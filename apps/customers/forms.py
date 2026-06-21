from django import forms
from .models import CreditCustomer
from apps.sales.models import Invoice

class CreditCustomerForm(forms.ModelForm):
    class Meta:
        model = CreditCustomer
        fields = '__all__'

class CustomerPaymentForm(forms.Form):
    invoice = forms.ModelChoiceField(queryset=Invoice.objects.none(), label='Invoice')
    amount = forms.DecimalField(max_digits=10, decimal_places=2, label='Payment Amount')
    
    def __init__(self, *args, **kwargs):
        customer = kwargs.pop('customer', None)
        super().__init__(*args, **kwargs)
        if customer:
            self.fields['invoice'].queryset = Invoice.objects.filter(
                customer=customer
            ).exclude(status='paid').exclude(status='cancelled')
