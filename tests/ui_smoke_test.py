"""UI smoke test: opens StockWise, visits every screen and drives the real
button handlers (add product, stock-in, billing, checkout, error cases).

Run on Windows:  py -3 tests/ui_smoke_test.py      (uses the REAL Tkinter)
Where Tkinter does not exist (e.g. a server) a stand-in is used, so only the
Python logic of the screens is checked - not how they look."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

try:
    import tkinter  # noqa: F401
    import tkinter.ttk  # noqa: F401
    REAL = True
except ImportError:
    import fake_tk
    fake_tk.install()
    REAL = False

from tkinter import messagebox  # noqa: E402
messagebox.askyesno = lambda *a, **k: True          # auto-confirm delete dialogs

from stockwise import database, inventory, sales  # noqa: E402

results = []


def check(label, condition):
    results.append(bool(condition))
    print(("PASS  " if condition else "FAIL  ") + label)


def main():
    tmp = tempfile.TemporaryDirectory()
    database.set_db_path(os.path.join(tmp.name, "smoke.db"))
    from stockwise.app import StockWiseApp
    app = StockWiseApp()
    print("Mode:", "REAL Tkinter window" if REAL else "STAND-IN Tkinter (logic only)")

    def status():
        return str(app.status.cget("text"))

    def tick():
        if REAL:
            app.update()

    # 1. every screen opens without error
    for key in app.pages:
        app.show(key)
        tick()
    check("All 6 screens open", len(app.pages) == 6)

    # 2. dashboard empty banner -> load demo data
    app.pages["dashboard"].load_demo()
    check("Demo data loads (15 products)", len(inventory.list_products()) == 15)

    # 3. add a product through the form
    pp = app.pages["products"]
    for key, val in zip(("name", "category", "price", "quantity", "reorder"),
                        ("Smoke Test Item", "Testing", "50", "10", "3")):
        pp.v[key].set(val)
    pp.add()
    new = [p for p in inventory.list_products() if p.name == "Smoke Test Item"]
    check("Add product via form", len(new) == 1 and "added" in status())
    pid = new[0].product_id

    # 4. validation messages
    pp.v["name"].set("")
    pp.add()
    check("Empty name shows error", "cannot be empty" in status())
    pp.v["name"].set("Bad Price"); pp.v["category"].set("Testing")
    pp.v["quantity"].set("5"); pp.v["reorder"].set("2"); pp.v["price"].set("-5")
    pp.add()
    check("Negative price shows error", "negative" in status())
    pp.v["price"].set("abc")
    pp.add()
    check("Text price shows error", "number" in status())

    # 5. stock control
    sp = app.pages["stock"]
    app.show("stock")
    sp.product_var.set(f"{pid} - Smoke Test Item")
    sp.type_var.set("IN"); sp.qty_var.set("5"); sp.note_var.set("smoke")
    sp.apply()
    check("Stock-in works", inventory.get_product(pid).quantity == 15)
    sp.type_var.set("OUT"); sp.qty_var.set("999")
    sp.apply()
    check("Stock-out beyond stock refused", inventory.get_product(pid).quantity == 15 and "Insufficient" in status())
    sp.type_var.set("ADJUST"); sp.qty_var.set("12")
    sp.apply()
    check("Adjust to counted quantity", inventory.get_product(pid).quantity == 12)
    check("History table filled", len(sp.history.tree.get_children()) > 0)

    # 6. billing
    bp = app.pages["billing"]
    app.show("billing")
    bp.checkout()
    check("Empty cart blocked", "cart is empty" in status().lower())
    bp.picker.tree.selection_set(str(pid))
    bp.qty.set("0")
    bp.add_to_cart()
    check("Zero quantity blocked", "at least 1" in status())
    bp.qty.set("99")
    bp.add_to_cart()
    check("Over-stock quantity blocked", "Not enough stock" in status())
    bp.qty.set("4")
    bp.add_to_cart()
    check("Add to cart", bp.cart.units == 4)
    bp.discount.set("10"); bp.customer.set("Smoke"); bp.payment.set("UPI")
    bp.update_totals()
    bp.checkout()
    check("Checkout succeeds + stock deducted", inventory.get_product(pid).quantity == 8 and "INV-" in status())
    check("Invoice saved (40 + discount -> 180.00)", sales.sales_history("smoke")[0]["total"] == 180.0)
    check("Cart cleared after checkout", bp.cart.is_empty)

    # 7. invoices / reports / delete safety
    for key in ("invoices", "reports", "dashboard"):
        app.show(key); tick()
    check("Invoice history lists sales", len(app.pages["invoices"].table.tree.get_children()) > 5)
    pp.selected_id = pid
    pp.delete()
    check("Delete blocked when product has sales", "sales history" in status())
    fresh = inventory.add_product("Deletable", "Testing", 5, 1, 1)
    pp.selected_id = fresh
    pp.delete()
    check("Delete works for unused product", all(p.name != "Deletable" for p in inventory.list_products()))

    if REAL:
        app.destroy()
    tmp.cleanup()
    print(f"\n{sum(results)} of {len(results)} UI checks passed.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
