import json

from django.conf import settings
from django.core.management.base import BaseCommand

from ...prepared_import.sync import synchronize


class Command(BaseCommand):
    help = 'Validate/stage local prepared v1 datasets; --publish explicitly activates valid releases'

    def add_arguments(self, parser):
        parser.add_argument('--root', default=settings.MARKET_IMPORT_ROOT)
        parser.add_argument('--publish', action='store_true')
        parser.add_argument(
            '--trigger',
            choices=['startup', 'manual', 'scheduled', 'test'],
            default='manual',
        )
        parser.add_argument(
            '--allow-coverage-loss',
            action='store_true',
            help='Explicitly reviewed removal of previously published keys',
        )
        parser.add_argument(
            '--product-candidate', action='store_true',
            help='Stage a single dataset under its separate product identity for review',
        )
        parser.add_argument('--dataset', help='Optional single approved dataset code')

    def handle(self, *args, **options):
        result = synchronize(
            options['root'],
            options['publish'],
            options['trigger'],
            options['allow_coverage_loss'],
            options['dataset'],
            product_candidate=options['product_candidate'],
        )
        self.stdout.write(json.dumps(result, sort_keys=True))
        if result['exit_code']:
            raise SystemExit(result['exit_code'])
