import os
import django
from collections import Counter

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import Product

def debug_duplicates():
    print("--- Searching for Shared EANs ---")
    
    # Get all EANs
    products = Product.objects.exclude(ean__isnull=True).exclude(ean='')
    eans = list(products.values_list('ean', flat=True))
    
    # Find duplicates
    counts = Counter(eans)
    duplicates = {ean: count for ean, count in counts.items() if count > 1}
    
    print(f"Total Products with EAN: {len(eans)}")
    print(f"Unique EANs: {len(counts)}")
    print(f"EANs shared by multiple products: {len(duplicates)}")
    
    if not duplicates:
        print("\nNO SHARED EANS FOUND automatically.")
        print("This means every EAN belongs to exactly one product ID.")
        print("The user might be seeing 'similar' EANs or empty EANs.")
    else:
        print("\n--- List of Shared EANs ---")
        for ean, count in duplicates.items():
            dups = Product.objects.filter(ean=ean)
            total_stock = sum(p.stock_quantity for p in dups)
            print(f"\nEAN: '{ean}' (Count: {count}, Total Stock: {total_stock})")
            for p in dups:
                print(f"  - ID: {p.id} | SKU: '{p.sku}' | Stock: {p.stock_quantity} | Name: {p.name[:50]}...")

if __name__ == "__main__":
    debug_duplicates()
