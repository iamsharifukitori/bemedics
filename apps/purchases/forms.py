from django import forms
from .models import PurchaseOrder, PurchaseOrderItem
from apps.products.models import Product

class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ('supplier', 'branch', 'expected_date', 'notes', 'tax')
        widgets = {
            'expected_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

class PurchaseOrderItemForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.filter(is_active=True), label='Product')
    quantity = forms.IntegerField(min_value=1, label='Quantity')
    unit_cost = forms.DecimalField(max_digits=10, decimal_places=2, label='Unit Cost')

class ReceiveGoodsForm(forms.Form):
    pass  # Dynamic form in template
