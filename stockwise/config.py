"""Application-wide settings (kept in one place so they are easy to change)."""
import os
import sys
from pathlib import Path

APP_NAME = "StockWise"
CURRENCY = "₹"          # Indian Rupee sign
STORE_NAME = "StockWise Demo Store"
PAYMENT_METHODS = ("Cash", "UPI", "Card", "Net banking")


def app_folder() -> Path:
    """Folder that holds the database. Works for normal runs and PyInstaller EXE."""
    if getattr(sys, "frozen", False):          # running as a packaged .exe
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


# The STOCKWISE_DB environment variable lets tests/screenshots use a separate DB.
DEFAULT_DB_PATH = Path(os.environ.get("STOCKWISE_DB", app_folder() / "stockwise.db"))


def money(value) -> str:
    """Format a number as money, e.g. 1234.5 -> '₹1,234.50'."""
    return f"{CURRENCY}{float(value):,.2f}"
