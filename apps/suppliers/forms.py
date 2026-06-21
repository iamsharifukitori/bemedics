from django import forms
from .models import Supplier
from apps.purchases.models import PurchaseOrder

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = '__all__'

class SupplierPaymentForm(forms.Form):
    purchase_order = forms.ModelChoiceField(queryset=PurchaseOrder.objects.none(), label='Purchase Order')
    amount = forms.DecimalField(max_digits=10, decimal_places=2)
    
    def __init__(self, *args, **kwargs):
        supplier = kwargs.pop('supplier', None)
        super().__init__(*args, **kwargs)
        if supplier:
            self.fields['purchase_order'].queryset = PurchaseOrder.objects.filter(
                supplier=supplier, status__in=['partial', 'received']
            ).exclude(grand_total=F('paid_amount'))
