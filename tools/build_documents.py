"""Build the university project report (DOCX) from the real project facts.

    py -3 tools/build_documents.py

Reads  team_info.json  (names, roll numbers, user tests ...),
       screenshots/*.png (made by CAPTURE_SCREENSHOTS.bat),
       docs/test_results.json, docs/efficiency_results.json, docs/diagrams/*.png
Anything not filled in appears as a YELLOW placeholder - nothing is invented.
Needs:  pip install python-docx   (BUILD_DOCUMENTS.bat does this for you)
"""
import inspect
import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_COLOR_INDEX, WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from stockwise import inventory, models, sales, validation  # noqa: E402

DIAG = ROOT / "docs" / "diagrams"
SHOTS = ROOT / "screenshots"
INFO = json.loads((ROOT / "team_info.json").read_text(encoding="utf-8"))
TESTS = json.loads((ROOT / "docs" / "test_results.json").read_text(encoding="utf-8"))
EFF = json.loads((ROOT / "docs" / "efficiency_results.json").read_text(encoding="utf-8"))
STORY = json.loads((ROOT / "docs" / "demo_story.json").read_text(encoding="utf-8"))
OUT = ROOT / "StockWise_Project_File.docx"

INDIGO = RGBColor(0x4F, 0x46, 0xE5)
DARK = RGBColor(0x0F, 0x17, 0x2A)
GREY = RGBColor(0x64, 0x74, 0x8B)
placeholders_used = []

FEATURES = [  # id, name, what it does, member index (0-4), main Python function(s)
    ("F1", "Product management", "Add, view, edit and delete products (ID, name, category, unit price, quantity, reorder level). Total inventory value. Products with sales history cannot be deleted.", 1, "inventory.add_product, update_product, delete_product"),
    ("F2", "Search & filter", "Live search by product name or category, category drop-down, 'low stock only' filter. Used on Products and Billing screens.", 2, "inventory.list_products"),
    ("F3", "Stock control", "Stock-in, stock-out and 'adjust to counted quantity'. Full movement history with balance. Low-stock alerts. Stock can never go below zero.", 3, "inventory.adjust_stock, movement_history"),
    ("F4", "Sales & billing", "Pick products, add to cart, line and bill totals, discount, payment method, stock check, invoice number, automatic stock deduction, invoice pop-up.", 4, "models.Cart.add, sales.create_sale"),
    ("F5", "Dashboard & navigation", "Sidebar navigation, KPI cards (products, revenue, low stock, units sold, inventory value), 7-day sales chart, restock list, recent invoices, status bar.", 0, "reports.dashboard_summary, StockWiseApp.show"),
    ("F6", "Reports & invoice history", "Revenue, bills, units, average bill; revenue by category; top products; inventory statistics; searchable invoice history; CSV export; invoice saved as text file.", 4, "reports.category_report, sales.sales_history, exports.*"),
    ("F7", "Input validation", "Rejects empty fields, text where numbers are needed, negative or zero prices/quantities, invalid product IDs, empty cart, insufficient stock; shows clear messages.", 2, "validation.parse_int, parse_price, validate_product"),
    ("F8", "SQLite storage", "Database created automatically on first launch. Tables: products, sales, sale_items, stock_movements. All-or-nothing transactions.", 1, "database.initialize_database, connect"),
]
ACTS = ["A3", "A4", "A5", "A6", "A7"]
COLS = ACTS + [f[0] for f in FEATURES] + ["UI", "Test", "PPT"]
HEAD = {"A3": "Act 3", "A4": "Act 4", "A5": "Act 5", "A6": "Act 6", "A7": "Act 7", "Test": "Testing"}
LED = {0: ["A3", "F5", "UI"], 1: ["A4", "F1", "F8"], 2: ["A5", "F2", "F7"], 3: ["A6", "F3", "PPT"], 4: ["A7", "F4", "F6", "Test"]}
HELPED = {0: ["A4", "A7", "F1", "PPT"], 1: ["A3", "A5", "F2", "PPT"], 2: ["A4", "A6", "F3", "UI", "Test"], 3: ["A5", "A7", "F4", "Test"], 4: ["A3", "A6", "F5"]}


