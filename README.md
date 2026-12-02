# StockWise - Inventory & Sales Management System

Python 3 + Tkinter + SQLite desktop app for small retail shops.
Course 2026CSAE100, Bennett University (Dr. Shakti Sharma).

## Features
Dashboard (KPIs, 7-day chart, restock list) - Products (add/edit/delete/search) - Stock control (in/out/adjust, history, low-stock alerts) -
Billing (cart, discount, payment, invoice, automatic stock deduction) - Invoice history + CSV export - Reports (category sales, top products) - full input validation.
Shortcuts: Ctrl+1..6 switch screens, Ctrl+F searches products.
## Run
How to run
Install Python 3 on Windows (tick "Add Python to PATH" in the installer).
Download or clone this repository and open the folder.
Double-click Run_StockWise_Windows.bat (or open a terminal in the folder and run py -3 main.py).
The database stockwise.db is created on the first launch. On the Dashboard, click Load demo data to try the app with sample products.

## Structure
```
main.py                  start the program
stockwise/
  config.py              settings, currency
  validation.py          M3  turn typed text into safe values / friendly errors
  models.py              M4  Product, CartLine, Cart
  database.py            M2  SQLite, schema, commit/rollback
  inventory.py           M2/M4 products + stock movements
  sales.py               M5  checkout, invoices
  reports.py exports.py  M5  analytics, CSV, text invoice
  seed.py                demo data (sample only)
  app.py ui/             M1 window, sidebar; one file per screen
tests/                   unit tests + screen test
tools/                   screenshots, report/slides builders, evidence scripts
docs/                    diagrams, test evidence
```
## Tests
`py -3 -m unittest -v`  and  `py -3 tests/ui_smoke_test.py`  (or RUN_TESTS.bat)

Team (Group G26, Course 2026CSAE100)
Name	Roll number
Amay Pratap Singh (team leader)	S26CSEU2527
Aditya Raghav	S26CSEU2507
Shubham Saini	S26CSEU3639
Mukul Tewatia	S26CSEU3638
Abhishek Chaudhary	S26CSEU2324

Faculty: Dr. Shakti Sharma, Bennett University.
