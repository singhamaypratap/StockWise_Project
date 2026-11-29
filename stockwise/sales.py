"""Billing and invoices (Member 5 - Sales, Billing & Reports)."""
from .database import connect, fetch_all, fetch_one, now_str
from .models import Cart, totals
from .validation import ValidationError, parse_percent, optional_text
from . import config


def create_sale(cart, customer="", payment_method="Cash", discount_percent: "float | str" = 0, sale_date=None):
    """Checkout. ONE transaction does everything:
       validate stock -> save sale + items -> deduct stock -> log movements.
    If anything fails, nothing is saved (rollback).  Returns the new sale_id.

    `cart` may be a Cart object or a list of {"product_id","quantity"} dictionaries."""
    lines = _normalise(cart)
    if not lines:
        raise ValidationError("The cart is empty. Add at least one product before checkout.")
    customer = optional_text(customer, 60)
    discount_percent = parse_percent(discount_percent)
    if payment_method not in config.PAYMENT_METHODS:
        raise ValidationError("Choose a valid payment method.")
    when = sale_date or now_str()
    with connect() as con:
        prepared, subtotal = [], 0.0
        for pid, qty in lines.items():                       # lines are already merged per product
            product = con.execute("SELECT * FROM products WHERE product_id=?", (pid,)).fetchone()
            if product is None:
                raise ValidationError(f"Product ID {pid} no longer exists.")
            if qty > product["quantity"]:
                raise ValidationError(f"Not enough stock for {product['name']}. "
                                      f"Available: {product['quantity']}, requested: {qty}.")
            line_total = round(product["price"] * qty, 2)
            subtotal += line_total
            prepared.append((product, qty, line_total))
        subtotal = round(subtotal, 2)
        discount, total = totals(subtotal, discount_percent)
        cur = con.execute(
            "INSERT INTO sales(sale_date,customer_name,payment_method,subtotal,discount_percent,"
            "discount_amount,total) VALUES(?,?,?,?,?,?,?)",
            (when, customer, payment_method, subtotal, discount_percent, discount, total))
        sale_id = cur.lastrowid
        con.execute("UPDATE sales SET invoice_no=? WHERE sale_id=?", (f"INV-{sale_id:05d}", sale_id))
        for product, qty, line_total in prepared:
            con.execute(
                "INSERT INTO sale_items(sale_id,product_id,product_name,category,quantity,unit_price,line_total)"
                " VALUES(?,?,?,?,?,?,?)",
                (sale_id, product["product_id"], product["name"], product["category"],
                 qty, product["price"], line_total))
            new_qty = product["quantity"] - qty
            con.execute("UPDATE products SET quantity=? WHERE product_id=?", (new_qty, product["product_id"]))
            con.execute(
                "INSERT INTO stock_movements(product_id,movement_type,quantity,balance_after,note,movement_date)"
                " VALUES(?,?,?,?,?,?)",
                (product["product_id"], "OUT", qty, new_qty, f"Sale INV-{sale_id:05d}", when))
        return sale_id


def _normalise(cart):
    """Merge duplicate products and validate quantities -> {product_id: quantity}."""
    if isinstance(cart, Cart):
        items = [{"product_id": l.product_id, "quantity": l.quantity} for l in cart.lines]
    else:
        items = list(cart or [])
    merged = {}
    for item in items:
        try:
            pid, qty = int(item["product_id"]), int(item["quantity"])
        except (KeyError, TypeError, ValueError):
            raise ValidationError("Invalid cart item.")
        if qty <= 0:
            raise ValidationError("Sale quantity must be greater than zero.")
        merged[pid] = merged.get(pid, 0) + qty
    return merged


def get_invoice(sale_id):
    """Return (header_row, [item_rows]) for one invoice."""
    head = fetch_one("SELECT * FROM sales WHERE sale_id=?", (sale_id,))
    if head is None:
        raise ValidationError("Invoice not found.")
    items = fetch_all("SELECT * FROM sale_items WHERE sale_id=? ORDER BY item_id", (sale_id,))
    return head, items


def sales_history(search="", limit=500):
    """Invoice history, newest first. Search matches invoice number or customer."""
    text = str(search or "").strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{text}%"
    return fetch_all(
        "SELECT s.*, (SELECT COALESCE(SUM(quantity),0) FROM sale_items i WHERE i.sale_id=s.sale_id) AS units "
        "FROM sales s WHERE invoice_no LIKE ? ESCAPE '\\' OR customer_name LIKE ? ESCAPE '\\' "
        "ORDER BY sale_id DESC LIMIT ?", (pattern, pattern, int(limit)))
