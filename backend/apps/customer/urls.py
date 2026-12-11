from django.urls import include, path
from rest_framework.routers import SimpleRouter

from . import accounts, privacy, session
from .resources import AccountRecords, BalanceRecords, GoalRecords, OwnedRecords, RESOURCES
from .workspace import DashboardView, OnboardingView, ProfileView, SimulationBaselineView

router = SimpleRouter()
router.register("goals", GoalRecords, basename="customer-goals")
router.register("accounts", AccountRecords, basename="customer-accounts")
router.register("balances", BalanceRecords, basename="customer-balances")
for name, serializer in RESOURCES.items():
    view = type(serializer.Meta.model.__name__ + "View", (OwnedRecords,), {"serializer_class": serializer})
    router.register(name, view, basename="customer-" + name)

urlpatterns = [
    path("session/", session.session, name="customer-session"),
    path("classroom-session/", session.classroom_session, name="customer-classroom-session"),
    path("register/", accounts.register, name="customer-register"),
    path("password/request/", accounts.request_recovery, name="customer-request-recovery"),
    path("password/reset/", accounts.reset_password, name="customer-reset-password"),
    path("password/change/", accounts.change_password, name="customer-change-password"),
    path("profile/", ProfileView.as_view(), name="customer-profile"),
    path("onboarding/", OnboardingView.as_view(), name="customer-onboarding"),
    path("dashboard/", DashboardView.as_view(), name="customer-dashboard"),
    path("simulation-baseline/", SimulationBaselineView.as_view(), name="customer-simulation-baseline"),
    path("export/", privacy.export_data, name="customer-export"),
    path("delete/", privacy.delete_account, name="customer-delete"),
    path("", include(router.urls)),
]
