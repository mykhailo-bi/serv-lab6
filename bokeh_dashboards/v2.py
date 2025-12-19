from typing import Dict, Any, Optional, Tuple

import math
import pandas as pd
import numpy as np
from bokeh.plotting import figure
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.palettes import Category20, Viridis256
from bokeh.embed import components
from bokeh.transform import cumsum

from analytics import repository
from utils.pandas_helpers import queryset_to_df


def _int_param(params: Optional[Dict[str, Any]], key: str, default: int) -> int:
    if not params:
        return default
    v = params.get(key)
    if v is None or v == '':
        return default
    try:
        return int(v)
    except Exception:
        try:
            return int(float(v))
        except Exception:
            return default


def _clean_param(val: Optional[Any]) -> Optional[str]:
    if val is None:
        return None
    s = str(val).strip()
    if s == '' or s.lower() in ('undefined', 'null', 'none'):
        return None
    return s


def _parse_dt_param(val: Optional[Any]) -> Optional[Any]:
    v = _clean_param(val)
    if not v:
        return None
    try:
        return pd.to_datetime(v)
    except Exception:
        return None


def _float_param(params: Optional[Dict[str, Any]], key: str, default: float) -> float:
    if not params:
        return default
    v = params.get(key)
    if v is None or v == '':
        return default
    try:
        return float(v)
    except Exception:
        return default


def _components_from_figure(p) -> Dict[str, str]:
    script, div = components(p)
    return {"script": script, "div": div}


def build_top_selling_bar_bokeh(start: Optional[str] = None, end: Optional[str] = None, limit: int = 10) -> Dict[str, str]:
    rows = repository.top_selling_products(start, end, limit)
    df = queryset_to_df(rows)
    p = figure(title="Top selling products by quantity", x_range=[], height=350, sizing_mode="stretch_width")
    if df.empty:
        p.text(x=0, y=0, text=["No data"], text_align="center")
        return _components_from_figure(p)

    name_col = 'product_name' if 'product_name' in df.columns else df.columns[0]
    qty_col = 'total_quantity' if 'total_quantity' in df.columns else 'total_qty'
    rev_col = 'total_revenue' if 'total_revenue' in df.columns else None

    df = df.sort_values(qty_col, ascending=False).head(limit)
    palette = Category20[20] if len(df) <= 20 else Viridis256
    df['color'] = palette[:len(df)]
    source = ColumnDataSource(df)

    p.x_range.factors = [str(x) for x in df[name_col].astype(str).tolist()]
    p.vbar(x=name_col, top=qty_col, width=0.8, source=source, fill_color='color')
    hover = HoverTool(tooltips=[("Product", f"@{name_col}"), (qty_col, f"@{qty_col}")] + ([(rev_col, f"@{rev_col}")] if rev_col and rev_col in df.columns else []))
    p.add_tools(hover)
    p.xaxis.major_label_orientation = math.pi/4
    p.yaxis.axis_label = "Quantity sold"
    return _components_from_figure(p)


def build_revenue_by_category_pie_bokeh(start: Optional[str] = None, end: Optional[str] = None) -> Dict[str, str]:
    rows = repository.revenue_by_category(start, end)
    df = queryset_to_df(rows)
    p = figure(title="Revenue share by category", height=350, sizing_mode="stretch_width", toolbar_location=None)
    if df.empty:
        p.text(x=0, y=0, text=["No data"], text_align="center")
        return _components_from_figure(p)

    cat_col = 'product_category_name' if 'product_category_name' in df.columns else 'product_category__name' if 'product_category__name' in df.columns else df.columns[1]
    rev_col = 'total_revenue' if 'total_revenue' in df.columns else df.columns[-1]

    df = df[df[rev_col] > 0].copy()
    df['angle'] = df[rev_col] / df[rev_col].sum() * 2 * math.pi
    palette = Category20[20] if len(df) <= 20 else Viridis256
    df['color'] = palette[:len(df)]

    source = ColumnDataSource(df)
    p.wedge(x=0, y=1, radius=0.8,
            start_angle=cumsum('angle', include_zero=True), end_angle=cumsum('angle'),
            line_color="white", fill_color='color', legend_field=str(cat_col), source=source)
    hover = HoverTool(tooltips=[(cat_col, f"@{cat_col}"), (rev_col, f"@{rev_col}")])
    p.add_tools(hover)
    p.axis.visible = False
    p.grid.grid_line_color = None
    return _components_from_figure(p)


