@echo off
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw cupcake.py & exit /b 0)
where pythonw >nul 2>nul && (start "" pythonw cupcake.py & exit /b 0)
echo Python is not installed. Install it from https://www.python.org/downloads/
pause
