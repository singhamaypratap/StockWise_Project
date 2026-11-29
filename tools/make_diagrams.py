"""Create the diagrams used in the report and slides (needs Graphviz + matplotlib).
Output: docs/diagrams/*.png   (the PNG files are already included in the project)"""
import html
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))

FONT = "Inter"
HEAD = f'''digraph G {{ rankdir=TB; bgcolor="white"; nodesep=0.35; ranksep=0.32; dpi=170;
node [fontname="{FONT}", fontsize=11, style="filled", color="#4F46E5", fillcolor="#EEF2FF", penwidth=1.3];
edge [fontname="{FONT}", fontsize=10, color="#475569", arrowsize=0.7];
'''
START = 'shape=oval, fillcolor="#0F172A", fontcolor="white", color="#0F172A"'
DEC = 'shape=diamond, margin="0.02,0.02"'
BOX = 'shape=box'
ERR = 'shape=box, fillcolor="#FEE2E2", color="#DC2626"'
OK = 'shape=box, fillcolor="#DCFCE7", color="#16A34A"'
WARN = 'shape=box, fillcolor="#FEF3C7", color="#D97706"'


def dot(name, body, extra=""):
    src = HEAD + extra + body + "\n}"
    with tempfile.NamedTemporaryFile("w", suffix=".dot", delete=False) as f:
        f.write(src)
    subprocess.run(["dot", "-Tpng", f.name, "-o", str(OUT / f"{name}.png")], check=True)
    print("made", name)


# ---------------------------------------------------------------- F1
dot("f1_add_product", f'''
s [label="F1  Add product\\n(button clicked)", {START}];
r [label="Read the 5 form fields", {BOX}];
d1 [label="Name, category\\nnot empty?", {DEC}];
d2 [label="Price number\\n> 0 ?", {DEC}];
d3 [label="Quantity, reorder\\nwhole numbers?", {DEC}];
d4 [label="Duplicate\\nproduct?", {DEC}];
ins [label="INSERT product\\ninto SQLite", {BOX}];
d5 [label="Quantity > 0 ?", {DEC}];
log [label="Log 'Opening stock'\\nmovement", {BOX}];
done [label="Refresh screens\\nSuccess message", {OK}];
e1 [label="Error:\\nempty field", {ERR}];
e2 [label="Error:\\nbad price", {ERR}];
e3 [label="Error:\\nwhole number needed", {ERR}];
e4 [label="Error:\\nalready exists", {ERR}];
s->r->d1; d1->d2 [label="yes"]; d1->e1 [label="no"];
d2->d3 [label="yes"]; d2->e2 [label="no"];
d3->d4 [label="yes"]; d3->e3 [label="no"];
d4->ins [label="no"]; d4->e4 [label="yes"];
ins->d5; d5->log [label="yes"]; d5->done [label="no"]; log->done;
{{rank=same; d1; e1}} {{rank=same; d2; e2}} {{rank=same; d3; e3}} {{rank=same; d4; e4}}
''')

# ---------------------------------------------------------------- F3
dot("f3_stock_control", f'''
s [label="F3  Record stock movement", {START}];
d0 [label="Product chosen\\nand exists?", {DEC}];
d1 [label="Quantity is a whole\\nnumber (>= 1; >= 0 for count)?", {DEC}];
t [label="Movement type?", {DEC}];
i [label="new = current + qty", {BOX}];
o [label="qty <= current ?", {DEC}];
o2 [label="new = current - qty", {BOX}];
a [label="counted != current ?", {DEC}];
a2 [label="new = counted quantity", {BOX}];
u [label="UPDATE product quantity\\nLog movement + balance", {BOX}];
done [label="Refresh screens\\nLow-stock alert if new <= reorder level", {OK}];
e0 [label="Error: choose a product", {ERR}];
e1 [label="Error: invalid quantity", {ERR}];
eo [label="Error: insufficient stock\\n(never negative)", {ERR}];
ea [label="Error: nothing to adjust", {ERR}];
s->d0; d0->d1 [label="yes"]; d0->e0 [label="no"]; d1->t [label="yes"]; d1->e1 [label="no"];
t->i [label="IN"]; t->o [label="OUT"]; t->a [label="ADJUST"];
o->o2 [label="yes"]; o->eo [label="no"]; a->a2 [label="yes"]; a->ea [label="no"];
i->u; o2->u; a2->u; u->done;
''')

