import os
import django
import dotenv
from inventory.services.kumho_ftp import KumhoFTP
import pandas as pd
import io

# Setup Django
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

def count_stock():
    print("--- Counting Total FTP Stock ---")
    ftp = KumhoFTP()
    try:
        ftp.connect()
        df = ftp.fetch_stock_file()
        
        total_qty = df['stock'].sum()
        total_rows = len(df)
        
        print(f"Total Lines/Products (Unique EANs): {total_rows}")
        print(f"Total Stock Quantity (Sum of all items): {total_qty}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    count_stock()
