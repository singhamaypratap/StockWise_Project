"""Input validation helpers (Member 3 - Search, Validation & Decision Logic).

Every value typed by the user arrives here as TEXT.  Each function either
returns a clean Python value or raises ValidationError with a message that a
shop owner can understand.  The UI simply shows that message.
"""
import math
import re

MAX_PRICE = 1_000_000
MAX_QTY = 1_000_000
_INT_PATTERN = re.compile(r"^[+-]?\d+$")


class ValidationError(ValueError):
    """Raised when user input is not acceptable."""


def clean_text(value, label, max_len=60):
    """Trim spaces; reject empty or very long text."""
    text = " ".join(str(value if value is not None else "").split())
    if not text:
        raise ValidationError(f"{label} cannot be empty.")
    if len(text) > max_len:
        raise ValidationError(f"{label} must be at most {max_len} characters.")
    return text


def optional_text(value, max_len=60):
    text = " ".join(str(value if value is not None else "").split())
    if len(text) > max_len:
        raise ValidationError(f"Text must be at most {max_len} characters.")
    return text


def parse_int(value, label, minimum=0, maximum=MAX_QTY):
    """Whole number between minimum and maximum."""
    if isinstance(value, bool):
        raise ValidationError(f"{label} must be a whole number.")
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value if value is not None else "").strip()
    if text == "":
        raise ValidationError(f"{label} cannot be empty.")
    if not _INT_PATTERN.match(text):
        raise ValidationError(f"{label} must be a whole number (for example 5), not '{text}'.")
    number = int(text)
    if number < 0 and minimum >= 0:
        raise ValidationError(f"{label} cannot be negative.")
    if number < minimum:
        if minimum == 1:
            raise ValidationError(f"{label} must be at least 1.")
        raise ValidationError(f"{label} must be at least {minimum}.")
    if number > maximum:
        raise ValidationError(f"{label} is too large (maximum {maximum:,}).")
    return number


def parse_price(value, label="Unit price"):
    """Positive money amount with at most 2 decimals kept."""
    text = str(value if value is not None else "").strip().replace(",", "")
    if text == "":
        raise ValidationError(f"{label} cannot be empty.")
    try:
        number = float(text)
    except ValueError:
        raise ValidationError(f"{label} must be a number (for example 49.50), not '{text}'.")
    if not math.isfinite(number):
        raise ValidationError(f"{label} must be a real number.")
    if number < 0:
        raise ValidationError(f"{label} cannot be negative.")
    if number == 0:
        raise ValidationError(f"{label} must be greater than zero.")
    if number > MAX_PRICE:
        raise ValidationError(f"{label} is too large (maximum {MAX_PRICE:,}).")
    return round(number, 2)


def parse_percent(value, label="Discount"):
    """Number between 0 and 100 (blank means 0)."""
    text = str(value if value is not None else "").strip()
    if text == "":
        return 0.0
    try:
        number = float(text)
    except ValueError:
        raise ValidationError(f"{label} must be a number between 0 and 100.")
    if not math.isfinite(number) or number < 0 or number > 100:
        raise ValidationError(f"{label} must be between 0 and 100 percent.")
    return round(number, 2)


def parse_product_id(value):
    """Product IDs are positive whole numbers (existence is checked in inventory.py)."""
    return parse_int(value, "Product ID", minimum=1, maximum=10**9)


def validate_product(name, category, price, quantity, reorder_level):
    """Validate all product form fields together -> clean tuple."""
    return (
        clean_text(name, "Product name", 80),
        clean_text(category, "Category", 40),
        parse_price(price),
        parse_int(quantity, "Quantity"),
        parse_int(reorder_level, "Reorder level"),
    )


def like_pattern(search):
    """Make a safe SQL LIKE pattern (so '%' and '_' typed by users are literal)."""
    text = str(search or "").strip()
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"
