from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view
from django.utils.dateparse import parse_datetime

def _clean_param(val):
    if val is None:
        return None
    v = str(val).strip()
    if v == '' or v.lower() in ('undefined', 'null', 'none'):
        return None
    return v

def _parse_dt_param(val):
    cleaned = _clean_param(val)
    return parse_datetime(cleaned) if cleaned else None

from analytics import repository
from utils.pandas_helpers import queryset_to_df, df_to_json_payload, compute_basic_stats
from bokeh_dashboards import v2 as bokeh_builder


class TopSellingProductsView(APIView):
    """
    GET /api/top-selling/?start=2025-01-01T00:00:00&end=2025-06-01T00:00:00&limit=10
    """
    def get(self, request):
        start = request.query_params.get('start')
        end = request.query_params.get('end')
        limit = int(request.query_params.get('limit', 10))
        start_dt = _parse_dt_param(start)
        end_dt = _parse_dt_param(end)
        rows = repository.top_selling_products(start_dt, end_dt, limit)
        df = queryset_to_df(rows)
        return Response(df_to_json_payload(df))


class RevenueByCategoryView(APIView):
    """
    GET /api/revenue-by-category/?start=...&end=...
    """
    def get(self, request):
        start = request.query_params.get('start')
        end = request.query_params.get('end')
        start_dt = _parse_dt_param(start)
        end_dt = _parse_dt_param(end)
        rows = repository.revenue_by_category(start_dt, end_dt)
        df = queryset_to_df(rows)
        return Response(df_to_json_payload(df))


class AvgOrderValueByMonthView(APIView):
    """
    GET /api/avg-order-value-by-month/?months=6
    """
    def get(self, request):
        months = int(request.query_params.get('months', 6))
        rows = repository.avg_order_value_by_month(months)
        df = queryset_to_df(rows)
        return Response(df_to_json_payload(df))


class HighAvgCustomersView(APIView):
    """
    GET /api/high-avg-customers/?min_avg=100.0
    """
    def get(self, request):
        min_avg = float(request.query_params.get('min_avg', 100.0))
        rows = repository.customers_with_high_avg_order(min_avg)
        df = queryset_to_df(rows)
        return Response(df_to_json_payload(df))


class LowStockByCategoryView(APIView):
    """
    GET /api/low-stock-by-category/?threshold=5
    """
    def get(self, request):
        threshold = int(request.query_params.get('threshold', 5))
        rows = repository.products_low_stock_by_category(threshold)
        df = queryset_to_df(rows)
        return Response(df_to_json_payload(df))


class OrderItemsDistributionView(APIView):
    """
    GET /api/order-items-distribution/?limit=50
    """
    def get(self, request):
        limit = int(request.query_params.get('limit', 50))
        rows = repository.order_items_distribution_by_product(limit)
        df = queryset_to_df(rows)
        return Response(df_to_json_payload(df))


class BasicStatsView(APIView):
    """
    GET /api/stats/?endpoint=top-selling&fields=total_revenue,total_quantity
    """
    def get(self, request):
        endpoint = request.query_params.get('endpoint')
        fields = request.query_params.get('fields')
        fields_list = fields.split(',') if fields else None
        df = None

        if endpoint:
            mapping = {
                'top-selling': repository.top_selling_products,
                'revenue-by-category': repository.revenue_by_category,
                'avg-order-value-by-month': repository.avg_order_value_by_month,
                'high-avg-customers': repository.customers_with_high_avg_order,
                'low-stock-by-category': repository.products_low_stock_by_category,
                'order-items-distribution': repository.order_items_distribution_by_product,
            }
            func = mapping.get(endpoint)
            if not func:
                return Response({"detail": "Unknown endpoint mapping"}, status=status.HTTP_400_BAD_REQUEST)
            rows = func()
            df = queryset_to_df(rows)
        else:
            return Response({"detail": "Provide 'endpoint' query param to compute stats from a repository call"}, status=status.HTTP_400_BAD_REQUEST)

        stats = compute_basic_stats(df, fields_list)
        return Response(stats)


