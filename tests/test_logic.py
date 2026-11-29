"""Automated tests for StockWise logic (run:  py -3 -m unittest -v)."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from stockwise import database, inventory, sales, reports, exports, seed
from stockwise.models import Cart, Product, totals
from stockwise.validation import (ValidationError, parse_int, parse_price,
                                  parse_percent, validate_product, like_pattern)


class DbTestCase(unittest.TestCase):
    """Each test gets a brand-new empty database."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path = database.DB_PATH
        database.set_db_path(Path(self.tmp.name) / "test.db")
        database.initialize_database()

    def tearDown(self):
        database.set_db_path(self.old_path)
        self.tmp.cleanup()

    def make(self, name="Pen", category="Stationery", price=10, qty=10, reorder=3):
        return inventory.add_product(name, category, price, qty, reorder)


class TestValidation(unittest.TestCase):
    def test_valid_product(self):
        self.assertEqual(validate_product(" Pen ", "Stationery", "12.5", "10", "3"),
                         ("Pen", "Stationery", 12.5, 10, 3))

    def test_empty_name(self):
        with self.assertRaises(ValidationError):
            validate_product("   ", "Stationery", 10, 2, 1)

    def test_negative_price(self):
        with self.assertRaises(ValidationError):
            parse_price("-5")

    def test_zero_price(self):
        with self.assertRaises(ValidationError):
            parse_price("0")

    def test_text_price(self):
        with self.assertRaises(ValidationError):
            parse_price("abc")

    def test_nan_and_inf_price(self):
        for bad in ("nan", "inf", "-inf"):
            with self.assertRaises(ValidationError):
                parse_price(bad)

    def test_decimal_quantity_rejected(self):
        with self.assertRaises(ValidationError):
            parse_int("2.5", "Quantity")

    def test_negative_quantity(self):
        with self.assertRaises(ValidationError):
            parse_int("-3", "Quantity")

    def test_sale_quantity_zero(self):
        with self.assertRaises(ValidationError):
            parse_int("0", "Quantity", minimum=1)

    def test_percent_limits(self):
        self.assertEqual(parse_percent(""), 0.0)
        self.assertEqual(parse_percent("12.5"), 12.5)
        for bad in ("-1", "101", "x"):
            with self.assertRaises(ValidationError):
                parse_percent(bad)

    def test_like_pattern_escapes_wildcards(self):
        self.assertEqual(like_pattern("50%"), "%50\\%%")

    def test_messages_are_friendly(self):
        with self.assertRaises(ValidationError) as ctx:
            parse_int("two", "Quantity")
        self.assertIn("whole number", str(ctx.exception))


class TestProductLogic(unittest.TestCase):
    def test_low_stock_and_value(self):
        p = Product(1, "Pen", "Stationery", 10.0, 2, 5)
        self.assertTrue(p.is_low_stock)
        self.assertEqual(p.stock_value, 20.0)
        self.assertEqual(p.status, "Low stock")
        self.assertEqual(Product(1, "x", "y", 1, 0, 5).status, "Out of stock")
        self.assertEqual(Product(1, "x", "y", 1, 50, 5).status, "In stock")

    def test_totals(self):
        self.assertEqual(totals(200.0, 10), (20.0, 180.0))


class TestCart(unittest.TestCase):
    def setUp(self):
        self.p = Product(1, "Pen", "Stationery", 10.0, 5, 2)

    def test_merge_same_product(self):
        c = Cart(); c.add(self.p, 2); c.add(self.p, 2)
        self.assertEqual(len(c.lines), 1)
        self.assertEqual(c.units, 4)
        self.assertEqual(c.subtotal, 40.0)

    def test_cannot_exceed_stock_across_lines(self):
        c = Cart(); c.add(self.p, 4)
        with self.assertRaises(ValidationError):
            c.add(self.p, 2)           # 4 + 2 > 5 available

    def test_zero_quantity(self):
        with self.assertRaises(ValidationError):
            Cart().add(self.p, 0)

    def test_remove_and_empty(self):
        c = Cart(); c.add(self.p, 1); c.remove(1)
        self.assertTrue(c.is_empty)


