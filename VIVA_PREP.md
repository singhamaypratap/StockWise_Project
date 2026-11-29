# Viva preparation (2-3 questions each; examiners may ask you to modify your code)

## M1 - Integration, Dashboard, Activity 3
1. **How do the screens connect?** `app.py` creates every page once and shows one at a time (`show()`); after any change `refresh_all()` updates all pages.
2. **Where do error messages appear?** `app.notify()` writes to the status bar; handlers are wrapped by the `@guarded` decorator which catches `ValueError`.
3. **Explain your decomposition.** Five modules, each with an owner; screens (ui/) call logic, logic calls database.
*Modify test:* change the dashboard to show 14 days -> `reports.daily_sales(14)` in `ui/dashboard.py`.

## M2 - Products, SQLite, Activity 4
1. **What tables exist and why?** products, sales, sale_items (one bill has many items), stock_movements (history).
2. **What is a transaction?** `database.connect()` commits if all works, rolls back on error, so no half-saved data.
3. **Why can't some products be deleted?** They have sales history; deleting would break old invoices (`inventory.delete_product`).
*Modify test:* add a `supplier` column -> change CREATE TABLE and `_add_missing_columns`.

## M3 - Search, validation, Activity 5
1. **How is "abc" rejected as quantity?** `validation.parse_int` checks a digits-only pattern, else raises `ValidationError` with a clear message.
2. **How does search work?** SQL `LIKE` on name or category; `%` and `_` are escaped so they are literal.
3. **Walk through the decision tree.** product exists? quantity >= 1? stock enough (including cart)? discount 0-100? low stock after sale?
*Modify test:* set max discount to 50 -> `parse_percent`.

## M4 - Models, stock control, Activity 6
1. **What is a class here?** `Product` has data + behaviour (`stock_value`, `status`); `Cart` holds `CartLine` objects and `add()` merges lines and checks stock.
2. **How is negative stock prevented?** `adjust_stock` refuses OUT when qty > current; database also has CHECK(quantity >= 0).
3. **Difference between OUT and ADJUST?** OUT removes a given amount; ADJUST sets stock to a counted number and records the difference.
*Modify test:* add status "Overstocked" when quantity > 10x reorder -> `Product.status`.

## M5 - Billing, reports, Activity 7
1. **What happens at checkout?** `sales.create_sale`: merge lines, check stock for each product, insert sale + items, deduct stock, log movements - all in one transaction.
2. **How is the invoice number made?** After inserting, `INV-` + sale_id padded to 5 digits.
3. **What story do the reports tell?** Revenue per category and top products show what to restock first.
*Modify test:* add a "Net banking" payment option -> `config.PAYMENT_METHODS`.

Everyone: be able to explain the flowchart of your feature and run your tests (`py -3 -m unittest -v`).
