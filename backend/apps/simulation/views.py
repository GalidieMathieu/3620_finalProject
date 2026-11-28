"""Private DRF endpoints for live calculations and sealed configurations."""

from io import BytesIO

from django.db.models import OuterRef, Subquery
from django.shortcuts import get_object_or_404
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import ParseError
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .engine import simulate
from .models import Revision
from .serializers import (
    ComparisonInput,
    DuplicateInput,
    SavedInput,
    SavedPatch,
    SimulationInput,
    TimingInput,
)


class BoundedJSONParser(JSONParser):
    def parse(self, stream, media_type=None, parser_context=None):
        limit = 512 * 1024
        body = stream.read(limit + 1)
        if len(body) > limit:
            raise ParseError("Simulation JSON exceeds 512 KiB.")
        return super().parse(BytesIO(body), media_type, parser_context)


class PrivateView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [BoundedJSONParser]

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
        return calculated(simulate(configuration, services.resolve(configuration)))


class Compare(PrivateView):
    def post(self, request):
        return calculated(services.comparison(payload(ComparisonInput, request)))


class PurchaseTiming(PrivateView):
    def post(self, request):
        return calculated(services.purchase_timing(payload(TimingInput, request)))


class ScenarioPage(PageNumberPagination):
    page_size = 25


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
