@echo off
echo Starting Real-Time Accident Detection System...
cd /d "%~dp0"

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat
pip install -r requirements.txt -q

echo.
echo Starting Flask backend on http://127.0.0.1:5050
echo Open http://127.0.0.1:5050 in your browser to use the app.
echo.
cd backend
python app.py
