@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"

py -3 --version >nul 2>nul
if not errorlevel 1 (
    py -3 bot.py %*
    goto end
)

for /d %%P in ("%LocalAppData%\Programs\Python\Python3*" "%UserProfile%\AppData\Local\Programs\Python\Python3*") do (
    if exist "%%~fP\python.exe" (
        "%%~fP\python.exe" bot.py %*
        goto end
    )
)

python --version >nul 2>nul
if not errorlevel 1 (
    python bot.py %*
    goto end
)

echo Python 3 was not found. Install Python from https://www.python.org/downloads/
pause
exit /b 1

:end
set "run_status=%ERRORLEVEL%"
pause
exit /b %run_status%
