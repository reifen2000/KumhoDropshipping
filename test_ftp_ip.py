import ftplib

hosts = ['116.203.203.232']
user = 'admin_kumho'
passwords = [
    'kumho_tyre$$123'
]

for h in hosts:
    for p in passwords:
        print(f"Trying host: {h} password: {p}")
        try:
            ftp = ftplib.FTP(h, timeout=5)
            ftp.login(user, p)
            print(f"SUCCESS with host: {h} password: {p}")
            ftp.quit()
        except Exception as e:
            print(f"FAILED with host: {h} password: {p} - Error: {e}")
