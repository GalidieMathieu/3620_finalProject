"""Explicit request contracts for the private Customer workspace."""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as ModelError
from django.db import IntegrityError, transaction
from django.db.models import Case, CharField, F, OuterRef, Subquery, Value, When
from django.db.models.functions import Cast, JSONObject
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ParseError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.bounded_json import BoundedJSONParser
from apps.session_authentication import WorkspaceSessionAuthentication

from . import models


class CustomerJSONParser(BoundedJSONParser):
    max_bytes = 16 * 1024


class PrivateAPI:
    authentication_classes = [WorkspaceSessionAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [CustomerJSONParser]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        return response


class AllowedModelSerializer(serializers.ModelSerializer):
    def to_internal_value(self, data):
        if isinstance(data, dict):
            unexpected = set(data) - {name for name, field in self.fields.items() if not field.read_only}
            if unexpected:
                raise serializers.ValidationError({"detail": "Request contains unsupported fields."})
        return super().to_internal_value(data)

    def validate_currency(self, value):
        if value != "USD":
            raise serializers.ValidationError("New entries must use USD.")
        return value

    def create(self, validated_data):
        return self.checked_save(super().create, validated_data)

    def update(self, instance, validated_data):
        return self.checked_save(super().update, instance, validated_data)

    @staticmethod
    def checked_save(save, *args):
        try:
            with transaction.atomic():
                return save(*args)
        except ModelError as error:
            raise serializers.ValidationError(error.message_dict) from error
        except IntegrityError as error:
            if getattr(getattr(error.__cause__, "diag", None), "sqlstate", None) in {"23503", "23505", "23514"}:
                raise serializers.ValidationError({"detail": "This record conflicts with existing records or rules."}) from error
            raise


class ScheduleSerializer(AllowedModelSerializer):
    def validate(self, attrs):
        cadence = attrs.get("cadence", getattr(self.instance, "cadence", None))
        if cadence != "monthly":
            if attrs.get("day_of_month") is not None:
                raise serializers.ValidationError({"day_of_month": "Choose monthly frequency to use a day of the month."})
            if self.instance and self.instance.day_of_month is not None:
                attrs["day_of_month"] = None
        return attrs


class IncomeSerializer(ScheduleSerializer):
    class Meta:
        model = models.IncomeStream
        fields = ("id", "label", "amount", "currency", "income_basis", "cadence", "day_of_month", "start_on", "end_on", "is_active")


class ExpenseSerializer(ScheduleSerializer):
    class Meta:
        model = models.Expense
        fields = ("id", "label", "category_code", "amount", "currency", "cadence", "day_of_month", "start_on", "end_on", "essential")


class AccountSerializer(AllowedModelSerializer):
    balance_entry = serializers.DictField(write_only=True, required=False)
    debt_terms = serializers.DictField(write_only=True, required=False)
    latest_balance = serializers.JSONField(read_only=True)
    recorded_terms = serializers.JSONField(read_only=True)

    class Meta:
        model = models.FinancialAccount
        fields = ("id", "name", "account_kind", "currency", "institution_label", "opened_on", "closed_on",
                  "balance_entry", "debt_terms", "latest_balance", "recorded_terms")

    def validate(self, attrs):
        if self.instance and (
            attrs.get("account_kind", self.instance.account_kind) != self.instance.account_kind
            or attrs.get("currency", self.instance.currency) != self.instance.currency
        ):
            raise serializers.ValidationError("Account type and currency are fixed. Create a new account to use a different type.")
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        balance = validated_data.pop("balance_entry", None)
        terms = validated_data.pop("debt_terms", None)
        return self.save_details(super().create(validated_data), balance, terms)

    @transaction.atomic
    def update(self, instance, validated_data):
        balance = validated_data.pop("balance_entry", None)
        terms = validated_data.pop("debt_terms", None)
        return self.save_details(super().update(instance, validated_data), balance, terms)

    def save_details(self, account, balance, terms):
        for key, data, serializer_class in (
            ("balance_entry", balance, BalanceSerializer),
            ("debt_terms", terms, LiabilitySerializer),
        ):
            if data is None:
                continue
            if "account" in data:
                raise serializers.ValidationError({key: "Use the account on this request."})
            records = serializer_class.Meta.model.objects.filter(owner_user_id=account.owner_user_id, account=account)
            if key == "balance_entry":
                fields = BalanceSerializer().fields
                try:
                    day = fields["balance_on"].run_validation(data.get("balance_on"))
                    basis = fields["valuation_basis"].run_validation(data.get("valuation_basis"))
                except serializers.ValidationError as error:
                    raise serializers.ValidationError({key: error.detail}) from error
                records = records.filter(balance_on=day, valuation_basis=basis)
            serializer = serializer_class(records.first(), data={**data, "account": account.pk}, context=self.context)
            if not serializer.is_valid():
                raise serializers.ValidationError({key: serializer.errors})
            serializer.save(owner_user_id=account.owner_user_id)
        return account


class AccountReference(serializers.PrimaryKeyRelatedField):
    def get_queryset(self):
        return models.FinancialAccount.objects.filter(owner_user=self.context["request"].user)


class BalanceSerializer(AllowedModelSerializer):
    account = AccountReference()

    class Meta:
        model = models.AccountBalance
        fields = ("id", "account", "balance_on", "amount", "valuation_basis")

    def validate(self, attrs):
        account = attrs.get("account", getattr(self.instance, "account", None))
        amount = attrs.get("amount", getattr(self.instance, "amount", None))
        if account and account.account_kind in LIABILITY_KINDS and amount is not None and amount < 0:
            raise serializers.ValidationError({"amount": "Use a positive amount owed."})
        return attrs


LIABILITY_KINDS = ("loan", "credit", "mortgage")


class LiabilitySerializer(AllowedModelSerializer):
    account = AccountReference()

    class Meta:
        model = models.LiabilityTerms
        fields = ("account", "apr_percent", "interest_convention", "required_payment", "remaining_term_months",
                  "is_variable_rate", "terms_as_of")

    def validate_account(self, account):
        if account.account_kind not in LIABILITY_KINDS or (self.instance and self.instance.pk != account.pk):
            raise serializers.ValidationError("Select the liability's original loan, credit or mortgage account.")
        return account


class GoalSerializer(AllowedModelSerializer):
    class Meta:
        model = models.Goal
        fields = ("id", "name", "goal_kind", "target_amount", "currency", "target_on", "target_reserve_months",
                  "priority", "state", "current_amount")
        read_only_fields = ("priority",)


class PropertySerializer(AllowedModelSerializer):
    class Meta:
        model = models.Property
        fields = ("id", "label", "address_text", "country_code", "property_type_code", "floor_area_sqft",
                  "currency", "use_context")


class PrivatePage(PageNumberPagination):
    page_size = 25


class OwnedRecords(PrivateAPI, viewsets.ModelViewSet):
    pagination_class = PrivatePage
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    ordering = ("pk",)

    def get_queryset(self):
        queryset = self.serializer_class.Meta.model.objects.filter(owner_user=self.request.user).order_by(*self.ordering)
        return queryset.select_for_update() if self.action in ("partial_update", "destroy", "primary") else queryset

    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(owner_user=self.request.user)

    def perform_destroy(self, instance):
        try:
            with transaction.atomic():
                instance.delete()
        except IntegrityError as error:
            raise ParseError("This entry is still referenced by another record.") from error


class GoalRecords(OwnedRecords):
    serializer_class = GoalSerializer
    ordering = ("-priority", "pk")

    @action(detail=True, methods=["post"])
    def primary(self, request, pk=None):
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            goal = self.get_object()
            if goal.state != "active":
                raise serializers.ValidationError("Select an active goal.")
            owned = self.get_queryset()
            owned.filter(priority=32767).exclude(pk=goal.pk).update(priority=32766)
            owned.filter(pk=goal.pk).update(priority=32767)
            goal.priority = 32767
        return Response(self.get_serializer(goal).data)


def latest_balance_rows(user):
    return models.AccountBalance.objects.filter(account_id=OuterRef("pk"), owner_user=user).order_by(
        "-balance_on",
        Case(When(valuation_basis="statement", then=Value(0)), When(valuation_basis="user_entered", then=Value(1)), default=Value(2)),
        "-pk",
    )


class AccountRecords(OwnedRecords):
    serializer_class = AccountSerializer

    def get_queryset(self):
        accounts = super().get_queryset()
        if self.action not in ("list", "retrieve"):
            return accounts
        balance = latest_balance_rows(self.request.user).annotate(record=JSONObject(
            amount=Cast("amount", CharField()), balance_on=F("balance_on"), valuation_basis=F("valuation_basis"),
        ))
        terms = models.LiabilityTerms.objects.filter(account_id=OuterRef("pk"), owner_user=self.request.user)
        terms = terms.annotate(record=JSONObject(
            apr_percent=Cast("apr_percent", CharField()), required_payment=Cast("required_payment", CharField()),
            remaining_term_months=F("remaining_term_months"), terms_as_of=F("terms_as_of"),
            is_variable_rate=F("is_variable_rate"), interest_convention=F("interest_convention"),
        ))
        return accounts.annotate(latest_balance=Subquery(balance.values("record")[:1]),
                                 recorded_terms=Subquery(terms.values("record")[:1]))


class BalanceRecords(OwnedRecords):
    serializer_class = BalanceSerializer
    ordering = ("-balance_on", "-pk")

    def get_queryset(self):
        records = super().get_queryset()
        if self.action == "list" and "account" in self.request.query_params:
            field = serializers.IntegerField(min_value=1, max_value=2**63 - 1)
            account = field.run_validation(self.request.query_params["account"])
            records = records.filter(account_id=account)
        return records


RESOURCES = {
    "income": IncomeSerializer,
    "expenses": ExpenseSerializer,
    "liabilities": LiabilitySerializer,
    "properties": PropertySerializer,
}
