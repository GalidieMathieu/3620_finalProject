"""One-time explicit model projection of the validated effective catalog.

Generated model modules are ordinary reviewable source, not runtime schema loading.
No deferred business/forecast tables or financial engines are generated.
"""
import ast
import hashlib
import json
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'backend'))
from apps.market_data.table_files.contracts import effective_catalog


def generate():
    gate = json.loads((root / 'docs/database/STAGE1_AUDIT.json').read_text())
    if gate['stage_1'] not in ('PASS', 'PASS_WITH_NONBLOCKING_LIMITATIONS') or gate['blockers']:
        raise ValueError('Stage 1 must pass before model changes')
    catalog = effective_catalog(root)
    excluded = {'customer_business_case', 'customer_business_cashflow', 'simulation_forecast_evaluation'}
    tables = {t['name']: t for t in catalog['tables'] if t['name'] not in excluded}
    names = {}
    for name, table in tables.items():
        if table['status'] == 'EXISTING_B2':
            names[name] = table['model']
        elif table['owner'] != 'django_framework':
            names[name] = ''.join(x.title() for x in name.split('_')[2 if name.startswith('market_data_') else 1:])
    def relation(column):
        target = column['fk']['table']
        return 'auth.User' if target == 'auth_user' else tables[target]['owner'] + '.' + names[target]
    def attr(name):
        return name[:-3] if name.endswith('_id') else name
    def cname(table, suffix):
        return 'ns_' + hashlib.sha256((table + suffix).encode()).hexdigest()[:19]
    for domain in ('market_data', 'customer', 'simulation'):
        text = ['"""Validated foundation models; generated from the v1 catalog plus v1.1 amendment."""',
                'from decimal import Decimal', 'from django.db import models', 'from django.db.models import F, Q',
                'from functools import partial',
                'from django.contrib.postgres.indexes import GistIndex',
                'from django.db.models.functions import Now',
                'from django.utils import timezone as django_timezone',
                'from apps.foundation_fields import (FoundationModel, FixedCharField, NativeGeometryField, AnalysisGeometryField, finite_decimal, bounded_json_object)', '']
        for table in tables.values():
            if table['owner'] != domain or not table['status'].startswith('PROPOSED'):
                continue
            name = table['name']; fields = {c['name']: c for c in table['columns']}
            covering_keys = [[col['name']] for col in table['columns'] if col['pk']]
            for unique in table['uniques']:
                match = re.search(r'\(([^)]+)\)', unique)
                if match and ' WHERE ' not in unique:
                    covering_keys.append([part.strip() for part in match[1].split(',')])
            attrs = {c['name']: attr(c['name']) if c['fk'] else c['name'] for c in table['columns']}
            text += ['', 'class ' + names[name] + '(FoundationModel):', '    ' + repr(table['purpose'])]
            enums = {}
            for check in table['checks']:
                for field, values in re.findall(r"(\w+)\s+IN\(([^)]+)\)", check, re.I):
                    if field not in fields:
                        continue
                    try:
                        vals = ast.literal_eval('(' + values + ',)')
                        if all(isinstance(v, (str, int)) for v in vals):
                            enums[field] = vals
                    except (ValueError, SyntaxError):
                        pass
            # Explicit finite vocabularies where the catalog used descriptive prose.
            extra = {
                'customer_expense': {'cadence': ('weekly','biweekly','semimonthly','monthly','quarterly','annual','one_off')},
                'customer_property_quote': {'quote_kind': ('purchase_offer','listing_price','listing_rent','executed_rent','room_rent','ADU_rent','unit_rent'), 'amount_period': ('one_off','month','night')},
                'simulation_result': {'value_state': ('available','unavailable','not_applicable'), 'result_kind': ('derived','scenario','forecast')},
            }
            enums.update(extra.get(name, {}))
            for col in table['columns']:
                column = col['name']; typ = col['type']; options = []
                if col['fk']:
                    constructor = 'OneToOneField' if col['pk'] else 'ForeignKey'
                    options = [repr(relation(col)), 'on_delete=models.' + ('SET_NULL' if col['fk']['on_delete'] == 'SET NULL' else col['fk']['on_delete']), "related_name='+'", 'db_column=' + repr(column)]
                    if any(key[0] == column for key in covering_keys):
                        options.append('db_index=False')
                elif col['pk']:
                    constructor = 'BigAutoField' if typ == 'bigint' else 'AutoField'
                elif typ.startswith(('varchar', 'char')):
                    constructor = 'FixedCharField' if typ.startswith('char') else 'CharField'
                    options.append('max_length=' + re.search(r'\d+', typ)[0])
                elif typ.startswith('numeric'):
                    constructor = 'DecimalField'
                    precision, scale = re.findall(r'\d+', typ)
                    options += ['max_digits=' + precision, 'decimal_places=' + scale, 'validators=[finite_decimal]']
                elif typ.startswith('geometry'):
                    constructor = 'AnalysisGeometryField' if '26912' in typ else 'NativeGeometryField'
                    if '26912' in typ:
                        options.append('srid=26912')
                    options.append('spatial_index=' + str('26912' not in typ))
                else:
                    constructor = {'bigint':'BigIntegerField','integer':'IntegerField','smallint':'SmallIntegerField','date':'DateField','timestamptz':'DateTimeField','boolean':'BooleanField','jsonb':'JSONField','text':'TextField'}[typ]
                    if typ == 'jsonb':
                        cap_match=re.search(r'max\s*(\d+)\s*(KiB|MiB)',col.get('description',''),re.I)
                        cap=int(cap_match[1])*(1024 if cap_match[2].lower()=='kib' else 1024*1024) if cap_match else 1024*1024
                        options += ['default=dict', 'validators=[partial(bounded_json_object, limit='+str(cap)+')]', 'blank=True']
                if col['pk']:
                    options.append('primary_key=True')
                elif col['unique']:
                    options.append('unique=True')
                if col['nullable']:
                    options += ['null=True', 'blank=True']
                default = col['default']
                if not col['pk']:
                    if default == "'{}'::jsonb":
                        options.append('db_default={}')
                    elif default == 'now()':
                        options.append('db_default=Now()')
                    elif default in ('true','false'):
                        options.append('db_default='+str(default=='true'))
                    elif default.startswith("'") and default.endswith("'"):
                        options.append('db_default='+repr(default.strip("'")))
                    elif re.fullmatch(r'-?\d+',default):
                        options.append('db_default='+default)
                if typ != 'jsonb' and not col['pk'] and default not in ('NONE', '') and not default.startswith('GENERATED'):
                    if default == 'now()' or default.startswith('APP:timezone.now'):
                        options.append('default=django_timezone.now')
                    elif default in ('true', 'false'):
                        options.append('default=' + str(default == 'true'))
                    elif default.startswith("'"):
                        options.append('default=' + repr(default.strip("'")))
                    elif re.fullmatch(r'-?\d+',default):
                        options.append('default=' + default)
                if column in enums:
                    options.append('choices=' + repr(tuple((v, v) for v in enums[column])))
                custom = constructor in ('FixedCharField','NativeGeometryField','AnalysisGeometryField')
                text.append('    ' + attrs[column] + ' = ' + ('' if custom else 'models.') + constructor + '(' + ', '.join(options) + ')')
            text += ['', '    class Meta:', '        db_table = ' + repr(name), '        constraints = [']
            constraints = []
            for i, unique in enumerate(table['uniques']):
                match = re.search(r'\(([^)]+)\)', unique)
                if not match:
                    continue
                cols = [x.strip() for x in match[1].split(',')]
                opts = ['fields=' + repr([attrs[c] for c in cols]), 'name=' + repr(cname(name,'unique'+str(i)))]
                if 'NULLS NOT DISTINCT' in unique:
                    opts.append('nulls_distinct=False')
                if ' WHERE ' in unique:
                    opts.append("condition=Q(role='baseline')")
                constraints.append('models.UniqueConstraint(' + ', '.join(opts) + ')')
            for field, values in enums.items():
                constraints.append('models.CheckConstraint(condition=Q(' + attrs[field] + '__in=' + repr(values) + '), name=' + repr(cname(name,'enum'+field)) + ')')
            # Scalar guards directly supported by declared semantics, not guessed signs.
            checks = ' '.join(table['checks'])
            for col in table['columns']:
                field=col['name']; a=attrs[field]
                if col['type'].startswith('numeric'):
                    p,s=map(int,re.findall(r'\d+',col['type']))
                    bound='9'*(p-s)+'.'+'9'*s
                    constraints.append(f"models.CheckConstraint(condition=Q({a}__isnull=True) | (Q({a}__gte=Decimal('-{bound}')) & Q({a}__lte=Decimal('{bound}'))), name={cname(name,'finite'+field)!r})")
                if col['type'] == 'char(3)':
                    constraints.append(f"models.CheckConstraint(condition=Q({a}__isnull=True) | Q({a}__regex=r'^[A-Z]{{3}}$'), name={cname(name,'currency'+field)!r})")
                if re.search(r'\b'+field+r'>=0',checks):
                    constraints.append(f"models.CheckConstraint(condition=Q({a}__isnull=True) | Q({a}__gte=0), name={cname(name,'nonnegative'+field)!r})")
                if re.search(r'\b'+field+r'>0',checks):
                    constraints.append(f"models.CheckConstraint(condition=Q({a}__isnull=True) | Q({a}__gt=0), name={cname(name,'positive'+field)!r})")
                if 'sha256' in field or field == 'event_fingerprint':
                    constraints.append(f"models.CheckConstraint(condition=Q({a}__regex=r'^[a-f0-9]{{64}}$'), name={cname(name,'hash'+field)!r})")
            for end, start in [('end_on','start_on'),('closed_on','opened_on'),('period_end','period_start'),('effective_to','effective_from'),('valid_until','quoted_on'),('end_on','start_on'),('finished_at','started_at')]:
                if end in fields and start in fields and end != start:
                    expression=f"models.CheckConstraint(condition=Q({end}__isnull=True) | Q({start}__isnull=True) | Q({end}__gte=F({start!r})), name={cname(name,'order'+end+start)!r})"
                    if expression not in constraints:constraints.append(expression)
            text += ['            ' + value + ',' for value in constraints]
            text += ['        ]', '        indexes = [']
            seen_indexes = set()
            for expression in table['indexes']:
                match = re.search(r'B-tree\(([^)]+)\)', expression)
                if not match:
                    continue
                cols = tuple(part.strip() for part in match[1].split(','))
                if cols in seen_indexes or not all(col in attrs for col in cols):
                    continue
                if any(key[:len(cols)] == list(cols) for key in covering_keys) or (len(cols)==1 and fields[cols[0]]['fk']):
                    continue
                seen_indexes.add(cols)
                text.append('            models.Index(fields=' + repr([attrs[col] for col in cols]) + ', name=' + repr(cname(name,'index'+','.join(cols))) + '),')
            if name == 'market_data_spatial_feature':
                text.append("            GistIndex(fields=['analysis_geom'], condition=Q(analysis_geom__isnull=False), name='ns_analysis_geom_gist'),")
            text += ['        ]', '']
        target = root / 'backend/apps' / domain / ('foundation_models.py' if domain == 'market_data' else 'models.py')
        target.write_text('\n'.join(text),encoding='utf8')
        print('Generated', target.relative_to(root))


if __name__ == '__main__':
    generate()
