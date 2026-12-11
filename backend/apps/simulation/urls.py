from django.urls import path

from . import views

app_name = "simulation"
urlpatterns = [
    path("preview/", views.Calculate.as_view(), name="preview"),
    path("run/", views.Calculate.as_view(), name="run"),
    path("compare/", views.Compare.as_view(), name="compare"),
    path("comparisons/", views.SavedComparisons.as_view(), name="comparisons"),
    path("comparisons/<int:pk>/", views.SavedComparisonDetail.as_view(), name="comparison"),
    path("purchase-timing/", views.PurchaseTiming.as_view(), name="purchase-timing"),
    path("affordability/", views.Affordability.as_view(), name="affordability"),
    path("sensitivity/", views.Sensitivity.as_view(), name="sensitivity"),
    path("capabilities/", views.Capabilities.as_view(), name="capabilities"),
    path("market/series/", views.AvailableSeries.as_view(), name="market-series"),
    path("market/latest/", views.LatestMarket.as_view(), name="market-latest"),
    path("market/history/", views.HistoricalMarket.as_view(), name="market-history"),
    path(
        "market/forecast/",
        views.HistoricalMarket.as_view(include_forecast=True),
        name="market-forecast",
    ),
    path("scenarios/", views.ScenarioList.as_view(), name="scenarios"),
    path("scenarios/<int:pk>/", views.ScenarioEdit.as_view(), name="scenario"),
    path(
        "scenarios/<int:pk>/duplicate/",
        views.ScenarioDuplicate.as_view(),
        name="duplicate",
    ),
    path("scenarios/<int:pk>/run/", views.ScenarioReplay.as_view(), name="saved-run"),
    path(
        "scenarios/<int:pk>/revisions/<int:number>/",
        views.ScenarioDetail.as_view(),
        name="revision",
    ),
    path(
        "scenarios/<int:pk>/revisions/<int:number>/run/",
        views.ScenarioReplay.as_view(),
        name="revision-run",
    ),
]
