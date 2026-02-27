import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.services.kumho_ftp import KumhoFTP
from inventory.models import Product

print("DB Products:", Product.objects.count())

try:
    ftp = KumhoFTP()
    df, filename, timestamp = ftp.fetch_stock_file()
    print("FTP File Rows:", len(df))
    # Count how many EANs match
    db_eans = set(Product.objects.values_list('ean', flat=True))
    ftp_eans = set(df['ean'].astype(str).str.strip().tolist())
    matches = db_eans.intersection(ftp_eans)
    print("Matching EANs:", len(matches))
except Exception as e:
    print("FTP Error:", e)
