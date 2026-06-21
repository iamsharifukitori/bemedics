from django.contrib import admin
from .models import Sale, SaleItem, Payment, Invoice

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0

class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('receipt_number', 'branch', 'cashier', 'total', 'sale_date')
    list_filter = ('branch', 'sale_date')
    search_fields = ('receipt_number',)
    inlines = [SaleItemInline, PaymentInline]
    date_hierarchy = 'sale_date'

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'customer', 'total', 'paid_amount', 'status', 'due_date')
    list_filter = ('status', 'is_proforma')
    search_fields = ('invoice_number', 'customer__name')
