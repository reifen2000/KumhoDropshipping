import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import SyncLog
deleted, _ = SyncLog.objects.all().delete()
print(f"Deleted {deleted} sync logs.")
