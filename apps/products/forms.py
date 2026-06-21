from django import forms
from .models import Product, Category, Brand, Manufacturer, Subcategory

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'
        widgets = {
            'barcode': forms.TextInput(attrs={'placeholder': 'Scan or type barcode'}),
            'selling_price': forms.NumberInput(attrs={'step': '0.50'}),
            'cost_price': forms.NumberInput(attrs={'step': '0.50'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['subcategory'].queryset = Subcategory.objects.all()
        if 'subcategory' in self.data and self.data.get('subcategory'):
            try:
                subcat = Subcategory.objects.get(id=self.data.get('subcategory'))
                self.fields['brand'].queryset = Brand.objects.filter(subcategory=subcat)
            except (ValueError, Subcategory.DoesNotExist):
                pass

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = '__all__'

class BrandForm(forms.ModelForm):
    class Meta:
        model = Brand
        fields = '__all__'

class ManufacturerForm(forms.ModelForm):
    class Meta:
        model = Manufacturer
        fields = '__all__'
