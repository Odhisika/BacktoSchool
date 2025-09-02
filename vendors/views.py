from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.utils.text import slugify
from django.utils import timezone

from store.models import Product, Book, Electronics, Footwear, Clothing, Stationary, Provisions
from orders.models import Order, OrderProduct
from category.models import Category
from .decorators import vendor_required
from .forms import StoreForm, get_product_form_class
from .models import Store
from .services import vendor_dashboard_analytics, vendor_items_queryset, vendor_orders_queryset

# Public vendor registration
@login_required
def become_vendor(request):
    """Allow existing users to become vendors"""
    if request.user.is_vendor:
        messages.info(request, "You're already a vendor!")
        return redirect('vendors:dashboard')
    
    if request.method == 'POST':
        request.user.is_vendor = True
        request.user.save()
        messages.success(request, "Congratulations! You're now a vendor. Set up your store below.")
        return redirect('vendors:store_setup')
    
    return render(request, 'vendors/become_vendor.html')

@vendor_required
def store_setup(request):
    """Initial store setup for new vendors"""
    store = request.user.store
    if request.method == 'POST':
        form = StoreForm(request.POST, request.FILES, instance=store)
        if form.is_valid():
            form.save()
            messages.success(request, "Store setup completed successfully!")
            return redirect('vendors:dashboard')
    else:
        form = StoreForm(instance=store)
    
    return render(request, 'vendors/store_setup.html', {'form': form, 'store': store})

@vendor_required
def dashboard_home(request):
    """Vendor dashboard home with analytics"""
    store = request.user.store
    analytics = vendor_dashboard_analytics(store)
    
    # Recent orders (last 10)
    recent_items = vendor_items_queryset(store).order_by('-order__created_at')[:10]
    
    return render(request, "vendors/dashboard.html", {
        "store": store,
        "analytics": analytics,
        "recent_items": recent_items,
    })

@vendor_required
def store_edit(request):
    """Edit store information"""
    store = request.user.store
    if request.method == "POST":
        form = StoreForm(request.POST, request.FILES, instance=store)
        if form.is_valid():
            form.save()
            messages.success(request, "Store updated successfully.")
            return redirect("vendors:dashboard")
    else:
        form = StoreForm(instance=store)
    return render(request, "vendors/store_form.html", {"form": form, "title": "Edit Store", "store": store})

