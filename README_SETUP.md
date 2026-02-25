# Kumho Dropshipping Middleware - Setup Guide

## 1. Prerequisites
- Python 3.10+ installed.
- Redis installed and running (for background tasks).
- PostgreSQL installed (optional, defaults to SQLite for dev).

## 2. Installation
Open your terminal in this folder (`kumho_project`) and run:

```bash
pip install -r requirements.txt
```

## 3. Configuration
The project uses `kumho_core/settings.py`. It defaults to SQLite.
To use PostgreSQL, set these Environment Variables:
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`

## 4. Initialize Database
Run the migrations to create tables:

```bash
python manage.py makemigrations inventory
python manage.py migrate
```

## 5. Create Admin User
To access the manual upload feature:

```bash
python manage.py createsuperuser
# Follow prompts to set username/password
```

## 6. Run the Server (Easy Way)
Simply run the included batch script to start both Django and Celery:
```bash
start_dev.bat
```

## 7. Manual Startup
### Django Server
```bash
python manage.py runserver
```

### Async Workers (Windows)
```bash
celery -A kumho_core worker --pool=solo -l info
```

### Async Workers (Linux/Mac)
```bash
celery -A kumho_core worker -l info
```
