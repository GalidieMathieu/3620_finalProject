import json

from django.core.management.base import BaseCommand

from ...models import DatasetPublication, ImportRun, MarketDataset, MarketObservation


class Command(BaseCommand):
    help = (
        'Machine-readable release, publication, observation and import-quality status'
    )

    def add_arguments(self, parser):
        parser.add_argument('--all', action='store_true')
        parser.add_argument('--dataset')

    def handle(self, *args, **options):
        datasets = MarketDataset.objects.select_related('source').order_by(
            'source__code', 'code'
        )
        if options['dataset']:
            datasets = datasets.filter(code=options['dataset'])
        output = []
        for dataset in datasets:
            publication = (
                DatasetPublication.objects.select_related('active_release')
                .filter(dataset=dataset)
                .first()
            )
            latest = (
                ImportRun.objects.filter(dataset=dataset)
                .order_by('-started_at', '-pk')
                .first()
            )
            output.append(
                {
                    'source_code': dataset.source.code,
                    'dataset_code': dataset.code,
                    'scope_id': dataset.configuration.get('scope_id'),
                    'releases': dataset.releases.count(),
                    'active_release_id': (
                        publication.active_release_id if publication else None
                    ),
                    'published_observations': (
                        MarketObservation.objects.filter(
                            release_id=publication.active_release_id
                        ).count()
                        if publication
                        else 0
                    ),
                    'status': 'ready' if publication else 'not_ready',
                    'last_import_status': latest.status if latest else None,
                    'last_import_summary': latest.summary if latest else None,
                    'quality': (
                        publication.active_release.validation_summary
                        if publication
                        else latest.summary if latest else {}
                    ),
                    'last_checked_at': (
                        dataset.last_checked_at.isoformat()
                        if dataset.last_checked_at
                        else None
                    ),
                }
            )
        self.stdout.write(
            json.dumps(
                {
                    'datasets': output,
                    'published_observations': sum(
                        item['published_observations'] for item in output
                    ),
                },
                sort_keys=True,
            )
        )
