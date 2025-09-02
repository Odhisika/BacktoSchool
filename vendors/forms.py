from django import forms
from django.utils.text import slugify
from store.models import Product, Book, Electronics, Footwear, Clothing, Stationary, Provisions
from category.models import Category, BookCategory, FootwearCategory, ClothingCategory, ProvisionCategory
from .models import Store

class StoreForm(forms.ModelForm):
    class Meta:
        model = Store
        fields = ["name", "description", "logo", "banner", "address", "phone", "email"]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
            'banner': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def save(self, commit=True):
        store = super().save(commit=False)
        if not store.slug:
            store.slug = slugify(store.name)
        if commit:
            store.save()
        return store

class BaseProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["product_name", "description", "price", "images", "stock", "category", "is_available"]
        widgets = {
            'product_name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'price': forms.NumberInput(attrs={'class': 'form-control'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'images': forms.FileInput(attrs={'class': 'form-control'}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def save(self, owner, commit=True):
        product = super().save(commit=False)
        product.store = owner.store
        product.slug = slugify(product.product_name)
        if commit:
            product.save()
        return product

class BookForm(BaseProductForm):
    class Meta(BaseProductForm.Meta):
        model = Book
        fields = BaseProductForm.Meta.fields + ["author", "publication_date", "book_category", "isbn"]
        widgets = {
            **BaseProductForm.Meta.widgets,
            'author': forms.TextInput(attrs={'class': 'form-control'}),
            'publication_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'book_category': forms.Select(attrs={'class': 'form-control'}),
            'isbn': forms.TextInput(attrs={'class': 'form-control'}),
        }

class ElectronicsForm(BaseProductForm):
    class Meta(BaseProductForm.Meta):
        model = Electronics
        fields = BaseProductForm.Meta.fields + ["brand", "warranty_period"]
        widgets = {
            **BaseProductForm.Meta.widgets,
            'brand': forms.TextInput(attrs={'class': 'form-control'}),
            'warranty_period': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class FootwearForm(BaseProductForm):
    class Meta(BaseProductForm.Meta):
        model = Footwear
        fields = BaseProductForm.Meta.fields + ["footwear_category", "shoe_type", "colors", "footsizes"]
        widgets = {
            **BaseProductForm.Meta.widgets,
            'footwear_category': forms.Select(attrs={'class': 'form-control'}),
            'shoe_type': forms.TextInput(attrs={'class': 'form-control'}),
            'colors': forms.CheckboxSelectMultiple(),
            'footsizes': forms.CheckboxSelectMultiple(),
        }

class ClothingForm(BaseProductForm):
    class Meta(BaseProductForm.Meta):
        model = Clothing
        fields = BaseProductForm.Meta.fields + ["clothing_category", "colors", "sizes"]
        widgets = {
            **BaseProductForm.Meta.widgets,
            'clothing_category': forms.Select(attrs={'class': 'form-control'}),
            'colors': forms.CheckboxSelectMultiple(),
            'sizes': forms.CheckboxSelectMultiple(),
        }

class StationaryForm(BaseProductForm):
    class Meta(BaseProductForm.Meta):
        model = Stationary
        fields = BaseProductForm.Meta.fields + ["brand", "pack_size"]
        widgets = {
            **BaseProductForm.Meta.widgets,
            'brand': forms.TextInput(attrs={'class': 'form-control'}),
            'pack_size': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class ProvisionsForm(BaseProductForm):
    class Meta(BaseProductForm.Meta):
        model = Provisions
        fields = BaseProductForm.Meta.fields + ["brand", "provision_category", "pack_size", "colors"]
        widgets = {
            **BaseProductForm.Meta.widgets,
            'brand': forms.TextInput(attrs={'class': 'form-control'}),
            'provision_category': forms.Select(attrs={'class': 'form-control'}),
            'pack_size': forms.NumberInput(attrs={'class': 'form-control'}),
            'colors': forms.CheckboxSelectMultiple(),
        }

# Form factory to get the right form based on category
def get_product_form_class(category_slug):
    form_mapping = {
        'books': BookForm,
        'electronics': ElectronicsForm,
        'footwear': FootwearForm,
        'clothing': ClothingForm,
        'stationary': StationaryForm,
        'provisions': ProvisionsForm,
    }
    return form_mapping.get(category_slug, BaseProductForm)