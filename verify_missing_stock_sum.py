import os
import sys
import django
import dotenv
from inventory.services.kumho_ftp import KumhoFTP
import pandas as pd

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Load Env
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')

# Setup Django
django.setup()

from inventory.models import Product
from django.db.models import Sum

def verify_discrepancy():
    print("--- Verifying Stock Discrepancy ---")
    
    # 1. Get DB Stats
    db_active = Product.objects.filter(stock_quantity__gt=0)
    db_count = db_active.count()
    db_stock = db_active.aggregate(Sum('stock_quantity'))['stock_quantity__sum'] or 0
    print(f"DB Active Count: {db_count}")
    print(f"DB Total Stock: {db_stock}")
    
    # 2. Get FTP Stats
    ftp = KumhoFTP()
    try:
        ftp.connect()
        df = ftp.fetch_stock_file()
        ftp_count = len(df)
        ftp_stock = df['stock'].sum()
        print(f"FTP Total Count: {ftp_count}")
        print(f"FTP Total Stock: {ftp_stock}")
        
        # 3. Analyze Missing
        ftp_eans = set(df['ean'].astype(str).str.strip())
        db_eans = set(Product.objects.values_list('ean', flat=True))
        
        missing_eans = ftp_eans - db_eans
        print(f"Missing EANs Count: {len(missing_eans)}")
        
        missing_rows = df[df['ean'].isin(missing_eans)]
        missing_stock_sum = missing_rows['stock'].sum()
        print(f"Stock held by Missing EANs: {missing_stock_sum}")
        
        # 4. Reconciliation
        reconciled_stock = db_stock + missing_stock_sum
        print(f"Reconciled Stock (DB + Missing): {reconciled_stock}")
        print(f"Difference (Reconciled - FTP): {reconciled_stock - ftp_stock}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    verify_discrepancy()
