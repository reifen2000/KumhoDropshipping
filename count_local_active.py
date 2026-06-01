import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import Product

print("Active Local DB Products:", Product.objects.filter(stock_quantity__gt=0).count())
