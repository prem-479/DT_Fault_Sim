@echo off
setlocal
cd /d "%~dp0\.."
where py >nul 2>nul
if %ERRORLEVEL%==0 (
  py -3 scripts\project.py %*
) else (
  python scripts\project.py %*
)
exit /b %ERRORLEVEL%
