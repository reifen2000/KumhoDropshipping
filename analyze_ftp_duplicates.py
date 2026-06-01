import os
import django
import pandas as pd
import io
import dotenv

# Setup Django
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.services.kumho_ftp import KumhoFTP

def analyze_identical_tires():
    print("--- Searching for Identical Tires in FTP CSV ---")
    
    ftp = KumhoFTP()
    try:
        ftp.connect()
        filename = ftp._get_latest_stock_file()
        print(f"Downloading: {filename}")
        
        bio = io.BytesIO()
        ftp.ftp.retrbinary(f'RETR {filename}', bio.write)
        bio.seek(0)
        
        # 1. Peek at data to find Name column
        print("\n--- Raw Data (First 3 lines) ---")
        preview_bio = io.BytesIO(bio.getvalue())
        for _ in range(3):
            line = preview_bio.readline().decode('utf-8', errors='ignore').strip()
            print(line)
            
        # 2. Parse (Assuming separated by ';')
        # We know:
        # Col 4 = Stock
        # Col 5 = EAN
        # We need to guess 'Name'. Usually it's Col 2 or 3.
        # Let's read first 10 columns to be safe
        bio.seek(0)
        df = pd.read_csv(
            bio, 
            sep=';', 
            header=None, 
            usecols=range(0, 19), # Read first 19 columns
            dtype=str
        )
        
        # Clean EAN
        df[5] = df[5].str.strip()
        
        # 3. Check for specific known EAN from DB
        known_ean = '8808956375041'
        print(f"\n--- Checking for Known DB Duplicate EAN: {known_ean} ---")
        param_rows = df[df[5] == known_ean]
        if not param_rows.empty:
            print(f"Found {len(param_rows)} rows for {known_ean}:")
            for idx, row in param_rows.iterrows():
                print(f"  Row {idx}: {row.to_list()}")
        else:
            print(f"EAN {known_ean} NOT found in this CSV.")

        # 4. Check for Identical Attributes (Pattern, Width, Ratio, Diameter, Load, Speed)
        # Assuming Cols: 8=Pattern, 9=Width, 10=Ratio, 11=Diameter, 12=Load Index
        print("\n--- Identifying Duplicates by Attributes (Pattern, Size, Load) ---")
        
        # Create a combined key
        # Using cols 8, 9, 10, 11, 12
        key_cols = [8, 9, 10, 11, 12] 
        # Clean them
        for c in key_cols:
            df[c] = df[c].fillna('').astype(str).str.strip()
            
        df['attrs'] = df[8] + " " + df[9] + "/" + df[10] + " R" + df[11] + " " + df[12]
        
        attr_counts = df['attrs'].value_counts()
        dup_attrs = attr_counts[attr_counts > 1]
        
        if dup_attrs.empty:
             print("No tires with identical attributes found.")
        else:
             print(f"Found {len(dup_attrs)} sets of tires with identical physical attributes.")
             print("(Showing top 10)")
             
             for attr, count in dup_attrs.head(10).items():
                 print(f"\nATTRS: {attr} (Count: {count})")
                 rows = df[df['attrs'] == attr]
                 for idx, row in rows.iterrows():
                     print(f"  - SKU: {row[0]} | EAN: {row[5]} | Name: {row[1]} | Stock: {row[4]}")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        try:
            ftp.ftp.quit()
        except:
            pass

if __name__ == "__main__":
    analyze_identical_tires()
