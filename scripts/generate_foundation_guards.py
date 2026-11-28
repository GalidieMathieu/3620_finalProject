"""Generate explicit, reversible PostgreSQL guards from the accepted catalog."""
import hashlib
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'backend'))
from apps.market_data.table_files.contracts import effective_catalog


def main():
    catalog = effective_catalog(root)
    excluded = {'customer_business_case','customer_business_cashflow','simulation_forecast_evaluation'}
    tables = [t for t in catalog['tables'] if t['status'].startswith('PROPOSED') and t['name'] not in excluded]
    sql = []
    reverse = []
    def constraint(table, suffix, expression):
        name = 'nsg_' + hashlib.sha256((table+suffix).encode()).hexdigest()[:18]
        sql.append(f'ALTER TABLE "{table}" ADD CONSTRAINT "{name}" {expression};')
        reverse.insert(0, f'ALTER TABLE "{table}" DROP CONSTRAINT IF EXISTS "{name}";')
    for table in tables:
        name = table['name']
        for i, fk in enumerate(table['composite_foreign_keys']):
            left = ','.join('"'+c+'"' for c in fk['columns'])
            right = ','.join('"'+c+'"' for c in fk['target_columns'])
            constraint(name,'composite'+str(i),f'FOREIGN KEY ({left}) REFERENCES "{fk["target_table"]}" ({right}) ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED')
        for col in table['columns']:
            if col['type'] == 'jsonb':
                cap = 1024*1024
                constraint(name, 'json'+col['name'], f"CHECK (jsonb_typeof(\"{col['name']}\")='object' AND octet_length(\"{col['name']}\"::text)<={cap})")
        if table['owner'] in ('customer','simulation'):
            trigger = 'nsg_owner_' + hashlib.sha256(name.encode()).hexdigest()[:12]
            sql.append(f"CREATE TRIGGER {trigger} BEFORE UPDATE ON {name} FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');")
            reverse.insert(0, f'DROP TRIGGER IF EXISTS {trigger} ON {name};')
    checks = {
        'market_data_spatial_feature': [
            'native_geom IS NULL OR ST_SRID(native_geom)=native_srid',
            "analysis_geom IS NULL OR (ST_SRID(analysis_geom)=26912 AND quality_details ? 'analysis_transform')", 'NOT property_eligible'],
        'market_data_address_parcel_match': ['NOT property_specific_use_approved'],
        'market_data_parcel_tax_group': ['NOT property_specific_use_approved AND NOT assessment_year_verified'],
        'market_data_zip_county_crosswalk': ['NOT property_specific_use_approved', 'source_quarter BETWEEN 1 AND 4',
            'res_ratio BETWEEN 0 AND 1 AND bus_ratio BETWEEN 0 AND 1 AND oth_ratio BETWEEN 0 AND 1 AND tot_ratio BETWEEN 0 AND 1'],
        'market_data_instrument': ["identity_kind<>'research_universe' OR (source_tradable IS FALSE AND usage_restriction='research_only')"],
        'customer_property_cost': ['(amount IS NULL) <> (rate_percent IS NULL)',
            'amount IS NULL OR amount>=0', 'rate_percent IS NULL OR (rate_percent>=0 AND rate_base IS NOT NULL)',
            "(tax_year IS NULL AND assessment_year IS NULL AND taxable_value IS NULL) OR cost_code='property_tax'"],
        'customer_position': ['quantity>=0', 'cost_basis IS NULL OR cost_basis>=0'],
        'customer_property_unit': ['bedrooms IS NULL OR bedrooms>=0'],
        'customer_product_quote': ["quote_kind='loan' OR (loan_principal IS NULL AND loan_term_months IS NULL AND points_percent IS NULL)",
            'loan_principal IS NULL OR loan_principal>=0', 'loan_term_months IS NULL OR loan_term_months>0', 'points_percent IS NULL OR points_percent>=0'],
        'simulation_revision': ['horizon_months>0',
            'octet_length(household_snapshot::text)+octet_length(property_snapshot::text)+octet_length(investment_snapshot::text)+octet_length(assumptions::text)+octet_length(input_provenance::text)<=4194304'],
        'simulation_result': ["(value_state='available' AND value IS NOT NULL) OR (value_state IN('unavailable','not_applicable') AND value IS NULL)",
            "unit NOT IN('USD','usd','currency','money') OR currency IS NOT NULL"],
        'simulation_rule_evidence': ['private_document_id IS NULL OR public_artifact_id IS NULL',
            "review_state<>'reviewed' OR (reviewed_at IS NOT NULL AND (private_document_id IS NOT NULL OR public_artifact_id IS NOT NULL))"],
    }
    bedroom = "(bedroom_definition IN('unsegmented','unreported') AND bedrooms_min IS NULL AND bedrooms_max IS NULL) OR (bedroom_definition='exact' AND bedrooms_min>=0 AND bedrooms_min=bedrooms_max) OR (bedroom_definition='range' AND bedrooms_min>=0 AND bedrooms_max>=bedrooms_min) OR (bedroom_definition='open_ended' AND bedrooms_min>=0 AND bedrooms_max IS NULL)"
    checks['market_data_housing_segment'] = [bedroom]
    checks['customer_property'] = [bedroom]
    for table, conditions in checks.items():
        for i, condition in enumerate(conditions):
            constraint(table, 'semantic'+str(i), 'CHECK ('+condition+')')
    body = (root / 'scripts/foundation_guard_functions.sql').read_text()
    sql.append(body)
    reverse.insert(0, 'DROP FUNCTION IF EXISTS ns_foundation_children_insert() CASCADE; DROP FUNCTION IF EXISTS ns_foundation_child_change() CASCADE; DROP FUNCTION IF EXISTS ns_foundation_private_guard() CASCADE;')
    # release ownership: scalar key, row lookup, set lookup over transition rows
    release_owners = {}
    for table in tables:
        name=table['name']
        if table['owner']=='market_data' and any(c['name']=='release_id' for c in table['columns']):
            release_owners[name] = ('release_id', 'SELECT $1::bigint', 'SELECT DISTINCT release_id FROM new_rows')
    for table, key, parent in [('market_data_spatial_feature','layer_id','market_data_spatial_layer'),
                                ('market_data_coverage_rule','policy_id','market_data_coverage_policy'),
                                ('market_data_address_parcel_candidate','match_id','market_data_address_parcel_match'),
                                ('market_data_parcel_tax_candidate_key','group_id','market_data_parcel_tax_group')]:
        release_owners[table]=(key, f'SELECT release_id FROM {parent} WHERE id=$1',f'SELECT DISTINCT p.release_id FROM new_rows n JOIN {parent} p ON p.id=n.{key}')
    release_owners['market_data_geography_feature']=('feature_id',
        'SELECT l.release_id FROM market_data_spatial_feature f JOIN market_data_spatial_layer l ON l.id=f.layer_id WHERE f.id=$1',
        'SELECT DISTINCT l.release_id FROM new_rows n JOIN market_data_spatial_feature f ON f.id=n.feature_id JOIN market_data_spatial_layer l ON l.id=f.layer_id')
    for table, (key, row_query, set_query) in release_owners.items():
        sql.append(f"CREATE TRIGGER nsg_insert AFTER INSERT ON {table} REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('{set_query}');")
        sql.append(f"CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('{key}','{row_query}');")
    for table in tables:
        name=table['name']
        if table['owner']=='market_data' and name not in release_owners:
            sql.append(f'CREATE TRIGGER nsg_immutable BEFORE UPDATE OR DELETE ON {name} FOR EACH ROW EXECUTE FUNCTION ns_md_immutable_guard();')
            reverse.insert(0,f'DROP TRIGGER IF EXISTS nsg_immutable ON {name};')
        if table['owner']=='simulation':
            sql.append(f'CREATE TRIGGER nsg_private BEFORE INSERT OR UPDATE OR DELETE ON {name} FOR EACH ROW EXECUTE FUNCTION ns_foundation_private_guard();')
    # Preserve old functions on reverse, rather than rewriting historical migrations.
    old=(root/'backend/apps/market_data/migrations/0002_integrity_guards.py').read_text()
    import ast
    old_sql=next(ast.literal_eval(n.value) for n in ast.parse(old).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SQL' for t in n.targets))
    for function in ['ns_md_release_guard','ns_md_staging_guard','ns_md_publication_guard']:
        start=old_sql.index('CREATE FUNCTION '+function)
        end=old_sql.index('END $$;',start)+len('END $$;')
        reverse.insert(0,old_sql[start:end].replace('CREATE FUNCTION','CREATE OR REPLACE FUNCTION',1))
        if function == 'ns_md_staging_guard':
            replacement = old_sql[start:end].replace('CREATE FUNCTION','CREATE OR REPLACE FUNCTION',1)
            replacement = replacement.replace("WHEN 'prepared_observations' THEN 'prepared'", "WHEN 'prepared_observations' THEN 'prepared' WHEN 'prepared_spatial' THEN 'prepared' WHEN 'prepared_reference' THEN 'prepared' WHEN 'prepared_relations' THEN 'prepared'")
            sql.append(replacement)
        if function == 'ns_md_publication_guard':
            replacement = old_sql[start:end].replace('CREATE FUNCTION','CREATE OR REPLACE FUNCTION',1)
            replacement = replacement.replace('BEGIN', "BEGIN\n  IF EXISTS(SELECT 1 FROM market_data_datasetrelease WHERE id=NEW.active_release_id AND contract_version='northstar-table-files/v1') THEN\n    RAISE EXCEPTION 'Research table-file imports are not publication-approved' USING ERRCODE='23514';\n  END IF;", 1)
            sql.append(replacement)
    migration_dir=root/'backend/apps/market_data/migrations'
    market_dependency=sorted(p.stem for p in migration_dir.glob('0005_*.py'))[-1]
    deps=[('market_data',market_dependency)]
    for domain in ['customer','simulation']:
        deps.append((domain,sorted(p.stem for p in (root/'backend/apps'/domain/'migrations').glob('0*.py'))[-1]))
    # market indexes may be a new 0006 migration; guard number follows that graph.
    market_latest=sorted(p.stem for p in migration_dir.glob('0*.py'))[-1]
    if not market_latest.endswith('foundation_guards'):
        deps[0]=('market_data',market_latest)
        number=int(market_latest.split('_')[0])+1
    else:
        number=int(market_latest.split('_')[0])
    target=migration_dir/f'{number:04d}_foundation_guards.py'
    target.write_text('"""Owner, release, spatial and sealed-input guards; existing history preserved."""\nfrom django.db import migrations\n\nSQL = r"""\n'+'\n'.join(sql)+'\n"""\n\nREVERSE_SQL = r"""\n'+'\n'.join(reverse)+'\n"""\n\nclass Migration(migrations.Migration):\n    dependencies = '+repr(deps)+'\n    operations = [migrations.RunSQL(SQL, REVERSE_SQL)]\n',encoding='utf8')
    print('Generated',target.relative_to(root))


if __name__ == '__main__':
    main()
