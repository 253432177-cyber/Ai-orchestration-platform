@echo off
echo Setting up backend...
cd /d "%~dp0"

if not exist venv (
    python -m venv venv
    echo Virtual environment created.
)

call venv\Scripts\activate

python -m pip install -r backend\requirements.txt

set PYTHONPATH=.
echo Starting backend on http://localhost:8000
uvicorn backend.main:app --reload --port 8000
