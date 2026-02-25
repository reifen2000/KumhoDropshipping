import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import Product

def clean_database_eans():
    print("--- Cleaning EANs in Database ---")
    
    products = Product.objects.exclude(ean__isnull=True).exclude(ean='')
    count = 0
    updated = 0
    
    for p in products:
        count += 1
        original = p.ean
        cleaned = str(original).strip()
        
        if original != cleaned:
            print(f"Fixing ID {p.id}: '{original}' -> '{cleaned}'")
            p.ean = cleaned
            p.save()
            updated += 1
            
    print(f"\nScanned {count} products.")
    print(f"Fixed {updated} dirty EANs.")
    
    if updated > 0:
        print("Done! Refresh the Admin page now.")
    else:
        print("All EANs were already clean. The issue might be something else.")

if __name__ == "__main__":
    clean_database_eans()
