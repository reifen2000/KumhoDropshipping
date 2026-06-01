import os
import django
import sys

sys.path.append('c:/Users/Yusuf/Desktop/KUMHO DROPSHIPPING')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.tasks import calculate_ghost_prices
from inventory.models import Product

# Clear suggestions to get a clean run
Product.objects.update(suggested_net_cost=None, suggested_sales_price=None)

# Run the task directly
test_res = calculate_ghost_prices()
print(f"Task Result: {test_res}")

# Check what was updated
updated = Product.objects.filter(suggested_net_cost__isnull=False)
print(f"Products with new Net Cost suggestions: {updated.count()}")

if updated.exists():
    p = updated.first()
    print(f"Sample - EAN: {p.ean}")
    print(f"  KB Price: {p.kb_price}")
    print(f"  Old Net Cost: {p.net_cost}")
    print(f"  Suggested Net Cost: {p.suggested_net_cost} (Reason: {p.suggested_net_cost_reason})")
    print(f"  Old Sales Price: {p.sales_price}")
    print(f"  Suggested Sales Price: {p.suggested_sales_price} (Reason: {p.suggested_sales_price_reason})")
