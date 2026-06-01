import os
import django
import sys
from decimal import Decimal

# Setup Django
sys.path.append('c:/Users/Yusuf/Desktop/KUMHO DROPSHIPPING')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from pricing.models import DiscountRule
from pricing.services import calculate_prices

# Create a mock KB_PRICE rule
DiscountRule.objects.all().delete()
rule = DiscountRule.objects.create(
    brand='Kumho',
    season='', # Global
    application_target='KB_PRICE',
    operation_type='PERCENTAGE',
    operation_direction='DISCOUNT',
    discount_percentage=Decimal('10.00'),
    priority=0,
    is_active=True
)

# Define dummy product context
product_context = {
    'brand': 'Kumho',
    'season': 'Sommer',
    'diameter': 15,
}

# Define test pricing (similar to what's in database)
kb_price = Decimal('100.00')
current_net_cost = Decimal('60.00')
current_sales_price = Decimal('75.00')

print(f"Active Rules: {DiscountRule.objects.count()}")
print(f"INPUTS:")
print(f"KB Price: {kb_price}")
print(f"Current Net Cost: {current_net_cost}")
print(f"Current Sales Price: {current_sales_price}")

print("\nExecuting calculation...")
new_net_cost, new_sales_price, kb_reason, nc_reason = calculate_prices(product_context, kb_price, current_net_cost, current_sales_price)

print(f"\nOUTPUTS:")
print(f"New Net Cost: {new_net_cost}")
print(f"New Sales Price: {new_sales_price}")
print(f"KB Rule Name: {kb_reason}")
print(f"NC Rule Name: {nc_reason}")
