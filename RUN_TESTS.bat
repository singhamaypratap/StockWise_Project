@echo off
cd /d "%~dp0"
echo ===== 1. Logic tests =====
py -3 -m unittest -v 2>&1 || python -m unittest -v
echo.
echo ===== 2. Screen tests (a window will flash open) =====
py -3 tests\ui_smoke_test.py || python tests\ui_smoke_test.py
echo.
echo Take a screenshot of this window for your Testing section.
pause
