import os
import django
import sys
from decimal import Decimal

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.tasks import calculate_ghost_prices
from inventory.models import Product

print(f"Products with KB>0: {Product.objects.filter(kb_price__gt=0).count()}")

# Clear past suggestions to do a clean run
Product.objects.update(suggested_net_cost=None, suggested_sales_price=None)

# Manually trigger the calculator
res = calculate_ghost_prices()
print(f"Trigger Res: {res}")

updated = Product.objects.filter(suggested_net_cost__isnull=False)
print(f"Products with new Net Cost drafts: {updated.count()}")

if updated.exists():
    p = updated.first()
    print(f"SAMPLE ITEM:")
    print(f"Name: {p.name}")
    print(f"KB Price: {p.kb_price}")
    print(f"Suggested Net Cost: {p.suggested_net_cost} ({p.suggested_net_cost_reason})")
    print(f"Suggested Sales Price: {p.suggested_sales_price}")
