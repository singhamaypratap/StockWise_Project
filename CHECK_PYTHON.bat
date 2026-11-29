@echo off
cd /d "%~dp0"
echo ============================================
echo   StockWise - Python check
echo ============================================
echo.
echo [1] Looking for Python...
py -3 --version
if errorlevel 1 (
  python --version
  if errorlevel 1 (
    echo.
    echo PYTHON IS NOT READY. Install it from https://www.python.org/downloads/windows/
    echo and tick "Add python.exe to PATH". Then run this file again.
    echo If Windows says "app execution aliases": Settings - Apps - Advanced app settings -
    echo App execution aliases - turn OFF python.exe and python3.exe.
    pause
    exit /b 1
  )
)
echo.
echo [2] Testing Tkinter - a small window should appear. Close it to continue.
py -3 -m tkinter || python -m tkinter
echo.
echo If you saw the small window, everything is ready.
echo Now double-click Run_StockWise_Windows.bat
pause