# ---------------------------------------------------------------- helpers
def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def borders(table, colour="CBD5E1", size=4):
    tbl = table._tbl
    pr = tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(size)); e.set(qn("w:color"), colour)
        b.append(e)
    pr.append(b)


def cell_margins(table, top=40, bottom=40, left=70, right=70):
    pr = table._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa")
        m.append(e)
    pr.append(m)


def is_placeholder(text):
    return "[FILL" in str(text)


def put(par, text, size=9, bold=False, italic=False, colour=None, font=None):
    """Add text; any '[FILL...]' text is highlighted yellow."""
    run = par.add_run(str(text))
    run.font.size = Pt(size); run.bold = bold; run.italic = italic
    if font:
        run.font.name = font
        run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if colour is not None:
        run.font.color.rgb = colour
    if is_placeholder(text):
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        placeholders_used.append(str(text)[:50])
    return run


def para(doc_or_cell, text="", size=9, bold=False, italic=False, colour=None, after=3, before=0, align=None, keep=False):
    p = doc_or_cell.add_paragraph()
    p.paragraph_format.space_after = Pt(after); p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.line_spacing = 1.08
    if keep:
        p.paragraph_format.keep_with_next = True
    if align:
        p.alignment = align
    if text:
        put(p, text, size, bold, italic, colour)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    put(p, text, 14 if level == 1 else 10.5, True, colour=DARK if level == 1 else INDIGO)
    if level == 1:
        pPr = p._p.get_or_add_pPr()
        bd = OxmlElement("w:pBdr")
        bt = OxmlElement("w:bottom")
        bt.set(qn("w:val"), "single"); bt.set(qn("w:sz"), "8"); bt.set(qn("w:space"), "1"); bt.set(qn("w:color"), "4F46E5")
        bd.append(bt); pPr.append(bd)
    return p


def bullet(doc, text, size=9):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5); p.paragraph_format.first_line_indent = Cm(-0.35)
    p.paragraph_format.space_after = Pt(1.5)
    put(p, "•  " + text, size)
    return p


def table(doc, header, rows, widths, size=8, head_fill="E0E7FF", align_center_from=None):
    t = doc.add_table(rows=1, cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    borders(t); cell_margins(t)
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        shade(c, head_fill); c.width = Cm(widths[i])
        c.paragraphs[0].paragraph_format.space_after = Pt(0)
        c.paragraphs[0].paragraph_format.keep_with_next = True
        put(c.paragraphs[0], h, size, True, colour=DARK)
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].width = Cm(widths[i])
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            if align_center_from is not None and i >= align_center_from:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            put(p, v, size)
            if is_placeholder(v):
                shade(cells[i], "FEF9C3")
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)
    for row in t.rows:                       # keep each row on one page
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); trPr.append(cs)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code_block(doc, code, size=6.8):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t, "E2E8F0"); cell_margins(t, 50, 50, 100, 100)
    t.autofit = False
    t.columns[0].width = Cm(17.6)
    c = t.rows[0].cells[0]
    c.width = Cm(17.6); shade(c, "F1F5F9")
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
    run = p.add_run(code.rstrip("\n"))
    run.font.name = "Consolas"; run._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    run.font.size = Pt(size)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def figure(doc, path, width_cm, caption, centre=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if centre else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(1); p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    para(doc, caption, 8, italic=True, colour=GREY, after=5, align=WD_ALIGN_PARAGRAPH.CENTER)


def source_of(obj, max_lines=60):
    """Real source code of a function/method, without its docstring, blank lines kept minimal."""
    import ast
    import textwrap
    src = textwrap.dedent(inspect.getsource(obj))
    tree = ast.parse(src)
    fn = tree.body[0]
    lines = src.splitlines()
    first = fn.body[0]
    if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) and isinstance(first.value.value, str):
        del lines[first.lineno - 1:first.end_lineno]
    lines = [l for l in lines if l.strip()]
    return "\n".join(lines[:max_lines])


