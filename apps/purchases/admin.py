from django.contrib import admin
from .models import PurchaseOrder, PurchaseOrderItem

class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 1

@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('po_number', 'supplier', 'branch', 'status', 'grand_total', 'paid_amount', 'created_at')
    list_filter = ('status', 'branch')
    search_fields = ('po_number', 'supplier__name')
    inlines = [PurchaseOrderItemInline]