# ---------------------------------------------------------------- F4
dot("f4_checkout", f'''
s [label="F4  Checkout", {START}];
d0 [label="Cart empty?", {DEC}];
m [label="Merge duplicate lines\\nCheck discount, payment", {BOX}];
b [label="BEGIN transaction", {BOX}];
d1 [label="All products exist\\nand stock enough?", {DEC}];
c [label="Subtotal, discount, total", {BOX}];
w [label="INSERT sale + items\\n(invoice INV-xxxxx)", {BOX}];
x [label="Deduct stock for each item\\nLog OUT movements", {BOX}];
ok [label="COMMIT\\nShow invoice", {OK}];
e0 [label="Error: cart is empty", {ERR}];
e1 [label="ROLLBACK\\nnot enough stock", {ERR}];
s->d0; d0->e0 [label="yes"]; d0->m [label="no"]; m->b->d1; d1->e1 [label="no"]; d1->c [label="yes"];
c->w->x->ok;
{{rank=same; d0; e0}} {{rank=same; d1; e1}}
''')

# ------------------------------------------------- Activity 3: decomposition
dot("a3_decomposition", f'''
rankdir=TB; node [shape=box, fontsize=10];
root [label="StockWise\\nInventory & Sales System", {START}];
m1 [label="DASHBOARD & NAVIGATION  (M1)\\n- KPI cards\\n- 7-day sales chart\\n- restock list\\n- sidebar, status bar", fillcolor="#E0E7FF"];
m2 [label="PRODUCTS & DATABASE  (M2)\\n- add / view / edit / delete\\n- SQLite tables\\n- safe delete rule\\n- inventory value", fillcolor="#DCFCE7", color="#16A34A"];
m3 [label="SEARCH & VALIDATION  (M3)\\n- name / category search\\n- category + low-stock filter\\n- parse numbers & text\\n- friendly messages", fillcolor="#FEF3C7", color="#D97706"];
m4 [label="STOCK CONTROL & MODELS  (M4)\\n- stock in / out / adjust\\n- movement history\\n- low-stock alerts\\n- Product & Cart classes", fillcolor="#FCE7F3", color="#DB2777"];
m5 [label="BILLING & REPORTS  (M5)\\n- cart, discount, checkout\\n- invoices & history\\n- category / top-product reports\\n- CSV export", fillcolor="#CFFAFE", color="#0891B2"];
root->m1; root->m2; root->m3; root->m4; root->m5;
''', extra="")

# ------------------------------------------------- Activity 5: decision tree
dot("a5_decision_tree", f'''
s [label="Sale request:\\nN units of product P", {START}];
d1 [label="P in catalogue?\\n(valid product ID)", {DEC}];
d2 [label="N is a whole number\\nand N >= 1 ?", {DEC}];
d3 [label="Stock >= N + units\\nalready in cart ?", {DEC}];
add [label="Add to cart\\n(merge with existing line)", {BOX}];
d4 [label="Discount between\\n0 and 100 % ?", {DEC}];
d5 [label="Stock after sale\\n<= reorder level ?", {DEC}];
sellow [label="Sell + show product as\\nLOW STOCK", {WARN}];
sell [label="Sell normally", {OK}];
e1 [label="Refuse: invalid product", {ERR}];
e2 [label="Refuse: bad quantity", {ERR}];
e3 [label="Refuse: not enough stock", {ERR}];
e4 [label="Refuse: bad discount", {ERR}];
s->d1; d1->e1 [label="no"]; d1->d2 [label="yes"]; d2->e2 [label="no"]; d2->d3 [label="yes"];
d3->e3 [label="no"]; d3->add [label="yes"]; add->d4; d4->e4 [label="no"]; d4->d5 [label="yes"];
d5->sellow [label="yes"]; d5->sell [label="no"];
{{rank=same; d1; e1}} {{rank=same; d2; e2}} {{rank=same; d3; e3}} {{rank=same; d4; e4}}
''')

# ------------------------------------------------- Activity 6: class diagram
def cls(name, title, attrs, methods, colour):
    rows = "".join(f'<TR><TD ALIGN="LEFT">{html.escape(a)}</TD></TR>' for a in attrs)
    meths = "".join(f'<TR><TD ALIGN="LEFT">{html.escape(m)}</TD></TR>' for m in methods)
    return (f'{name} [shape=plain, label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" COLOR="{colour}">'
            f'<TR><TD BGCOLOR="{colour}"><FONT COLOR="white"><B>{title}</B></FONT></TD></TR>{rows}'
            f'{("<HR/>" + meths) if meths else ""}</TABLE>>, fontname="{FONT}", fontsize=10];\n')


