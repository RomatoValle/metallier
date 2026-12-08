@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Construction de Metallier.exe ===
where python >nul 2>nul
if errorlevel 1 (
  echo Python n'est pas installe. Installez-le depuis https://www.python.org/downloads/
  echo en cochant "Add python.exe to PATH", puis relancez ce fichier.
  pause
  exit /b 1
)
python -m pip install --upgrade pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name Metallier app.py
if errorlevel 1 (
  echo La construction a echoue.
  pause
  exit /b 1
)
copy /y dist\Metallier.exe Metallier.exe >nul
echo.
echo Termine : Metallier.exe est dans ce dossier.
pause
