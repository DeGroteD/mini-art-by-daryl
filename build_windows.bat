@echo off
setlocal
cd /d "%~dp0"
echo Installing build dependencies...
py -3 -m pip install --upgrade pip
py -3 -m pip install -r requirements.txt
echo Building Windows application...
py -3 -m PyInstaller --noconfirm --clean --windowed --onefile --name "Mini-Art by Daryl" mini_art.py
if exist "dist\Mini-Art by Daryl.exe" (
  echo SUCCESS: dist\Mini-Art by Daryl.exe
) else (
  echo BUILD FAILED. Read the error messages above.
)
pause
