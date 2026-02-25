@echo off
echo Starting Kumho Dropshipping Middleware...
echo.

:: Start Django Server in a new window
echo Starting Django Server...
start "Django Server" cmd /k "python manage.py runserver 8000 --noreload"

:: Start Celery Worker in a new window (using solo pool for Windows compatibility)
echo Starting Celery Worker...
start "Celery Worker" cmd /k "python -m celery -A kumho_core worker --pool=solo -l info"

echo.
echo Servers are starting in separate windows.
echo Ensure you have Redis running!
pause
