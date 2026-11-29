@echo off
cd /d "%~dp0"
echo StockWise will open and take real screenshots by itself.
echo Do NOT touch the mouse or keyboard until it says DONE.
echo (It uses temporary demo data - your own stockwise.db is not touched.)
pause
py -3 tools\capture_screenshots.py || python tools\capture_screenshots.py
echo.
echo Screenshots are in the "screenshots" folder.
pause
