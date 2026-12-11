"""Private DRF endpoints for live calculations and sealed configurations."""

from django.db.models import OuterRef, Subquery
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from apps.bounded_json import BoundedJSONParser
from apps.market_data.services.analytics import (
    compare_monthly_levels,
    historical_rates,
    indicators,
)
from apps.market_data.services.forecast_artifacts import read_forecast
from apps.market_data.services.query import MarketDataQueryService, day_cutoff
from apps.market_data.services.simulation_references import METRICS
from apps.session_authentication import WorkspaceSessionAuthentication

from . import services
from .affordability import estimate
from .models import Comparison, Revision
from .serializers import (
    AffordabilityInput,
    ComparisonInput,
    DuplicateInput,
    MarketDiscovery,
    MarketIndicatorWindow,
    MarketLatest,
    MarketWindow,
    SavedInput,
    SavedComparisonInput,
    SavedPatch,
    SensitivityInput,
    SimulationInput,
    TimingInput,
    SCHEMA_VERSION,
)


class SimulationWriteThrottle(UserRateThrottle):
    scope = "simulation_write"
    rate = "40/minute"

    def allow_request(self, request, view):
        return request.method in ("GET", "HEAD", "OPTIONS") or super().allow_request(request, view)


class PrivateView(APIView):
    authentication_classes = [WorkspaceSessionAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [BoundedJSONParser]
    throttle_classes = [SimulationWriteThrottle]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        return response


def payload(serializer_class, request):
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def calculated(value, status=200):
    return Response(services.frozen(value), status=status)


class Calculate(PrivateView):
    def post(self, request):
        configuration = payload(SimulationInput, request)
        return calculated(
            services.calculate(configuration, services.resolve(configuration))
        )


class Compare(PrivateView):
    def post(self, request):
        return calculated(services.comparison(payload(ComparisonInput, request)))


class PurchaseTiming(PrivateView):
    def post(self, request):
        return calculated(services.purchase_timing(payload(TimingInput, request)))


class Affordability(PrivateView):
    def post(self, request):
        return calculated(estimate(**payload(AffordabilityInput, request)))


class Sensitivity(PrivateView):
    def post(self, request):
        return calculated(services.sensitivity(payload(SensitivityInput, request)))


class MarketThrottle(AnonRateThrottle):
    scope = "simulation_market_read"
    rate = "60/minute"


class PublicMarketView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [MarketThrottle]

    def parameters(self, serializer_class, request):
        serializer = serializer_class(data=request.query_params.dict())
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data


class Capabilities(PublicMarketView):
    def get(self, request):
        return calculated(
            {
                "schema_version": SCHEMA_VERSION,
                "market_metrics": {
                    key: {"metric": value[0], "unit": value[1]}
                    for key, value in METRICS.items()
                },
                "assumption_methods": [
                    "manual",
                    "historical_reference",
                    "evaluated_forecast",
                    "deterministic_stress",
                ],
                "forecast_horizons": [3, 6, 12],
                "forecast_artifacts_required": True,
                "probability_estimates": "unavailable",
            }
        )


class AvailableSeries(PublicMarketView):
    def get(self, request):
        parameters = self.parameters(MarketDiscovery, request)
        parameters.setdefault("as_of", timezone.localdate())
        result = MarketDataQueryService().get_available_series(**parameters)
        return calculated({"schema_version": SCHEMA_VERSION, **result})


class LatestMarket(PublicMarketView):
    def get(self, request):
        parameters = self.parameters(MarketLatest, request)
        as_of = parameters.pop("as_of", timezone.localdate())
        result = MarketDataQueryService().get_latest_observation(
            **parameters,
            as_of_reference_date=as_of,
            published_at=day_cutoff(as_of),
        )
        return calculated({"schema_version": SCHEMA_VERSION, "observation": result})


class HistoricalMarket(PublicMarketView):
    include_forecast = False

    def get(self, request):
        parameters = self.parameters(
            MarketWindow if self.include_forecast else MarketIndicatorWindow, request
        )
        as_of = parameters.pop("as_of")
        benchmark_kind = parameters.pop("benchmark_kind", None)
        benchmark_series = parameters.pop("benchmark_series_id", None)
        benchmark_geography = parameters.pop("benchmark_geography_id", None)
        query = MarketDataQueryService()
        history = query.get_history_as_published(
            **parameters, published_at=day_cutoff(as_of)
        )
        metadata = {
            key: value for key, value in history.items() if key != "observations"
        }
        response = {"schema_version": SCHEMA_VERSION, "series": metadata}
        if self.include_forecast:
            response["forecast"] = read_forecast(history)
        else:
            response.update(
                observations=history.get("observations", []),
                indicators=indicators(history),
                historical_assumptions=historical_rates(history),
            )
            if benchmark_kind:
                benchmark = query.get_history_as_published(
                    benchmark_kind,
                    benchmark_series,
                    day_cutoff(as_of),
                    parameters["start_date"],
                    parameters["end_date"],
                    geography_id=benchmark_geography,
                )
                response["benchmark"] = {
                    "series": {
                        key: value
                        for key, value in benchmark.items()
                        if key != "observations"
                    },
                    "indicators": compare_monthly_levels(history, benchmark),
                }
        return calculated(response)


class ScenarioPage(PageNumberPagination):
    page_size = 25


class SavedComparisons(PrivateView):
    def get(self, request):
        records = Comparison.objects.filter(owner_user=request.user).order_by("-created_at", "-pk")
        pagination = ScenarioPage()
        page = pagination.paginate_queryset(records.values("id", "name", "created_at"), request, view=self)
        return pagination.get_paginated_response(services.frozen(page))

    def post(self, request):
        record = services.save_comparison(request.user, payload(SavedComparisonInput, request))
        return calculated({"id": record.pk, "name": record.name}, status=201)


class SavedComparisonDetail(PrivateView):
    def get(self, request, pk):
        return calculated(services.describe_comparison(request.user, pk))

    def delete(self, request, pk):
        get_object_or_404(Comparison, owner_user=request.user, pk=pk).delete()
        return Response(status=204)


class ScenarioList(PrivateView):
    def get(self, request):
        latest = Revision.objects.filter(
            scenario_id=OuterRef("pk"),
            owner_user_id=request.user.pk,
            sealed_at__isnull=False,
        )
        queryset = (
            services.owned_scenarios(request.user)
            .annotate(
                revision=Subquery(
                    latest.order_by("-revision_number").values("revision_number")[:1]
                )
            )
            .order_by("-updated_at", "-pk")
            .values(
                "id", "name", "scenario_type", "revision", "created_at", "updated_at"
            )
        )
        pagination = ScenarioPage()
        page = pagination.paginate_queryset(queryset, request, view=self)
        return pagination.get_paginated_response(services.frozen(page))

    def post(self, request):
        data = payload(SavedInput, request)
        return calculated(services.save_scenario(request.user, **data), status=201)


class ScenarioDetail(PrivateView):
    def get(self, request, pk, number=None):
        scenario = get_object_or_404(services.owned_scenarios(request.user), pk=pk)
        revision = services.latest_revision(scenario, number)
        return calculated(
            services.describe(scenario, revision, services.revision_run(revision))
        )


class ScenarioEdit(ScenarioDetail):
    def put(self, request, pk):
        return calculated(
            services.edit_scenario(request.user, pk, **payload(SavedInput, request))
        )

    def patch(self, request, pk):
        # PATCH may replace the name, the complete configuration, or both.
        return calculated(
            services.edit_scenario(request.user, pk, **payload(SavedPatch, request))
        )

    def delete(self, request, pk):
        services.erase_scenario(request.user, pk)
        return Response(status=204)


class ScenarioDuplicate(PrivateView):
    def post(self, request, pk):
        scenario = get_object_or_404(services.owned_scenarios(request.user), pk=pk)
        data = payload(DuplicateInput, request)
        configuration, references = services.saved_inputs(
            services.latest_revision(scenario)
        )
        name = data.get("name", f"{scenario.name[:143]} (copy)")
        return calculated(
            services.save_scenario(request.user, name, configuration, references),
            status=201,
        )


class ScenarioReplay(PrivateView):
    def post(self, request, pk, number=None):
        scenario = get_object_or_404(services.owned_scenarios(request.user), pk=pk)
        return calculated(services.replay(services.latest_revision(scenario, number)))
