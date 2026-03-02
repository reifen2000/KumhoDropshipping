@echo off
ssh root@94.130.223.49 "cd /var/www/kumho-middleware && git pull origin master && docker compose -f docker-compose.prod.yml build && docker compose -f docker-compose.prod.yml up -d"
echo Done.
