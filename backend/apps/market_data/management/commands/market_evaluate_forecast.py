from datetime import date

from django.core.management.base import BaseCommand, CommandError

from ...services.forecast_artifacts import write_forecast
from ...services.query import MarketDataQueryService, day_cutoff


class Command(BaseCommand):
    help = "Evaluate and store an offline forecast for an eligible published monthly series."

    def add_arguments(self, parser):
        parser.add_argument("kind", choices=("home_value", "rent", "inflation"))
        parser.add_argument("series_id", type=int)
        parser.add_argument("start_date", type=date.fromisoformat)
        parser.add_argument("end_date", type=date.fromisoformat)
        parser.add_argument("--geography-id", type=int)
        parser.add_argument("--as-of", type=date.fromisoformat, required=True)

    def handle(self, *args, **options):
        try:
            if options["end_date"] > options["as_of"]:
                raise ValueError(
                    "The observation window must end on or before the as-of date."
                )
            history = MarketDataQueryService().get_history_as_published(
                options["kind"],
                options["series_id"],
                day_cutoff(options["as_of"]),
                options["start_date"],
                options["end_date"],
                geography_id=options["geography_id"],
            )
            result = write_forecast(history)
        except (ValueError, OSError) as error:
            raise CommandError(str(error)) from error
        self.stdout.write(f"{result['status']} ({result['model_version']})")
