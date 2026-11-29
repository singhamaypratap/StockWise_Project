# Live demo script (about 8 minutes). Laptop plugged in; app already open; demo data loaded.

| Min | Who | Show | Say |
|---|---|---|---|
| 0:00 | M1 | Dashboard | "StockWise is for small shops. KPI cards show products, revenue, low-stock items. The list on the right is what to restock." Click each sidebar item. |
| 1:30 | M2 | Products | Add product "Demo Soap / Household / 45 / 20 / 5". Edit its price. Try deleting a product that has sales -> refused (safe delete). Show total inventory value. Mention SQLite file stockwise.db. |
| 3:00 | M3 | Search + errors | Type "dairy" (search by category). Low-stock-only tick. Then Add product with price -50 and with "abc" -> red messages. |
| 4:15 | M4 | Stock Control | Stock-in 20 on Full Cream Milk -> history row. Stock-out 999 -> "Insufficient stock". Adjust to counted quantity. Show alerts list. |
| 5:30 | M5 | Billing | Add 2 products to cart, quantity 0 -> error; quantity too big -> error; valid -> discount 10, UPI, Checkout. Invoice pop-up, save as text. Show stock reduced. |
| 7:00 | M5 | Invoices + Reports | Open the invoice in history; Reports charts: "Grocery earns most; these items need restocking." |
| 7:45 | M1 | Close | Run RUN_TESTS.bat result screenshot / mention 45 tests. |

Each person demonstrates and can explain **their own** feature. Error-handling demo: M3 (inputs), M4 (stock), M5 (cart).
Backup: if the app crashes, reopen with Run_StockWise_Windows.bat; have the screenshots and PPT ready.
