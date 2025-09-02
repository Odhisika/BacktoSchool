from django.shortcuts import render
from store.models import Product, ReviewRating, Book, Provisions, Stationary,  Footwear,  Electronics, ReviewRating,  Clothing
from category.models import BookCategory, ProvisionCategory, FootwearCategory,  ClothingCategory
import random

# Step 1: First, consolidate the product_reports_view function in your views.py file
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from store.models import Product, Book, Electronics, Footwear, Clothing, Stationary, Provisions,  Category
from django.db.models import Count, Avg
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.db.models import Count, Sum, Avg, F, Q
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth
from django.utils import timezone
import datetime
from datetime import timedelta
from orders.models import Order, OrderProduct, PaymentProof
from store.models import Product
from datetime import date
from calendar import monthrange

from django.db.models import Sum, Case, When, Value, F, DecimalField, Func
from django.db.models.functions import TruncMonth, TruncQuarter, TruncYear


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


@staff_member_required
def finance_dashboard_view(request):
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
    elif period == 'quarter':
        # Start of current quarter
        current_quarter = ((today.month - 1) // 3) + 1
        start_date = date(today.year, 3 * current_quarter - 2, 1)
        # Previous quarter
        if current_quarter == 1:
            previous_start = date(today.year - 1, 10, 1)
            previous_end = date(today.year - 1, 12, 31)
        else:
            previous_start = date(today.year, 3 * (current_quarter - 1) - 2, 1)
            last_day = monthrange(today.year, 3 * current_quarter - 3)[1]
            previous_end = date(today.year, 3 * current_quarter - 3, last_day)
        date_trunc = TruncQuarter if hasattr(Func, 'TruncQuarter') else TruncMonth
        date_format = 'Q%q %Y' if hasattr(Func, 'TruncQuarter') else '%B %Y'
    elif period == 'year':
        # Start of current year
        start_date = date(today.year, 1, 1)
        # Previous year
        previous_start = date(today.year - 1, 1, 1)
        previous_end = date(today.year - 1, 12, 31)
        date_trunc = TruncYear
        date_format = '%Y'
    else:  # month
        # Start of current month
        start_date = today.replace(day=1)
        # Previous month
        if start_date.month == 1:
            previous_start = date(start_date.year-1, 12, 1)
            previous_end = date(start_date.year-1, 12, 31)
        else:
            previous_start = date(start_date.year, start_date.month-1, 1)
            last_day = monthrange(start_date.year, start_date.month-1)[1]
            previous_end = date(start_date.year, start_date.month-1, last_day)
        date_trunc = TruncMonth
        date_format = '%B %Y'
    
    # Calculate end date for current period
    end_date = today
    
    # Total Revenue (all time)
    total_revenue = Order.objects.filter(is_ordered=True).aggregate(total=Sum('order_total'))['total'] or 0
    
    # Current Period Revenue
    current_period_revenue = Order.objects.filter(
        created_at__date__range=[start_date, end_date], 
        is_ordered=True
    ).aggregate(total=Sum('order_total'))['total'] or 0
    
    # Previous Period Revenue
    previous_period_revenue = Order.objects.filter(
        created_at__date__range=[previous_start, previous_end], 
        is_ordered=True
    ).aggregate(total=Sum('order_total'))['total'] or 0
    
    # Calculate revenue growth rate
    revenue_growth_rate = 0
    if previous_period_revenue > 0:
        revenue_growth_rate = ((current_period_revenue - previous_period_revenue) / previous_period_revenue) * 100
    
    # Current Period Orders (for AVG calculation)
    current_period_orders_count = Order.objects.filter(
        created_at__date__range=[start_date, end_date], 
        is_ordered=True
    ).count()
    
    # Previous Period Orders (for AVG calculation)
    previous_period_orders_count = Order.objects.filter(
        created_at__date__range=[previous_start, previous_end], 
        is_ordered=True
    ).count()
    
    # Average Order Value
    average_order_value = 0
    if current_period_orders_count > 0:
        average_order_value = current_period_revenue / current_period_orders_count
    
    # Previous Average Order Value
    previous_average_order_value = 0
    if previous_period_orders_count > 0:
        previous_average_order_value = previous_period_revenue / previous_period_orders_count
    
    # Calculate AOV growth rate
    aov_growth_rate = 0
    if previous_average_order_value > 0:
        aov_growth_rate = ((average_order_value - previous_average_order_value) / previous_average_order_value) * 100
    
    # Payment Status Breakdown for Current Period
    # For this example, we'll assume:
    # - Paid orders have confirmed payment_proof
    # - Pending orders have pending payment_proof
    # - Unpaid orders have no payment_proof or rejected payment_proof
    
    # Paid Orders
    paid_orders = Order.objects.filter(
        created_at__date__range=[start_date, end_date],
        is_ordered=True,
        paymentproof__status='confirmed'
    ).distinct()
    
    paid_orders_count = paid_orders.count()
    paid_orders_value = paid_orders.aggregate(total=Sum('order_total'))['total'] or 0
    
    # Pending Orders
    pending_orders = Order.objects.filter(
        created_at__date__range=[start_date, end_date],
        is_ordered=True,
        paymentproof__status='pending'
    ).distinct()
    
    pending_orders_count = pending_orders.count()
    pending_orders_value = pending_orders.aggregate(total=Sum('order_total'))['total'] or 0
    
    # Unpaid Orders (all orders minus paid and pending)
    unpaid_orders = Order.objects.filter(
        created_at__date__range=[start_date, end_date],
        is_ordered=True
    ).exclude(
        Q(paymentproof__status='confirmed') | Q(paymentproof__status='pending')
    ).distinct()
    
    unpaid_orders_count = unpaid_orders.count()
    unpaid_orders_value = unpaid_orders.aggregate(total=Sum('order_total'))['total'] or 0
    
    # Payment Conversion Rate (% of orders that are paid)
    total_orders_in_period = paid_orders_count + pending_orders_count + unpaid_orders_count
    payment_conversion_rate = 0
    if total_orders_in_period > 0:
        payment_conversion_rate = (paid_orders_count / total_orders_in_period) * 100
    
    # Previous Payment Conversion Rate
    previous_paid_orders = Order.objects.filter(
        created_at__date__range=[previous_start, previous_end],
        is_ordered=True,
        paymentproof__status='confirmed'
    ).distinct().count()
    
    previous_total_orders = Order.objects.filter(
        created_at__date__range=[previous_start, previous_end],
        is_ordered=True
    ).count()
    
    previous_payment_conversion_rate = 0
    if previous_total_orders > 0:
        previous_payment_conversion_rate = (previous_paid_orders / previous_total_orders) * 100
    
    # Calculate Conversion Rate growth
    conversion_growth_rate = 0
    if previous_payment_conversion_rate > 0:
        conversion_growth_rate = ((payment_conversion_rate - previous_payment_conversion_rate) / previous_payment_conversion_rate) * 100
    
    # Outstanding Amount (unpaid + pending)
    total_outstanding = unpaid_orders_value + pending_orders_value
    
    # Previous Outstanding Amount
    previous_unpaid_orders_value = Order.objects.filter(
        created_at__date__range=[previous_start, previous_end],
        is_ordered=True
    ).exclude(
        Q(paymentproof__status='confirmed') | Q(paymentproof__status='pending')
    ).distinct().aggregate(total=Sum('order_total'))['total'] or 0
    
    previous_pending_orders_value = Order.objects.filter(
        created_at__date__range=[previous_start, previous_end],
        is_ordered=True,
        paymentproof__status='pending'
    ).distinct().aggregate(total=Sum('order_total'))['total'] or 0
    
    previous_total_outstanding = previous_unpaid_orders_value + previous_pending_orders_value
    
    # Calculate Outstanding Amount growth rate
    outstanding_growth_rate = 0
    if previous_total_outstanding > 0:
        outstanding_growth_rate = ((total_outstanding - previous_total_outstanding) / previous_total_outstanding) * 100
    
    # Percentages for pie chart
    total_value = paid_orders_value + pending_orders_value + unpaid_orders_value
    paid_percentage = 0
    pending_percentage = 0
    unpaid_percentage = 0
    
    if total_value > 0:
        paid_percentage = (paid_orders_value / total_value) * 100
        pending_percentage = (pending_orders_value / total_value) * 100
        unpaid_percentage = (unpaid_orders_value / total_value) * 100
    
    # Top Products by Revenue
    top_products_by_revenue = OrderProduct.objects.filter(
        order__created_at__date__range=[start_date, end_date],
        order__is_ordered=True
    ).values(
        'product__product_name'
    ).annotate(
        total_revenue=Sum(F('quantity') * F('product__price')),
        total_quantity=Sum('quantity'),
        average_price=Avg('product__price')
    ).order_by('-total_revenue')[:10]
    
    # Revenue by Product Category
    revenue_by_category = OrderProduct.objects.filter(
        order__created_at__date__range=[start_date, end_date],
        order__is_ordered=True
    ).values(
        'product__category__category_name'
    ).annotate(
        total_revenue=Sum(F('quantity') * F('product__price'))
    ).order_by('-total_revenue')
    
    category_labels = []
    category_revenue = []
    for category in revenue_by_category:
        if category['product__category__category_name']:  # Check for None values
            category_labels.append(category['product__category__category_name'])
            category_revenue.append(float(category['total_revenue']))
    
    # Payment methods
        payment_method = []  

    
    if start_date and end_date:
        payment_method = PaymentProof.objects.filter(
            order__created_at__date__range=[start_date, end_date],
            status='confirmed'
        ).values(
            'order__payment_method'
        ).annotate(
            count=Count('id'),
            total_amount=Sum('order__order_total')
        ).order_by('-total_amount')

        total_paid_amount = sum(method['total_amount'] for method in payment_method)

        if total_paid_amount > 0:
            for method in payment_method:
                method['percentage'] = (method['total_amount'] / total_paid_amount) * 100
                method['payment_method'] = method.pop('order__payment_method')  # Optional rename

    # Time series data for charts
    time_series_data = Order.objects.filter(
        created_at__date__range=[start_date, end_date],
        is_ordered=True
    ).annotate(
        period=date_trunc('created_at')
    ).values('period').annotate(
        total_revenue=Sum('order_total'),
        paid_revenue=Sum(Case(
            When(paymentproof__status='confirmed', then=F('order_total')),
            default=Value(0, output_field=DecimalField())
        )),
        pending_revenue=Sum(Case(
            When(paymentproof__status='pending', then=F('order_total')),
            default=Value(0, output_field=DecimalField())
        ))
    ).order_by('period')
    
    # Prepare chart data
    chart_dates = []
    chart_revenue = []
    chart_paid_revenue = []
    chart_pending_revenue = []
    
    for entry in time_series_data:
        chart_dates.append(entry['period'].strftime(date_format))
        chart_revenue.append(float(entry['total_revenue']))
        chart_paid_revenue.append(float(entry['paid_revenue']))
        chart_pending_revenue.append(float(entry['pending_revenue']))
    
    context = {
        'period': period,
        'start_date': start_date,
        'end_date': end_date,
        'total_revenue': total_revenue,
        'current_period_revenue': current_period_revenue,
        'previous_period_revenue': previous_period_revenue,
        'revenue_growth_rate': revenue_growth_rate,
        'average_order_value': average_order_value,
        'previous_average_order_value': previous_average_order_value,
        'aov_growth_rate': aov_growth_rate,
        'paid_orders_count': paid_orders_count,
        'paid_orders_value': paid_orders_value,
        'paid_percentage': paid_percentage,
        'pending_orders_count': pending_orders_count,
        'pending_orders_value': pending_orders_value,
        'pending_percentage': pending_percentage,
        'unpaid_orders_count': unpaid_orders_count,
        'unpaid_orders_value': unpaid_orders_value,
        'unpaid_percentage': unpaid_percentage,
        'payment_conversion_rate': payment_conversion_rate,
        'previous_payment_conversion_rate': previous_payment_conversion_rate,
        'conversion_growth_rate': conversion_growth_rate,
        'total_outstanding': total_outstanding,
        'previous_total_outstanding': previous_total_outstanding,
        'outstanding_growth_rate': outstanding_growth_rate,
        'top_products_by_revenue': top_products_by_revenue,
        'payment_methods': payment_method,
        'chart_dates': chart_dates,
        'chart_revenue': chart_revenue,
        'chart_paid_revenue': chart_paid_revenue,
        'chart_pending_revenue': chart_pending_revenue,
        'category_labels': category_labels,
        'category_revenue': category_revenue,
    }
    
    return render(request, 'admin/reports/finance_dashboard.html', context)

def home(request):
    # Fetch a few from each category
    books = list(Book.objects.filter(is_available=True)[:3])
    provisions = list(Provisions.objects.filter(is_available=True)[:3])
    stationery = list(Stationary.objects.filter(is_available=True)[:3])
    footwear = list(Footwear.objects.filter(is_available=True)[:3])
    electronics = list(Electronics.objects.filter(is_available=True)[:3])
    clothing = list(Clothing.objects.filter(is_available=True)[:3])

    mixed_products = books + provisions + stationery + footwear + electronics + clothing
    random.shuffle(mixed_products)
    featured_products = mixed_products[:12]

    
    product_ids = [product.id for product in featured_products]
    reviews = ReviewRating.objects.filter(product_id__in=product_ids, status=True)

    context = {
        'products': featured_products,
        'reviews': reviews,
        'category': 'home',
        'page_name': 'home',
    }
    return render(request, 'home.html', context)



def books(request):
    categories = BookCategory.objects.all() 
    books = Book.objects.filter(is_available=True)
    
    
    reviews_dict = {}  
    for book in books:
        reviews_dict[book.id] = ReviewRating.objects.filter(product_id=book.id, status=True)

    context = {
        'products': books,
        'categories': categories,
        'reviews': reviews_dict,  
        'category': 'books',
        'page_name': 'books',
    }
    return render(request, 'books/books.html', context)

def provisions(request):
    categories = ProvisionCategory.objects.all() 
    provisions = Provisions.objects.filter(is_available=True)

    # Get the reviews
    reviews = None
    for product in provisions:
        reviews = ReviewRating.objects.filter(product_id=product.id, status=True)

    context = {
        'products': provisions,
        'reviews': reviews,
        'category': 'provisions',
        'page_name': 'provisions',

    }
    return render(request, 'provision/provisions.html', context)

def stationary(request):
    stationary = Stationary.objects.filter(is_available=True)

    reviews = None  
    for product in stationary:
        reviews = ReviewRating.objects.filter(product_id=product.id, status=True)

    context = {
        'products': stationary,
        'reviews': reviews,
        'category': 'stationary',
        'page_name': 'stationary',
    }
    return render(request, 'stationary/stationary.html', context)


def footwear(request):
    categories = FootwearCategory.objects.all() 
    footwear = Footwear.objects.filter(is_available=True)

    # Get the reviews
    reviews = None
    for product in footwear:
        reviews = ReviewRating.objects.filter(product_id=product.id, status=True)

    context = {
        'products': footwear,
        'reviews': reviews,
        'categories': categories,
        'category': 'footwear',
        'page_name': 'footwear',
    }

    return render(request, 'footwear/footwear.html', context)


def electronics(request):
    electronics = Electronics.objects.filter(is_available=True)

    # Get the reviews
    reviews = None
    for product in electronics:
        reviews = ReviewRating.objects.filter(product_id=product.id, status=True)

    context = {
        'products': electronics,
        'reviews': reviews,
        'category': 'electronics',
        'page_name': 'electronics',
    }

    return render(request, 'electronics/electronics.html', context)


def clothing(request):
    categories = ClothingCategory.objects.all() 
    clothing = Clothing.objects.filter(is_available=True)

    # Get the reviews
    reviews = None
    for product in clothing:
        reviews = ReviewRating.objects.filter(product_id=product.id, status=True)

    context = {
        'products': clothing,
        'reviews': reviews,
        'categories': categories,
        'category': 'clothing',
        'page_name': 'clothing',
    }

    return render(request, 'uniform/uniform.html', context)


###### Chatbot Integration

import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import logging
import re

# Set up logging
logger = logging.getLogger(__name__)

@csrf_exempt
def chatbot_reply(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_message = data.get('message', '')
            
            # Convert message to lowercase for easier matching
            message_lower = user_message.lower()

            # Define comprehensive knowledge base for the chatbot
            knowledge_base = {
                # Greeting responses
                "greeting": {
                    "keywords": ["hi", "hello", "hey", "good morning", "good afternoon", "good evening", "greetings"],
                    "response": "Hello there! Welcome to Backtoschool. How can I help you with your school supplies today?"
                },
                
                # Books category
                "books": {
                    "keywords": ["book", "textbook", "novel", "story book", "storybook", "reading", "study guide", "workbook"],
                    "response": "We have a comprehensive collection of books including textbooks for all grade levels, storybooks, workbooks, and study guides. Our books range from GHS 15 to GHS 100 depending on the type. Would you like recommendations for a specific grade level or subject?"
                },
                
                # Uniform category
                "uniforms": {
                    "keywords": ["uniform", "school uniform", "dress", "shirt", "shorts", "skirt", "pinafore"],
                    "response": "Our uniform section offers high-quality school uniforms for all ages. We stock shirts, shorts, skirts, pinafores, and complete uniform sets. Prices range from GHS 30 to GHS 150. Do you need uniforms for a specific school or age group?"
                },
                
                # Inner wear category
                "innerwear": {
                    "keywords": ["inner", "underwear", "vest", "singlet", "undershirt", "boxer", "briefs", "panties", "socks"],
                    "response": "We provide comfortable and durable inner wear for students including vests, singlets, underwear, and socks. Our products are available in various sizes for all age groups, starting from GHS 10. What specific inner wear items are you looking for?"
                },
                
                # Footwear category
                "footwear": {
                    "keywords": ["shoe", "footwear", "sandal", "sneaker", "canvas", "boot", "sock"],
                    "response": "Our footwear collection includes school shoes, sandals, sneakers, and sports shoes suitable for school activities. We have sizes for all age groups, and prices range from GHS 50 to GHS 200. Are you looking for a specific type of school footwear?"
                },
                
                # Stationery category
                "stationery": {
                    "keywords": ["stationery", "pen", "pencil", "eraser", "ruler", "notebook", "exercise book", "crayon", "marker", "highlighter", "sharpener", "calculator"],
                    "response": "Our stationery section is fully stocked with all essential items including pens, pencils, notebooks, exercise books, erasers, rulers, calculators, and more. We have both standard and premium options, with prices starting from GHS 2. What specific stationery items do you need?"
                },
                
                # Provisions category
                "provisions": {
                    "keywords": ["provision", "food", "snack", "beverage", "drink", "milk", "chocolate", "biscuit", "cereal", "milo", "sugar", "tea"],
                    "response": "We offer a wide range of provisions for students including beverages, snacks, cereals, and other essential food items. Our provisions are carefully selected to meet nutritional needs while being convenient for school use. Prices vary based on the items. What specific provisions are you interested in?"
                },
                
                # Electronics category
                "electronics": {
                    "keywords": ["electronic", "calculator", "computer", "laptop", "tablet", "phone", "headphone", "earphone", "printer", "flash drive", "memory card"],
                    "response": "Our electronics section includes calculators, tablets, educational computers, headphones, flash drives, and other school-related electronic devices. We offer options for various budgets and educational levels. Prices range from GHS 20 for basic calculators to GHS 1500+ for laptops. What kind of electronic device are you looking for?"
                },
                
                # Dormitory essentials category
                "dormitory": {
                    "keywords": ["dormitory", "dorm", "boarding", "trunk", "chest", "suitcase", "mattress", "pillow", "bedding", "towel", "toiletry", "bucket", "mosquito net", "chop box"],
                    "response": "For boarding students, we have all dormitory essentials including trunks, chop boxes, mattresses, pillows, bedding sets, towels, toiletries, buckets, and mosquito nets. Our items are durable and specifically designed for boarding school use. Prices range from GHS 30 for basic items to GHS 300+ for trunks and mattresses. Which boarding items do you need?"
                },
                
                # Price information
                "pricing": {
                    "keywords": ["price", "cost", "how much", "expensive", "cheap", "affordable", "discount", "offer", "sale", "promotion"],
                    "response": "Our prices are competitive and vary based on the product category and quality. We offer regular discounts and special back-to-school promotions. For specific pricing, please let me know which product you're interested in. We also have bulk purchase discounts for schools and large orders."
                },
                
                # Shipping and delivery
                "delivery": {
                    "keywords": ["delivery", "shipping", "ship", "deliver", "send", "receive", "courier", "transport"],
                    "response": "We offer delivery services throughout Ghana. Delivery within Accra typically takes 1-2 business days, while delivery to other regions takes 2-5 business days. Delivery fees start from GHS 15 depending on location and order size. For bulk orders, we offer special delivery arrangements. Where would you like your order delivered?"
                },
                
                # Payment methods
                "payment": {
                    "keywords": ["payment", "pay", "mobile money", "momo", "bank transfer", "credit card", "debit card", "cash on delivery", "cod"],
                    "response": "We accept various payment methods including Mobile Money (MTN, Vodafone, AirtelTigo), bank transfers, credit/debit cards, and cash on delivery in select areas. All our payment options are secure and convenient. Which payment method would you prefer to use?"
                },
                
                # Order process
                "ordering": {
                    "keywords": ["order", "buy", "purchase", "checkout", "cart", "shopping", "shop", "how to buy", "how to order"],
                    "response": "Ordering from us is simple! Browse our website, add items to your cart, proceed to checkout, provide delivery information, choose your payment method, and confirm your order. You'll receive an order confirmation via email or SMS, and we'll update you on your delivery status. Would you like assistance with placing an order now?"
                },
                
                # Returns and refunds
                "returns": {
                    "keywords": ["return", "refund", "exchange", "damaged", "wrong", "defective", "quality issue", "cancel"],
                    "response": "We have a 7-day return policy for unopened and undamaged items. If you receive a defective product, we offer exchanges or refunds. Please contact our customer service with your order details to process any returns or exchanges. Note that custom uniform orders may have different return policies."
                },
                
                # School list assistance
                "school_list": {
                    "keywords": ["school list", "requirements", "supplies list", "shopping list", "checklist"],
                    "response": "We can help you fulfill your school supplies list! Simply send us your school's requirements, and we'll put together all the items for you. This service saves you time and ensures you get everything needed. We're familiar with the requirements of many schools in Ghana. Would you like to share your school list with us?"
                },
                
                # Special packages
                "packages": {
                    "keywords": ["package", "bundle", "set", "combo", "kit", "complete", "starter", "all in one"],
                    "response": "We offer convenient grade-specific packages that include all essential items for specific class levels. Our starter kits and bundles save you money compared to buying items individually. Popular options include our Stationery Bundle, Boarding School Kit, and Complete Class Packages. What grade or package type are you interested in?"
                },
                
                # Contact and support
                "contact": {
                    "keywords": ["contact", "help", "support", "customer service", "speak", "talk", "call", "email", "phone", "assistance", "agent", "human", "person"],
                    "response": "Our customer support team is available Monday to Saturday, 8am to 6pm. You can reach us by phone at 030-XXX-XXXX, by email at support@backtoschool.com.gh, or via WhatsApp at +233 XX XXX XXXX. Would you like me to connect you with a customer service representative?"
                },
                
                # Store locations
                "location": {
                    "keywords": ["location", "store", "shop", "branch", "physical", "visit", "address", "where", "office", "headquarter"],
                    "response": "Besides our online store, we have physical locations in Accra (East Legon and Circle), Kumasi (Adum), and Takoradi. Our stores are open Monday to Saturday, 9am to 7pm, and Sunday, 12pm to 5pm. Would you like the specific address of any of our locations?"
                },
                
                # Bulk orders and school partnerships
                "bulk_orders": {
                    "keywords": ["bulk", "wholesale", "school order", "institution", "large order", "partnership", "collaborate", "supply"],
                    "response": "We work with schools and institutions for bulk supply arrangements at wholesale rates. We offer special pricing, customized ordering, and dedicated account management for bulk orders. Many schools across Ghana partner with us for their supply needs. Please contact our business department at business@backtoschool.com.gh for more information."
                },
                
                # Age or grade specific questions
                "age_specific": {
                    "keywords": ["kindergarten", "primary", "junior high", "jhs", "senior high", "shs", "university", "college", "preschool", "nursery", "grade", "class", "form", "year"],
                    "response": "We cater to all educational levels from preschool to university. Each level has age-appropriate supplies, books, and materials. Our staff can help recommend suitable products based on age, grade level, or specific school requirements. What educational level are you shopping for?"
                },
                
                # Brand questions
                "brands": {
                    "keywords": ["brand", "quality", "best", "top", "premium", "recommended", "popular"],
                    "response": "We carry reputable local and international brands known for quality and durability. Some of our popular brands include Stedman for uniforms, BIC and Stabilo for stationery, Polo for bags, and various trusted publishers for books. We carefully select brands that offer good value while meeting school standards."
                },
                
                # Custom uniform requests
                "custom_uniforms": {
                    "keywords": ["custom uniform", "school logo", "embroidery", "tailor", "sew", "made to measure", "specific school"],
                    "response": "We offer custom uniform services with school logo embroidery and specific design requirements. For custom orders, we need your measurements and school specifications. Production typically takes 7-14 days depending on quantity. Please note that custom uniform orders require a 50% advance payment."
                },
                
                # Opening hours
                "opening_hours": {
                    "keywords": ["open", "close", "hours", "timing", "when", "schedule", "holiday", "weekend"],
                    "response": "Our online store is available 24/7. Our physical stores operate Monday to Saturday from 9am to 7pm, and Sunday from 12pm to 5pm. During back-to-school seasons (August-September and January), we extend our hours to 8am-8pm daily. Customer support is available Monday to Saturday, 8am to 6pm."
                },
                
                # Special needs supplies
                "special_needs": {
                    "keywords": ["special need", "disability", "accessible", "adaptive", "learning difficulty", "dyslexia", "adhd", "autism"],
                    "response": "We stock adaptive learning materials and supplies for students with special educational needs. These include specialized stationery, sensory items, and adapted learning tools. Our staff can guide you to appropriate resources based on specific learning needs. Please let us know the particular requirements you're looking for."
                },
                
                # Generic query
                "generic": {
                    "keywords": [],  # This will be our fallback
                    "response": "Thank you for your message! I'd be happy to help with your school supply needs. We offer books, uniforms, stationery, provisions, electronics, and dormitory essentials. Could you please provide more details about what you're looking for?"
                }
            }

            # Try to match user message to a category
            matched_response = None
            
            # First pass: Look for exact matches or strong keyword matches
            for category, data in knowledge_base.items():
                if category == "generic":  # Skip the generic fallback in first pass
                    continue
                    
                for keyword in data["keywords"]:
                    # Check for exact matches or keyword surrounded by word boundaries
                    pattern = r'\b' + re.escape(keyword) + r'\b'
                    if re.search(pattern, message_lower):
                        matched_response = data["response"]
                        logger.info(f"Matched category: {category}, keyword: {keyword}")
                        break
                
                if matched_response:
                    break
            
            # Second pass: If no strong match, look for partial matches
            if not matched_response:
                best_match = None
                highest_score = 0
                
                for category, data in knowledge_base.items():
                    if category == "generic":  # Skip the generic fallback in second pass too
                        continue
                        
                    score = 0
                    for keyword in data["keywords"]:
                        if keyword in message_lower:
                            # Longer keywords get higher scores
                            score += len(keyword)
                    
                    if score > highest_score:
                        highest_score = score
                        best_match = category
                
                if best_match and highest_score > 3:  # Minimum threshold to avoid weak matches
                    matched_response = knowledge_base[best_match]["response"]
                    logger.info(f"Partial match: {best_match}, score: {highest_score}")
            
            # If we have a match from our knowledge base, return it
            if matched_response:
                return JsonResponse({"reply": matched_response})
            
            # If no match so far, try the API call
            try:
                system_prompt = (
                    "You are a customer support assistant for 'Backtoschool', an educational e-commerce website in Ghana. "
                    "Focus exclusively on answering questions about these products and services:\n"
                    "- School supplies (books, stationery, school bags)\n"
                    "- School uniforms and inner wear\n"
                    "- Footwear for school\n"
                    "- Provisions for students\n"
                    "- Electronics for education\n"
                    "- Dormitory essentials for boarding students\n"
                    "- Delivery within Ghana (2-5 days)\n"
                    "- Ordering process and payment methods\n"
                    "- School-related items ONLY\n\n"
                    "Keep responses brief (2-3 sentences) and focused on school supplies.\n"
                    "Always encourage the customer to provide more details about what they need.\n"
                    "If asked about unrelated topics, respond: "
                    "\"I specialize in school-related products and services. "
                    "How can I assist you with school supplies today?\""
                )

                headers = {
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer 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'
                }

                payload = {
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 150  # Limit response length
                }

                res = requests.post('https://openrouter.ai/api/v1/chat/completions', 
                                   headers=headers, 
                                   json=payload,
                                   timeout=10)
                
                if res.status_code == 200:
                    res_data = res.json()
                    bot_reply = res_data['choices'][0]['message']['content']
                    return JsonResponse({"reply": bot_reply})
                else:
                    logger.error(f"API Error: {res.status_code} - {res.text}")
                    # Use generic fallback if API fails
                    return JsonResponse({
                        "reply": knowledge_base["generic"]["response"]
                    })
                    
            except Exception as e:
                logger.error(f"API Request Error: {str(e)}")
                # Use generic fallback if API fails
                return JsonResponse({
                    "reply": knowledge_base["generic"]["response"]
                })
                
        except Exception as e:
            logger.error(f"General Error: {str(e)}")
            return JsonResponse({
                "reply": "I'm here to help with your school supply needs. Could you please try asking your question again?"
            })
    
    return JsonResponse({"reply": "How can I help you with school supplies today?"})