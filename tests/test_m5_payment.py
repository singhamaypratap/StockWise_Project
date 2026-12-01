"""M5 tests - new payment method (written by Member 5)."""
import unittest

from stockwise import inventory, sales
from stockwise.validation import ValidationError
from tests.test_logic import DbTestCase


class TestNetBanking(DbTestCase):
    def test_net_banking_payment_is_accepted(self):
        pid = inventory.add_product("Pen", "Stationery", 10, 5, 2)
        sid = sales.create_sale([{"product_id": pid, "quantity": 1}], payment_method="Net banking")
        self.assertEqual(sales.get_invoice(sid)[0]["payment_method"], "Net banking")

    def test_unknown_payment_is_still_rejected(self):
        pid = inventory.add_product("Pen", "Stationery", 10, 5, 2)
        with self.assertRaises(ValidationError):
            sales.create_sale([{"product_id": pid, "quantity": 1}], payment_method="Barter")


if __name__ == "__main__":
    unittest.main()