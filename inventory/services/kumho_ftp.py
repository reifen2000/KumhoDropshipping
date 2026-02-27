import ftplib
import pandas as pd
import io
import os
from django.conf import settings

class KumhoFTP:
    def __init__(self):
        self.host = os.environ.get('KUMHO_FTP_HOST', 'b2b.reifen2000.com')
        self.user = os.environ.get('KUMHO_FTP_USER', 'admin_kumho')
        self.password = os.environ.get('KUMHO_FTP_PASSWORD')
        self.ftp = None

    def connect(self):
        """Connects to the FTP server in standard (insecure) mode."""
        try:
            self.ftp = ftplib.FTP(self.host)
            self.ftp.login(self.user, self.password)
            return True
        except Exception as e:
            print(f"FTP Connection Failed: {e}")
            raise e

    def _get_latest_stock_file(self):
        """Finds the latest CSV file containing 'stock' in the filename.
           Returns (filename, timestamp_datetime)"""
        import datetime
        try:
            files = self.ftp.nlst()
        except Exception as e:
            print(f"FTP List Failed: {e}")
            raise e

        # Filter: .csv (case-insensitive) AND 'stock' in name (case-insensitive)
        candidates = [f for f in files if f.lower().endswith('.csv') and 'stock' in f.lower()]

        if not candidates:
            raise FileNotFoundError("No file matching '*stock*.csv' found on FTP server.")

        latest_file = None
        latest_time_str = None
        latest_dt = None

        for f in candidates:
            try:
                # Try MDTM command to get modification time
                # proper format is YYYYMMDDHHMMSS
                # Response example: "213 20230515120000"
                mdtm = self.ftp.sendcmd(f"MDTM {f}")
                
                if mdtm.startswith('213 '):
                    time_str = mdtm[4:].strip()
                    # Parse to datetime
                    # format: YYYYMMDDHHMMSS
                    try:
                        import datetime
                        from django.utils import timezone
                        dt_naive = datetime.datetime.strptime(time_str, "%Y%m%d%H%M%S")
                        dt = timezone.make_aware(dt_naive)
                    except ValueError:
                         # Fallback if format is weird
                         import datetime
                         from django.utils import timezone
                         dt = timezone.now()

                    if latest_time_str is None or time_str > latest_time_str:
                        latest_time_str = time_str
                        latest_file = f
                        latest_dt = dt
            except Exception:
                pass
        
        # Fallback if MDTM failed
        if not latest_file:
             candidates.sort()
             latest_file = candidates[-1]
             latest_dt = datetime.datetime.now() # Fallback to now if we can't get it
             
        return latest_file, latest_dt

    def fetch_stock_file(self, filename=None):
        """Downloads the stock file and returns a (DataFrame, filename, timestamp)."""
        import datetime
        timestamp = None
        
        if not self.ftp:
            self.connect()

        try:
            # Dynamic detection if filename not provided
            if not filename:
                filename, timestamp = self._get_latest_stock_file()
                print(f"Detected latest stock file: {filename} ({timestamp})")
            else:
                 # Try to get timestamp for provided file
                 try:
                    mdtm = self.ftp.sendcmd(f"MDTM {filename}")
                    if mdtm.startswith('213 '):
                         time_str = mdtm[4:].strip()
                         timestamp = datetime.datetime.strptime(time_str, "%Y%m%d%H%M%S")
                 except:
                    timestamp = datetime.datetime.now() # Fallback

            bio = io.BytesIO()
            self.ftp.retrbinary(f'RETR {filename}', bio.write)
            bio.seek(0)

            bio = io.BytesIO()
            self.ftp.retrbinary(f'RETR {filename}', bio.write)
            bio.seek(0)
            
            # User Specs:
            # No Headers.
            # Column 5 (Index 4) -> Stock
            # Column 6 (Index 5) -> EAN (PK)
            # Ignore others.
            
            # User Specs:
            # No Headers.
            # Column 5 (Index 4) -> Stock
            # Column 6 (Index 5) -> EAN (PK)
            # Ignore others.
            
            # Parse as strings first to handle "49.000 " formats
            df = pd.read_csv(
                bio, 
                sep=';',
                header=None,
                usecols=[4, 5],
                names=['stock_raw', 'ean'],
                dtype={'stock_raw': str, 'ean': str}
            )
            
            # Clean EAN: Strip whitespace and remove '.0' float trailing from corrupt CSV engines
            df['ean'] = df['ean'].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
            
            # Clean Stock: "49.000 " -> 49
            # 1. Replace ',' with '.' (just in case)
            # 2. Convert to float (handles "49.000")
            # 3. Fillna(0)
            # 4. Convert to int
            # Clean Stock & Apply Safety Logic
            # 1. Convert to numeric (Raw Stock)
            raw_stock = pd.to_numeric(
                df['stock_raw'].str.replace(',', '.'), 
                errors='coerce'
            ).fillna(0).astype(int)

            # 2. Apply Threshold (If Raw < 11, Stock = 0)
            # We do this FIRST or simply ensure the buffer logic handles it roughly, 
            # but explicit requirement: "If raw_qty < 11 -> Result is 0"
            
            # 3. Apply Buffer (Subtract 7)
            buffer_stock = raw_stock - 7
            
            # 4. Floor at 0
            # If buffer < 0, result is 0
            # Also if Raw < 11, result is 0 (which is covered by 11-7=4 > 0, so valid, 
            # but maybe they want stricty < 11 is 0. 
            # Example: Raw 10 -> Buffer 3. 
            # Instruction: "take only the stock which is not less than 11 from ftp" -> implies Raw < 11 is 0.
            # So if Raw=10, Buffer=3, but Final=0.
            
            # Let's combine:
            # Mask for Raw < 11
            mask_low_stock = raw_stock < 11
            
            # Apply buffer
            safe_stock = buffer_stock
            
            # Apply floor (0)
            safe_stock = safe_stock.clip(lower=0)
            
            # Apply Threshold (Force 0 if original raw was < 11)
            safe_stock[mask_low_stock] = 0

            # 5. Sets of 4 (Sell only in sets of 4) - CANCELLED by User
            # User request: "you dont need to round it to 4x"
            # final_stock = (safe_stock // 4) * 4
            final_stock = safe_stock
            
            df['stock'] = final_stock.astype(int)
            
            return df[['stock', 'ean']], filename, timestamp
            
        except Exception as e:
            print(f"FTP Download/Parse Failed: {e}")
            raise e
        finally:
            try:
                self.ftp.quit()
            except:
                pass
