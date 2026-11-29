"""SQLite persistence layer (Member 2 - Database & Product CRUD).

* The database file is created automatically on first launch.
* connect() is a context manager: it COMMITS if everything worked and
  ROLLS BACK if any error happens, so half-finished transactions never remain.
"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from . import config

DB_PATH = config.DEFAULT_DB_PATH


def set_db_path(path):
    """Point the program to another database file (used by tests/screenshots)."""
    global DB_PATH
    DB_PATH = path


def now_str() -> str:
    """Local date-time as text, e.g. '2026-11-29 14:05:09'."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def connect():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _add_missing_columns(con, table, columns):
    """Upgrade databases created by an older version of StockWise."""
    existing = {row["name"] for row in con.execute(f"PRAGMA table_info({table})")}
    for name, ddl in columns.items():
        if name not in existing:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")


def initialize_database():
    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                category      TEXT NOT NULL,
                price         REAL NOT NULL CHECK(price >= 0),
                quantity      INTEGER NOT NULL CHECK(quantity >= 0),
                reorder_level INTEGER NOT NULL DEFAULT 5 CHECK(reorder_level >= 0)
            )""")
        con.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                sale_id          INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_no       TEXT,
                sale_date        TEXT NOT NULL,
                customer_name    TEXT NOT NULL DEFAULT '',
                payment_method   TEXT NOT NULL DEFAULT 'Cash',
                subtotal         REAL NOT NULL DEFAULT 0,
                discount_percent REAL NOT NULL DEFAULT 0,
                discount_amount  REAL NOT NULL DEFAULT 0,
                total            REAL NOT NULL CHECK(total >= 0)
            )""")
        con.execute("""
            CREATE TABLE IF NOT EXISTS sale_items (
                item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_id      INTEGER NOT NULL,
                product_id   INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                category     TEXT NOT NULL DEFAULT '',
                quantity     INTEGER NOT NULL CHECK(quantity > 0),
                unit_price   REAL NOT NULL CHECK(unit_price >= 0),
                line_total   REAL NOT NULL CHECK(line_total >= 0),
                FOREIGN KEY(sale_id) REFERENCES sales(sale_id),
                FOREIGN KEY(product_id) REFERENCES products(product_id)
            )""")
        con.execute("""
            CREATE TABLE IF NOT EXISTS stock_movements (
                movement_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id    INTEGER NOT NULL,
                movement_type TEXT NOT NULL,
                quantity      INTEGER NOT NULL,
                balance_after INTEGER,
                note          TEXT,
                movement_date TEXT NOT NULL,
                FOREIGN KEY(product_id) REFERENCES products(product_id)
            )""")
        # --- upgrade older databases (from the first starter version) ---
        _add_missing_columns(con, "sales", {
            "invoice_no": "TEXT", "customer_name": "TEXT NOT NULL DEFAULT ''",
            "payment_method": "TEXT NOT NULL DEFAULT 'Cash'",
            "subtotal": "REAL NOT NULL DEFAULT 0",
            "discount_percent": "REAL NOT NULL DEFAULT 0",
            "discount_amount": "REAL NOT NULL DEFAULT 0"})
        _add_missing_columns(con, "sale_items", {"category": "TEXT NOT NULL DEFAULT ''"})
        _add_missing_columns(con, "stock_movements", {"balance_after": "INTEGER"})
        con.execute("UPDATE sales SET invoice_no = 'INV-' || printf('%05d', sale_id) "
                    "WHERE invoice_no IS NULL OR invoice_no = ''")
        con.execute("UPDATE sales SET subtotal = total WHERE subtotal = 0 AND total > 0")
        con.execute("""UPDATE sale_items SET category =
                       (SELECT p.category FROM products p WHERE p.product_id = sale_items.product_id)
                       WHERE category = ''""")
        con.execute("CREATE INDEX IF NOT EXISTS idx_items_sale ON sale_items(sale_id)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_moves_product ON stock_movements(product_id)")


def fetch_all(query, params=()):
    with connect() as con:
        return con.execute(query, params).fetchall()


def fetch_one(query, params=()):
    with connect() as con:
        return con.execute(query, params).fetchone()
