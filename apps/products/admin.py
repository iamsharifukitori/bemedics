from django.contrib import admin
from .models import Category, Subcategory, Brand, Manufacturer, Product

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(Subcategory)
class SubcategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'category')
    list_filter = ('category',)

@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'manufacturer', 'subcategory')
    list_filter = ('manufacturer', 'subcategory')

@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    list_display = ('name', 'country')
    search_fields = ('name',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'barcode', 'sku', 'brand', 'selling_price', 'is_active')
    list_filter = ('is_active', 'is_prescription_only', 'subcategory', 'brand')
    search_fields = ('name', 'barcode', 'sku')
    list_editable = ('selling_price', 'is_active')
