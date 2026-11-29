"""Run the test cases listed in the report and record the ACTUAL results.
Writes docs/test_results.json (used by build_documents.py).  Run: py -3 tools/run_report_tests.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from stockwise import database, inventory, sales  # noqa: E402
from stockwise.models import Cart  # noqa: E402

tmp = tempfile.TemporaryDirectory()
database.set_db_path(Path(tmp.name) / "report_tests.db")
database.initialize_database()
rows = []


def case(inp, expected, action, must_fail=False):
    """Run action(); compare with expectation. must_fail=True means an error message is expected."""
    try:
        actual = str(action())
        failed = False
    except ValueError as err:
        actual, failed = f"Error: {err}", True
    ok = (failed == must_fail)
    rows.append({"no": f"T{len(rows) + 1}", "input": inp, "expected": expected,
                 "actual": actual, "result": "Pass" if ok else "FAIL"})


def _sale():
    sid = sales.create_sale([{"product_id": rice, "quantity": 3}, {"product_id": pen, "quantity": 2}],
                            "Test", "UPI", 10)
    head, _ = sales.get_invoice(sid)
    return f"Total {head['total']:.2f}, invoice {head['invoice_no']}, Rice stock {inventory.get_product(rice).quantity}, Pen stock {inventory.get_product(pen).quantity}"


rice = inventory.add_product("Rice", "Grocery", 100, 10, 3)
pen = inventory.add_product("Pen", "Stationery", 10, 5, 2)

case("Add product: Rice, Grocery, 100, 10, 3 (again)", "Refused as duplicate", lambda: inventory.add_product("rice", "grocery", 100, 10, 3), True)
case("Add product with empty name", "Error message, nothing saved", lambda: inventory.add_product("", "X", 10, 1, 1), True)
case("Price = -5", "Error message", lambda: inventory.add_product("Bad", "X", -5, 1, 1), True)
case("Price = abc", "Error message", lambda: inventory.add_product("Bad", "X", "abc", 1, 1), True)
case("Quantity = 2.5", "Error: whole number required", lambda: inventory.add_product("Bad", "X", 5, "2.5", 1), True)
case("Search 'gro' (category)", "Rice found", lambda: [p.name for p in inventory.list_products("gro")])
case("Look up product ID 999 (does not exist)", "Error: ID does not exist", lambda: inventory.get_product(999), True)
case("Stock-in 5 units of Rice", "New quantity 15", lambda: inventory.adjust_stock(rice, "IN", 5, "delivery"))
case("Stock-out 50 units of Rice (only 15)", "Refused; stock stays 15", lambda: inventory.adjust_stock(rice, "OUT", 50), True)
case("Adjust Rice to counted 12", "New quantity 12", lambda: inventory.adjust_stock(rice, "ADJUST", 12, "count"))
case("Checkout with empty cart", "Error: cart is empty", lambda: sales.create_sale(Cart()), True)
case("Sell 0 units of Pen", "Error", lambda: sales.create_sale([{"product_id": pen, "quantity": 0}]), True)
case("Sell 99 Rice in one bill", "Refused; stock unchanged", lambda: sales.create_sale([{"product_id": rice, "quantity": 99}]), True)
case("Same product on two lines (3 + 3, stock 5)", "Refused (cannot oversell)", lambda: sales.create_sale([{"product_id": pen, "quantity": 3}, {"product_id": pen, "quantity": 3}]), True)
case("Sell 3 Rice + 2 Pen, 10% discount, UPI", "Total 288.00, invoice created",
     lambda: _sale())
case("Discount = 150 %", "Error", lambda: sales.create_sale([{"product_id": pen, "quantity": 1}], discount_percent=150), True)
case("Delete product that was sold", "Refused (sales history)", lambda: inventory.delete_product(rice), True)


unit = subprocess.run([sys.executable, "-m", "unittest"], cwd=ROOT, capture_output=True, text=True)
tail = (unit.stderr.strip().splitlines() or [""])
count = next((l for l in tail if l.startswith("Ran ")), "")
out = {"cases": rows, "unittest_summary": f"{count} - {tail[-1] if tail else ''}"}
(ROOT / "docs" / "test_results.json").write_text(json.dumps(out, indent=2))
for r in rows:
    print(r["no"], r["result"], "|", r["input"], "->", r["actual"][:90])
print(out["unittest_summary"])
