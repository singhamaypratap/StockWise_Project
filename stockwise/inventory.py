"""Product catalogue and stock control (Members 2 & 4).

Every function that changes stock runs inside ONE database transaction and
writes a row to stock_movements, so the history always matches the stock.
"""
from .database import connect, fetch_all, fetch_one, now_str
from .models import Product
from .validation import (ValidationError, validate_product, parse_int,
                         parse_product_id, optional_text, like_pattern)

MOVEMENT_TYPES = ("IN", "OUT", "ADJUST")


# ---------------------------------------------------------------- products
def list_products(search="", category=None, low_only=False):
    """Search by name OR category; optional category filter and low-stock filter."""
    sql = ["SELECT * FROM products WHERE (name LIKE ? ESCAPE '\\' OR category LIKE ? ESCAPE '\\')"]
    pattern = like_pattern(search)
    params = [pattern, pattern]
    if category and category != "All":
        sql.append("AND category = ?")
        params.append(category)
    if low_only:
        sql.append("AND quantity <= reorder_level")
    sql.append("ORDER BY name COLLATE NOCASE")
    return [Product.from_row(r) for r in fetch_all(" ".join(sql), params)]


def get_product(product_id) -> Product:
    """Return a product or raise a friendly error for an invalid ID."""
    pid = parse_product_id(product_id)
    row = fetch_one("SELECT * FROM products WHERE product_id=?", (pid,))
    if row is None:
        raise ValidationError(f"Product ID {pid} does not exist.")
    return Product.from_row(row)


def list_categories():
    return [r["category"] for r in fetch_all(
        "SELECT DISTINCT category FROM products ORDER BY category COLLATE NOCASE")]


def _duplicate_exists(con, name, category, ignore_id=None):
    row = con.execute(
        "SELECT product_id FROM products WHERE lower(name)=lower(?) AND lower(category)=lower(?)",
        (name, category)).fetchone()
    return row is not None and row["product_id"] != ignore_id


def _log(con, product_id, mtype, qty, balance, note):
    con.execute(
        "INSERT INTO stock_movements(product_id,movement_type,quantity,balance_after,note,movement_date)"
        " VALUES(?,?,?,?,?,?)", (product_id, mtype, qty, balance, note, now_str()))


def add_product(name, category, price, quantity, reorder_level):
    values = validate_product(name, category, price, quantity, reorder_level)
    with connect() as con:
        if _duplicate_exists(con, values[0], values[1]):
            raise ValidationError("This product already exists in that category. Use Stock Control to add stock.")
        cur = con.execute(
            "INSERT INTO products(name,category,price,quantity,reorder_level) VALUES(?,?,?,?,?)", values)
        pid = cur.lastrowid
        if values[3] > 0:
            _log(con, pid, "IN", values[3], values[3], "Opening stock")
        return pid


def update_product(product_id, name, category, price, quantity, reorder_level):
    pid = parse_product_id(product_id)
    values = validate_product(name, category, price, quantity, reorder_level)
    with connect() as con:
        old = con.execute("SELECT quantity FROM products WHERE product_id=?", (pid,)).fetchone()
        if old is None:
            raise ValidationError(f"Product ID {pid} does not exist.")
        if _duplicate_exists(con, values[0], values[1], ignore_id=pid):
            raise ValidationError("Another product with this name and category already exists.")
        con.execute("UPDATE products SET name=?,category=?,price=?,quantity=?,reorder_level=? "
                    "WHERE product_id=?", (*values, pid))
        delta = values[3] - old["quantity"]
        if delta:
            _log(con, pid, "ADJUST", delta, values[3], "Quantity changed while editing product")


def delete_product(product_id):
    """Delete only when safe: products that appear in past sales are protected."""
    pid = parse_product_id(product_id)
    with connect() as con:
        if con.execute("SELECT 1 FROM products WHERE product_id=?", (pid,)).fetchone() is None:
            raise ValidationError(f"Product ID {pid} does not exist.")
        if con.execute("SELECT 1 FROM sale_items WHERE product_id=? LIMIT 1", (pid,)).fetchone():
            raise ValidationError("This product has sales history, so it cannot be deleted. "
                                  "Set its stock to zero instead.")
        con.execute("DELETE FROM stock_movements WHERE product_id=?", (pid,))
        con.execute("DELETE FROM products WHERE product_id=?", (pid,))


# ------------------------------------------------------------ stock control
def adjust_stock(product_id, movement_type, quantity, note=""):
    """Stock-in, stock-out, or adjustment to a counted quantity.

    IN      -> add `quantity` units
    OUT     -> remove `quantity` units (never below zero)
    ADJUST  -> set stock to the counted `quantity` (records the difference)
    Returns the new quantity.
    """
    pid = parse_product_id(product_id)
    if movement_type not in MOVEMENT_TYPES:
        raise ValidationError("Movement type must be IN, OUT or ADJUST.")
    note = optional_text(note, 120)
    qty = parse_int(quantity, "Quantity", minimum=0 if movement_type == "ADJUST" else 1)
    with connect() as con:
        row = con.execute("SELECT quantity FROM products WHERE product_id=?", (pid,)).fetchone()
        if row is None:
            raise ValidationError(f"Product ID {pid} does not exist.")
        current = row["quantity"]
        if movement_type == "IN":
            new_qty, logged = current + qty, qty
        elif movement_type == "OUT":
            if qty > current:
                raise ValidationError(f"Insufficient stock: only {current} unit(s) available, cannot remove {qty}.")
            new_qty, logged = current - qty, qty
        else:
            new_qty, logged = qty, qty - current
            if logged == 0:
                raise ValidationError("The counted quantity equals the current stock - nothing to adjust.")
        con.execute("UPDATE products SET quantity=? WHERE product_id=?", (new_qty, pid))
        _log(con, pid, movement_type, logged, new_qty, note)
        return new_qty


def movement_history(product_id=None, limit=300):
    sql = ("SELECT m.*, p.name AS product_name FROM stock_movements m "
           "JOIN products p ON p.product_id = m.product_id")
    params = []
    if product_id:
        sql += " WHERE m.product_id = ?"
        params.append(parse_product_id(product_id))
    sql += " ORDER BY m.movement_id DESC LIMIT ?"
    params.append(int(limit))
    return fetch_all(sql, params)


def low_stock_products():
    return [Product.from_row(r) for r in fetch_all(
        "SELECT * FROM products WHERE quantity <= reorder_level "
        "ORDER BY (quantity - reorder_level), name COLLATE NOCASE")]


def inventory_stats():
    row = fetch_one("""SELECT COUNT(*) AS products,
                              COALESCE(SUM(quantity),0) AS units,
                              COALESCE(SUM(price*quantity),0) AS value,
                              COALESCE(SUM(quantity <= reorder_level),0) AS low,
                              COALESCE(SUM(quantity = 0),0) AS out_of_stock
                       FROM products""")
    return {"products": row["products"], "units_on_hand": row["units"],
            "inventory_value": round(row["value"], 2), "low_stock": row["low"],
            "out_of_stock": row["out_of_stock"]}
