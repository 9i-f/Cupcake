@echo off
rem Cupcake one-click release: sets the version, uploads everything to GitHub and starts the installer build.
rem GitHub then publishes Cupcake-setup.exe on the Releases page, and everyone's Cupcake offers the update.
cd /d "%~dp0"
title Release Cupcake

rem Find Git: on PATH, in its usual install folders, or the copy that comes with GitHub Desktop
rem (a freshly installed Git isn't on PATH for windows opened from Explorer until you sign in again).
where git >nul 2>nul && goto havegit
for %%g in ("%ProgramFiles%\Git\cmd" "%ProgramFiles(x86)%\Git\cmd" "%LocalAppData%\Programs\Git\cmd") do (
  if exist "%%~g\git.exe" ( set "PATH=%%~g;%PATH%" & goto havegit )
)
for /d %%d in ("%LocalAppData%\GitHubDesktop\app-*") do (
  if exist "%%~d\resources\app\git\cmd\git.exe" set "GHD=%%~d\resources\app\git\cmd"
)
if defined GHD ( set "PATH=%GHD%;%PATH%" & goto havegit )
echo Git was not found. Open PowerShell and run:   winget install Git.Git
echo Then sign out of Windows and back in (or restart), and double-click release.bat again.
pause & exit /b 1
:havegit

for /f %%v in ('powershell -NoProfile -Command "(Select-String -Path version.py -Pattern '\d+\.\d+\.\d+').Matches[0].Value"') do set CUR=%%v
echo.
echo   Current version: %CUR%
echo.
set NEW=
set /p NEW=  New version (for example 1.2.1), then Enter:  
if "%NEW%"=="" ( echo No version typed, nothing done. & pause & exit /b 1 )
echo %NEW%| findstr /r "^[0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*$" >nul
if errorlevel 1 ( echo "%NEW%" is not like 1.2.1 - nothing done. & pause & exit /b 1 )

git rev-parse "v%NEW%" >nul 2>nul
if not errorlevel 1 ( echo Version %NEW% was already released. Pick a higher number. & pause & exit /b 1 )

echo __version__ = "%NEW%"> version.py
echo.
echo Uploading to GitHub...
git add -A || goto fail
git commit -m "Cupcake %NEW%" >nul
git push || goto fail
git tag "v%NEW%" || goto fail
git push origin "v%NEW%" || goto fail

for /f "delims=" %%u in ('git remote get-url origin') do set URL=%%u
set URL=%URL:.git=%
echo.
echo Done! GitHub is now building Cupcake-setup.exe (about 5 minutes).
echo It appears here when ready:  %URL%/releases/tag/v%NEW%
start "" "%URL%/actions"
pause
exit /b 0

:fail
echo.
echo Something went wrong - see the message above. Nothing was released.
pause
exit /b 1
