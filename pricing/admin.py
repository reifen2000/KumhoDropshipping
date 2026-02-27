from django.contrib import admin
from .models import DiscountRule

@admin.register(DiscountRule)
class DiscountRuleAdmin(admin.ModelAdmin):
    list_display = ('brand', 'season', 'diameter_min', 'diameter_max', 'discount_percentage', 'priority')
    list_filter = ('brand', 'season')
    search_fields = ('brand',)
