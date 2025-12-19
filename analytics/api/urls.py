from django.urls import path
from . import views
from benchmarks import views as bench_views

urlpatterns = [
    path('', views.api_root, name='api-root'),
    path('top-selling/', views.TopSellingProductsView.as_view(), name='top-selling'),
    path('revenue-by-category/', views.RevenueByCategoryView.as_view(), name='revenue-by-category'),
    path('avg-order-value-by-month/', views.AvgOrderValueByMonthView.as_view(), name='avg-order-value-by-month'),
    path('high-avg-customers/', views.HighAvgCustomersView.as_view(), name='high-avg-customers'),
    path('low-stock-by-category/', views.LowStockByCategoryView.as_view(), name='low-stock-by-category'),
    path('order-items-distribution/', views.OrderItemsDistributionView.as_view(), name='order-items-distribution'),
    path('stats/', views.BasicStatsView.as_view(), name='basic-stats'),
    path('bokeh-figures/', views.BokehFiguresView.as_view(), name='bokeh-figures'),
    path('benchmarks-summary/', views.BenchmarkSummaryView.as_view(), name='benchmarks-summary'),
    path('benchmarks-details/', views.BenchmarkDetailsView.as_view(), name='benchmarks-details'),
    path('benchmarks/start/', bench_views.start_benchmark, name='benchmarks-start'),
    path('benchmarks/status/<str:job_id>/', bench_views.job_status, name='benchmarks-status'),
    path('benchmarks/list-summaries/', bench_views.list_summaries, name='benchmarks-list-summaries'),
    path('benchmarks/list-results/', bench_views.list_results, name='benchmarks-list-results'),
]