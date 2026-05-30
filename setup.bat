@echo off
echo Checking Python...
python --version
if errorlevel 1 (
    echo ERROR: Python not found. Download from https://python.org/downloads
    echo Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)

echo Checking Node...
node --version
if errorlevel 1 (
    echo ERROR: Node not found. Download from https://nodejs.org
    pause
    exit /b 1
)

echo Copying .env...
if not exist .env copy .env.example .env

echo.
echo Setup complete.
echo 1. Edit .env and add your GROQ_API_KEY
echo 2. Double-click run_backend.bat  (keep this window open)
echo 3. Double-click run_frontend.bat in a new window
echo 4. Open http://localhost:5173
pause
