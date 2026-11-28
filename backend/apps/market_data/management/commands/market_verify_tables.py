"""Read-only integrity and source-value checks for the canonical import."""
from collections import Counter
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from django.apps import apps
from django.contrib.gis.geos import GEOSGeometry
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from psycopg import sql

from apps.market_data.models import Geography, Instrument, MarketObservation
from apps.market_data.table_files.attestation import NULL, rows
from apps.market_data.table_files.contracts import effective_catalog, sha
from apps.market_data.table_files.importer import scoped_counts, verify_release_states, key_ranges


class Command(BaseCommand):
    help = 'Verify completed table imports through live SQL, PostGIS and Django ORM.'

    def add_arguments(self,parser):
        parser.add_argument('--root',type=Path,default=Path('/workspace'))
        parser.add_argument('--report',type=Path,required=True)
        parser.add_argument('--skip-full-geometry',action='store_true')

    def handle(self,*args,**options):
        root=options['root'].resolve()
        manifest=json.loads((root/'data/sql_ready/v1/manifest.json').read_text())
        files={f['table'].split('.')[1]:f for f in manifest['files']}
        def source(short):return rows(root,files['market_data_'+short])
        releases=list(source('datasetrelease'))
        index=json.loads((root/'data/reports/database_foundation/attestations_v1_1/index.json').read_text())
        catalog=effective_catalog(root)
        deferred={'customer_business_case','customer_business_cashflow','simulation_forecast_evaluation'}
        report={'sealed_manifest_sha256':sha(root/'data/sql_ready/v1/manifest.json'),
                'database':connection.settings_dict['NAME'],'read_only':True,'checks':{},'limitations':[]}
        with transaction.atomic(),connection.cursor() as cursor:
            cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            report['checks']['release_states']='PASS' if verify_release_states(releases,index) else 'FAIL'
            report['input_row_counts']=scoped_counts(root,manifest,[int(r['id']) for r in releases])
            cursor.execute('SELECT version(),PostGIS_Full_Version()')
            report['server_version'],report['postgis_version']=cursor.fetchone()
            cursor.execute("SELECT schemaname,count(*) FROM pg_tables WHERE schemaname NOT IN('pg_catalog','information_schema') GROUP BY schemaname ORDER BY schemaname")
            report['physical_schema_table_counts']=dict(cursor.fetchall())
            domain_models=[m for m in apps.get_models() if m._meta.app_label in ('market_data','customer','simulation')]
            report['domain_model_counts']=dict(Counter(m._meta.app_label for m in domain_models))
            actual_tables=set(connection.introspection.table_names(cursor))
            expected={t['name'] for t in catalog['tables'] if t['name'] not in deferred}
            report['missing_tables']=sorted(expected-actual_tables)
            report['checks']['intended_tables']='PASS' if not report['missing_tables'] else 'FAIL'
            cursor.execute("SELECT count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace AND NOT convalidated")
            report['unvalidated_constraints']=cursor.fetchone()[0]
            report['checks']['validated_constraints']='PASS' if not report['unvalidated_constraints'] else 'FAIL'
            cursor.execute("SELECT contype,count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace GROUP BY contype")
            report['constraint_counts']=dict(cursor.fetchall())
            fk_results={}
            for table in catalog['tables']:
                if table['name'] in deferred:continue
                for col in table['columns']:
                    fk=col['fk']
                    if not fk:continue
                    cursor.execute(sql.SQL('SELECT count(*) FROM {} c LEFT JOIN {} p ON p.{}=c.{} WHERE c.{} IS NOT NULL AND p.{} IS NULL').format(
                        sql.Identifier(table['name']),sql.Identifier(fk['table']),sql.Identifier(fk['column']),
                        sql.Identifier(col['name']),sql.Identifier(col['name']),sql.Identifier(fk['column'])))
                    fk_results[table['name']+'.'+col['name']]=cursor.fetchone()[0]
            report['foreign_key_orphans']=fk_results
            report['checks']['all_foreign_keys']='PASS' if not any(fk_results.values()) else 'FAIL'
            private_counts={m._meta.db_table:m.objects.count() for m in domain_models if m._meta.app_label in ('customer','simulation')}
            report['application_owned_row_counts']=private_counts
            report['checks']['no_fabricated_private_rows']='PASS' if not any(private_counts.values()) else 'FAIL'
            cursor.execute('SELECT count(*) FROM market_data_spatial_feature WHERE property_eligible')
            report['property_eligible_spatial_features'] = cursor.fetchone()[0]
            cursor.execute('SELECT count(*) FROM market_data_address_parcel_match WHERE property_specific_use_approved')
            report['property_approved_address_matches'] = cursor.fetchone()[0]
            report['checks']['no_inferred_property_approval'] = 'PASS' if not (
                report['property_eligible_spatial_features'] or report['property_approved_address_matches']) else 'FAIL'
            cursor.execute('SELECT count(*) FROM market_data_spatial_feature WHERE native_geom IS NOT NULL AND ST_SRID(native_geom)<>native_srid')
            report['native_srid_mismatches']=cursor.fetchone()[0]
            report['checks']['native_srids']='PASS' if not report['native_srid_mismatches'] else 'FAIL'
            cursor.execute('SELECT native_srid,GeometryType(native_geom),count(*) FROM market_data_spatial_feature GROUP BY native_srid,GeometryType(native_geom) ORDER BY native_srid,GeometryType(native_geom)')
            report['native_geometry_groups']=[{'srid':s,'type':t,'count':c} for s,t,c in cursor.fetchall()]
            if not options['skip_full_geometry']:
                totals = [0] * 6
                next_progress = 200000
                for bounds, params in key_ranges(cursor, 'market_data_spatial_feature', 'id', 5000):
                    cursor.execute(sql.SQL("""WITH assessed AS MATERIALIZED (
                        SELECT geometry_valid,native_geom IS NULL AS missing,
                               CASE WHEN GeometryType(native_geom) IN('POINT','LINESTRING','POLYGON','MULTIPOINT','MULTILINESTRING','MULTIPOLYGON','GEOMETRYCOLLECTION')
                                         AND NOT ST_HasArc(native_geom)
                                    THEN ST_IsValid(native_geom,0) END AS actual_valid
                        FROM market_data_spatial_feature s WHERE {})
                        SELECT count(*),count(*) FILTER(WHERE missing),count(*) FILTER(WHERE actual_valid),
                               count(*) FILTER(WHERE actual_valid IS FALSE),count(*) FILTER(WHERE NOT missing AND actual_valid IS NULL),
                               count(*) FILTER(WHERE actual_valid IS NOT NULL AND actual_valid IS DISTINCT FROM geometry_valid) FROM assessed""").format(bounds), params)
                    totals = [left + right for left, right in zip(totals, cursor.fetchone())]
                    if totals[0] >= next_progress:
                        print('Native geometry validity:', totals[0], 'assessed', flush=True)
                        next_progress = totals[0] + 200000
                report['native_geometry_validity']=dict(zip(['features','missing','valid','invalid_retained','unsupported_curves','source_flag_differences'],totals))
                report['checks']['native_validity_assessed']='PASS' if totals[0] == files['market_data_spatial_feature']['records'] else 'FAIL'
                if report['native_geometry_validity']['unsupported_curves']:
                    report['limitations'].append('GEOS validity is not assessed for native arcs or other unsupported type forms; original geometries and flags remain preserved.')
                if report['native_geometry_validity']['source_flag_differences']:
                    report['limitations'].append('PostGIS/source validity flag differences are reported without repair or property approval.')
            else:
                report['native_geometry_validity']='NOT RUN: skipped for persistence-only recheck'
            cursor.execute("""WITH points AS MATERIALIZED (
                SELECT f.id,f.native_geom FROM market_data_spatial_feature f JOIN market_data_spatial_layer l ON l.id=f.layer_id
                WHERE l.layer_kind='address' AND CASE WHEN GeometryType(f.native_geom)='POINT'
                    THEN ST_IsValid(f.native_geom,0) ELSE false END ORDER BY f.id LIMIT 20),
                boundaries AS MATERIALIZED (
                SELECT f.id,f.native_geom,f.native_srid FROM market_data_spatial_feature f JOIN market_data_spatial_layer l ON l.id=f.layer_id
                WHERE l.layer_kind='boundary' AND CASE WHEN GeometryType(f.native_geom) IN('POLYGON','MULTIPOLYGON')
                    AND NOT ST_HasArc(f.native_geom) THEN ST_IsValid(f.native_geom,0) ELSE false END)
                SELECT count(*),count(*) FILTER(WHERE ST_Intersects(b.native_geom,ST_Transform(p.native_geom,b.native_srid))),
                       count(*) FILTER(WHERE ST_Contains(b.native_geom,ST_Transform(p.native_geom,b.native_srid)))
                FROM points p CROSS JOIN boundaries b""")
            pairs,intersections,contained=cursor.fetchone()
            report['spatial_queries']={'pairs':pairs,'intersections':intersections,'point_in_polygon':contained,'property_eligibility_inferred':False}
            report['checks']['spatial_queries']='PASS' if intersections and contained else 'FAIL'
            cursor.execute("SELECT indexdef FROM pg_indexes WHERE tablename='market_data_spatial_feature' AND indexdef ILIKE '%gist%'")
            report['spatial_indexes']=[r[0] for r in cursor.fetchall()]
            report['checks']['spatial_indexes']='PASS' if len(report['spatial_indexes'])==2 and any('WHERE' in s for s in report['spatial_indexes']) else 'FAIL'
            municipality=next(r for r in source('geography') if r['namespace']=='ugrc_municipality_fips')
            obj=Geography.objects.get(namespace=municipality['namespace'],external_code=municipality['external_code'],boundary_version=municipality['boundary_version'])
            assert obj.pk==int(municipality['id']) and obj.name==municipality['name'] and obj.metadata==json.loads(municipality['metadata'])
            report['orm_queries']={'municipality':{'status':'PASS','namespace':obj.namespace,'identifier':obj.external_code,'name':obj.name}}
            # A source-backed ordinary native shape also checks GeoDjango's
            # read converter, independently of the SQL-only curved-type checks.
            spatial_row = next(source('spatial_feature'))
            spatial_model = apps.get_model('market_data', 'SpatialFeature')
            feature = spatial_model.objects.select_related('layer__release__dataset__source').get(pk=int(spatial_row['id']))
            expected_geometry = GEOSGeometry(spatial_row['native_geom'])
            assert bytes(feature.native_geom.ewkb) == bytes(expected_geometry.ewkb)
            assert feature.native_srid == int(spatial_row['native_srid']) == feature.native_geom.srid
            assert feature.source_record_id == spatial_row['source_record_id']
            assert feature.native_attributes == json.loads(spatial_row['native_attributes'])
            report['orm_queries']['native_parcel_geometry'] = {
                'status':'PASS', 'feature_id':str(feature.pk), 'srid':feature.native_srid,
                'geometry_type':feature.native_geom.geom_type,
                'source':feature.layer.release.dataset.source.code,
                'expected_ewkb_sha256':hashlib.sha256(bytes(expected_geometry.ewkb)).hexdigest(),
                'actual_ewkb_sha256':hashlib.sha256(bytes(feature.native_geom.ewkb)).hexdigest(),
                'property_eligibility_inferred':False}
            series={r['id']:r for r in source('marketseries')};metrics={r['id']:r for r in source('marketmetric')}
            segments={r['series_id']:r for r in source('housing_segment')}
            wanted={'housing_history':'zhvi_typical_home_value_usd','rent_history':'zori_typical_observed_rent_usd_month',
                    'economic_history':'cpi_u_sa_1982_84_100','mortgage_history':'pmms_30y_fixed_rate_percent',
                    'restricted_return_proxy':'french_market_total_return_proxy','rental_bedroom_summary':'manual_reported_mean_usd'}
            selected={}
            for row in source('marketobservation'):
                s=series[row['series_id']];metric=metrics[s['metric_id']]
                for key,code in wanted.items():
                    if key in selected or metric['code']!=code:continue
                    if key=='rental_bedroom_summary' and segments.get(s['id'],{}).get('bedroom_definition')!='exact':continue
                    selected[key]=(row,s,metric)
            for key,(row,s,metric) in selected.items():
                value=MarketObservation.objects.select_related('series__dataset__source','series__geography','series__metric','release').get(
                    series__dataset_id=int(s['dataset_id']),series__metric_id=int(s['metric_id']),series__geography_id=int(s['geography_id']),
                    series_id=int(s['id']),release_id=int(row['release_id']),reference_date=date.fromisoformat(row['reference_date']))
                assert value.pk==int(row['id']) and value.value==Decimal(row['value'])
                assert value.observation_metadata==json.loads(row['observation_metadata'])
                assert value.period_start==(None if row['period_start']==NULL else date.fromisoformat(row['period_start']))
                assert value.period_end==(None if row['period_end']==NULL else date.fromisoformat(row['period_end']))
                assert value.source_row_number==(None if row['source_row_number']==NULL else int(row['source_row_number']))
                report['orm_queries'][key]={'status':'PASS','source':value.series.dataset.source.code,'metric':metric['code'],
                    'unit':value.series.metric.unit,'frequency':value.series.frequency,'date':value.reference_date.isoformat(),
                    'expected_value':row['value'],'actual_value':str(value.value),'release_fingerprint':value.release.release_fingerprint}
            report['checks']['representative_orm_values']='PASS' if set(wanted)<=set(selected) else 'FAIL'
            for row in source('instrument'):
                obj=Instrument.objects.get(pk=int(row['id']))
                assert obj.asset_class==row['asset_class'] and obj.definition==json.loads(row['definition'])
                if row['namespace']=='french_research_universe':assert obj.identity_kind=='research_universe' and obj.source_tradable is False
                assert obj.usage_restriction=='research_only'
            report['checks']['instrument_semantics']='PASS'
            report['limitations'] += ['Treasury daily/snapshot facts have no eligible scalar table-file representation; original artifacts retained.',
                'Individual advertised listings are retained artifacts; rental ORM checks use source-defined summaries, not executed leases or a joint type/bedroom cube.',
                'Table-file releases are unpublished research; financial/property eligibility and forward-return approval remain separate.']
        report['status']='PASS' if all(value=='PASS' for value in report['checks'].values()) else 'FAIL'
        options['report'].parent.mkdir(parents=True,exist_ok=True)
        options['report'].write_text(json.dumps(report,indent=2,default=str)+'\n',encoding='utf8')
        self.stdout.write(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(options['report'])}))
        if report['status']!='PASS':raise CommandError('Live table-file verification failed; inspect the report.')
