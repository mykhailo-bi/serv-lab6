from django.db.models import Sum, Count, Avg, F, FloatField, ExpressionWrapper, Q
from django.db.models.functions import TruncMonth
from datetime import datetime, timedelta

from .models import Product, Category, Order, OrderItem, Customer


def top_selling_products(start_date: datetime = None, end_date: datetime = None, limit: int = 10):
    qs = OrderItem.objects.select_related('product', 'order')

    if start_date:
        qs = qs.filter(order__created_at__gte=start_date)
    if end_date:
        qs = qs.filter(order__created_at__lte=end_date)

    total_qty = Sum('quantity')
    total_rev = Sum(ExpressionWrapper(F('quantity') * F('unit_price'), output_field=FloatField()))

    results = (
        qs.values('product__id', 'product__sku', 'product__name')
        .annotate(total_quantity=total_qty, total_revenue=total_rev)
        .filter(total_quantity__gt=0)
        .order_by('-total_quantity', '-total_revenue')[:limit]
    )
    return list(results)


def revenue_by_category(start_date: datetime = None, end_date: datetime = None):
    qs = OrderItem.objects.select_related('product__category', 'order')

    if start_date:
        qs = qs.filter(order__created_at__gte=start_date)
    if end_date:
        qs = qs.filter(order__created_at__lte=end_date)

    revenue_expr = Sum(ExpressionWrapper(F('quantity') * F('unit_price'), output_field=FloatField()))

    results = (
        qs.values('product__category__id', 'product__category__name')
        .annotate(total_revenue=revenue_expr)
        .filter(total_revenue__gt=0)
        .order_by('-total_revenue')
    )
    return list(results)


def avg_order_value_by_month(months: int = 6):
    end = datetime.now()
    start = end - timedelta(days=30 * months)

    order_revenue = Sum(
        ExpressionWrapper(F('items__quantity') * F('items__unit_price'), output_field=FloatField())
    )

    orders = (
        Order.objects.filter(created_at__gte=start, created_at__lte=end)
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(orders_count=Count('id', distinct=True), total_revenue=order_revenue)
        .annotate(avg_order_value=ExpressionWrapper(F('total_revenue') / F('orders_count'), output_field=FloatField()))
        .order_by('month')
    )
    return list(orders)


def customers_with_high_avg_order(min_avg: float = 100.0):
    total_spent = Sum(ExpressionWrapper(F('orders__items__quantity') * F('orders__items__unit_price'), output_field=FloatField()))

    customers = (
        Customer.objects.values('id', 'first_name', 'last_name', 'email')
        .annotate(total_spent=total_spent, orders_count=Count('orders', distinct=True))
        .filter(orders_count__gt=0)  
    )

    customers = customers.annotate(avg_order_value=ExpressionWrapper(F('total_spent') / F('orders_count'), output_field=FloatField()))
    customers = customers.filter(avg_order_value__gte=min_avg).order_by('-avg_order_value')

    return list(customers)


def products_low_stock_by_category(threshold: int = 5):
    qs = Product.objects.select_related('category')

    low_stock_count = Count('id', filter=Q(stock__lte=threshold))

    results = (
        qs.values('category__id', 'category__name')
        .annotate(low_stock_products=low_stock_count)
        .filter(low_stock_products__gt=0)
        .order_by('-low_stock_products')
    )
    return list(results)


def order_items_distribution_by_product(limit: int = 50):
    qs = OrderItem.objects.select_related('product')

    total_qty = Sum('quantity')
    orders_count = Count('order', distinct=True)

    results = (
        qs.values('product__id', 'product__sku', 'product__name')
        .annotate(total_quantity=total_qty, orders_count=orders_count)
        .filter(orders_count__gt=0)
        .annotate(avg_quantity_per_order=ExpressionWrapper(F('total_quantity') / F('orders_count'), output_field=FloatField()))
        .order_by('-total_quantity')[:limit]
    )
    return list(results)