@echo off
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe"
if not exist "%PY%" set "PY=python"
set "PYW=%LOCALAPPDATA%\Python\pythoncore-3.14-64\pythonw.exe"
if not exist "%PYW%" set "PYW=pythonw"
"%PY%" -c "import PySide6" 2>nul
if not errorlevel 1 goto start
echo PySide6 wird einmalig installiert, das dauert etwas ...
"%PY%" -m pip install PySide6
if errorlevel 1 goto fehler
:start
start "" "%PYW%" kurier_horizon.py --demo
if errorlevel 1 goto fehler
goto :eof
:fehler
echo.
echo Etwas ging schief. Mach ein Foto von diesem Fenster.
pause
