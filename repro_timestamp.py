import os
import django
from unittest.mock import MagicMock
import datetime

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from inventory.services.kumho_ftp import KumhoFTP

def test_kumho_ftp_timestamp():
    print("Testing KumhoFTP Timestamp Logic...")
    ftp = KumhoFTP()
    
    # Mock the internal FTP object
    ftp.ftp = MagicMock()
    
    # Mock nlst response
    ftp.ftp.nlst.return_value = ['test_stock.csv', 'other.txt']
    
    # Mock MDTM response
    # Format: 213 YYYYMMDDHHMMSS
    # Let's say: 2023-10-25 12:30:45 -> 20231025123045
    ftp.ftp.sendcmd.return_value = '213 20231025123045'
    
    # Test _get_latest_stock_file
    filename, timestamp = ftp._get_latest_stock_file()
    
    print(f"Result: Filename={filename}, Timestamp={timestamp}")
    
    assert filename == 'test_stock.csv'
    assert isinstance(timestamp, datetime.datetime)
    assert timestamp.year == 2023
    assert timestamp.month == 10
    assert timestamp.day == 25
    assert timestamp.hour == 12
    assert timestamp.minute == 30
    assert timestamp.second == 45
    
    print("Timestamp parsing VERIFIED.")

if __name__ == "__main__":
    test_kumho_ftp_timestamp()