class TestInventory(DbTestCase):
    def test_add_and_search(self):
        self.make("Blue Pen", "Stationery")
        self.make("Rice", "Grocery")
        self.assertEqual([p.name for p in inventory.list_products("pen")], ["Blue Pen"])
        self.assertEqual([p.name for p in inventory.list_products("groc")], ["Rice"])
        self.assertEqual(len(inventory.list_products()), 2)

    def test_search_wildcard_is_literal(self):
        self.make("Pen")
        self.assertEqual(inventory.list_products("%"), [])

    def test_duplicate_product_rejected(self):
        self.make("Pen", "Stationery")
        with self.assertRaises(ValidationError):
            self.make("pen", "stationery")

    def test_invalid_product_id(self):
        for bad in (999, "abc", 0, -4):
            with self.assertRaises(ValidationError):
                inventory.get_product(bad)

    def test_stock_in_out(self):
        pid = self.make(qty=10)
        self.assertEqual(inventory.adjust_stock(pid, "IN", 5, "delivery"), 15)
        self.assertEqual(inventory.adjust_stock(pid, "OUT", 3, "damaged"), 12)
        self.assertEqual(inventory.get_product(pid).quantity, 12)

    def test_no_negative_inventory(self):
        pid = self.make(qty=2)
        with self.assertRaises(ValidationError):
            inventory.adjust_stock(pid, "OUT", 3)
        self.assertEqual(inventory.get_product(pid).quantity, 2)

    def test_adjust_to_counted_quantity(self):
        pid = self.make(qty=10)
        self.assertEqual(inventory.adjust_stock(pid, "ADJUST", 7, "stock count"), 7)
        last = inventory.movement_history(pid)[0]
        self.assertEqual((last["movement_type"], last["quantity"], last["balance_after"]), ("ADJUST", -3, 7))
        with self.assertRaises(ValidationError):
            inventory.adjust_stock(pid, "ADJUST", 7)      # nothing to change

    def test_history_recorded(self):
        pid = self.make(qty=10)
        inventory.adjust_stock(pid, "OUT", 1)
        types = [m["movement_type"] for m in inventory.movement_history(pid)]
        self.assertEqual(types, ["OUT", "IN"])            # newest first (IN = opening stock)

    def test_update_logs_change(self):
        pid = self.make(qty=10)
        inventory.update_product(pid, "Pen", "Stationery", 12, 14, 3)
        self.assertEqual(inventory.get_product(pid).quantity, 14)
        self.assertEqual(inventory.movement_history(pid)[0]["quantity"], 4)

    def test_delete_safe_and_protected(self):
        free = self.make("Free", "X")
        inventory.delete_product(free)
        self.assertEqual(inventory.list_products(), [])
        used = self.make("Used", "X")
        sales.create_sale([{"product_id": used, "quantity": 1}])
        with self.assertRaises(ValidationError):
            inventory.delete_product(used)

    def test_stats_and_low_stock(self):
        self.make("A", "C", 10, 2, 5)     # low
        self.make("B", "C", 20, 50, 5)
        self.make("C", "C", 5, 0, 1)      # out
        s = inventory.inventory_stats()
        self.assertEqual((s["products"], s["low_stock"], s["out_of_stock"]), (3, 2, 1))
        self.assertEqual(s["inventory_value"], 10 * 2 + 20 * 50)
        self.assertEqual(len(inventory.low_stock_products()), 2)


class TestSales(DbTestCase):
    def setUp(self):
        super().setUp()
        self.pen = self.make("Pen", "Stationery", 10, 10, 2)
        self.rice = self.make("Rice", "Grocery", 100, 5, 2)

    def test_checkout_saves_and_deducts_stock(self):
        cart = Cart()
        cart.add(inventory.get_product(self.pen), 3)
        cart.add(inventory.get_product(self.rice), 2)
        sid = sales.create_sale(cart, "Asha", "UPI", 10)
        head, items = sales.get_invoice(sid)
        self.assertEqual(head["invoice_no"], f"INV-{sid:05d}")
        self.assertEqual((head["subtotal"], head["discount_amount"], head["total"]), (230.0, 23.0, 207.0))
        self.assertEqual(len(items), 2)
        self.assertEqual(inventory.get_product(self.pen).quantity, 7)
        self.assertEqual(inventory.get_product(self.rice).quantity, 3)

    def test_empty_cart_rejected(self):
        with self.assertRaises(ValidationError):
            sales.create_sale([])
        with self.assertRaises(ValidationError):
            sales.create_sale(Cart())

    def test_insufficient_stock_blocks_whole_sale(self):
        with self.assertRaises(ValidationError):
            sales.create_sale([{"product_id": self.pen, "quantity": 2},
                               {"product_id": self.rice, "quantity": 99}])
        self.assertEqual(inventory.get_product(self.pen).quantity, 10)   # rolled back / untouched
        self.assertEqual(sales.sales_history(), [])

    def test_duplicate_lines_cannot_oversell(self):
        """Bug found in the first starter version: two lines of the same product."""
        with self.assertRaises(ValidationError):
            sales.create_sale([{"product_id": self.rice, "quantity": 3},
                               {"product_id": self.rice, "quantity": 3}])
        self.assertEqual(inventory.get_product(self.rice).quantity, 5)

    def test_bad_quantities(self):
        for q in (0, -2, "x"):
            with self.assertRaises(ValidationError):
                sales.create_sale([{"product_id": self.pen, "quantity": q}])

    def test_invalid_product_in_cart(self):
        with self.assertRaises(ValidationError):
            sales.create_sale([{"product_id": 12345, "quantity": 1}])

    def test_bad_discount_and_payment(self):
        with self.assertRaises(ValidationError):
            sales.create_sale([{"product_id": self.pen, "quantity": 1}], discount_percent=150)
        with self.assertRaises(ValidationError):
            sales.create_sale([{"product_id": self.pen, "quantity": 1}], payment_method="Crypto")

    def test_movement_logged_for_sale(self):
        sid = sales.create_sale([{"product_id": self.pen, "quantity": 2}])
        m = inventory.movement_history(self.pen)[0]
        self.assertEqual((m["movement_type"], m["quantity"], m["balance_after"]), ("OUT", 2, 8))
        self.assertIn(f"INV-{sid:05d}", m["note"])

    def test_history_search(self):
        sales.create_sale([{"product_id": self.pen, "quantity": 1}], "Asha")
        sales.create_sale([{"product_id": self.pen, "quantity": 1}], "Bilal")
        self.assertEqual(len(sales.sales_history("asha")), 1)
        self.assertEqual(len(sales.sales_history()), 2)


