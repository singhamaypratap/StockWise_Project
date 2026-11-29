"""Take REAL screenshots of the running StockWise application (Windows).

Run by double-clicking CAPTURE_SCREENSHOTS.bat.  The program opens, loads
DEMO data into a temporary database (your real stockwise.db is not touched),
visits each screen, and saves PNG files into the screenshots/ folder.
Do not touch the mouse until it says DONE.
"""
import base64
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from stockwise import database, inventory, seed  # noqa: E402
from stockwise.app import StockWiseApp, enable_high_dpi  # noqa: E402
from stockwise.ui.billing import show_invoice  # noqa: E402

OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)

PS_TEMPLATE = r'''
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System.Runtime.InteropServices;
public class DpiFix { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }
"@
[DpiFix]::SetProcessDPIAware() | Out-Null
$bmp = New-Object System.Drawing.Bitmap(@@W@@, @@H@@)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen(@@X@@, @@Y@@, 0, 0, $bmp.Size)
$bmp.Save('@@PATH@@', [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
'''


def grab(widget, name):
    """Save the area of `widget` on screen as screenshots/<name>.png"""
    widget.update_idletasks()
    widget.update()
    x, y, w, h = widget.winfo_rootx(), widget.winfo_rooty(), widget.winfo_width(), widget.winfo_height()
    path = OUT / f"{name}.png"
    try:
        from PIL import ImageGrab                       # used when Pillow is installed
        ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(path)
    except Exception:
        script = (PS_TEMPLATE.replace("@@X@@", str(x)).replace("@@Y@@", str(y)).replace("@@W@@", str(w))
                  .replace("@@H@@", str(h)).replace("@@PATH@@", str(path).replace("'", "''")))
        encoded = base64.b64encode(script.encode("utf-16-le")).decode()
        result = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                                 "-EncodedCommand", encoded], capture_output=True, text=True)
        if result.returncode != 0 or not path.exists():
            raise RuntimeError("PowerShell could not save the picture: " + (result.stderr or result.stdout or "no message")[:600])
    print("  saved", path.name)


def main():
    if not sys.platform.startswith("win"):
        print("This screenshot tool is for Windows. On another system use your own screenshot tool.")
        return
    print("Starting StockWise for screenshots... a window should open now.")
    enable_high_dpi()
    tmp = tempfile.TemporaryDirectory()
    database.set_db_path(Path(tmp.name) / "screenshots.db")
    app = StockWiseApp()
    app.attributes("-topmost", True)
    seed.load_demo_data()
    app.refresh_all()
    products = inventory.list_products()
    by_name = {p.name: p for p in products}
    steps = []

    def step(fn):
        steps.append(fn)
        return fn

    @step
    def dashboard():
        app.show("dashboard"); grab(app, "01_dashboard")

    @step
    def products_screen():
        app.show("products")
        pp = app.pages["products"]
        pid = by_name["Toor Dal 1kg"].product_id
        pp.table.tree.selection_set(str(pid)); pp.on_select()
        grab(app, "02_products")

    @step
    def product_search():
        pp = app.pages["products"]
        pp.clear_form(); pp.search.set("dairy"); app.update()
        grab(app, "03_product_search")
        pp.search.set("")

    @step
    def stock_screen():
        app.show("stock")
        sp = app.pages["stock"]
        p = by_name["Full Cream Milk 1L"]
        sp.product_var.set(f"{p.product_id} - {p.name}")
        sp.type_var.set("IN"); sp.qty_var.set("30"); sp.note_var.set("Supplier delivery")
        sp.apply()
        sp.show_current()
        grab(app, "04_stock_control")

    @step
    def billing_screen():
        app.show("billing")
        bp = app.pages["billing"]
        for name, qty in (("Basmati Rice 5kg", 2), ("Amul Butter 500g", 1), ("Gel Pen (Blue)", 5)):
            bp.picker.tree.selection_set(str(by_name[name].product_id))
            bp.qty.set(str(qty)); bp.add_to_cart()
        bp.customer.set("Aarav"); bp.payment.set("UPI"); bp.discount.set("5")
        bp.update_totals()
        grab(app, "05_billing_cart")

    @step
    def invoice_window():
        bp = app.pages["billing"]
        bp.checkout()                       # opens the invoice pop-up
        app.update()
        wins = [w for w in app.winfo_children() if isinstance(w, tk.Toplevel)]
        if wins:
            wins[-1].attributes("-topmost", True); wins[-1].lift(); wins[-1].update()
            grab(wins[-1], "06_invoice")
            wins[-1].destroy()

    @step
    def history_screen():
        app.show("invoices")
        ip = app.pages["invoices"]
        first = ip.table.tree.get_children()[0]
        ip.table.tree.selection_set(first); ip.show_selected()
        grab(app, "07_invoice_history")

    @step
    def reports_screen():
        app.show("reports"); grab(app, "08_reports")

    @step
    def error_empty_cart():
        app.show("billing"); app.pages["billing"].checkout()
        grab(app, "09_error_empty_cart")

    @step
    def error_negative_price():
        app.show("products")
        pp = app.pages["products"]; pp.clear_form()
        for k, v in zip(("name", "category", "price", "quantity", "reorder"), ("Test Item", "Grocery", "-50", "10", "3")):
            pp.v[k].set(v)
        pp.add()
        grab(app, "10_error_negative_price")
        pp.clear_form()

    @step
    def error_insufficient_stock():
        app.show("stock")
        sp = app.pages["stock"]
        p = by_name["Highlighter Set"]
        sp.product_var.set(f"{p.product_id} - {p.name}"); sp.show_current()
        sp.type_var.set("OUT"); sp.qty_var.set("50"); sp.apply()
        grab(app, "11_error_insufficient_stock")

    def run(i=0):
        if i >= len(steps):
            print("\nDONE - screenshots saved in:", OUT)
            app.destroy()
            return
        try:
            steps[i]()
        except Exception as err:                       # keep going if one screen fails
            import traceback
            print("  PROBLEM in step", steps[i].__name__, "->", err)
            with open(OUT / "capture_log.txt", "a", encoding="utf-8") as log:
                log.write(f"step {steps[i].__name__}\n{traceback.format_exc()}\n")
        app.after(900, lambda: run(i + 1))

    app.after(1500, run)
    app.mainloop()
    tmp.cleanup()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        text = traceback.format_exc()
        print("\nCAPTURE FAILED. Send a screenshot of this text:\n")
        print(text)
        (OUT / "capture_log.txt").write_text(text, encoding="utf-8")