body = ""
body += cls("Product", "Product", ["product_id: int", "name: str", "category: str", "price: float", "quantity: int", "reorder_level: int"],
            ["stock_value -> float", "is_low_stock -> bool", "status -> str"], "#4F46E5")
body += cls("CartLine", "CartLine", ["product_id: int", "name: str", "unit_price: float", "quantity: int"],
            ["line_total -> float"], "#0891B2")
body += cls("Cart", "Cart", ["lines: list[CartLine]"],
            ["add(product, qty)", "remove(product_id)", "clear()", "subtotal -> float", "units -> int"], "#0891B2")
body += cls("Sale", "Sale / Invoice (DB row)", ["sale_id, invoice_no", "sale_date, customer", "payment_method", "subtotal, discount, total"],
            ["created by sales.create_sale()"], "#16A34A")
body += cls("Item", "SaleItem (DB row)", ["sale_id, product_id", "quantity, unit_price", "line_total, category"], [], "#16A34A")
body += cls("Move", "StockMovement (DB row)", ["product_id", "movement_type  IN/OUT/ADJUST", "quantity, balance_after", "note, movement_date"],
            ["written by inventory.py"], "#D97706")
body += '''Cart -> CartLine [label=" 1 .. *", arrowhead=diamond];
CartLine -> Product [label=" refers to", style=dashed];
Cart -> Sale [label=" checkout creates", style=dashed];
Sale -> Item [label=" 1 .. *", arrowhead=diamond];
Item -> Product [label=" sells", style=dashed];
Product -> Move [label=" history  1 .. *", arrowhead=diamond];
'''
dot("a6_class_diagram", body, extra="rankdir=LR; nodesep=0.5; ranksep=0.7;\n")

# ----------------------------------------------- wireframes (matplotlib)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams["font.family"] = "Inter"
fig, axes = plt.subplots(2, 3, figsize=(13, 6.6))
titles = ["1  Dashboard", "2  Products", "3  Stock Control", "4  Billing", "5  Invoice History", "6  Reports"]


def box(ax, x, y, w, h, label="", fc="#F8FAFC", ec="#94A3B8", fs=6.5, bold=False, color="#334155", ha="center"):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=0.8))
    if label:
        ax.text(x + (w / 2 if ha == "center" else 1.2), y + h / 2, label, ha=ha, va="center", fontsize=fs,
                color=color, fontweight="bold" if bold else "normal")


def frame(ax, title, nav):
    ax.set_xlim(0, 100); ax.set_ylim(0, 62); ax.axis("off"); ax.invert_yaxis()
    ax.set_title(title, fontsize=10, fontweight="bold", loc="left", color="#0F172A")
    box(ax, 0, 0, 100, 62, fc="#F4F6FB")
    box(ax, 0, 0, 17, 62, fc="#0F172A", ec="#0F172A")
    ax.text(2, 5, "STOCKWISE", color="white", fontsize=6.5, fontweight="bold")
    for i, n in enumerate(["Dashboard", "Products", "Stock", "Billing", "Invoices", "Reports"]):
        active = i == nav
        box(ax, 1.5, 11 + i * 6.5, 14, 5, n, fc="#4F46E5" if active else "#0F172A", ec="#0F172A" if not active else "#4F46E5",
            fs=5.5, color="white")
    box(ax, 17, 55, 83, 7, "status bar: success / error messages", fc="#DCFCE7", ec="#DCFCE7", fs=5.5, color="#166534")


def kpis(ax, y=9, n=5, x0=20, total=78):
    w = (total - (n - 1) * 1.5) / n
    for i in range(n):
        box(ax, x0 + i * (w + 1.5), y, w, 9, "KPI", fc="white", fs=6)


for ax, t, nav in zip(axes.flat, titles, range(6)):
    frame(ax, t, nav)
