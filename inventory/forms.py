from django import forms
from .models import Product

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'sku', 'ean', 'name', 'width', 'ratio', 'diameter',
            'stock_quantity', 'kb_price', 'net_cost', 'sales_price'
        ]
        widgets = {
            'sku': forms.TextInput(attrs={'class': 'form-control bg-light', 'placeholder': 'Unique Matchcode/SKU'}),
            'ean': forms.TextInput(attrs={'class': 'form-control bg-light', 'placeholder': 'Optional EAN'}),
            'name': forms.TextInput(attrs={'class': 'form-control bg-light', 'placeholder': 'e.g. Kumho HS52 225/45 R17'}),
            'width': forms.NumberInput(attrs={'class': 'form-control bg-light', 'placeholder': 'e.g., 225'}),
            'ratio': forms.NumberInput(attrs={'class': 'form-control bg-light', 'placeholder': 'e.g., 45'}),
            'diameter': forms.NumberInput(attrs={'class': 'form-control bg-light', 'placeholder': 'e.g., 17'}),
            'stock_quantity': forms.NumberInput(attrs={'class': 'form-control bg-light'}),
            'kb_price': forms.NumberInput(attrs={'class': 'form-control bg-light', 'step': '0.01'}),
            'net_cost': forms.NumberInput(attrs={'class': 'form-control bg-light', 'step': '0.01'}),
            'sales_price': forms.NumberInput(attrs={'class': 'form-control bg-light', 'step': '0.01'}),
        }
