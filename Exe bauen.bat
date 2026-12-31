@echo off
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PY=%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe"
if not exist "%PY%" set "PY=python"
echo Benoetigte Werkzeuge werden geprueft ...
"%PY%" -m pip install --quiet PySide6 "pyinstaller>=6.15"
if errorlevel 1 goto fehler
"%PY%" bauen.py
if errorlevel 1 goto fehler
pause
goto :eof
:fehler
echo.
echo Etwas ging schief. Mach ein Foto von diesem Fenster.
pause
