import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import Product

print("Local DB Products:", Product.objects.count())
