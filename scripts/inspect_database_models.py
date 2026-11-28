"""Inspect installed Django models/checks without loading .env or connecting to DB."""
import json
import os
from pathlib import Path
import secrets
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    # Ephemeral process-only settings; no service is started and no secret is output.
    os.environ['DJANGO_SECRET_KEY'] = secrets.token_urlsafe(48)
    os.environ['POSTGRES_PASSWORD'] = secrets.token_urlsafe(48)
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
    sys.path.insert(0, str(root / 'backend'))
    native_handles = []
    if os.name == 'nt':
        # Reuse the already installed optional GIS wheel libraries for inspection;
        # do not install pipeline dependencies into the application environment.
        libraries=root/'data_pipeline/.venv/Lib/site-packages/pyogrio.libs'
        if libraries.is_dir():
            geos=next(libraries.glob('geos_c-*.dll'),None)
            gdal=next(libraries.glob('gdal-*.dll'),None)
            if geos and gdal:
                native_handles.append(os.add_dll_directory(str(libraries)))
                from django.conf import settings
                settings.GEOS_LIBRARY_PATH=str(geos)
                settings.GDAL_LIBRARY_PATH=str(gdal)
    import django
    django.setup()
    from django.apps import apps
    from django.core.checks import run_checks
    issues = run_checks()
    models = [
        {'domain': model._meta.app_label, 'model': model.__name__,
         'table': model._meta.db_table,
         'fields': [{'column': field.column, 'type': field.get_internal_type(),
                     'nullable': field.null, 'primary_key': field.primary_key}
                    for field in model._meta.local_fields]}
        for model in apps.get_models()
        if model._meta.app_label in ('customer', 'simulation', 'market_data')
    ]
    result = {
        'django_version': django.get_version(),
        'system_check': 'PASS' if not issues else 'FAIL',
        'issues': [str(issue) for issue in issues],
        'database_connected': False, 'models': models,
        'migration_files': [str(path.relative_to(root)).replace('\\', '/')
                            for path in sorted((root / 'backend/apps').glob('*/migrations/0*.py'))],
    }
    target = root / 'docs/database/INSTALLED_DJANGO_AUDIT.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({
        'django': django.get_version(), 'system_check': result['system_check'],
        'market_models': sum(model['domain']=='market_data' for model in models),
        'domain_models': len(models), 'market_migration_files': sum('/market_data/' in path for path in result['migration_files']),
        'database_connected': False,
    }))
    return bool(issues)


if __name__ == '__main__':
    raise SystemExit(main())
