"""M2 tests - database structure (written by Member 2)."""
import sqlite3
import unittest

from stockwise import database
from tests.test_logic import DbTestCase


class TestDatabaseStructure(DbTestCase):
    def test_all_four_tables_exist(self):
        names = {r["name"] for r in database.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")}
        for table in ("products", "sales", "sale_items", "stock_movements"):
            self.assertIn(table, names)

    def test_indexes_are_created(self):
        names = {r["name"] for r in database.fetch_all("SELECT name FROM sqlite_master WHERE type='index'")}
        self.assertIn("idx_items_sale", names)
        self.assertIn("idx_moves_product", names)

    def test_database_itself_blocks_negative_quantity(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with database.connect() as con:
                con.execute("INSERT INTO products(name,category,price,quantity,reorder_level) "
                            "VALUES('x','y',1,-5,1)")


if __name__ == "__main__":
    unittest.main()