def build_avg_order_value_line_bokeh(months: int = 6) -> Dict[str, str]:
    rows = repository.avg_order_value_by_month(months)
    df = queryset_to_df(rows)
    p = figure(title="Average order value by month", x_axis_type="datetime", height=350, sizing_mode="stretch_width")
    if df.empty:
        p.text(x=0, y=0, text=["No data"], text_align="center")
        return _components_from_figure(p)

    month_col = 'month' if 'month' in df.columns else df.columns[0]
    avg_col = 'avg_order_value' if 'avg_order_value' in df.columns else 'avg'

    try:
        if pd.api.types.is_numeric_dtype(df[month_col]):
            df[month_col] = pd.to_datetime(df[month_col], unit='ns', errors='coerce')
        else:
            df[month_col] = pd.to_datetime(df[month_col], errors='coerce')
    except Exception:
        df[month_col] = pd.to_datetime(df[month_col].astype(str), errors='coerce')

    df = df[df[month_col].notnull()]
    if df.empty:
        p.text(x=0, y=0, text=["No data"], text_align="center")
        return _components_from_figure(p)

    df = df.sort_values(month_col)
    source = ColumnDataSource(df)
    p.line(x=month_col, y=avg_col, line_width=2, source=source)
    p.circle(x=month_col, y=avg_col, size=6, source=source)
    hover = HoverTool(tooltips=[("Month", f"@{month_col}{{%F}}"), (avg_col, f"@{avg_col}")], formatters={f"@{month_col}": "datetime"})
    p.add_tools(hover)
    p.yaxis.axis_label = "Avg order value"
    return _components_from_figure(p)


def build_high_avg_customers_bar_bokeh(min_avg: float = 100.0, limit: int = 20) -> Dict[str, str]:
    rows = repository.customers_with_high_avg_order(min_avg)
    df = queryset_to_df(rows)
    p = figure(title=f"Customers with avg order >= {min_avg}", x_range=[], height=350, sizing_mode="stretch_width")
    if df.empty:
        p.text(x=0, y=0, text=["No data"], text_align="center")
        return _components_from_figure(p)

    if 'first_name' in df.columns and 'last_name' in df.columns:
        df['customer_label'] = df['first_name'].fillna('') + ' ' + df['last_name'].fillna('')
    elif 'email' in df.columns:
        df['customer_label'] = df['email']
    else:
        df['customer_label'] = df['id'].astype(str)

    avg_col = 'avg_order_value' if 'avg_order_value' in df.columns else 'avg'
    df = df.sort_values(avg_col, ascending=False).head(limit)
    palette = Category20[20] if len(df) <= 20 else Viridis256
    df['color'] = palette[:len(df)]
    source = ColumnDataSource(df)
    p.x_range.factors = [str(x) for x in df['customer_label'].astype(str).tolist()]
    p.vbar(x='customer_label', top=avg_col, width=0.8, source=source, fill_color='color')
    hover = HoverTool(tooltips=[("Customer", "@customer_label"), (avg_col, f"@{avg_col}")])
    p.add_tools(hover)
    p.xaxis.major_label_orientation = math.pi/4
    p.yaxis.axis_label = "Avg order value"
    return _components_from_figure(p)


