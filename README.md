# StockWise - Inventory & Sales Management System

Python 3 + Tkinter + SQLite desktop app for small retail shops.
Course 2026CSAE100, Group G26, Bennett University (Dr. Shakti Sharma).

## Features
Dashboard (KPIs, 7-day chart, restock list) - Products (add/edit/delete/search) - Stock control (in/out/adjust, history, low-stock alerts) -
Billing (cart, discount, payment, invoice, automatic stock deduction) - Invoice history + CSV export - Reports (category sales, top products) - full input validation.
Shortcuts: Ctrl+1..6 switch screens, Ctrl+F searches products.
## Run
`py -3 main.py`  (or double-click Run_StockWise_Windows.bat). The database `stockwise.db` is created on first launch. See WINDOWS_SETUP.md.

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
