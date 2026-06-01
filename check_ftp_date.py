import os
import django
import dotenv
from inventory.services.kumho_ftp import KumhoFTP

# Setup Django
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

def check_file_date():
    print("--- Checking File Date ---")
    ftp = KumhoFTP()
    try:
        ftp.connect()
        filename = ftp._get_latest_stock_file()
        print(f"File: {filename}")
        
        # Get modification time
        # MDTM might not be supported by all servers, but listing usually shows it
        # Try MDTM
        try:
             mdtm = ftp.ftp.sendcmd(f"MDTM {filename}")
             print(f"MDTM: {mdtm}")
        except:
             print("MDTM not supported.")
             
        # List with details
        ftp.ftp.dir(filename)
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_file_date()