def build_low_stock_by_category_bar_bokeh(threshold: int = 5) -> Dict[str, str]:
    rows = repository.products_low_stock_by_category(threshold)
    df = queryset_to_df(rows)
    p = figure(title=f"Low-stock products per category (<= {threshold})", x_range=[], height=350, sizing_mode="stretch_width")
    if df.empty:
        p.text(x=0, y=0, text=["No data"], text_align="center")
        return _components_from_figure(p)

    cat_col = 'category_name' if 'category_name' in df.columns else 'category__name' if 'category__name' in df.columns else df.columns[1]
    count_col = 'low_stock_products' if 'low_stock_products' in df.columns else df.columns[-1]

    df = df.sort_values(count_col, ascending=False)
    palette = Category20[20] if len(df) <= 20 else Viridis256
    df['color'] = palette[:len(df)]
    source = ColumnDataSource(df)
    p.x_range.factors = [str(x) for x in df[cat_col].astype(str).tolist()]
    p.vbar(x=cat_col, top=count_col, width=0.8, source=source, fill_color='color')
    hover = HoverTool(tooltips=[(cat_col, f"@{cat_col}"), (count_col, f"@{count_col}")])
    p.add_tools(hover)
    p.xaxis.major_label_orientation = math.pi/4
    p.yaxis.axis_label = "Count of low-stock products"
    return _components_from_figure(p)


def build_order_items_distribution_hist_bokeh(limit: int = 50, bins: int = 20) -> Dict[str, str]:
    rows = repository.order_items_distribution_by_product(limit)
    df = queryset_to_df(rows)
    p = figure(title="Distribution of total quantities per product (histogram)", height=350, sizing_mode="stretch_width")
    if df.empty:
        p.text(x=0, y=0, text=["No data"], text_align="center")
        return _components_from_figure(p)

    qty_col = 'total_quantity' if 'total_quantity' in df.columns else df.columns[-2] if len(df.columns) >= 2 else df.columns[-1]
    series = pd.to_numeric(df[qty_col].dropna(), errors='coerce')
    hist, edges = np.histogram(series, bins=bins)

    hist_df = {
        'top': hist.tolist(),
        'left': edges[:-1].tolist(),
        'right': edges[1:].tolist(),
    }
    palette = Category20[20] if len(hist) <= 20 else Viridis256
    hist_df['color'] = palette[:len(hist)]
    source = ColumnDataSource(hist_df)
    p.quad(top='top', bottom=0, left='left', right='right', source=source, fill_color='color')
    hover = HoverTool(tooltips=[("range", "@left - @right"), ("count", "@top")])
    p.add_tools(hover)
    p.xaxis.axis_label = "Total quantity"
    p.yaxis.axis_label = "Count (products)"
    return _components_from_figure(p)


def build_all_figures(params: Optional[Dict[str, Any]] = None) -> Dict[str, Dict[str, str]]:
    params = params or {}
    top_limit = _int_param(params, 'limit', 10)
    revenue_start = _parse_dt_param(params.get('start'))
    revenue_end = _parse_dt_param(params.get('end'))
    months = _int_param(params, 'months', 6)
    min_avg = _float_param(params, 'min_avg', 100.0)
    low_threshold = _int_param(params, 'threshold', 5)
    hist_limit = _int_param(params, 'limit', 50)
    bins = _int_param(params, 'bins', 20)

    figs = {
        "top_selling": build_top_selling_bar_bokeh(revenue_start, revenue_end, top_limit),
        "revenue_by_category": build_revenue_by_category_pie_bokeh(revenue_start, revenue_end),
        "avg_order_value_by_month": build_avg_order_value_line_bokeh(months),
        "high_avg_customers": build_high_avg_customers_bar_bokeh(min_avg, _int_param(params, 'limit', 20)),
        "low_stock_by_category": build_low_stock_by_category_bar_bokeh(low_threshold),
        "order_items_distribution": build_order_items_distribution_hist_bokeh(hist_limit, bins),
    }
    return figs