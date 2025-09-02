# from django.contrib import admin
# from django.urls import path
# from .views import product_reports_view, order_reports_view

# def register_custom_admin_urls():
#     original_get_urls = admin.site.get_urls

#     def get_urls():
#         custom_urls = [
#             path("reports/products/", admin.site.admin_view(product_reports_view), name="product-reports"),
#             path("reports/products/", admin.site.admin_view(order_reports_view), name="order-reports"),
#         ]
#         return custom_urls + original_get_urls()

#     admin.site.get_urls = get_urls

# register_custom_admin_urls()



# class CustomAdminSite(admin.AdminSite):
#     site_header = "Product Administration"
#     site_title = "Product Admin Portal"
#     index_title = "Welcome to Product Admin Portal"
    
#     def get_urls():
#      custom_urls = [
#         path("reports/products/", admin.site.admin_view(product_reports_view), name="product-reports"),
#         path("reports/orders/", admin.site.admin_view(order_reports_view), name="order-reports"), 
#     ]

#      return custom_urls + super().get_urls()

# # Replace the default admin site with our custom one
# admin_site = CustomAdminSite(name="product_admin")
