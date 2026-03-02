@echo off
ssh -o StrictHostKeyChecking=no root@46.225.142.207 "cd /opt/kumho-middleware && git pull origin master && docker compose -f docker-compose.prod.yml build && docker compose -f docker-compose.prod.yml up -d"
echo Done.
