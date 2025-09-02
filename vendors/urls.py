from django.urls import path
from . import views

app_name = "vendors"

urlpatterns = [
    # Authentication & Setup
    path("become-vendor/", views.become_vendor, name="become_vendor"),
    path("setup/", views.store_setup, name="store_setup"),
    
    # Dashboard
    path("", views.dashboard_home, name="dashboard"),
    path("store/edit/", views.store_edit, name="store_edit"),

    # Products
    path("products/", views.products_list, name="products"),
    path("products/add/", views.product_create, name="product_add"),
    path("products/add/<slug:category_slug>/", views.product_create_form, name="product_create_form"),
    path("products/<int:pk>/edit/", views.product_update, name="product_edit"),
    path("products/<int:pk>/delete/", views.product_delete, name="product_delete"),
    path("products/<int:pk>/toggle-availability/", views.toggle_product_availability, name="toggle_availability"),

    # Orders
    path("orders/", views.orders_list, name="orders"),
    path("orders/<int:order_id>/", views.order_detail, name="order_detail"),

    # Reports
    path("reports/sales/", views.sales_report, name="sales_report"),
    
    # Public store view
    path("store/<slug:slug>/", views.vendor_store_detail, name="store_detail"),
]