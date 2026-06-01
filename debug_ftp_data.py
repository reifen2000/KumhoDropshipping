import os
import django
import pandas as pd
import io

# Setup Django
import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.services.kumho_ftp import KumhoFTP
from inventory.models import Product

def debug_sync():
    print("--- DEBUGGING FTP SYNC ---")
    
    # 1. Inspect Local DB EANs
    print("\n1. LOCAL DATABASE (Sample EANs)")
    db_products = Product.objects.exclude(ean__isnull=True).exclude(ean='')
    print(f"Total Products with EAN: {db_products.count()}")
    if db_products.exists():
        print("Sample EANs in DB:", list(db_products.values_list('ean', flat=True)[:5]))
        # Check for whitespace
        sample = db_products.first()
        print(f"First DB EAN repr: {repr(sample.ean)}")
    else:
        print("!! NO PRODUCTS WITH EAN IN DB !! (This explains why sync updates nothing)")
        return

    # 2. Inspect FTP File
    print("\n2. FTP FILE ANALYSIS")
    ftp = KumhoFTP()
    try:
        ftp.connect()
        filename = ftp._get_latest_stock_file()
        print(f"Detected File: {filename}")
        
        bio = io.BytesIO()
        # ftp.connect() # Already connected
        ftp.ftp.retrbinary(f'RETR {filename}', bio.write)
        bio.seek(0)
        
        # Read raw first few lines
        print("\n--- Raw File Content (First 3 lines) ---")
        for _ in range(3):
            print(bio.readline().decode('utf-8', errors='ignore').strip())
        bio.seek(0)
        
        # Parse Data
        # User said: Column 5 (Index 4) -> Stock, Column 6 (Index 5) -> EAN. No Header.
        # Separator assumed: ';'
        try:
            df = pd.read_csv(
                bio, 
                sep=';', 
                header=None,
                usecols=[4, 5],
                names=['stock', 'ean'],
                dtype={'stock': str, 'ean': str} # Read as string first to inspect
            )
            print(f"\nParsed {len(df)} rows.")
            print("--- DataFrame Head ---")
            print(df.head())
            
            # Check EAN format in CSV
            print(f"First CSV EAN repr: {repr(df.iloc[0]['ean'])}")
            
            # 3. Match Analysis
            print("\n3. MATCHING ANALYSIS")
            csv_eans = set(df['ean'].dropna().str.strip())
            db_eans = set(db_products.values_list('ean', flat=True))
            
            matches = csv_eans.intersection(db_eans)
            missing_in_db = csv_eans - db_eans
            
            print(f"Total Unique EANs in FTP: {len(csv_eans)}")
            print(f"Total Unique EANs in DB: {len(db_eans)}")
            print(f"Common EANs (Updated): {len(matches)}")
            print(f"Missing in DB (Skipped): {len(missing_in_db)}")
            
            if missing_in_db:
                print(f"\n--- Missing EANs in DB ({len(missing_in_db)}) ---")
                # Sort for better readability
                missing_list = sorted(list(missing_in_db))
                for ean in missing_list:
                    stock_val = df[df['ean'] == ean]['stock'].values[0]
                    print(f"EAN: {ean}, Stock: {stock_val}")
                    
                print("\nReason: These products exist in the Kumho FTP stock file but are NOT in your local database.")
                print("Solution: These products need to be imported via the Master Data (PRICAT) pipeline first.")

        except Exception as e:
            print(f"Pandas Parse Error: {e}")

    except Exception as e:
        print(f"FTP Error: {e}")

if __name__ == "__main__":
    debug_sync()
