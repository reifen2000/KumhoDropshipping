import os
import django
import dotenv
from inventory.services.kumho_ftp import KumhoFTP
import io

# Setup Django
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

def debug_raw():
    print("--- RAW DUMP PROTOCOL ---")
    ftp = KumhoFTP()
    try:
        ftp.connect()
        
        # 1. List Directory Details (to detect folders vs files)
        print("\n[1] Directory Listing:")
        ftp.ftp.dir()
        
        target_eans = ['8808956120962', '8808956364564']
        files_to_check = ['MatEYKF_stock.csv', 'BSTNK.txt']
        
        for fname in files_to_check:
            print(f"\n[2] Inspecting {fname} ...")
            try:
                bio = io.BytesIO()
                ftp.ftp.retrbinary(f'RETR {fname}', bio.write)
                bio.seek(0)
                # Try UTF-8 then Latin-1
                try:
                    content = bio.getvalue().decode('utf-8')
                except:
                    content = bio.getvalue().decode('latin-1', errors='ignore')
                
                lines = content.splitlines()
                print(f"    Total Lines: {len(lines)}")
                print("    Head (First 3):")
                for l in lines[:3]:
                    print(f"      {l}")
                    
                print(f"    Searching for targets in {fname}:")
                found_any = False
                for ean in target_eans:
                    matches = [l for l in lines if ean in l]
                    if matches:
                        found_any = True
                        for m in matches:
                            print(f"      [MATCH {ean}] -> {m}")
                    else:
                        print(f"      [NO MATCH {ean}]")
                        
            except Exception as e:
                print(f"    Failed to read {fname}: {e}")

    except Exception as e:
        print(f"Genral Error: {e}")

if __name__ == "__main__":
    debug_raw()
