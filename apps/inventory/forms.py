from django import forms
from .models import StockBatch

class StockBatchForm(forms.ModelForm):
    class Meta:
        model = StockBatch
        fields = '__all__'
        widgets = {
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
            'received_date': forms.DateInput(attrs={'type': 'date'}),
        }
