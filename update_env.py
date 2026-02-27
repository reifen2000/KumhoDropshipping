import os

with open('.env', 'r') as f:
    lines = f.readlines()

with open('.env', 'w') as f:
    for line in lines:
        if line.startswith('KUMHO_FTP_HOST'):
            f.write('KUMHO_FTP_HOST=116.203.203.232\n')
        elif line.startswith('KUMHO_FTP_PASSWORD'):
            f.write('KUMHO_FTP_PASSWORD=kumho_tyre$$$$123\n')
        else:
            f.write(line)
