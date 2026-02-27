import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.tasks import sync_kumho_stock
print("Starting Sync...")
result = sync_kumho_stock(force=True)
print(f"Sync Result: {result}")
