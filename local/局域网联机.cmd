@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0"
where.exe py.exe >nul 2>nul
if errorlevel 1 (
  python.exe -B -u app.py --lan --open
) else (
  py.exe -3 -B -u app.py --lan --open
)
if errorlevel 1 (
  echo.
  echo Check Python 3.10+ x64 and read README.md.
  pause
)
popd
endlocal
