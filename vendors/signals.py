from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.text import slugify
from accounts.models import Account
from .models import Store

@receiver(post_save, sender=Account)
def create_store_for_vendor(sender, instance, created, **kwargs):
    if created and instance.is_vendor:
        store_name = f"{instance.full_name()}'s Store" if instance.full_name() else f"{instance.username}'s Store"
        Store.objects.create(
            owner=instance,
            name=store_name,
            slug=slugify(store_name),
            email=instance.email
        )

@receiver(post_save, sender=Account)
def save_store(sender, instance, **kwargs):
    if instance.is_vendor and hasattr(instance, 'store'):
        instance.store.save()