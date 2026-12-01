"""M4 tests - stock control edge cases (written by Member 4)."""
import unittest

from stockwise import inventory
from stockwise.validation import ValidationError
from tests.test_logic import DbTestCase


class TestStockEdgeCases(DbTestCase):
    def setUp(self):
        super().setUp()
        self.pid = inventory.add_product("Pen", "Stationery", 10, 5, 2)

    def test_stock_in_zero_is_rejected(self):
        with self.assertRaises(ValidationError):
            inventory.adjust_stock(self.pid, "IN", 0)

    def test_unknown_movement_type_is_rejected(self):
        with self.assertRaises(ValidationError):
            inventory.adjust_stock(self.pid, "STEAL", 1)

    def test_removing_exact_stock_gives_zero_and_out_of_stock(self):
        inventory.adjust_stock(self.pid, "OUT", 5)
        self.assertEqual(inventory.get_product(self.pid).status, "Out of stock")

    def test_low_stock_status_at_reorder_level(self):
        inventory.adjust_stock(self.pid, "OUT", 3)      # 5 -> 2 = reorder level
        self.assertEqual(inventory.get_product(self.pid).status, "Low stock")


if __name__ == "__main__":
    unittest.main()