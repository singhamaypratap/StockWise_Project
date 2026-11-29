"""Sample (demo) data so the application can be shown quickly.

Everything created here is DEMO DATA, not real shop data.  The Dashboard has a
'Load demo data' button that calls load_demo_data() once on an empty shop.
"""
import random
from datetime import datetime, timedelta

from .database import connect
from .inventory import add_product, list_products
from .sales import create_sale

DEMO_PRODUCTS = [
    # name, category, price, quantity, reorder level
    ("Basmati Rice 5kg", "Grocery", 620, 40, 10),
    ("Sunflower Oil 1L", "Grocery", 165, 6, 10),
    ("Tata Salt 1kg", "Grocery", 28, 80, 20),
    ("Toor Dal 1kg", "Grocery", 145, 25, 10),
    ("Amul Butter 500g", "Dairy", 285, 18, 8),
    ("Full Cream Milk 1L", "Dairy", 68, 4, 12),
    ("Paneer 200g", "Dairy", 95, 15, 6),
    ("Notebook A4 (200 pages)", "Stationery", 85, 60, 15),
    ("Gel Pen (Blue)", "Stationery", 10, 120, 40),
    ("Highlighter Set", "Stationery", 150, 3, 8),
    ("Dishwash Liquid 500ml", "Household", 110, 22, 8),
    ("Bath Soap (Pack of 4)", "Household", 160, 12, 10),
    ("Orange Juice 1L", "Beverages", 120, 30, 10),
    ("Green Tea (25 bags)", "Beverages", 185, 9, 10),
    ("Potato Chips 100g", "Snacks", 40, 0, 15),
]


def load_demo_data(force=False):
    """Add demo products and ~14 days of invoices. Returns False if shop is not empty."""
    if list_products() and not force:
        return False
    for row in DEMO_PRODUCTS:
        try:
            add_product(*row)
        except ValueError:
            pass                                   # product already there (force=True)
    rng = random.Random(7)                         # fixed seed -> same demo every time
    products = list_products()
    customers = ["", "Aarav", "Meera", "Rohan", "Sana", "", "Kabir", ""]
    for day_back in range(13, -1, -1):
        for _ in range(rng.randint(1, 3)):
            cart = []
            for p in rng.sample(products, rng.randint(1, 3)):
                if p.quantity > 6 and p.quantity > p.reorder_level + 2:
                    cart.append({"product_id": p.product_id, "quantity": rng.randint(1, 3)})
            if not cart:
                continue
            when = (datetime.now() - timedelta(days=day_back, hours=rng.randint(0, 6))).replace(microsecond=0)
            try:
                create_sale(cart, rng.choice(customers), rng.choice(["Cash", "UPI", "Card"]),
                            rng.choice([0, 0, 0, 5, 10]), sale_date=when.strftime("%Y-%m-%d %H:%M:%S"))
            except ValueError:
                pass
            products = list_products()
    return True


def clear_all_data():
    """Erase every table (used by 'Reset' for a fresh demo)."""
    with connect() as con:
        for table in ("sale_items", "sales", "stock_movements", "products"):
            con.execute(f"DELETE FROM {table}")
        con.execute("DELETE FROM sqlite_sequence")
