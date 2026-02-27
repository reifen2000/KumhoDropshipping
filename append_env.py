with open('/opt/kumho-middleware/.env', 'a') as f:
    f.write('\nDB_NAME=kumho_db\nDB_USER=postgres\nDB_PASSWORD=postgres\nDB_HOST=db\nDB_PORT=5432\n')
