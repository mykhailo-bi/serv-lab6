from typing import Dict, Any, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from analytics import repository
from utils.pandas_helpers import queryset_to_df


def build_top_selling_bar(start: Optional[str] = None, end: Optional[str] = None, limit: int = 10) -> Dict[str, Any]:
    rows = repository.top_selling_products(start, end, limit)
    df = queryset_to_df(rows)
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Top selling products (no data)")
        return fig.to_dict()


    name_col = 'product_name' if 'product_name' in df.columns else df.columns[0]
    qty_col = 'total_quantity' if 'total_quantity' in df.columns else 'total_qty'
    rev_col = 'total_revenue' if 'total_revenue' in df.columns else None

    fig = px.bar(df, x=name_col, y=qty_col, text=qty_col, title="Top selling products by quantity")
    if rev_col and rev_col in df.columns:
        fig.update_traces(hovertemplate=f"%{{x}}<br>{qty_col}: %{{y}}<br>{rev_col}: %{{customdata[0]}}",
                          customdata=df[[rev_col]].values)
    fig.update_layout(xaxis_title="Product", yaxis_title="Quantity sold", showlegend=False)
    return fig.to_dict()


def build_revenue_by_category_pie(start: Optional[str] = None, end: Optional[str] = None) -> Dict[str, Any]:
    rows = repository.revenue_by_category(start, end)
    df = queryset_to_df(rows)
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Revenue by category (no data)")
        return fig.to_dict()

    cat_col = 'product_category_name' if 'product_category_name' in df.columns else 'product_category__name' if 'product_category__name' in df.columns else df.columns[1]
    rev_col = 'total_revenue' if 'total_revenue' in df.columns else df.columns[-1]


    df = df[df[rev_col] > 0]

    fig = px.pie(df, names=cat_col, values=rev_col, title="Revenue share by category", hole=0.3)
    fig.update_traces(textinfo='percent+label')
    return fig.to_dict()


def build_avg_order_value_line(months: int = 6) -> Dict[str, Any]:
    rows = repository.avg_order_value_by_month(months)
    df = queryset_to_df(rows)

    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Avg order value by month (no data)")
        return fig.to_dict()


    month_col = 'month' if 'month' in df.columns else df.columns[0]
    avg_col = 'avg_order_value' if 'avg_order_value' in df.columns else 'avg'


    if pd.api.types.is_numeric_dtype(df[month_col]):

        df[month_col] = pd.to_datetime(df[month_col], unit='ns', errors='coerce')
    else:
        df[month_col] = pd.to_datetime(df[month_col], errors='coerce')


    df = df[df[month_col].notnull()]

    fig = px.line(df.sort_values(month_col), x=month_col, y=avg_col, markers=True, title="Average order value by month")
    fig.update_layout(xaxis_title="Month", yaxis_title="Avg order value")
    return fig.to_dict()


def build_high_avg_customers_bar(min_avg: float = 100.0, limit: int = 20) -> Dict[str, Any]:
    rows = repository.customers_with_high_avg_order(min_avg)
    df = queryset_to_df(rows)
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Customers with high average order (no data)")
        return fig.to_dict()


    if 'first_name' in df.columns and 'last_name' in df.columns:
        df['customer_label'] = df['first_name'].fillna('') + ' ' + df['last_name'].fillna('')
    elif 'id' in df.columns:
        df['customer_label'] = df['id'].astype(str)
    else:
        df['customer_label'] = df.iloc[:, 0].astype(str)

    avg_col = 'avg_order_value' if 'avg_order_value' in df.columns else 'avg'
    df = df.sort_values(avg_col, ascending=False).head(limit)

    fig = px.bar(df, x='customer_label', y=avg_col, title=f"Customers with avg order >= {min_avg}")
    fig.update_layout(xaxis_title="Customer", yaxis_title="Avg order value", xaxis_tickangle=-45)
    return fig.to_dict()


def build_low_stock_by_category_bar(threshold: int = 5) -> Dict[str, Any]:
    rows = repository.products_low_stock_by_category(threshold)
    df = queryset_to_df(rows)
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Low stock by category (no data)")
        return fig.to_dict()

    cat_col = 'category_name' if 'category_name' in df.columns else 'category__name' if 'category__name' in df.columns else df.columns[1]
    count_col = 'low_stock_products' if 'low_stock_products' in df.columns else df.columns[-1]

    fig = px.bar(df.sort_values(count_col, ascending=False), x=cat_col, y=count_col, title=f"Low-stock products per category (<= {threshold})")
    fig.update_layout(xaxis_title="Category", yaxis_title="Count of low-stock products", xaxis_tickangle=-45)
    return fig.to_dict()


