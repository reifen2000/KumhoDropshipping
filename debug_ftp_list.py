import os
import django
import dotenv
from inventory.services.kumho_ftp import KumhoFTP

# Setup Django
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

def list_ftp_files():
    print("--- Listing ALL FTP Files ---")
    ftp = KumhoFTP()
    try:
        ftp.connect()
        files = ftp.ftp.nlst()
        print(f"Found {len(files)} files:")
        for f in files:
            print(f" - {f}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    list_ftp_files()
