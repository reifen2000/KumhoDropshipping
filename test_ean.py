import os
import django
import sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.services.kumho_ftp import KumhoFTP
from inventory.models import Product

print('Fetching FTP File...')
ftp = KumhoFTP()
df, filename, ts = ftp.fetch_stock_file()

print('FTP File Top 5 EANs vs SKUs:')
for _, row in df.head(5).iterrows():
    print(f"EAN: '{row['ean']}' | Stock: {row['stock']}")

db_eans = Product.objects.exclude(ean__isnull=True).values_list('ean', flat=True)[:5]
print('DB File Top 5 EANs:')
for ean in db_eans:
    print(f"DB EAN: '{ean}'")

ftp_eans = set(df['ean'].unique())
db_eans_set = set(Product.objects.exclude(ean__isnull=True).values_list('ean', flat=True))

matches = ftp_eans.intersection(db_eans_set)
print(f'Total Matches found: {len(matches)}')
if len(matches) == 0:
    print('FTP SAMPLE EAN:', list(ftp_eans)[0] if ftp_eans else 'NONE')
    print('DB SAMPLE EAN:', list(db_eans_set)[0] if db_eans_set else 'NONE')
else:
    print('SAMPLE MATCH:', list(matches)[0])