a = axes.flat
# 1 dashboard
box(a[0], 20, 2, 40, 4, "Dashboard", fc="#F4F6FB", ec="#F4F6FB", fs=8, bold=True, ha="left")
kpis(a[0]); box(a[0], 20, 21, 46, 28, "Sales - last 7 days\n(bar chart)", fc="white"); box(a[0], 68, 21, 30, 28, "Restock list", fc="white"); box(a[0], 20, 50, 78, 4.5, "Recent invoices", fc="white", fs=5.5)
# 2 products
box(a[1], 20, 2, 40, 4, "Products", fc="#F4F6FB", ec="#F4F6FB", fs=8, bold=True, ha="left")
box(a[1], 20, 9, 24, 44, "Form:\nname\ncategory\nprice\nquantity\nreorder\n[Add][Update]\n[Delete][Clear]", fc="white")
box(a[1], 46, 9, 52, 6, "Search  |  Category v  |  Low only  |  Export", fc="white", fs=5.5); box(a[1], 46, 17, 52, 30, "Product table\n(ID, name, category, price, qty, reorder, value, status)", fc="white", fs=5.5); box(a[1], 46, 48, 52, 5, "Total inventory value", fc="white", fs=5.5)
# 3 stock
box(a[2], 20, 2, 40, 4, "Stock Control", fc="#F4F6FB", ec="#F4F6FB", fs=8, bold=True, ha="left")
box(a[2], 20, 9, 28, 24, "Record movement:\nproduct v\n( ) In ( ) Out ( ) Adjust\nquantity, note\n[Record]", fc="white"); box(a[2], 20, 35, 28, 18, "Low-stock alerts", fc="white"); box(a[2], 50, 9, 48, 44, "Stock movement history\n(date, product, type, change, balance, note)", fc="white")
# 4 billing
box(a[3], 20, 2, 40, 4, "Billing", fc="#F4F6FB", ec="#F4F6FB", fs=8, bold=True, ha="left")
box(a[3], 20, 9, 38, 44, "1. Select product\nsearch  [......]\nproduct list\nqty [1]  [Add to cart]", fc="white"); box(a[3], 60, 9, 38, 44, "2. Cart & checkout\ncart lines\ncustomer | payment | discount\nSubtotal / Discount / TOTAL\n[Checkout & invoice]", fc="white")
# 5 invoices
box(a[4], 20, 2, 40, 4, "Invoice History", fc="#F4F6FB", ec="#F4F6FB", fs=8, bold=True, ha="left")
box(a[4], 20, 9, 46, 44, "Search  [Export CSV]\nInvoice table\n(no, date, customer,\npayment, units, total)", fc="white"); box(a[4], 68, 9, 30, 44, "Invoice details\n(text invoice)\n[Save as text]", fc="white")
# 6 reports
box(a[5], 20, 2, 40, 4, "Reports & Analytics", fc="#F4F6FB", ec="#F4F6FB", fs=8, bold=True, ha="left")
kpis(a[5], n=4); box(a[5], 20, 21, 38, 15, "Revenue by category", fc="white"); box(a[5], 60, 21, 38, 15, "Top-selling products", fc="white"); box(a[5], 20, 37, 38, 16, "Category-wise sales table", fc="white"); box(a[5], 60, 37, 38, 16, "Inventory statistics", fc="white")
fig.suptitle("StockWise screen wireframes (design sketches - real screenshots are in Section 6)", fontsize=10, y=0.995, color="#475569")
fig.tight_layout()
fig.savefig(OUT / "wireframes.png", dpi=150)
print("made wireframes")

# --------------------------------------- Activity 7: data story chart (demo data)
import tempfile as _t
from stockwise import database, seed, reports
tmp = _t.TemporaryDirectory()
database.set_db_path(Path(tmp.name) / "story.db")
database.initialize_database()
seed.load_demo_data()
cats = reports.category_report()
daily = reports.daily_sales(14)
summary = reports.dashboard_summary()
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 3.6), gridspec_kw={"width_ratios": [1, 1.25]})
labels = [c["category"] for c in cats][::-1]
vals = [c["revenue"] for c in cats][::-1]
ax1.barh(labels, vals, color=["#4F46E5" if i == len(vals) - 1 else "#C7D2FE" for i in range(len(vals))])
ax1.set_title("Revenue by category (demo data)", fontsize=10, loc="left")
for i, v in enumerate(vals):
    ax1.text(v, i, f"  ₹{v:,.0f}", va="center", fontsize=8)
ax1.spines[["top", "right"]].set_visible(False); ax1.set_xlim(0, max(vals) * 1.25)
ax2.bar([d[0] for d in daily], [d[1] for d in daily], color="#4F46E5")
ax2.set_title("Daily revenue, last 14 days (demo data)", fontsize=10, loc="left")
ax2.tick_params(axis="x", rotation=60, labelsize=7); ax2.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "a7_story.png", dpi=150)
import json
(ROOT / "docs" / "demo_story.json").write_text(json.dumps({
    "summary": summary, "categories": [dict(c) for c in cats]}, indent=2, default=str))
print("made a7 story", summary["revenue"])