def screenshot_grid(doc, items, cols=3, width=5.7, height=3.55):
    """Real screenshots if present, otherwise a labelled yellow placeholder."""
    rows = (len(items) + cols - 1) // cols
    t = doc.add_table(rows=rows, cols=cols)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell_margins(t, 20, 20, 40, 40)
    for idx, (fname, caption) in enumerate(items):
        c = t.rows[idx // cols].cells[idx % cols]
        c.width = Cm(17.6 / cols)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        path = SHOTS / f"{fname}.png"
        if path.exists():
            p.add_run().add_picture(str(path), width=Cm(width))
        else:
            shade(c, "FEF9C3")
            put(p, f"\n[FILL: real screenshot {fname}.png]\n(run CAPTURE_SCREENSHOTS.bat)\n", 7)
            for _ in range(3):
                p.add_run("\n")
            placeholders_used.append(f"screenshot {fname}")
        cp = c.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_after = Pt(3)
        put(cp, caption, 7, italic=True, colour=GREY)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def member(i, key):
    return INFO["members"][i].get(key, "[FILL]")


def member_label(i):
    name = member(i, "name")
    return name if not is_placeholder(name) else f"[FILL: Member {i + 1}]"


# ------------------------------------------------------------------ build
def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(1.7)
    sec.top_margin, sec.bottom_margin = Cm(1.5), Cm(1.5)
    st = doc.styles["Normal"]
    st.font.name = "Calibri"; st.font.size = Pt(9)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    # footer with page number
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    put(fp, "StockWise - Project File - 2026CSAE100, G26 - Bennett University - page ", 7.5, colour=GREY)
    r = fp.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text
        r._r.append(el)
    r.font.size = Pt(7.5)

    # ===== 1. TITLE PAGE =====
    heading(doc, "1. Title Page")
    p = para(doc, "", after=0)
    put(p, "StockWise", 30, True, colour=DARK)
    para(doc, "Inventory & Sales Management System for Small Retail Shops", 13, colour=INDIGO, after=6)
    table(doc, ["Item", "Details"], [
        ["Project", "StockWise - Inventory & Sales Management System (Project No. 5)"],
        ["Team name", INFO["team_name"]],
        ["Course", "Computational Thinking and Programming - 2026CSAE100, Lecture Group G26"],
        ["Faculty", "Dr. Shakti Sharma"],
        ["University", "Bennett University - Milestone 2 / Final Project Submission"],
        ["GitHub repository", INFO["repo_url"]],
        ["Technology", "Python 3, Tkinter (GUI), SQLite (database), object-oriented programming"],
        ["Team leader", f"{member_label(0)} (Member 1) - integration, dashboard, navigation, Activity 3"],
    ], [3.6, 14.0], 8.5)
    rows = []
    roles = ["Team Leader", "Member", "Member", "Member", "Member"]
    for i in range(5):
        rows.append([str(i + 1), member(i, "name"), member(i, "roll"), member(i, "github"), roles[i]])
    table(doc, ["#", "Name", "Roll number", "GitHub username", "Role"], rows, [0.8, 5.6, 3.4, 4.6, 3.2], 8.5)
    para(doc, "Changes since Milestone 1", 9.5, True, after=2)
    put(para(doc, "", after=2), INFO["milestone1_changes"], 9)

    # ===== 2. PROBLEM STATEMENT =====
    heading(doc, "2. Problem Statement and Users")
    para(doc, "Small retail shops often track stock in notebooks or loose spreadsheets. Products run out unnoticed, bills are added up by hand "
              "and the owner cannot easily see what sells best. StockWise gives a shopkeeper one simple desktop program to manage products, "
              "stock, sales, billing and reports in one place.", 9.5, after=4)
    p = para(doc, "", after=2)
    put(p, "Where we saw the problem: ", 9.5, True)
    put(p, INFO["problem_seen"], 9.5)
    p = para(doc, "", after=2)
    put(p, "Users: ", 9.5, True)
    put(p, "(1) the shop owner/manager, who watches stock levels and reports; (2) the billing counter staff, who create invoices quickly; "
           "(3) a store-room helper, who records goods received or removed.", 9.5)
    p = para(doc, "", after=2)
    put(p, "Changes from Milestone 1: ", 9.5, True)
    put(p, INFO["milestone1_changes"], 9.5)

    # ===== 3. FEATURES =====
    heading(doc, "3. Features")
    rows = [[f[0], f[1], f[2], f[4], member_label(f[3])] for f in FEATURES]
    table(doc, ["No.", "Feature", "What it does", "Python function(s)", "Made by"], rows, [0.9, 2.5, 7.1, 4.2, 2.9], 7.8)
    para(doc, "Activity 3 - problem decomposition: the whole project was broken into five modules (Figure 1), and each feature above into the small Python function(s) that do it.", 9, after=2)
    figure(doc, DIAG / "a3_decomposition.png", 15.0, "Figure 1 - Decomposition of StockWise into modules and owners (Activity 3)")

    # ===== 4. UI DESIGN =====
    heading(doc, "4. UI Design")
    para(doc, "StockWise has one window with a dark sidebar (menu) and six screens: Dashboard, Products, Stock Control, Billing, Invoices and Reports. "
              "A status bar at the bottom shows green success messages and red error messages, so the user never sees a confusing crash. "
              "Colours show meaning: amber rows = low stock, red rows = out of stock. The wireframes below were drawn before coding; "
              "the real screenshots are in Section 6.", 9, after=3)
    figure(doc, DIAG / "wireframes.png", 17.2, "Figure 2 - Wireframes of the six screens (design sketches, not screenshots)")
    p = para(doc, "", after=3)
    put(p, "User flow: ", 9, True)
    put(p, "Products (add items) → Stock Control (receive stock) → Billing (pick product, quantity, add to cart, discount, checkout) → "
           "Invoice pop-up (save as text) → Invoices (history) → Dashboard / Reports (totals and charts). "
           "Low-stock items turn amber/red on every screen and appear in the restock list.", 9)
    p = para(doc, "", after=2)
    put(p, "Prototype test with at least 3 real users ", 9, True)
    put(p, "(do not print names, faces or phone numbers without permission):", 9)
    rows = [[u.get("user"), u.get("task"), u.get("difficulty"), u.get("improvement")] for u in INFO["user_tests"][:3]]
    table(doc, ["User (role only)", "Task given", "What they found difficult", "Improvement we made"], rows, [3.4, 4.6, 4.8, 4.8], 8)

    # ===== 5. LOGIC =====
    heading(doc, "5. Logic: Flowcharts and Pseudocode")
    para(doc, "Every main feature has a flowchart or pseudocode. Decisions (diamonds) are the validation and safety rules the program actually uses. "
              "F4 (checkout) runs as one database transaction: if any check fails, nothing is saved.", 9, after=3)
    t = doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, (img, cap, w) in zip(t.rows[0].cells, [("f1_add_product", "F1 - Add product", 7.6), ("f4_checkout", "F4 - Checkout (one transaction)", 8.4)]):
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(DIAG / f"{img}.png"), width=Cm(w))
        cp = c.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        put(cp, f"Figure - {cap}", 7.5, italic=True, colour=GREY)
    figure(doc, DIAG / "f3_stock_control.png", 12.5, "Figure - F3 Stock movement (stock-in / stock-out / adjust)")
    code_block(doc, """F2 Search (pseudocode)                              F5 Dashboard (pseudocode)
text  = search box;  category = drop-down            products = COUNT(products);  low = COUNT(quantity <= reorder_level)
FOR each product in database:                        revenue  = SUM(sales.total);   units = SUM(sale_items.quantity)
    IF category is 'All' OR product.category == category:   FOR each of the last 7 days: total = revenue of that day (0 if none)
        IF text is empty OR text in name OR text in category:   draw KPI cards, bar chart, list of products with quantity <= reorder
            IF low_only is off OR quantity <= reorder: SHOW row
colour row: amber if quantity <= reorder, red if quantity == 0

F6 Reports (pseudocode)                              F7 Validation (pseudocode)  - used by every form
FOR each sale item: group by category                FUNCTION parse_int(text):
    units += quantity;  revenue += line_total             IF text empty -> error 'cannot be empty'
bills = COUNT(sales);  average = revenue / bills          IF text is not digits (e.g. '2.5', 'abc') -> error 'whole number'
IF bills == 0: average = 0   (avoid divide by zero)       IF number < minimum -> error 'cannot be negative' / 'at least 1'
top products = sort by units sold, take 5                 RETURN number
history: search invoice number OR customer name      FUNCTION parse_price(text): same idea, must be finite and > 0

F8 Storage (pseudocode)
ON START: IF stockwise.db is missing -> create tables products, sales, sale_items, stock_movements (add new columns to old databases)
EVERY WRITE: BEGIN; do all changes; IF any error -> ROLLBACK ELSE COMMIT""", 6.6)

    para(doc, "Activity 5 - decision tree. Before a product goes into the cart the program asks the questions in Figure 3. The same choices are written with "
              "if / elif / else in Cart.add, sales.create_sale and inventory.adjust_stock (Key code 1, 3, 4 in Section 6).", 9, after=2, keep=True)
    figure(doc, DIAG / "a5_decision_tree.png", 7.0, "Figure 3 - Decision tree for one sale line (Activity 5)")

    # ===== 6. CODE & OUTPUT =====
    heading(doc, "6. Python Code and Output")
    p = para(doc, "", after=3)
    put(p, "Full source code: ", 9, True)
    put(p, INFO["repo_url"], 9)
    put(p, ". Structure: main.py starts the program; the stockwise/ package holds the logic (validation.py, models.py, database.py, inventory.py, "
           "sales.py, reports.py, exports.py, seed.py) and stockwise/ui/ holds one file per screen. Logic never imports Tkinter, so it can be tested without a window.", 9)
    para(doc, "Key code 1 - Cart class: merges lines and checks stock (models.py, F4, Member 4)", 8.5, True, colour=INDIGO, after=1, keep=True)
    code_block(doc, source_of(models.Cart.add))
    para(doc, "Key code 2 - input validation (validation.py, F7, Member 3)", 8.5, True, colour=INDIGO, after=1, keep=True)
    code_block(doc, source_of(validation.parse_int))
    para(doc, "Key code 3 - stock movement with safe rules (inventory.py, F3, Member 4)", 8.5, True, colour=INDIGO, after=1, keep=True)
    code_block(doc, source_of(inventory.adjust_stock, 40))
    para(doc, "Key code 4 - checkout as one transaction (sales.py, F4, Member 5)", 8.5, True, colour=INDIGO, after=1, keep=True)
    code_block(doc, source_of(sales.create_sale, 52))
    para(doc, "Modules in one line each: validation.py turns typed text into safe values or friendly errors; models.py defines Product, CartLine and Cart; "
              "database.py opens SQLite, creates tables and commits/rolls back; inventory.py = products + stock movements; sales.py = checkout and invoices; "
              "reports.py = totals for charts; exports.py = CSV and text invoices; ui/*.py = screens.", 8.5, after=4)
    para(doc, "Output screenshots (real, captured from the running application with sample data)", 9, True, after=2, keep=True)
    screenshot_grid(doc, [
        ("01_dashboard", "F5 Dashboard"), ("02_products", "F1 Products + edit form"), ("03_product_search", "F2 Search 'dairy'"),
        ("04_stock_control", "F3 Stock-in + history"), ("05_billing_cart", "F4 Billing cart"), ("06_invoice", "F4 Invoice pop-up"),
        ("07_invoice_history", "F6 Invoice history"), ("08_reports", "F6 Reports & charts"), ("09_error_empty_cart", "F7 Error: empty cart"),
        ("10_error_negative_price", "F7 Error: negative price"), ("11_error_insufficient_stock", "F7 Error: insufficient stock")])

    heading(doc, "Data organisation, classes and result interpretation (Activities 4, 6, 7)", 2)
    para(doc, "Which Python data type is used for what, and why (Activity 4):", 9, True, after=2, keep=True)
    table(doc, ["Data type", "Used for", "Why"], [
        ["class (dataclass)", "Product, CartLine, Cart (models.py)", "Groups the details of one thing with the rules about it, e.g. Product.status"],
        ["list", "Cart.lines, search results, rows shown in tables", "Ordered collection that grows as products are added"],
        ["dictionary", "Merged cart {product_id: quantity}, ID map for drop-downs, dashboard totals", "Fast look-up by key; merging duplicate products"],
        ["tuple", "Validated form values (name, category, price, qty, reorder)", "Fixed group of values that must not change"],
        ["file / database", "stockwise.db (SQLite), CSV export, text invoice", "Data must survive after the program closes"]], [3.0, 7.4, 7.2], 7.8)
    put(para(doc, "", after=2), "Card-sorting session: " + INFO["card_sorting_note"], 9)
    para(doc, "Result: every 'card' of data (product name, price, quantity, bill number, customer, discount, date, movement type ...) ended in one of four groups, "
              "which became the four SQLite tables: products, sales, sale_items and stock_movements. A bill has many items, so items have their own table.", 9, after=3)
    table(doc, ["Table 6.1 - Efficiency comparison", "200 look-ups among 100,000 products"], [
        ["Plain Python list (search one by one)", f"{EFF['list_ms']} ms"],
        ["Python dictionary keyed by product ID", f"{EFF['dict_ms']} ms"],
        ["SQLite PRIMARY KEY look-up", f"{EFF['sqlite_ms']} ms"]], [8.5, 9.1], 8)
    para(doc, "Measured by tools/efficiency_demo.py on the development computer; rerun it on your laptop and use your numbers.", 8, italic=True, colour=GREY, after=3)
    para(doc, "Activity 6 - objects and classes. Main things in the shop and what they are in code (Figure 4): Product (attributes: id, name, category, price, quantity, reorder level; "
              "can report stock_value, is_low_stock, status), Cart (holds CartLines; can add, remove, clear, give subtotal). Invoices, items and stock movements are saved as database records.", 9, after=2, keep=True)
    figure(doc, DIAG / "a6_class_diagram.png", 16.5, "Figure 4 - Class and table model (Activity 6)")
    top = STORY["categories"][0]
    total = sum(c["revenue"] for c in STORY["categories"])
    share = round(100 * top["revenue"] / total)
    para(doc, "Activity 7 - interpreting the output. Sample (demo) data produced by the Reports logic - NOT a real shop:", 9, True, after=2, keep=True)
    table(doc, ["Category", "Bills", "Units sold", "Revenue (\u20b9)"],
          [[c["category"], c["bills"], c["units"], f"{c['revenue']:,.2f}"] for c in STORY["categories"]], [6.0, 3.0, 3.6, 5.0], 8)
    figure(doc, DIAG / "a7_story.png", 15.0, "Figure 5 - Charts from the sample data (Activity 7)")
    para(doc, f"What it means: {STORY['summary']['bills']} bills earned \u20b9{STORY['summary']['revenue']:,.0f}; {top['category']} gave about {share}% of category revenue, and "
              f"{STORY['summary']['low_stock']} products are at or below their reorder level. The shopkeeper should protect stock of the best-selling category first and restock the flagged items before they run out.", 9, after=3)

    # ===== 7. TESTING =====
    heading(doc, "7. Testing")
    para(doc, f"Automated: {TESTS['unittest_summary']} (tests/test_logic.py) plus a screen test that drives the real buttons (tests/ui_smoke_test.py). "
              "The table below lists cases from tools/run_report_tests.py; the 'Actual output' column is what the program really returned when the script ran.", 9, after=3)
    rows = [[c["no"], c["input"], c["expected"], c["actual"][:105], c["result"]] for c in TESTS["cases"]]
    table(doc, ["No.", "Input", "Expected output", "Actual output", "Pass/Fail"], rows, [0.9, 4.6, 3.6, 7.2, 1.3], 7.3)
    para(doc, "Bugs found and fixed", 9.5, True, after=2, keep=True)
    for b in [
        "Selling the same product on two bill lines could pass the stock check twice and crash with a database error -> lines are now merged and checked together (test T14).",
        "A price typed as 'nan' or 'inf' was accepted as a number -> validation now rejects non-finite values.",
        "Sale times were saved in UTC (hours behind India) -> times are saved in local time.",
        "Typing % or _ in the search box matched every product -> special characters are now searched literally.",
        "Bills had no invoice number, discount or payment method -> added INV-00001 style numbers, discount % and payment method.",
        "Checkout and stock deduction now happen in one transaction, so a failed sale leaves stock unchanged (test T13).",
    ] + [x for x in INFO.get("extra_bugs", []) if x]:
        bullet(doc, b, 8.5)

    # ===== 8. ACTIVITIES =====
    heading(doc, "8. Activities 3-7 on Our Project")
    para(doc, "The work for Activities 3-7 is inside Sections 2-7 (figures and tables are not repeated here). The table shows where to find each one, and a short note says what it added to StockWise.", 9, after=3)
    def helpers(*idx):
        return ", ".join(member_label(i) for i in idx)
    acts = [
        ("Activity 3", "Problem decomposition: modules, features and the Python function behind each", "Section 3 (Features table, Figure 1); Section 5 (flowcharts)", member_label(0), helpers(1, 2, 3, 4)),
        ("Activity 4", "Data organisation: card sorting, data types (list, tuple, dictionary, class, file) and efficiency comparison", "Section 6 (data-type table, Table 6.1); Section 6 database.py", member_label(1), helpers(0, 2)),
        ("Activity 5", "Decision tree: input checks and stock rules, written as if-elif-else", "Section 5 (Figure 3); Section 6 (Key code 1, 3, 4)", member_label(2), helpers(0, 3)),
        ("Activity 6", "Object modelling: Product, CartLine, Cart classes and database records", "Section 6 (Figure 4, Key code 1)", member_label(3), helpers(2, 4)),
        ("Activity 7", "Data interpretation: charts and tables from sample data, and what they mean", "Section 6 (Figure 5, screenshot 08); Section 7 (test results)", member_label(4), helpers(0, 3)),
    ]
    table(doc, ["Activity", "What we did on StockWise", "Where it is used in this file", "Led by", "Helped by"],
          [list(a) for a in acts], [1.7, 5.6, 4.6, 2.7, 3.0], 7.6)
    for title, text in [
        ("Activity 3 added:", "a clear module list and owner for every part, so five people could work without overwriting each other."),
        ("Activity 4 added:", "four tables instead of one big list, and proof (Table 6.1) that key look-ups beat scanning a list."),
        ("Activity 5 added:", "a fixed order of checks (product exists, quantity valid, stock enough, discount valid) that every sale follows."),
        ("Activity 6 added:", "Product and Cart classes that keep rules next to their data, so screens stay simple."),
        ("Activity 7 added:", "reports that turn sales rows into a restocking decision for the shopkeeper."),
    ]:
        p = para(doc, "", after=1)
        put(p, title + " ", 8.5, True); put(p, text, 8.5)

    # ===== 9. CONTRIBUTION TABLE =====
    heading(doc, "9. Contribution Table")
    p = para(doc, "", after=3)
    put(p, "[FILL: PROPOSED DRAFT - every member must check this table, change it to match the work actually done, and agree. Delete this line after the team agrees.]", 8.5, True)
    override = INFO.get("contribution_override")
    rows = []
    for i in range(5):
        label = f"{member_label(i)} ({member(i, 'roll')})"
        row = [label]
        for col in COLS:
            if override:
                row.append(override[i][col])
            else:
                row.append("Led" if col in LED[i] else ("Helped" if col in HELPED[i] else "None"))
        rows.append(row)
    t = table(doc, ["Member (Name, Roll No.)"] + [HEAD.get(c, c) for c in COLS], rows, [3.4] + [0.945] * 16, 6.3, align_center_from=1)
    for r in t.rows[1:]:
        for c in r.cells[1:]:
            txt = c.text.strip()
            if txt == "Led":
                shade(c, "BBF7D0")
            elif txt == "Helped":
                shade(c, "FEF3C7")
    para(doc, "Act 3-7 = Activities 3-7; F1-F8 = features in Section 3; UI, Testing and PPT = team tasks. Only Led / Helped / None are used. Everyone leads at least one activity or feature.", 8, italic=True, colour=GREY, after=3)
    p = para(doc, "", after=2)
    put(p, "All members agree that this table is correct. ", 9, True)
    put(p, "Agreed by: ", 9)
    for i in range(5):
        put(p, member_label(i) + ("; " if i < 4 else ""), 9)
    doc.save(OUT)
    print("Saved", OUT)
    uniq = sorted(set(placeholders_used))
    print(f"{len(uniq)} placeholder(s) still to fill (yellow in the document):")
    for u in uniq[:30]:
        print("   -", u)


if __name__ == "__main__":
    build()
