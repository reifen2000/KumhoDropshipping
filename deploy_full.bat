@echo off
ssh -o StrictHostKeyChecking=no root@46.225.142.207 "cd /opt/kumho-middleware && git pull origin master && docker compose -f docker-compose.prod.yml up -d --build && docker compose -f docker-compose.prod.yml exec -T web python manage.py migrate"
echo Done.
