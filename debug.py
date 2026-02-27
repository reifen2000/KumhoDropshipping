import io  
from inventory.services.kumho_ftp import KumhoFTP  
import pandas as pd  
ftp = KumhoFTP()  
ftp.connect()  
filename, ts = ftp._get_latest_stock_file()  
bio = io.BytesIO()  
ftp.ftp.retrbinary(f'RETR {filename}', bio.write)  
bio.seek(0)  
df = pd.read_csv(bio, sep=';', header=None, dtype=str, encoding='ISO-8859-1')  
print(df.head(2).values.tolist()) 
