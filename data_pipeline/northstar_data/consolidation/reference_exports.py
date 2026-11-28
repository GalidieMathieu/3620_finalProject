"""Materialize existing reference/provenance tables from preserved local inputs."""

from collections import defaultdict
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
from pathlib import Path
import re

from shapely import set_srid, to_wkb
from shapely.geometry import shape

from .build import NULL, VERSION, identity, read_csv
from .storage import dump, sha


def project(root):
    csv.field_size_limit(2**31 - 1)
    root = root.resolve()
    mp = root / 'data/sql_ready/v1/manifest.json'
    manifest = json.loads(mp.read_text())
    if manifest.get('reference_geometry_and_acquisition_projected'):
        return
    if manifest['file_validation_status'] != 'PASS':
        raise ValueError('Require an existing fully validated export')
    out = mp.parent
    catalog = json.loads((root / manifest['schema_catalog']).read_text())
    tables = {t['name']: t for t in catalog['tables']}
    entries = {x['table'].split('.')[1]: x for x in manifest['files']}
    index = json.loads((root / 'data/relocation_index.json').read_text())['paths']
    original = json.loads(json.dumps(manifest))
    dump(
        root / 'data/reports/consolidation/manifest_before_reference_projection.json',
        original,
    )
    small_names = (
        'market_data_datasource',
        'market_data_marketdataset',
        'market_data_datasetrelease',
        'market_data_dataartifact',
        'market_data_releaseartifact',
        'market_data_geography',
        'market_data_spatial_layer',
        'market_data_coverage_rule',
        'market_data_marketmetric',
        'market_data_marketseries',
    )
    records = {
        name: list(read_csv(root / entries[name]['file'])) for name in small_names
    }
    records['market_data_geography_feature'] = []
    records['market_data_acquisition_event'] = []
    records['market_data_housing_segment'] = []
    artifacts = {x['sha256']: x for x in records['market_data_dataartifact']}
    aid = {x['id']: x for x in records['market_data_dataartifact']}
    sources = {x['code']: x['id'] for x in records['market_data_datasource']}
    ds = {x['code']: x for x in records['market_data_marketdataset']}
    releases = {x['dataset_id']: x for x in records['market_data_datasetrelease']}
    geos = {
        (x['namespace'], x['external_code']): x
        for x in records['market_data_geography']
    }
    allowed = {x['geography_id']: x for x in records['market_data_coverage_rule']}
    now = datetime.now(timezone.utc).isoformat()
    appended = []
    observations = []
    results = []

    def enc(value):
        return json.dumps(
            value, separators=(',', ':'), ensure_ascii=True, allow_nan=False
        )

    def add_geo(namespace, code, name, version, level='county'):
        key = (namespace, code)
        if key in geos:
            return geos[key]['id']
        ident = str(identity('market_data_geography', str((namespace, code, version))))
        row = dict(
            id=ident,
            namespace=namespace,
            external_code=code,
            name=name,
            level=level,
            state_code='UT',
            boundary_version=version,
            metadata=enc({'property_eligible': False, 'source_identifier_only': True}),
        )
        records['market_data_geography'].append(row)
        geos[key] = row
        return ident

    def dataset(code, artifact, source, definition):
        if code in ds:
            ds[code]['payload_kind'] = 'reference'
            return ds[code]['id'], releases[ds[code]['id']]['id']
        did = str(identity('market_data_marketdataset', code))
        rid = str(identity('market_data_datasetrelease', code))
        d = dict(
            id=did,
            source_id=sources[source],
            code=code,
            name=code.replace('_', ' '),
            description=definition,
            source_url=artifact['source_url'],
            methodology_url=NULL,
            configuration=enc(
                {
                    'publication_approved': False,
                    'property_eligible': False,
                    'rights': 'SOURCE_SPECIFIC_REFERENCE_PRIVATE_UNTIL_CLEARED',
                }
            ),
            active='true',
            last_checked_at=NULL,
            payload_kind='reference',
        )
        r = dict(
            id=rid,
            dataset_id=did,
            release_fingerprint=hashlib.sha256(
                (code + artifact['sha256']).encode()
            ).hexdigest(),
            contract_version='northstar-table-files/v1',
            preparation_version=VERSION,
            source_version_label=artifact['sha256'],
            source_published_at=NULL,
            first_seen_at=now,
            validation_state='pending',
            validation_summary=enc({'publication_approved': False}),
            validated_at=NULL,
            created_at=now,
        )
        records['market_data_marketdataset'].append(d)
        records['market_data_datasetrelease'].append(r)
        ds[code] = d
        releases[did] = r
        records['market_data_releaseartifact'].append(
            dict(
                id=str(
                    identity(
                        'market_data_releaseartifact',
                        (rid, artifact['id'], 'source_input'),
                    )
                ),
                release_id=rid,
                artifact_id=artifact['id'],
                role='source_input',
                position='0',
            )
        )
        return did, rid

    def feature(
        code, lid, native_id, geom, attrs, county=None, gid=None, artifact=None, mode=''
    ):
        record = code + ':' + str(native_id)
        fid = str(identity('market_data_spatial_feature', record))
        if geom is not None and geom['type'] in ('Polygon', 'MultiPolygon'):
            polygons = (
                [geom['coordinates']]
                if geom['type'] == 'Polygon'
                else geom['coordinates']
            )
            if any(
                ring and ring[0] != ring[-1] for polygon in polygons for ring in polygon
            ):
                raise ValueError(
                    'Unclosed native ring requires explicit quarantine; do not auto-repair'
                )
        obj = shape(geom) if geom is not None else None
        if obj is not None:
            bounds = obj.bounds
            if not obj.is_empty and not (
                -180 <= bounds[0] <= bounds[2] <= 180
                and -90 <= bounds[1] <= bounds[3] <= 90
            ):
                raise ValueError('Reference geometry not EPSG4326: ' + record)
        geometry = (
            to_wkb(set_srid(obj, 4326), hex=True, include_srid=True)
            if obj is not None
            else NULL
        )
        rule = allowed.get(str(gid), {})
        row = dict(
            id=fid,
            layer_id=lid,
            source_record_id=record,
            source_oid=str(native_id),
            native_srid='4326',
            native_geom=geometry,
            analysis_geom=NULL,
            county_fips=county or NULL,
            source_vintage=NULL,
            geometry_missing=str(obj is None).lower(),
            geometry_valid=str(bool(obj is not None and obj.is_valid)).lower(),
            county_boundary_checked='false',
            outside_source_county=NULL,
            crosses_county_boundary=NULL,
            display_candidate=str(
                rule.get('display_allowed') == 'true'
                and rule.get('requires_boundary_review') == 'false'
            ).lower(),
            property_eligible='false',
            native_attributes=enc(attrs),
            quality_details=enc(
                {
                    'geometry_mode': mode,
                    'empty_native_geometry': bool(obj is not None and obj.is_empty),
                    'county_intersection_not_recomputed': True,
                    'no_geometry_repair': True,
                }
            ),
        )
        appended.append(row)
        if gid is not None:
            records['market_data_geography_feature'].append(
                dict(
                    id=str(identity('market_data_geography_feature', (gid, fid))),
                    geography_id=str(gid),
                    feature_id=fid,
                    mapping_method='literal_source_identifier_same_retained_reference',
                    review_state='candidate',
                    evidence_artifact_id=artifact['id'],
                )
            )

    for name, code, namespace in [
        ('gis_counties', 'ugrc_county_boundary_reference', 'ugrc_county_fips'),
        (
            'gis_municipal',
            'ugrc_municipal_boundary_reference',
            'ugrc_municipality_fips',
        ),
        (
            'gis_zips',
            'ugrc_postal_zip_boundary_reference',
            'ugrc_approximate_postal_zip',
        ),
    ]:
        old = 'data/raw/' + name + '.geojson'
        path = root / index[old]
        artifact = artifacts[sha(path)]
        _, rid = dataset(
            code,
            artifact,
            'utah-gis',
            'Existing publisher GeoJSON assembled from retained HTTP pages; reference/display only. Source IDs and native coordinates retained, no financial/property approval.',
        )
        features = json.loads(path.read_text())['features']
        lid = str(identity('market_data_spatial_layer', code))
        records['market_data_spatial_layer'].append(
            dict(
                id=lid,
                release_id=rid,
                artifact_id=artifact['id'],
                source_id=code,
                layer_name=name,
                layer_kind='boundary',
                native_srid='4326',
                geometry_mode='publisher_geojson_outsr4326_assembly',
                source_vintage_label=artifact['sha256'],
                feature_count=str(len(features)),
                source_identifier_kind='OBJECTID',
                descriptor=enc(
                    {
                        'source_file_srid': 4326,
                        'native_http_representation_preserved': True,
                        'original_representation': 'assembled GeoJSON from retained publisher HTTP bodies',
                        'source_input_sha256': artifact['sha256'],
                        'property_eligible': False,
                    }
                ),
            )
        )
        before = len(appended)
        for x in features:
            a = x['properties']
            native = a['OBJECTID']
            gid = None
            county = None
            if name == 'gis_counties':
                county = a['FIPS_STR']
                gid = add_geo(
                    namespace,
                    county,
                    a['NAME'],
                    'source_snapshot_' + artifact['sha256'][:24],
                )
            elif name == 'gis_municipal':
                candidate = geos.get((namespace, str(a.get('FIPS', '')).zfill(5)))
                if candidate:
                    gid = candidate['id']
            else:
                candidate = geos.get((namespace, str(a.get('ZIP5', '')).zfill(5)))
                if candidate:
                    gid = candidate['id']
            feature(
                code,
                lid,
                native,
                x['geometry'],
                a,
                county,
                gid,
                artifact,
                'publisher_geojson_outsr4326_assembly',
            )
        results.append(
            {
                'dataset': code,
                'records': len(appended) - before,
                'kind': 'reused_original_reference',
            }
        )

    # The existing V4 prepared reference is a declared reprojected representation;
    # retain that SRID/mode explicitly, never relabel it as original publisher 3857.
    inventory = list(
        read_csv(
            root
            / 'data/reports/acquired/v4-fa705c1c85f0ef84a1f24149/PREPARED_DATASET_INVENTORY.csv'
        )
    )
    item = next(
        x for x in inventory if x['dataset'] == 'fema_utah_county_risk_reference'
    )
    path = root / item['path']
    artifact = artifacts[sha(path)]
    code = item['dataset']
    _, rid = dataset(code, artifact, 'fema', item['definition'])
    lid = str(identity('market_data_spatial_layer', code))
    native_rows = list(read_csv(path))
    records['market_data_spatial_layer'].append(
        dict(
            id=lid,
            release_id=rid,
            artifact_id=artifact['id'],
            source_id=code,
            layer_name=code,
            layer_kind='boundary',
            native_srid='4326',
            geometry_mode='declared_reprojected_reference_from_3857',
            source_vintage_label=artifact['sha256'],
            feature_count=str(len(native_rows)),
            source_identifier_kind='source_object_id',
            descriptor=enc(
                {
                    'import_representation_srid': 4326,
                    'original_publisher_native_srid': 3857,
                    'reprojection_previously_completed_in_v4': True,
                    'no_new_reprojection_or_geometry_repair': True,
                    'original_3857_bytes_retained': True,
                    'not_parcel_risk_or_insurance_quote': True,
                }
            ),
        )
    )
    for x in native_rows:
        if x['geometry_srid'] != '4326':
            raise ValueError('Unexpected FEMA prepared reference CRS')
        gid = add_geo(
            'fema_county_fips',
            x['county_fips'],
            x['county_name'],
            'source_snapshot_' + artifact['sha256'][:24],
        )
        feature(
            code,
            lid,
            x['source_object_id'],
            json.loads(x['geometry_geojson']),
            json.loads(x['attributes_json']),
            x['county_fips'],
            gid,
            artifact,
            'declared_reprojected_reference_from_3857',
        )
    results.append(
        {
            'dataset': code,
            'records': len(native_rows),
            'kind': 'reused_declared_v4_reference_representation',
        }
    )

    # Twenty already-prepared HUD area/bedroom values fit the existing scalar
    # schema exactly. Fiscal dates and area identities stay distinct from county
    # aliases, current asking rents and source observations taken on a day.
    item = next(x for x in inventory if x['dataset'] == 'hud_fmr_area_fy2027_backlog')
    code = item['dataset']
    did = ds[code]['id']
    rid = releases[did]['id']
    path = root / item['path']
    metrics = {x['code']: x for x in records['market_data_marketmetric']}
    metric = metrics['hud_gross_monthly_fmr_usd']
    series_info = {x['id']: x for x in records['market_data_marketseries']}
    for i, x in enumerate(read_csv(path), 1):
        key = ('hud_fmr_area_entity', x['hud_area_entity_id'])
        if key not in geos:
            version = 'hud_fmr_area_fy2027_native_entity'
            gid = str(identity('market_data_geography', str((key[0], key[1], version))))
            g = dict(
                id=gid,
                namespace=key[0],
                external_code=key[1],
                name=x['hud_area_name'],
                level='metro',
                state_code=NULL,
                boundary_version=version,
                metadata=enc(
                    {
                        'included_counties_source': x['included_counties_source'],
                        'not_census_cbsa_or_municipal_polygon': True,
                        'property_eligible': False,
                    }
                ),
            )
            records['market_data_geography'].append(g)
            geos[key] = g
        gid = geos[key]['id']
        segment = 'bedrooms_' + x['bedrooms_exact']
        key_text = enc((code, metric['code'], gid, 'annual', segment))
        sid = str(identity('market_data_marketseries', key_text))
        s = dict(
            id=sid,
            dataset_id=did,
            metric_id=metric['id'],
            geography_id=gid,
            source_series_key=hashlib.sha256(key_text.encode()).hexdigest(),
            frequency='annual',
            segment_code=segment,
            seasonal_adjustment='not_applicable',
            methodology_code='hud_publisher_methodology',
            description='HUD FY2027 area-level gross policy rent; county aliases are not independent new rent measurements.',
            is_active='true',
        )
        records['market_data_marketseries'].append(s)
        series_info[sid] = s
        observations.append(
            dict(
                id=str(
                    identity(
                        'market_data_marketobservation', (rid, sid, x['period_end'])
                    )
                ),
                release_id=rid,
                series_id=sid,
                reference_date=x['period_end'],
                period_start=x['period_start'],
                period_end=x['period_end'],
                value=x['gross_fmr_usd_month'],
                validation_status='warning_accepted',
                source_row_number=str(i),
                observation_metadata=enc(
                    {
                        'measurement': x['measurement'],
                        'fiscal_year': x['fiscal_year'],
                        'reference_date_is_fiscal_label_not_point_observation': True,
                        'included_counties_source': x['included_counties_source'],
                        'bedrooms_exact': x['bedrooms_exact'],
                        'county_aliases_not_independent_measurements': True,
                        'prepared_sha256': sha(path),
                        'prepared_row': i,
                        'publication_approved': False,
                        'property_eligibility': False,
                    }
                ),
            )
        )

    # Segment projections use literal source definitions only. They never join
    # separate property-type and bedroom marginals or certify a legal house type.
    ds_by_id = {x['id']: x['code'] for x in records['market_data_marketdataset']}
    metric_by_id = {x['id']: x['code'] for x in records['market_data_marketmetric']}
    source_meta = {}
    candidates = {
        x['id']
        for x in records['market_data_marketseries']
        if ds_by_id[x['dataset_id']].startswith(
            ('zillow_', 'hud_fmr_', 'acs_', 'manual_')
        )
    }
    for row in read_csv(root / entries['market_data_marketobservation']['file']):
        if row['series_id'] in candidates and row['series_id'] not in source_meta:
            source_meta[row['series_id']] = json.loads(row['observation_metadata'])
    for row in observations:
        source_meta[row['series_id']] = json.loads(row['observation_metadata'])
    for s in records['market_data_marketseries']:
        code = ds_by_id[s['dataset_id']]
        metriccode = metric_by_id[s['metric_id']]
        meta = source_meta.get(s['id'], {})
        typ = None
        measurement = 'unknown'
        bed = ''
        label = s['segment_code']
        if code.startswith('zillow_zhvi_'):
            typ = 'mixed_sfr_condo'
            measurement = 'not_applicable'
            bed = 'all'
        elif code.startswith('zillow_zori_'):
            typ = 'mixed_sfr_condo_multifamily'
            measurement = 'typical_market'
            bed = 'all'
        elif code.startswith('hud_fmr_') and re.fullmatch(r'bedrooms_\d+', label):
            typ = 'publisher_unsegmented_housing'
            measurement = 'gross_policy'
            bed = label.split('_')[-1]
        elif 'b25031' in code:
            shell = meta.get('table_shell', {})
            label = shell.get('src_label', label)
            typ = 'unsegmented_survey_housing'
            measurement = 'gross_survey'
            if label.lower().startswith('total'):
                bed = 'all'
            elif label.lower() == 'no bedroom':
                bed = '0'
            else:
                match = re.match(r'(\d+)\s+(.*)', label)
                if match:
                    bed = match[1] + ('+' if 'more' in match[2] else '')
        elif code.startswith('acs_') and 'median_gross_rent' in metriccode:
            typ = 'unsegmented_survey_housing'
            measurement = 'gross_survey'
            bed = 'all'
        elif code.startswith('manual_'):
            try:
                native = json.loads(label)
            except ValueError:
                continue
            native_type = native.get('property_type', '')
            typ = (
                'publisher_labelled_housing'
                if native_type
                else 'publisher_unreported_type'
            )
            bed = native.get(
                'bedrooms_exact',
                native.get('bedrooms', native.get('bedroom_category', '')),
            )
            # Source reports are transcriptions with unconfirmed statistic/fee
            # definitions; do not relabel them as executed or gross rents.
            measurement = 'unknown'
        if typ is None:
            continue
        bed = str(bed)
        minimum = maximum = NULL
        definition = 'unreported'
        if bed.isdigit():
            definition = 'exact'
            minimum = maximum = bed
        elif re.fullmatch(r'\d+\+', bed):
            definition = 'open_ended'
            minimum = bed[:-1]
        elif bed.lower() in ('studio', '0br'):
            definition = 'exact'
            minimum = maximum = '0'
        elif bed.lower() == 'all':
            definition = 'unsegmented'
        records['market_data_housing_segment'].append(
            dict(
                series_id=s['id'],
                property_type_code=typ,
                bedroom_definition=definition,
                bedrooms_min=minimum,
                bedrooms_max=maximum,
                rent_measurement=measurement,
                utilities_included=NULL,
                publisher_segment_label=label,
                projection_version='literal_source_segments/v1',
            )
        )

    # Known per-file dates/status/URLs are evidence; do not infer a new download
    # or a successful measurement acquisition from existence or a checksum.
    consumers = defaultdict(set)
    for link in records['market_data_releaseartifact']:
        consumers[str(link['artifact_id'])].add(
            next(
                d['id']
                for d in records['market_data_marketdataset']
                if d['id']
                == next(
                    r['dataset_id']
                    for r in records['market_data_datasetrelease']
                    if r['id'] == link['release_id']
                )
            )
        )
    events = {}
    ledger = list(read_csv(root / 'docs/data/DATA_RELOCATION_MANIFEST.csv'))
    by_old = {x['original_path']: x for x in ledger}
    for r in ledger:
        obj = artifacts.get(r['sha256'])
        if (
            not obj
            or obj['kind'] != 'raw_source'
            or int(obj['size_bytes']) == 0
            or not r['acquired_at']
        ):
            continue
        try:
            captured = datetime.fromisoformat(r['acquired_at'].replace('Z', '+00:00'))
            if captured.tzinfo is None:
                continue
            captured = captured.astimezone(timezone.utc).isoformat()
        except ValueError:
            continue
        url = (
            r['source_url']
            if r['source_url'] and len(r['source_url']) <= 2048
            else NULL
        )
        receipt = None
        for candidate in (
            r['original_path'] + '.receipt.json',
            str(Path(r['original_path']).with_suffix('.receipt.json')).replace(
                '\\', '/'
            ),
        ):
            if candidate in by_old and by_old[candidate]['sha256'] in artifacts:
                receipt = artifacts[by_old[candidate]['sha256']]['id']
                break
        for did in consumers[obj['id']]:
            key = (did, obj['sha256'], captured, url)
            if key in events:
                continue
            fp = hashlib.sha256(enc(key).encode()).hexdigest()
            events[key] = dict(
                id=str(identity('market_data_acquisition_event', fp)),
                dataset_id=did,
                artifact_id=obj['id'],
                receipt_artifact_id=receipt or NULL,
                event_fingerprint=fp,
                acquired_at=captured,
                recorded_at=now,
                locally_documented_url=url,
                origin='preserved_input_receipt',
                source_version_label=obj['sha256'],
                receipt_metadata=enc(
                    {
                        'source_status_as_recorded': r['source_status'],
                        'original_location': r['original_path'],
                        'evidence_ledger': 'docs/data/DATA_RELOCATION_MANIFEST.csv',
                        'not_a_new_download': True,
                        'successful_measurement_not_inferred_from_retention': True,
                        'per_consumer_dataset_context_not_independent_download_count': True,
                    }
                ),
            )
    records['market_data_acquisition_event'] = list(events.values())

    def write(name, values):
        path = out / 'public' / (name + '.csv.gz')
        with (
            path.open('wb') as raw,
            gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as gz,
            io.TextIOWrapper(gz, encoding='utf-8', newline='') as f,
        ):
            w = csv.DictWriter(
                f,
                fieldnames=[c['name'] for c in tables[name]['columns']],
                lineterminator='\n',
            )
            w.writeheader()
            w.writerows(values)
        entry = entries.setdefault(
            name,
            {
                'table': 'public.' + name,
                'file': path.relative_to(root).as_posix(),
                'columns': [c['name'] for c in tables[name]['columns']],
                'schema_status': tables[name]['status'],
                'conflict_handling': 'Isolated staging; canonical natural-key reconciliation/FK remap; identical SHA NOOP; no finalized-release overwrite',
            },
        )
        entry.update(sha256=sha(path), bytes=path.stat().st_size, records=len(values))

    # First all reference dimensions/edges, then append one headerless gzip member
    # to the existing fully validated spatial-feature CSV. Existing rows unchanged.
    for name, values in records.items():
        write(name, values)
    name = 'market_data_spatial_feature'
    entry = entries[name]
    path = root / entry['file']
    with (
        path.open('ab') as raw,
        gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as gz,
        io.TextIOWrapper(gz, encoding='utf-8', newline='') as f,
    ):
        w = csv.DictWriter(f, fieldnames=entry['columns'], lineterminator='\n')
        w.writerows(appended)
    entry.update(
        records=entry['records'] + len(appended),
        bytes=path.stat().st_size,
        sha256=sha(path),
    )
    if observations:
        entry = entries['market_data_marketobservation']
        path = root / entry['file']
        with (
            path.open('ab') as raw,
            gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as gz,
            io.TextIOWrapper(gz, encoding='utf-8', newline='') as f,
        ):
            w = csv.DictWriter(f, fieldnames=entry['columns'], lineterminator='\n')
            w.writerows(observations)
        entry.update(
            records=entry['records'] + len(observations),
            bytes=path.stat().st_size,
            sha256=sha(path),
        )
    for i, name in enumerate(
        [
            n
            for level in catalog['fk_topological_levels']
            for n in level
            if n in entries
        ],
        1,
    ):
        entries[name]['import_sequence'] = i
    manifest['files'] = sorted(entries.values(), key=lambda x: x['import_sequence'])
    manifest['tables_without_external_files'] = [
        x
        for x in manifest['tables_without_external_files']
        if x['table'].split('.')[1] not in entries
    ]
    manifest['file_validation_status'] = 'PENDING_REFERENCE_PROJECTION'
    manifest['reference_geometry_and_acquisition_projected'] = True
    manifest['provenance_fingerprints_sealed'] = False
    dump(mp, manifest)
    dump(
        root / 'docs/data/REFERENCE_PROJECTION_RECONCILIATION.json',
        {
            'status': 'PROJECTED_PENDING_FULL_CONTRACT_CHECK',
            'source_layers': results,
            'new_reference_features': len(appended),
            'geography_feature_edges': len(records['market_data_geography_feature']),
            'literal_source_housing_segments': len(
                records['market_data_housing_segment']
            ),
            'hud_area_policy_observations': len(observations),
            'receipt_based_acquisition_contexts': len(events),
            'new_downloads': 0,
            'original_spatial_rows_unchanged': original['files'][
                next(
                    i
                    for i, x in enumerate(original['files'])
                    if x['table'] == 'public.market_data_spatial_feature'
                )
            ]['records'],
        },
    )
