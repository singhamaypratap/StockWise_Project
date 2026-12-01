"""M3 tests - more input validation cases (written by Member 3)."""
import unittest

from stockwise.validation import ValidationError, clean_text, parse_price, parse_int


class TestMoreValidation(unittest.TestCase):
    def test_name_too_long_is_rejected(self):
        with self.assertRaises(ValidationError):
            clean_text("A" * 100, "Product name", 80)

    def test_price_too_large_is_rejected(self):
        with self.assertRaises(ValidationError):
            parse_price("99999999")

    def test_extra_spaces_are_trimmed(self):
        self.assertEqual(clean_text("  Blue    Pen  ", "Name"), "Blue Pen")

    def test_quantity_with_letters_is_rejected(self):
        with self.assertRaises(ValidationError):
            parse_int("12abc", "Quantity")

    def test_price_with_comma_is_accepted(self):
        self.assertEqual(parse_price("1,250.50"), 1250.5)


if __name__ == "__main__":
    unittest.main()