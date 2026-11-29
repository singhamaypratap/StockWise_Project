"""Activity 4 evidence: how data organisation changes speed.
Looks up 200 product IDs among 100,000 products using (a) a plain list,
(b) a dictionary keyed by ID, (c) an SQLite PRIMARY KEY.  Run: py -3 tools/efficiency_demo.py
The numbers depend on your computer - run it on your laptop and use YOUR numbers."""
import json
import random
import sqlite3
import time
from pathlib import Path

N, LOOKUPS = 100_000, 200
products = [(i, f"Item {i}", i % 50) for i in range(1, N + 1)]
targets = random.Random(1).sample(range(1, N + 1), LOOKUPS)

t = time.perf_counter()
for target in targets:
    next(p for p in products if p[0] == target)
list_ms = (time.perf_counter() - t) * 1000

by_id = {p[0]: p for p in products}
t = time.perf_counter()
for target in targets:
    by_id[target]
dict_ms = (time.perf_counter() - t) * 1000

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE p(product_id INTEGER PRIMARY KEY, name TEXT, cat INT)")
con.executemany("INSERT INTO p VALUES(?,?,?)", products)
t = time.perf_counter()
for target in targets:
    con.execute("SELECT * FROM p WHERE product_id=?", (target,)).fetchone()
sql_ms = (time.perf_counter() - t) * 1000

result = {"products": N, "lookups": LOOKUPS, "list_ms": round(list_ms, 1),
          "dict_ms": round(dict_ms, 3), "sqlite_ms": round(sql_ms, 2)}
print(result)
print(f"List search is about {list_ms / max(sql_ms, 0.001):,.0f}x slower than the SQLite key lookup.")
out = Path(__file__).resolve().parent.parent / "docs" / "efficiency_results.json"
out.write_text(json.dumps(result, indent=2))
