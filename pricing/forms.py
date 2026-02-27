from django import forms
from .models import DiscountRule

class DiscountRuleForm(forms.ModelForm):
    class Meta:
        model = DiscountRule
        fields = ['brand', 'season', 'diameter_min', 'diameter_max', 'discount_percentage', 'priority']
        widgets = {
            'brand': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Kumho'}),
            'season': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Sommer, Winter, Ganzjahres, or leave empty'}),
            'diameter_min': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 14'}),
            'diameter_max': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 22'}),
            'discount_percentage': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 45.00', 'step': '0.01'}),
            'priority': forms.NumberInput(attrs={'class': 'form-control'}),
        }
