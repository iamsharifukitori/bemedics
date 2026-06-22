from django import forms
from django.forms import inlineformset_factory
from .models import Sale, SaleItem

class SaleForm(forms.ModelForm):
    """Form for editing a sale (non-item fields)."""
    class Meta:
        model = Sale
        fields = ['discount', 'notes', 'customer']
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'discount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.50', 'placeholder': '0.00'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'Optional notes...'}),
        }


class SaleItemForm(forms.ModelForm):
    """Form for individual sale item within an inline formset."""
    class Meta:
        model = SaleItem
        fields = ['product', 'batch', 'quantity', 'price']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'batch': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'min': 1}),
            'price': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.50'}),
        }


# Inline formset for editing sale items
SaleItemFormSet = inlineformset_factory(
    Sale,
    SaleItem,
    form=SaleItemForm,
    extra=0,
    can_delete=True,
    min_num=1,
    validate_min=True,
)
