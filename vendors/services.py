from decimal import Decimal
from django.db.models import Sum, Count, Q, F
from django.utils import timezone
from datetime import timedelta
from orders.models import OrderProduct

def vendor_items_queryset(store):
    """Return OrderProduct queryset that belongs to a store via product.store."""
    return OrderProduct.objects.select_related("order", "product").filter(product__store=store)

def vendor_orders_queryset(store):
    """Orders that include at least one item from the store."""
    from orders.models import Order
    item_qs = vendor_items_queryset(store)
    return Order.objects.filter(orderproduct__in=item_qs).distinct()

def vendor_sales_summary(store):
    """Compute totals (gross revenue and items) for current store."""
    items = vendor_items_queryset(store)
    total_qty = items.aggregate(total_qty=Sum("quantity"))['total_qty'] or 0
    gross = sum([(item.quantity * item.product_price) for item in items])
    return {"gross": gross, "total_qty": total_qty}

def vendor_dashboard_analytics(store):
    """Comprehensive analytics for vendor dashboard"""
    now = timezone.now()
    last_30_days = now - timedelta(days=30)
    last_7_days = now - timedelta(days=7)
    
    # Basic counts
    total_products = store.products.filter(is_available=True).count()
    total_orders = vendor_orders_queryset(store).count()
    
    # Sales data
    all_items = vendor_items_queryset(store)
    recent_items = all_items.filter(order__created_at__gte=last_30_days)
    weekly_items = all_items.filter(order__created_at__gte=last_7_days)
    
    total_sales = sum([(item.quantity * item.product_price) for item in all_items])
    monthly_sales = sum([(item.quantity * item.product_price) for item in recent_items])
    weekly_sales = sum([(item.quantity * item.product_price) for item in weekly_items])
    
    # Top products
    top_products = store.products.filter(is_available=True).annotate(
        order_count=Count('orderproduct')
    ).order_by('-order_count')[:5]
    
    return {
        'total_products': total_products,
        'total_orders': total_orders,
        'total_sales': total_sales,
        'monthly_sales': monthly_sales,
        'weekly_sales': weekly_sales,
        'top_products': top_products,
        'low_stock_products': store.products.filter(stock__lte=10, is_available=True).count()
    }