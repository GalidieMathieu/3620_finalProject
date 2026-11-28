"""Import the canonical table handoff; deliberately separate from B2 publication."""
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError

from apps.market_data.table_files.importer import import_tables, TableImportInterrupted


class Command(BaseCommand):
    help = 'Verify and import canonical SQL-ready table files without publication.'

    def add_arguments(self, parser):
        parser.add_argument('--root', type=Path, default=Path('/workspace'))
        parser.add_argument('--report', type=Path)
        parser.add_argument('--full-verify', action='store_true')
        parser.add_argument('--fail-after-table', type=int)

    def handle(self, *args, **options):
        interrupted=False
        try:
            report=import_tables(options['root'],options['fail_after_table'],options['full_verify'])
        except TableImportInterrupted as exc:
            report=exc.report;interrupted=True
        except (ValueError,OSError) as exc:
            raise CommandError(str(exc)) from exc
        except DatabaseError as exc:
            cause=exc.__cause__
            diagnostic=getattr(cause,'diag',None)
            raise CommandError('Canonical import database failure: state=%s table=%s constraint=%s. The failing table transaction is rolled back; earlier pending tables can be retried.' % (
                getattr(cause,'sqlstate','unknown'),getattr(diagnostic,'table_name',None),getattr(diagnostic,'constraint_name',None))) from exc
        if options['report']:
            options['report'].parent.mkdir(parents=True,exist_ok=True)
            options['report'].write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        self.stdout.write(json.dumps(report))
        if interrupted:
            raise CommandError('Controlled isolated interruption; committed pending tables can be safely retried.')
