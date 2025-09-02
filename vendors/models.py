from django.db import models
from django.conf import settings
from django.utils import timezone
from accounts.models import Account

class Store(models.Model):
    owner = models.OneToOneField(Account, on_delete=models.CASCADE, related_name="store")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True, null=True)
    logo = models.ImageField(upload_to="store_logos/", blank=True, null=True)
    banner = models.ImageField(upload_to="store_banners/", blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=10.00)
    created_at = models.DateTimeField(default=timezone.now)
    modified_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Store"
        verbose_name_plural = "Stores"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('vendor_store_detail', args=[self.slug])

    def total_products(self):
        return self.products.filter(is_available=True).count()

    def total_sales(self):
        from orders.models import OrderProduct
        items = OrderProduct.objects.filter(product__store=self)
        return sum(item.quantity * item.product_price for item in items)

class VendorOrder(models.Model):
    """Optional: for splitting orders by vendor"""
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name="vendor_orders")
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="vendor_orders")
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    commission = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    vendor_earning = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("store", "order")
        ordering = ("-created_at",)

    def __str__(self):
        return f"VendorOrder #{self.id} — {self.store.name} / Order {self.order.order_number}"

    def calculate_commission(self):
        commission_amount = (self.subtotal * self.store.commission_rate) / 100
        self.commission = commission_amount
        self.vendor_earning = self.subtotal - commission_amount
        return commission_amount