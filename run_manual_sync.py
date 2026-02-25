import os
import django

# Setup Django Environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
os.environ['KUMHO_FTP_PASSWORD'] = 'kumho_tyre$$123'  # Injecting provided password
django.setup()

from inventory.tasks import sync_kumho_stock

print("--- Starting Manual Stock Sync ---")
print("Applying Safety Stock Logic: (Raw - 7), and if Raw < 11 then Stock = 0")
try:
    result = sync_kumho_stock()
    print(f"Sync Result: {result}")
except Exception as e:
    print(f"Error during sync: {e}")
print("--- Sync Completed ---")
