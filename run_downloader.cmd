@echo off
if exist venv\Scripts\activate.bat (
  echo Activating virtual environment...
  call venv\Scripts\activate.bat
) else (
  echo Virtual environment not found. Run install_win.cmd first.
  pause
  exit /b 1
)

echo Starting CivitAIGenerationsDownloader...
python app.py
pause
