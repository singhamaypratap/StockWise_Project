@echo off
cd /d "%~dp0"
echo Building StockWise.exe (needs internet once, to install PyInstaller)...
py -3 -m pip install pyinstaller
py -3 -m PyInstaller --noconfirm --onefile --windowed --name StockWise main.py
echo.
echo If successful the program is: dist\StockWise.exe  (its database is created next to it)
pause
