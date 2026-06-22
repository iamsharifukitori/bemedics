from django import forms
from .models import PurchaseOrder, PurchaseOrderItem
from apps.products.models import Product

class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ('supplier', 'branch', 'expected_date', 'notes', 'tax')
        widgets = {
            'supplier': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'expected_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Optional notes for this order...'}),
            'tax': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'step': '0.01'}),
        }

class PurchaseOrderItemForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.filter(is_active=True), label='Product')
    quantity = forms.IntegerField(min_value=1, label='Quantity')
    unit_cost = forms.DecimalField(max_digits=10, decimal_places=2, label='Unit Cost')

class ReceiveGoodsForm(forms.Form):
    pass  # Dynamic form in template
