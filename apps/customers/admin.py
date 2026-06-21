from django.contrib import admin
from .models import CreditCustomer

@admin.register(CreditCustomer)
class CreditCustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'id_number', 'credit_limit', 'current_balance', 'is_active')
    search_fields = ('name', 'phone', 'id_number')
