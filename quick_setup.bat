@echo off
setlocal
echo ==========================================
echo   Kumho Middleware - Quick Setup
echo ==========================================

REM Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in your PATH.
    echo Please install Python 3.10+ from python.org and try again.
    pause
    exit /b 1
)

echo.
echo [1/4] Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b %errorlevel%
)

echo.
echo [2/4] Setting up database...
python manage.py makemigrations inventory
python manage.py migrate

echo.
echo [3/4] Creating Admin User...
echo.
echo *** PLEASE CREATE A SUPERUSER ACCOUNT ***
echo (Enter a username, email is optional, and a password)
python manage.py createsuperuser

echo.
echo [4/4] Starting Server...
echo.
echo The server will start now.
echo Open your browser to: http://127.0.0.1:8000/admin/
echo.
echo Press Ctrl+C to stop the server.
echo.
start http://127.0.0.1:8000/admin/
python manage.py runserver

endlocal
