import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import Product
from django.db.models import Sum

print('Total:', Product.objects.count())
print('Active:', Product.objects.filter(stock_quantity__gt=0).count())
total_stock = Product.objects.aggregate(Sum('stock_quantity'))['stock_quantity__sum']
print('Total Stock Quantity:', total_stock)

sample = list(Product.objects.filter(stock_quantity__gt=0).values('sku', 'ean', 'stock_quantity')[:5])
print('Sample Active:', sample)
