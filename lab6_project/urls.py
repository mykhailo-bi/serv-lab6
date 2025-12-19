from django.contrib import admin
from django.urls import path, include
from rest_framework import routers
from django.views.generic import RedirectView


from analytics.views import DashboardPlotlyView, DashboardBokehView, BenchmarkResultsView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("analytics.api.urls")),
    path("dash/plotly/", DashboardPlotlyView.as_view(), name="dash-plotly"),
    path("dash/bokeh/", DashboardBokehView.as_view(), name="dash-bokeh"),
    path("dash/benchmarks/", BenchmarkResultsView.as_view(), name="dash-benchmarks"),
    path("dash/v1/", DashboardPlotlyView.as_view(), name="dash-v1"),
    path("dash/v2/", DashboardBokehView.as_view(), name="dash-v2"),
]