class TestReportsAndExports(DbTestCase):
    def setUp(self):
        super().setUp()
        self.pen = self.make("Pen", "Stationery", 10, 100, 2)
        self.rice = self.make("Rice", "Grocery", 100, 50, 2)
        sales.create_sale([{"product_id": self.pen, "quantity": 4}, {"product_id": self.rice, "quantity": 1}])
        sales.create_sale([{"product_id": self.rice, "quantity": 2}], "Asha", "Card", 10)

    def test_summary(self):
        s = reports.dashboard_summary()
        self.assertEqual((s["bills"], s["units_sold"]), (2, 7))
        self.assertEqual(s["revenue"], 140.0 + 180.0)
        self.assertEqual(s["average_bill"], 160.0)

    def test_category_report(self):
        rows = {r["category"]: (r["units"], r["revenue"]) for r in reports.category_report()}
        self.assertEqual(rows["Grocery"], (3, 300.0))
        self.assertEqual(rows["Stationery"], (4, 40.0))

    def test_top_and_daily(self):
        self.assertEqual(reports.top_products(1)[0]["product_name"], "Pen")
        days = reports.daily_sales(7)
        self.assertEqual(len(days), 7)
        self.assertAlmostEqual(days[-1][1], 320.0)

    def test_exports(self):
        csv_path = exports.export_products_csv(Path(self.tmp.name) / "p.csv")
        self.assertIn("Pen", csv_path.read_text(encoding="utf-8-sig"))
        sales_csv = exports.export_sales_csv(Path(self.tmp.name) / "s.csv")
        self.assertIn("INV-00001", sales_csv.read_text(encoding="utf-8-sig"))
        text = exports.invoice_text(2)
        self.assertIn("GRAND TOTAL", text)
        self.assertIn("Asha", text)


class TestDatabaseSetup(unittest.TestCase):
    def test_creates_db_automatically(self):
        with tempfile.TemporaryDirectory() as d:
            old = database.DB_PATH
            database.set_db_path(Path(d) / "fresh.db")
            try:
                self.assertFalse(database.DB_PATH.exists())
                database.initialize_database()
                self.assertTrue(database.DB_PATH.exists())
                names = {r["name"] for r in database.fetch_all(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                self.assertTrue({"products", "sales", "sale_items", "stock_movements"} <= names)
            finally:
                database.set_db_path(old)

    def test_old_database_is_upgraded(self):
        """A database made by the first starter version must still open."""
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "old.db"
            con = sqlite3.connect(path)
            con.executescript("""
              CREATE TABLE products(product_id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,
                category TEXT NOT NULL,price REAL NOT NULL,quantity INTEGER NOT NULL,reorder_level INTEGER NOT NULL DEFAULT 5);
              CREATE TABLE sales(sale_id INTEGER PRIMARY KEY AUTOINCREMENT,sale_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,total REAL NOT NULL);
              CREATE TABLE sale_items(item_id INTEGER PRIMARY KEY AUTOINCREMENT,sale_id INTEGER NOT NULL,product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,quantity INTEGER NOT NULL,unit_price REAL NOT NULL,line_total REAL NOT NULL);
              CREATE TABLE stock_movements(movement_id INTEGER PRIMARY KEY AUTOINCREMENT,product_id INTEGER NOT NULL,
                movement_type TEXT NOT NULL,quantity INTEGER NOT NULL,note TEXT,movement_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
              INSERT INTO products(name,category,price,quantity,reorder_level) VALUES('Pen','Stationery',10,5,2);
              INSERT INTO sales(total) VALUES(30);
              INSERT INTO sale_items(sale_id,product_id,product_name,quantity,unit_price,line_total) VALUES(1,1,'Pen',3,10,30);
            """)
            con.commit(); con.close()
            old = database.DB_PATH
            database.set_db_path(path)
            try:
                database.initialize_database()
                self.assertEqual(sales.sales_history()[0]["invoice_no"], "INV-00001")
                self.assertEqual(reports.category_report()[0]["category"], "Stationery")
            finally:
                database.set_db_path(old)


class TestDemoData(DbTestCase):
    def test_demo_loads_once(self):
        self.assertTrue(seed.load_demo_data())
        self.assertFalse(seed.load_demo_data())
        s = reports.dashboard_summary()
        self.assertGreater(s["bills"], 5)
        self.assertGreater(s["low_stock"], 0)
        seed.clear_all_data()
        self.assertEqual(inventory.list_products(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
