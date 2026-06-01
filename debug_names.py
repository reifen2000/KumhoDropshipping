import os
import django
from collections import Counter

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import Product

def check_names():
    print("--- Searching for Duplicate Names ---")
    
    # Get all Names
    products = Product.objects.all()
    names = list(products.values_list('name', flat=True))
    
    # Find duplicates
    counts = Counter(names)
    duplicates = {name: count for name, count in counts.items() if count > 1}
    
    print(f"Total Products: {len(names)}")
    print(f"Duplicate Names found: {len(duplicates)}")
    
    print("\n--- Potential User Confusion (Duplicate Names, Different EANs) ---")
    found_stock_1 = False
    
    for name, count in duplicates.items():
        dups = Product.objects.filter(name=name)
        stocks = [p.stock_quantity for p in dups]
        eans = [p.ean for p in dups]
        
        # Filter for cases where stock is 1 (as user mentioned)
        if 1 in stocks:
            found_stock_1 = True
            print(f"\nNAME: {name[:60]}...")
            for p in dups:
                print(f"  - ID: {p.id} | SKU: '{p.sku}' | EAN: '{p.ean}' | Stock: {p.stock_quantity}")
                
    if not found_stock_1:
        print("\nNo duplicate-name products found with Stock=1.")

if __name__ == "__main__":
    check_names()
