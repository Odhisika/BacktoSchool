# Step 1: First, consolidate the product_reports_view function in your views.py file
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from store.models import Product, Book, Electronics, Footwear, Clothing, Stationary, Provisions, ReviewRating, Category
from django.db.models import Count, Avg

@staff_member_required
def product_reports_view(request):
    total_products = Product.objects.count()
    available_products = Product.objects.filter(is_available=True).count()
    unavailable_products = total_products - available_products

    avg_rating = ReviewRating.objects.aggregate(avg=Avg('rating'))['avg'] or 0
    total_reviews = ReviewRating.objects.count()

    most_reviewed = Product.objects.annotate(num_reviews=Count('reviews')).order_by('-num_reviews')[:5]
    top_rated = Product.objects.annotate(avg_rating=Avg('reviews__rating')).order_by('-avg_rating')[:5]
    low_stock_products = Product.objects.filter(stock__lt=10)

    # Count per model
    count_by_type = {
        'Books': Book.objects.count(),
        'Electronics': Electronics.objects.count(),
        'Footwear': Footwear.objects.count(),
        'Clothing': Clothing.objects.count(),
        'Stationary': Stationary.objects.count(),
        'Provisions': Provisions.objects.count(),
    }

    # Products by main category
    products_by_category = Category.objects.annotate(product_count=Count('products'))

    context = {
        'total_products': total_products,
        'available_products': available_products,
        'unavailable_products': unavailable_products,
        'avg_rating': avg_rating,
        'total_reviews': total_reviews,
        'most_reviewed': most_reviewed,
        'top_rated': top_rated,
        'low_stock_products': low_stock_products,
        'count_by_type': count_by_type,
        'products_by_category': products_by_category,
    }

    return render(request, 'admin/reports/product_report.html', context)



from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.db.models import Count, Sum, Avg, F, Q
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth
from django.utils import timezone
import datetime
from datetime import timedelta
from orders.models import Order, OrderProduct, PaymentProof
from store.models import Product


@staff_member_required
def order_reports_view(request):
    # Get the date range for filtering
    period = request.GET.get('period', 'month')  # Default to month
    
    # Current date
    today = timezone.now().date()
    
    # Filter dates based on the selected period
    if period == 'day':
        start_date = today
        previous_start = today - timedelta(days=1)
        previous_end = previous_start
        date_trunc = TruncDay
        date_format = '%Y-%m-%d'
    elif period == 'week':
        # Start of current week (Monday)
        start_date = today - timedelta(days=today.weekday())
        # Previous week
        previous_start = start_date - timedelta(days=7)
        previous_end = start_date - timedelta(days=1)
        date_trunc = TruncWeek
        date_format = 'Week %W, %Y'
    else:  # month
        # Start of current month
        start_date = today.replace(day=1)
        # Previous month
        if start_date.month == 1:
            previous_start = start_date.replace(year=start_date.year-1, month=12)
        else:
            previous_start = start_date.replace(month=start_date.month-1)
        previous_end = start_date - timedelta(days=1)
        date_trunc = TruncMonth
        date_format = '%B %Y'
    
    # Calculate end date for current period
    end_date = today
    
    # Order Counts
    total_orders = Order.objects.count()
    current_period_orders = Order.objects.filter(created_at__date__range=[start_date, end_date]).count()
    previous_period_orders = Order.objects.filter(created_at__date__range=[previous_start, previous_end]).count()
    
    # Calculate order growth rate
    order_growth_rate = 0
    if previous_period_orders > 0:
        order_growth_rate = ((current_period_orders - previous_period_orders) / previous_period_orders) * 100
    
    # Sales Revenue
    current_period_revenue = Order.objects.filter(
        created_at__date__range=[start_date, end_date], 
        is_ordered=True
    ).aggregate(total=Sum('order_total'))['total'] or 0
    
    previous_period_revenue = Order.objects.filter(
        created_at__date__range=[previous_start, previous_end], 
        is_ordered=True
    ).aggregate(total=Sum('order_total'))['total'] or 0
    
    # Calculate revenue growth rate
    revenue_growth_rate = 0
    if previous_period_revenue > 0:
        revenue_growth_rate = ((current_period_revenue - previous_period_revenue) / previous_period_revenue) * 100
    
    # Orders by Status
    orders_by_status = Order.objects.values('status').annotate(count=Count('id')).order_by('status')
    
    # Payment Statuses
    payment_status_counts = {
        'pending': PaymentProof.objects.filter(status='pending').count(),
        'confirmed': PaymentProof.objects.filter(status='confirmed').count(),
        'rejected': PaymentProof.objects.filter(status='rejected').count(),
    }
    
    # Daily Sales for the last 30 days
    thirty_days_ago = today - timedelta(days=30)
    daily_sales = Order.objects.filter(
        created_at__date__gte=thirty_days_ago,
        is_ordered=True
    ).annotate(
        day=TruncDay('created_at')
    ).values('day').annotate(
        total_sales=Sum('order_total'),
        order_count=Count('id')
    ).order_by('day')
    
    # Most ordered products
    most_ordered_products = OrderProduct.objects.values(
        'product__product_name'
    ).annotate(
        total_quantity=Sum('quantity')
    ).order_by('-total_quantity')[:10]
    
    # Sales by time period (daily/weekly/monthly)
    time_period_sales = Order.objects.filter(
        is_ordered=True
    ).annotate(
        period=date_trunc('created_at')
    ).values('period').annotate(
        total_sales=Sum('order_total'),
        order_count=Count('id')
    ).order_by('period')
    
    # Prepare data for charts
    chart_dates = []
    chart_sales = []
    chart_orders = []
    
    for entry in time_period_sales:
        chart_dates.append(entry['period'].strftime(date_format))
        chart_sales.append(float(entry['total_sales']))
        chart_orders.append(entry['order_count'])
    
    # Status data for pie chart
    status_labels = []
    status_counts = []
    
    for status_data in orders_by_status:
        status_labels.append(status_data['status'])
        status_counts.append(status_data['count'])
    
    context = {
        'period': period,
        'total_orders': total_orders,
        'current_period_orders': current_period_orders,
        'previous_period_orders': previous_period_orders,
        'order_growth_rate': round(order_growth_rate, 2),
        'current_period_revenue': current_period_revenue,
        'previous_period_revenue': previous_period_revenue,
        'revenue_growth_rate': round(revenue_growth_rate, 2),
        'orders_by_status': orders_by_status,
        'payment_status_counts': payment_status_counts,
        'daily_sales': daily_sales,
        'most_ordered_products': most_ordered_products,
        'chart_dates': chart_dates,
        'chart_sales': chart_sales,
        'chart_orders': chart_orders,
        'status_labels': status_labels,
        'status_counts': status_counts,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'admin/reports/order_report.html', context)