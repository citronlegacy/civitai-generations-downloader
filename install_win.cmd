@echo off
echo Creating virtual environment (venv)...
python -m venv venv

echo Activating virtual environment and installing dependencies...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

echo.
echo Installation complete. To run the downloader, run: run_downloader.cmd
pause
