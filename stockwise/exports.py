"""File handling: CSV exports and plain-text invoices (Member 5)."""
import csv
from pathlib import Path

from . import config
from .inventory import list_products
from .sales import get_invoice, sales_history


def export_products_csv(path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Product ID", "Name", "Category", "Unit price", "Quantity", "Reorder level",
                    "Stock value", "Status"])
        for p in list_products():
            w.writerow([p.product_id, p.name, p.category, p.price, p.quantity,
                        p.reorder_level, p.stock_value, p.status])
    return Path(path)


def export_sales_csv(path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Invoice", "Date", "Customer", "Payment", "Units", "Subtotal",
                    "Discount %", "Total"])
        for s in sales_history(limit=100000):
            w.writerow([s["invoice_no"], s["sale_date"], s["customer_name"], s["payment_method"],
                        s["units"], s["subtotal"], s["discount_percent"], s["total"]])
    return Path(path)


def invoice_text(sale_id) -> str:
    """Nicely formatted invoice (monospace text)."""
    head, items = get_invoice(sale_id)
    line = "=" * 62
    out = [line, f"{config.STORE_NAME:^62}", f"{'TAX INVOICE / BILL':^62}", line,
           f"Invoice : {head['invoice_no']}", f"Date    : {head['sale_date']}",
           f"Customer: {head['customer_name'] or 'Walk-in customer'}",
           f"Payment : {head['payment_method']}", "-" * 62,
           f"{'Item':<28}{'Qty':>5}{'Rate':>13}{'Amount':>16}", "-" * 62]
    for it in items:
        out.append(f"{it['product_name'][:27]:<28}{it['quantity']:>5}"
                   f"{it['unit_price']:>13,.2f}{it['line_total']:>16,.2f}")
    out += ["-" * 62, f"{'Subtotal':<46}{head['subtotal']:>16,.2f}"]
    if head["discount_percent"]:
        out.append(f"{'Discount (' + format(head['discount_percent'], 'g') + '%)':<46}"
                   f"{-head['discount_amount']:>16,.2f}")
    out += [f"{'GRAND TOTAL (' + config.CURRENCY + ')':<46}{head['total']:>16,.2f}", line,
            f"{'Thank you for shopping with us!':^62}"]
    return "\n".join(out)


def save_invoice_text(sale_id, path):
    Path(path).write_text(invoice_text(sale_id), encoding="utf-8")
    return Path(path)
