# Get StockWise running on Windows (beginner steps)

1. Click **Launch Python** in the "Python Install Manager" window. If it offers to install a Python runtime, accept the latest Python 3.
2. Unzip this project (right-click -> Extract All). Open the folder.
3. Double-click **CHECK_PYTHON.bat**.
   - It prints a Python version.
   - A small Tk window appears -> Tkinter works. Close it.
4. Double-click **Run_StockWise_Windows.bat**. The StockWise window opens.
5. On the Dashboard click **Load demo data** to see sample products and sales.

## If something fails
- "Python was not found" / opens Microsoft Store: Settings -> Apps -> Advanced app settings -> **App execution aliases** -> turn OFF `python.exe` and `python3.exe`. Run CHECK_PYTHON.bat again.
- Command Prompt check: `py -3 --version`, then `py -3 -m tkinter`.
- Any red error text: take a screenshot of the whole window and send it to us. A file `stockwise_error.log` is also created next to main.py.

## Optional EXE
Double-click BUILD_WINDOWS_EXE.bat (internet needed once). Result: `dist\StockWise.exe`.
