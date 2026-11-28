from django.urls import path

from . import views

app_name = "simulation"
urlpatterns = [
    path("preview/", views.Calculate.as_view(), name="preview"),
    path("run/", views.Calculate.as_view(), name="run"),
    path("compare/", views.Compare.as_view(), name="compare"),
    path("purchase-timing/", views.PurchaseTiming.as_view(), name="purchase-timing"),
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
