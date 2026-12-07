@echo off
rem Builds dist\Cupcake\Cupcake.exe and then dist\Cupcake-setup.exe
rem Needs: Python 3.9+ (python.org) and Inno Setup 6 (https://jrsoftware.org/isdl.php or: winget install JRSoftware.InnoSetup)
cd /d "%~dp0"

set PY=
where py >nul 2>nul && set PY=py
if not defined PY (python -c "1" >nul 2>nul && set PY=python)
if not defined PY (
  echo Python is not installed. Get it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^).
  pause & exit /b 1
)

for /f "delims=" %%v in ('%PY% -c "from cupcake.version import __version__; print(__version__)"') do set VERSION=%%v
echo Building Cupcake %VERSION%

%PY% -m pip install --upgrade pyinstaller || goto fail
%PY% -m cupcake.ui.tray cupcake.ico || goto fail
%PY% -m PyInstaller --noconfirm --clean --noconsole --name Cupcake --icon cupcake.ico main.py || goto fail

set ISCC=
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set ISCC="%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set ISCC="%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC (
  echo.
  echo Cupcake.exe is ready in dist\Cupcake, but Inno Setup 6 is not installed, so no installer was made.
  echo Install it with:  winget install JRSoftware.InnoSetup   then run this file again.
  pause & exit /b 1
)
%ISCC% /DAppVersion=%VERSION% installer\cupcake.iss || goto fail
echo.
echo Done: dist\Cupcake-setup.exe  (version %VERSION%)
pause
exit /b 0

:fail
echo.
echo Build failed - see the error above.
pause
exit /b 1
