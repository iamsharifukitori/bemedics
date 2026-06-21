from django.contrib import admin
from .models import StockBatch, StockAlert

@admin.register(StockBatch)
class StockBatchAdmin(admin.ModelAdmin):
    list_display = ('product', 'branch', 'batch_number', 'expiry_date', 'quantity', 'purchase_price')
    list_filter = ('branch', 'is_active', 'expiry_date')
    search_fields = ('product__name', 'batch_number')
    date_hierarchy = 'expiry_date'

@admin.register(StockAlert)
class StockAlertAdmin(admin.ModelAdmin):
    list_display = ('product', 'branch', 'current_quantity', 'alert_quantity', 'is_resolved', 'created_at')
    list_filter = ('is_resolved', 'branch')
