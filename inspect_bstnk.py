import os
import django
import dotenv
from inventory.services.kumho_ftp import KumhoFTP
import io

# Setup Django
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

def inspect_bstnk():
    print("--- Inspecting BSTNK.txt ---")
    ftp = KumhoFTP()
    try:
        ftp.connect()
        bio = io.BytesIO()
        ftp.ftp.retrbinary('RETR BSTNK.txt', bio.write)
        bio.seek(0)
        content = bio.read().decode('utf-8', errors='ignore') # or latin-1
        
        lines = content.splitlines()
        print(f"Read {len(lines)} lines.")
        print("First 5 lines:")
        for i in range(min(5, len(lines))):
            print(lines[i])
            
        print("\nSearching for 8808956120962 in BSTNK.txt...")
        matches = [line for line in lines if '8808956120962' in line]
        for m in matches:
            print(f"MATCH: {m}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    inspect_bstnk()
