from django import forms
from .models import DiscountRule

class DiscountRuleForm(forms.ModelForm):
    class Meta:
        model = DiscountRule
        fields = [
            'brand', 'season', 'diameter_min', 'diameter_max', 
            'application_target', 'operation_type', 'operation_direction', 
            'discount_percentage', 'priority', 'is_active',
            'specific_product', 'valid_from', 'valid_until'
        ]
        widgets = {
            'brand': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Kumho'}),
            'season': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Sommer, Winter, etc'}),
            'diameter_min': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Optional: 14'}),
            'diameter_max': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Optional: 22'}),
            'application_target': forms.Select(attrs={'class': 'form-select'}),
            'operation_type': forms.Select(attrs={'class': 'form-select'}),
            'operation_direction': forms.Select(attrs={'class': 'form-select'}),
            'discount_percentage': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 45.00', 'step': '0.01'}),
            'priority': forms.NumberInput(attrs={'class': 'form-control', 'value': 0}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input', 'role': 'switch'}),
            'specific_product': forms.Select(attrs={'class': 'form-select select2-basic', 'data-placeholder': 'Optional: Select specific tire...'}),
            'valid_from': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'valid_until': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        }