def build_order_items_distribution_bar(limit: int = 50) -> Dict[str, Any]:
    rows = repository.order_items_distribution_by_product(limit)
    df = queryset_to_df(rows)
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Order items distribution by product (no data)")
        return fig.to_dict()

    qty_col = 'total_quantity' if 'total_quantity' in df.columns else df.columns[-2] if len(df.columns) >= 2 else df.columns[-1]
    name_col = 'product_name' if 'product_name' in df.columns else df.columns[1]

    df = df.sort_values(qty_col, ascending=False).head(limit)
    fig = px.bar(df, x=name_col, y=qty_col, title="Total quantity per product (top products)")
    fig.update_layout(yaxis_title="Total quantity", xaxis_title="Product", xaxis_tickangle=-45)
    return fig.to_dict()


def build_benchmarks_plot(func_name: str = "top_selling_products") -> Dict[str, Any]:
    import os
    import pandas as pd

    safe_name = str(func_name)
    csv_path = os.path.join(os.path.dirname(__file__), '..', 'benchmarks', f"summary_{safe_name}.csv")
    csv_path = os.path.normpath(csv_path)
    if not os.path.exists(csv_path):
        fig = go.Figure()
        fig.update_layout(title=f"Benchmarks summary for '{safe_name}' (no data)")
        return fig.to_dict()

    try:
        df = pd.read_csv(csv_path)
    except Exception:
        fig = go.Figure()
        fig.update_layout(title=f"Benchmarks summary for '{safe_name}' (failed to read CSV)")
        return fig.to_dict()

    if df.empty:
        fig = go.Figure()
        fig.update_layout(title=f"Benchmarks summary for '{safe_name}' (empty)")
        return fig.to_dict()


    for col in ['workers', 'throughput_req_s', 'mean_ms', 'median_ms', 'total_time_s']:
        if col not in df.columns:
            df[col] = pd.to_numeric(df.get(col, []), errors='coerce')


    traces = []
    modes = df['mode'].unique().tolist() if 'mode' in df.columns else []
    for mode in modes:
        sub = df[df['mode'] == mode].sort_values('workers')
        if sub.empty:
            continue
        traces.append({
            "x": sub['workers'].tolist(),
            "y": sub['throughput_req_s'].tolist(),
            "mode": "lines+markers",
            "name": f"{mode} throughput (req/s)",
            "yaxis": "y1"
        })
        traces.append({
            "x": sub['workers'].tolist(),
            "y": (sub['mean_ms'] / 1000.0).tolist() if 'mean_ms' in sub.columns else [None]*len(sub),
            "mode": "lines+markers",
            "name": f"{mode} mean_latency_s",
            "yaxis": "y2",
            "line": {"dash": "dash"}
        })

    layout = {
        "title": f"Benchmark summary for {safe_name}",
        "xaxis": {"title": "Workers"},
        "yaxis": {"title": "Throughput (req/s)", "side": "left"},
        "yaxis2": {"title": "Mean latency (s)", "overlaying": "y", "side": "right"},
        "legend": {"orientation": "h"},
        "margin": {"t": 60, "b": 60}
    }

    fig = {"data": traces, "layout": layout}
    return fig


def build_all_figures(params: Optional[Dict[str, Any]] = None) -> Dict[str, Dict[str, Any]]:
    params = params or {}
    figs = {
        "top_selling": build_top_selling_bar(params.get('start'), params.get('end'), int(params.get('limit', 10))),
        "revenue_by_category": build_revenue_by_category_pie(params.get('start'), params.get('end')),
        "avg_order_value_by_month": build_avg_order_value_line(int(params.get('months', 6))),
        "high_avg_customers": build_high_avg_customers_bar(float(params.get('min_avg', 100.0)), int(params.get('limit', 20))),
        "low_stock_by_category": build_low_stock_by_category_bar(int(params.get('threshold', 5))),
        "order_items_distribution": build_order_items_distribution_bar(int(params.get('limit', 50))),
    }
    return figs