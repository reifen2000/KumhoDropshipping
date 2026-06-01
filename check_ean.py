import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import Product

def check_specific_ean():
    ean = '8808956035631'
    print(f"--- Checking Database for EAN: {ean} ---")
    
    products = Product.objects.filter(ean=ean)
    count = products.count()
    
    if count == 0:
        print("RESULT: NOT FOUND in Database.")
        print("Possible reasons: Deleted, filtered out during sync, or never imported.")
    else:
        print(f"RESULT: Found {count} row(s) in Database.")
        for p in products:
            print(f"  - ID: {p.id} | SKU: '{p.sku}' | Stock: {p.stock_quantity} | Name: {p.name}")
            
if __name__ == "__main__":
    check_specific_ean()
