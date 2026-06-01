import os
import django
import pandas as pd
import io
import dotenv

# Setup Django
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.models import Product
from inventory.services.kumho_ftp import KumhoFTP

def check_eans():
    eans_to_check = ['8808956364564', '8808956120962']
    
    print("\n=== 1. Checking Database ===")
    for ean in eans_to_check:
        exists = Product.objects.filter(ean=ean).exists()
        print(f"EAN {ean} in DB? {exists}")
        if exists:
            p = Product.objects.get(ean=ean)
            print(f"  -> Stock: {p.stock_quantity}, Name: {p.name}")

    print("\n=== 2. Checking FTP File (Deep Dive) ===")
    ftp = KumhoFTP()
    try:
        ftp.connect()
        # Download raw first to ensure we get all cols for attribute check
        filename = ftp._get_latest_stock_file()
        print(f"Downloading: {filename}")
        
        bio = io.BytesIO()
        ftp.ftp.retrbinary(f'RETR {filename}', bio.write)
        bio.seek(0)
        
        # Parse all columns for attribute matching explanation
        df = pd.read_csv(
            bio, 
            sep=';', 
            header=None, 
            usecols=range(0, 19), 
            dtype=str
        )
        
        # Clean Stock (Col 4)
        df['stock'] = pd.to_numeric(
            df[4].str.replace(',', '.'), 
            errors='coerce'
        ).fillna(0).astype(int)
        
        # Clean EAN (Col 5)
        df['ean'] = df[5].astype(str).str.strip()
        
        target_ean = '8808956120962'
        
        # Find Target
        target_rows = df[df['ean'] == target_ean]
        if target_rows.empty:
            print(f"Target EAN {target_ean} NOT FOUND in raw CSV.")
        else:
            target_row = target_rows.iloc[0]
            target_name = str(target_row[1]).strip()
            # Attributes: Pattern(8), Width(9), Ratio(10), Diameter(11), Load(12), Speed(13)
            # Adjust indices if needed based on previous file dumps, looks like 8-12 + 13?
            # Based on previous dump: 1587413;KH 315/80 R225...;...;...;49.000;EAN;KUMHO;ZZZ;MD01(8);315(9);80(10);225(11);156(12)
            target_attrs = {
                'pattern': str(target_row[8]).strip(),
                'width': str(target_row[9]).strip(),
                'ratio': str(target_row[10]).strip(),
                'diameter': str(target_row[11]).strip(),
                'load': str(target_row[12]).strip()
            }
            
            print(f"Target Found: Stock={target_row['stock']}")
            print(f"  Name: {target_name}")
            print(f"  Attrs: {target_attrs}")
            
            # Search by Name
            print("\n--- Searching by Same NAME ---")
            # Note: exact match might fail if spaces differ
            same_name = df[df[1].str.strip() == target_name]
            if len(same_name) > 1:
                print(f"Found {len(same_name)} rows with same Name:")
                print(same_name[[0, 1, 'stock', 'ean']])
                print(f"Total Stock (Name): {same_name['stock'].sum()}")
            else:
                print("No other rows with exact same Name.")

            # Search by Spec
            print("\n--- Searching by Same SPECS (Pattern, Size, Load) ---")
            same_specs = df[
                (df[8].str.strip() == target_attrs['pattern']) &
                (df[9].str.strip() == target_attrs['width']) &
                (df[10].str.strip() == target_attrs['ratio']) &
                (df[11].str.strip() == target_attrs['diameter']) &
                (df[12].str.strip() == target_attrs['load'])
            ]
            
            if len(same_specs) > 0:
                print(f"Found {len(same_specs)} rows with same Specs:")
                for idx, row in same_specs.iterrows():
                    print(f"  - SKU: {row[0]} | EAN: {row['ean']} | Stock: {row['stock']} | Name: {row[1]}")
                
                print(f"Total Stock (Specs): {same_specs['stock'].sum()}")
            else:
                print("No rows found with matching specs.")

            # Loose Search
            print("\n--- Loose Search (Name contains 215, 75, 16, KC53) ---")
            # Filter rows where name contains all tokens
            tokens = ['215', '75', '16', 'KC53']
            loose_matches = df[df[1].astype(str).apply(lambda x: all(t in x for t in tokens))]
            
            if len(loose_matches) > 0:
                 print(f"Found {len(loose_matches)} loose matches:")
                 for idx, row in loose_matches.iterrows():
                     print(f"  - SKU: {row[0]} | EAN: {row['ean']} | Stock: {row['stock']} | Name: {row[1]}")
                 print(f"Total Stock (Loose): {loose_matches['stock'].sum()}")
            else:
                 print("No loose matches found.")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_eans()