@vendor_required
def products_list(request):
    """List vendor's products with search and filtering"""
    store = request.user.store
    products = Product.objects.filter(store=store).order_by("-created_date")
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        products = products.filter(
            Q(product_name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Filter by availability
    availability = request.GET.get('availability')
    if availability == 'available':
        products = products.filter(is_available=True)
    elif availability == 'unavailable':
        products = products.filter(is_available=False)
    
    # Filter by low stock
    low_stock = request.GET.get('low_stock')
    if low_stock:
        products = products.filter(stock__lte=10)
    
    paginator = Paginator(products, 20)
    page = request.GET.get("page")
    page_obj = paginator.get_page(page)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'availability': availability,
        'low_stock': low_stock,
        'store': store,
    }
    return render(request, "vendors/products_list.html", context)

@vendor_required
def product_create(request):
    """Create new product - step 1: choose category"""
    categories = Category.objects.all()
    
    if request.method == 'POST':
        category_id = request.POST.get('category')
        category = get_object_or_404(Category, id=category_id)
        return redirect('vendors:product_create_form', category_slug=category.slug)
    
    return render(request, 'vendors/product_category_select.html', {'categories': categories})

@vendor_required
def product_create_form(request, category_slug):
    """Create new product - step 2: product form based on category"""
    category = get_object_or_404(Category, slug=category_slug)
    form_class = get_product_form_class(category_slug)
    
    if request.method == "POST":
        form = form_class(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(owner=request.user)
            messages.success(request, f"{product.product_name} created successfully.")
            return redirect("vendors:products")
    else:
        form = form_class(initial={'category': category})
    
    return render(request, "vendors/product_form.html", {
        "form": form, 
        "title": f"Add {category.category_name}", 
        "category": category
    })

@vendor_required
def product_update(request, pk):
    """Update existing product"""
    product = get_object_or_404(Product, pk=pk, store=request.user.store)
    
    # Get the appropriate form based on product type
    form_class = get_product_form_class(product.category.slug)
    
    if request.method == "POST":
        form = form_class(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save(owner=request.user)
            messages.success(request, f"{product.product_name} updated successfully.")
            return redirect("vendors:products")
    else:
        form = form_class(instance=product)
    
    return render(request, "vendors/product_form.html", {
        "form": form, 
        "title": f"Edit {product.product_name}",
        "product": product
    })

@vendor_required
def product_delete(request, pk):
    """Delete product"""
    product = get_object_or_404(Product, pk=pk, store=request.user.store)
    if request.method == "POST":
        product_name = product.product_name
        product.delete()
        messages.success(request, f"{product_name} deleted successfully.")
        return redirect("vendors:products")
    
    return render(request, "vendors/product_delete.html", {
        "product": product,
        "title": f"Delete {product.product_name}"
    })

@vendor_required
def orders_list(request):
    """List vendor's orders"""
    store = request.user.store
    items = vendor_items_queryset(store).select_related('order', 'product').order_by("-order__created_at")
    
    # Filter by order status
    status = request.GET.get('status')
    if status:
        items = items.filter(order__status=status)
    
    paginator = Paginator(items, 25)
    page_obj = paginator.get_page(request.GET.get("page"))
    
    # Get unique order statuses for filter
    from orders.models import Order
    order_choices = Order._meta.get_field('status').choices if hasattr(Order, 'status') else []
    
    return render(request, "vendors/orders_list.html", {
        "page_obj": page_obj,
        "status": status,
        "order_choices": order_choices,
        "store": store,
    })

@vendor_required
def order_detail(request, order_id):
    """View specific order details for vendor"""
    store = request.user.store
    order = get_object_or_404(Order, id=order_id)
    
    # Get items from this order that belong to this vendor
    vendor_items = OrderProduct.objects.filter(
        order=order, 
        product__store=store
    ).select_related('product')
    
    if not vendor_items.exists():
        messages.error(request, "Order not found or doesn't belong to your store.")
        return redirect('vendors:orders')
    
    return render(request, 'vendors/order_detail.html', {
        'order': order,
        'vendor_items': vendor_items,
        'store': store,
    })

@vendor_required
def sales_report(request):
    """Sales analytics and reports"""
    from django.db.models import Sum, Count
    from datetime import datetime, timedelta
    
    store = request.user.store
    items = vendor_items_queryset(store)
    
    # Date filtering
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if date_from:
        items = items.filter(order__created_at__gte=date_from)
    if date_to:
        items = items.filter(order__created_at__lte=date_to)
    
    # Calculate totals
    total_items = items.aggregate(total=Sum("quantity"))['total'] or 0
    total_orders = items.values('order').distinct().count()
    gross_sales = sum([(item.quantity * item.product_price) for item in items])
    
    # Top selling products
    top_products = store.products.annotate(
        total_sold=Count('orderproduct')
    ).order_by('-total_sold')[:10]
    
    # Monthly sales data for charts
    monthly_data = []
    for i in range(12):
        month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(days=30*i)
        month_end = month_start + timedelta(days=30)
        month_items = items.filter(order__created_at__gte=month_start, order__created_at__lt=month_end)
        month_sales = sum([(item.quantity * item.product_price) for item in month_items])
        monthly_data.append({
            'month': month_start.strftime('%b %Y'),
            'sales': float(month_sales)
        })
    
    return render(request, "vendors/sales_report.html", {
        "total_items": total_items,
        "total_orders": total_orders,
        "gross_sales": gross_sales,
        "top_products": top_products,
        "monthly_data": monthly_data[::-1],  # Reverse for chronological order
        "date_from": date_from,
        "date_to": date_to,
        "store": store,
    })

# AJAX endpoints
@vendor_required
@require_POST
def toggle_product_availability(request, pk):
    """Toggle product availability via AJAX"""
    product = get_object_or_404(Product, pk=pk, store=request.user.store)
    product.is_available = not product.is_available
    product.save()
    
    return JsonResponse({
        'success': True,
        'is_available': product.is_available,
        'message': f'Product {"activated" if product.is_available else "deactivated"} successfully.'
    })

# Public store view
def vendor_store_detail(request, slug):
    """Public view of vendor store"""
    store = get_object_or_404(Store, slug=slug, is_active=True)
    products = store.products.filter(is_available=True).order_by('-created_date')
    
    # Pagination
    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    return render(request, 'vendors/store_public.html', {
        'store': store,
        'page_obj': page_obj,
    })