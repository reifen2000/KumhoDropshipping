import os
import django
import dotenv
from django.db.models import Sum

# Load .env
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.tasks import sync_kumho_stock
from inventory.models import Product

print("Starting manual sync...")
try:
    result = sync_kumho_stock()
    print(f"Sync Result: {result}")
    
    # Verification
    total_stock = Product.objects.aggregate(Sum('stock_quantity'))['stock_quantity__sum']
    print(f"Total Stock in DB: {total_stock}")
    
    products_with_stock = Product.objects.filter(stock_quantity__gt=0).count()
    print(f"Products with stock > 0: {products_with_stock}")
    
    if products_with_stock > 0:
        sample = Product.objects.filter(stock_quantity__gt=0).first()
        print(f"Sample: {sample.sku} - Stock: {sample.stock_quantity}")
    else:
        print("WARNING: Stock is still 0 everywhere.")

except Exception as e:
    print(f"Sync Failed: {e}")