class BokehFiguresView(APIView):
    """
    GET /api/bokeh-figures/?start=...&end=...&limit=...&threshold=...&months=...&min_avg=...
    """
    def get(self, request):

        start = request.query_params.get('start')
        end = request.query_params.get('end')
        params = {
            'start': _clean_param(start),
            'end': _clean_param(end),
            'limit': _clean_param(request.query_params.get('limit')),
            'threshold': _clean_param(request.query_params.get('threshold')),
            'months': _clean_param(request.query_params.get('months')),
            'min_avg': _clean_param(request.query_params.get('min_avg')),
            'bins': _clean_param(request.query_params.get('bins')),
        }
        figs = bokeh_builder.build_all_figures(params)
        return Response(figs)


class BenchmarkSummaryView(APIView):
    """
    GET /api/benchmarks-summary/?func=<repo_func_name>
    """
    def get(self, request):
        func = request.query_params.get('func', 'top_selling_products')
        import os
        import pandas as pd


        csv_path = os.path.join(os.path.dirname(__file__), '..', '..', 'benchmarks', f"summary_{func}.csv")
        csv_path = os.path.normpath(csv_path)
        if not os.path.exists(csv_path):
            return Response({"detail": f"No benchmark summary found for '{func}'"}, status=status.HTTP_404_NOT_FOUND)
        try:
            df = pd.read_csv(csv_path)
        except Exception as e:
            return Response({"detail": "Failed to read CSV", "error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


        from utils.pandas_helpers import df_to_json_payload
        payload = df_to_json_payload(df)
        return Response(payload)

class BenchmarkDetailsView(APIView):
    """
    GET /api/benchmarks-details/?func=<repo_func_name>
    """
    def get(self, request):
        func = request.query_params.get('func', 'top_selling_products')
        import os
        import pandas as pd
        from glob import glob


        dir_path = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', 'benchmarks'))
        if not os.path.isdir(dir_path):
            return Response({"detail": "Benchmarks directory not found"}, status=status.HTTP_404_NOT_FOUND)

        pattern = os.path.join(dir_path, f"results_{func}_*.csv")
        matches = sorted(glob(pattern), reverse=True)
        if not matches:
            return Response({"detail": f"No per-run results found for '{func}'"}, status=status.HTTP_404_NOT_FOUND)

        latest = matches[0]
        try:
            df = pd.read_csv(latest)
        except Exception as e:
            return Response({"detail": "Failed to read CSV", "error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



        if 'duration_ms' in df.columns:
            df['duration_s'] = pd.to_numeric(df['duration_ms'], errors='coerce') / 1000.0
        else:

            df['duration_s'] = None



        df = df.reset_index(drop=False)
        if 'index' in df.columns:
            df.rename(columns={'index': 'request_index'}, inplace=True)

        if 'request_index' not in df.columns:
            df['request_index'] = list(range(len(df)))

        from utils.pandas_helpers import df_to_json_payload
        payload = df_to_json_payload(df)

        payload['_source_file'] = os.path.basename(latest)
        return Response(payload)


@api_view(['GET'])
def api_root(request):
    return Response({
        "top_selling": "/api/top-selling/",
        "revenue_by_category": "/api/revenue-by-category/",
        "avg_order_value_by_month": "/api/avg-order-value-by-month/",
        "high_avg_customers": "/api/high-avg-customers/",
        "low_stock_by_category": "/api/low-stock-by-category/",
        "order_items_distribution": "/api/order-items-distribution/",
        "basic_stats": "/api/stats/?endpoint=<name>&fields=col1,col2",
        "bokeh_figures": "/api/bokeh-figures/",
        "benchmarks_summary": "/api/benchmarks-summary/?func=<name>"
    })