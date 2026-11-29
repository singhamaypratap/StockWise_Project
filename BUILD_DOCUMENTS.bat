@echo off
cd /d "%~dp0"
echo Installing the two small helper libraries (needs internet once)...
py -3 -m pip install python-docx python-pptx pillow
echo.
echo Building report and slides from team_info.json and the screenshots folder...
py -3 tools\build_documents.py
py -3 tools\build_pptx.py
echo.
echo Done: StockWise_Project_File.docx and StockWise_Presentation.pptx
echo Open the DOCX in Word -> check yellow places -> File - Save As - PDF (name: TeamName_ProjectFile.pdf)
pause
