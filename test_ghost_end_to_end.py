import os
import django
import sys
from decimal import Decimal

# Setup Django
sys.path.append('c:/Users/Yusuf/Desktop/KUMHO DROPSHIPPING')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.tasks import calculate_ghost_prices
from inventory.models import Product
from pricing.models import DiscountRule

# 1. Setup a clean environment
Product.objects.all().delete()
DiscountRule.objects.all().delete()

# 2. Inject a dummy "Kumho" product that will definitely trigger the condition in tasks.py
test_product = Product.objects.create(
    sku='TEST-001',
    ean='1234567890123',
    name='Kumho Wintercraft WP71',
    kb_price=Decimal('100.00'),
    net_cost=Decimal('100.00'),      # Same as KB initially
    sales_price=Decimal('125.00'),   # Fallback 25% markup
    stock_quantity=10,
    width=205,
    ratio=55,
    diameter=16,
    specs={'product_type': '210'}    # Indicates Winter
)

# 3. Create a KB Price active rule for Kumho Winter tyres
rule = DiscountRule.objects.create(
    brand='Kumho',
    season='Winter',
    application_target='KB_PRICE',
    operation_type='PERCENTAGE',
    operation_direction='DISCOUNT',
    discount_percentage=Decimal('10.00'),
    priority=0,
    is_active=True
)

print(f"--- SETUP ---")
print(f"Product Input KB Price: {test_product.kb_price}")
print(f"Product Input Net Cost: {test_product.net_cost}")
print(f"Product Input Sales Price: {test_product.sales_price}")
print(f"Rule Target: {rule.application_target} (-{rule.discount_percentage}%)")

# 4. Trigger the ghost engine
print("\n--- RUNNING calculate_ghost_prices() ---")
calculate_ghost_prices()

# 5. Check the result
p = Product.objects.get(sku='TEST-001')
print(f"\n--- GHOST PRICE RESULTS ---")
print(f"New Computed KB Price: (Immutable) {p.kb_price}")
print(f"New Suggested Net Cost: {p.suggested_net_cost} (Reason: {p.suggested_net_cost_reason})")
print(f"New Suggested Sales Price: {p.suggested_sales_price} (Reason: {p.suggested_sales_price_reason})")
