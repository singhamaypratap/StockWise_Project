@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 main.py
    if not errorlevel 1 goto end
)
where python >nul 2>nul
if %errorlevel%==0 (
    python main.py
    if not errorlevel 1 goto end
)
echo.
echo StockWise could not start. Run CHECK_PYTHON.bat and read the message.
echo If an error text is shown above, send a screenshot of it to your helper.
pause
:end
endlocal
