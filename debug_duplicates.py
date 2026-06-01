import os
import django
from collections import Counter

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import Product

def check_duplicates():
    print("--- Searching for Duplicate EANs ---")
    
    # Get all EANs that are not null/empty
    products = Product.objects.exclude(ean__isnull=True).exclude(ean='')
    eans = list(products.values_list('ean', flat=True))
    
    # Find duplicates
    counts = Counter(eans)
    duplicates = {ean: count for ean, count in counts.items() if count > 1}
    
    print(f"Total Products with EAN: {len(eans)}")
    print(f"Unique EANs: {len(counts)}")
    print(f"Duplicate EANs found: {len(duplicates)}")
    
    print("\n--- Detailed Duplicate Analysis ---")
    for ean, count in duplicates.items():
        dups = Product.objects.filter(ean=ean)
        total_stock = sum(p.stock_quantity for p in dups)
        
        print(f"\nEAN: {ean} (Count: {count}, Total Stock: {total_stock})")
        for p in dups:
            print(f"  - ID: {p.id} | SKU: {p.sku:<20} | Stock: {p.stock_quantity:<5} | Name: {p.name}")

if __name__ == "__main__":
    check_duplicates()
