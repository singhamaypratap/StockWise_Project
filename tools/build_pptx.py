"""Build the 8-slide presentation (PPTX).   py -3 tools/build_pptx.py
Uses real screenshots from screenshots/ when they exist, otherwise yellow placeholders.
Needs:  pip install python-pptx"""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
INFO = json.loads((ROOT / "team_info.json").read_text(encoding="utf-8"))
TESTS = json.loads((ROOT / "docs" / "test_results.json").read_text(encoding="utf-8"))
DIAG, SHOTS = ROOT / "docs" / "diagrams", ROOT / "screenshots"
OUT = ROOT / "StockWise_Presentation.pptx"

INDIGO, DARK, GREY = RGBColor(0x4F, 0x46, 0xE5), RGBColor(0x0F, 0x17, 0x2A), RGBColor(0x64, 0x74, 0x8B)
LIGHT, WHITE, YELLOW = RGBColor(0xEE, 0xF2, 0xFF), RGBColor(255, 255, 255), RGBColor(0xFE, 0xF9, 0xC3)
GREEN, AMBER, RED = RGBColor(0x16, 0xA3, 0x4A), RGBColor(0xD9, 0x77, 0x06), RGBColor(0xDC, 0x26, 0x26)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def name(i):
    n = INFO["members"][i]["name"]
    return n if "[FILL" not in n else f"Member {i + 1}"


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line; s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    return s


def text(slide, x, y, w, h, content, size=16, bold=False, colour=DARK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    lines = content if isinstance(content, list) else [content]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = line
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = colour; r.font.name = "Calibri"
        p.space_after = Pt(4)
    return tb


def base(title, n, speakers, notes):
    s = prs.slides.add_slide(BLANK)
    rect(s, 0, 0, 13.333, 0.95, DARK)
    rect(s, 0, 0, 0.18, 7.5, INDIGO)
    text(s, 0.5, 0.13, 10.5, 0.7, title, 28, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 11.0, 0.2, 2.2, 0.5, f"{n} / 8", 14, False, RGBColor(0x94, 0xA3, 0xB8), PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
    text(s, 0.5, 7.0, 9, 0.4, "StockWise  |  2026CSAE100 - G26  |  Bennett University", 11, False, GREY)
    tag = rect(s, 9.4, 7.02, 3.6, 0.36, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 9.4, 7.02, 3.6, 0.36, "Speaker: " + speakers, 11, True, INDIGO, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = notes
    return s


def picture_or_placeholder(slide, fname, x, y, w, h, caption=""):
    path = SHOTS / f"{fname}.png"
    if path.exists():
        from PIL import Image
        iw, ih = Image.open(path).size
        scale = min(w / iw, h / ih) * 1.0
        pw, ph = iw * scale, ih * scale
        slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y), Inches(pw), Inches(ph))
    else:
        rect(slide, x, y, w, h, YELLOW, RGBColor(0xCA, 0x8A, 0x04))
        text(slide, x, y, w, h, [f"[FILL: real screenshot", f"{fname}.png]", "run CAPTURE_SCREENSHOTS.bat"], 11, False, DARK, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    if caption:
        text(slide, x, y + h + 0.02, w, 0.3, caption, 11, False, GREY, PP_ALIGN.CENTER)


def card(slide, x, y, w, h, title, body, colour=INDIGO, size=13):
    rect(slide, x, y, w, h, WHITE, RGBColor(0xE2, 0xE8, 0xF0))
    rect(slide, x, y, 0.09, h, colour)
    text(slide, x + 0.2, y + 0.08, w - 0.3, 0.4, title, 15, True, DARK)
    text(slide, x + 0.2, y + 0.5, w - 0.3, h - 0.55, body, size, False, GREY)


# ---- 1 Title
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 13.333, 7.5, DARK); rect(s, 0, 0, 0.35, 7.5, INDIGO)
text(s, 0.9, 1.3, 11, 1.2, "StockWise", 66, True, WHITE)
text(s, 0.9, 2.55, 11, 0.8, "Inventory & Sales Management System for small retail shops", 26, False, RGBColor(0xC7, 0xD2, 0xFE))
text(s, 0.9, 3.5, 11, 0.5, f"Team: {INFO['team_name']}   |   Python 3 + Tkinter + SQLite", 16, False, RGBColor(0x94, 0xA3, 0xB8))
for i in range(5):
    x = 0.9 + (i % 5) * 2.4
    rect(s, x, 4.5, 2.25, 1.25, RGBColor(0x1E, 0x29, 0x3B), shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x, 4.55, 2.25, 0.6, name(i), 14, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, x, 5.1, 2.25, 0.5, ("Team Leader" if i == 0 else f"Member {i + 1}") + "\n" + INFO["members"][i]["roll"], 11, False, RGBColor(0x94, 0xA3, 0xB8), PP_ALIGN.CENTER)
text(s, 0.9, 6.5, 11, 0.4, "Course 2026CSAE100 - Group G26 - Dr. Shakti Sharma - Bennett University", 14, False, RGBColor(0x94, 0xA3, 0xB8))
tag = text(s, 9.4, 6.9, 3.6, 0.4, f"Speaker: {name(0)}", 12, True, RGBColor(0xC7, 0xD2, 0xFE), PP_ALIGN.RIGHT)
s.notes_slide.notes_text_frame.text = "Member 1: greet, introduce the team and project name, say each member's module in one line."

# ---- 2 Problem
s = base("Problem statement and users", 2, f"{name(0)} (M1)", "Member 1: explain the problem in two lines, then the three users. Mention what changed since Milestone 1.")
text(s, 0.6, 1.3, 12, 1.3, "Small shops track stock in notebooks. Items run out unnoticed, bills are added by hand, and the owner cannot see what sells best.", 22, False, DARK)
card(s, 0.6, 2.9, 3.9, 2.6, "Shop owner / manager", ["Watches stock health", "Reads sales reports", "Decides what to reorder"], INDIGO, 15)
card(s, 4.7, 2.9, 3.9, 2.6, "Billing counter staff", ["Builds bills quickly", "Gets stock checked automatically", "Prints / saves the invoice"], GREEN, 15)
card(s, 8.8, 2.9, 3.9, 2.6, "Store-room helper", ["Records goods received", "Records damage / loss", "Corrects counts after stock-take"], AMBER, 15)
rect(s, 0.6, 5.75, 12.1, 0.9, LIGHT)
text(s, 0.8, 5.8, 11.8, 0.8, "Our solution: one desktop program - products, stock, billing, invoices and reports - stored permanently in SQLite.", 17, True, INDIGO, anchor=MSO_ANCHOR.MIDDLE)

# ---- 3 Features
s = base("Features", 3, f"{name(1)} (M2)", "Member 2: walk through F1-F8 quickly; say who built each. Demo F1 and F8 (database) live.")
feats = [("F1 Products", "Add, edit, delete, inventory value", 1), ("F2 Search", "Name / category / low-stock filter", 2),
         ("F3 Stock control", "In, out, adjust, history, alerts", 3), ("F4 Billing", "Cart, discount, invoice, auto stock deduction", 4),
         ("F5 Dashboard", "KPI cards, 7-day chart, restock list", 0), ("F6 Reports", "Category sales, top products, invoice history, CSV", 4),
         ("F7 Validation", "Clear errors for every bad input", 2), ("F8 SQLite", "Auto-created database, safe transactions", 1)]
cols = [INDIGO, AMBER, RGBColor(0xDB, 0x27, 0x77), GREEN, INDIGO, GREEN, AMBER, RGBColor(0x08, 0x91, 0xB2)]
for i, (t, d, m) in enumerate(feats):
    x, y = 0.6 + (i % 4) * 3.05, 1.35 + (i // 4) * 2.75
    card(s, x, y, 2.9, 2.5, t, [d, "", f"Built by: {name(m)}"], cols[i], 13)

# ---- 4 UI
s = base("UI design and screenshots", 4, f"{name(2)} (M3)", "Member 3: explain sidebar navigation, colour meaning (amber low, red out), and the status bar for errors. Mention the user tests and what changed.")
picture_or_placeholder(s, "01_dashboard", 0.5, 1.2, 4.1, 2.7, "Dashboard")
picture_or_placeholder(s, "05_billing_cart", 4.7, 1.2, 4.1, 2.7, "Billing")
picture_or_placeholder(s, "08_reports", 8.9, 1.2, 4.1, 2.7, "Reports")
picture_or_placeholder(s, "02_products", 0.5, 4.3, 4.1, 2.3, "Products")
picture_or_placeholder(s, "04_stock_control", 4.7, 4.3, 4.1, 2.3, "Stock control")
picture_or_placeholder(s, "10_error_negative_price", 8.9, 4.3, 4.1, 2.3, "Friendly error message")

# ---- 5 Logic
s = base("Logic and Python concepts", 5, f"{name(3)} (M4)", "Member 4: explain the checkout flowchart (decision: stock enough? yes/no -> commit or rollback), then the Python concepts used.")
s.shapes.add_picture(str(DIAG / "f4_checkout.png"), Inches(0.6), Inches(1.15), height=Inches(5.7))
concepts = [("Variables & data types", "text from forms → int / float"), ("Conditions", "if / elif / else in every validation"),
            ("Loops", "for each cart line / product / day"), ("Lists & dictionaries", "cart lines, merged quantities, id map"),
            ("Functions", "parse_int, adjust_stock, create_sale"), ("Classes (OOP)", "Product, CartLine, Cart"),
            ("File & DB handling", "SQLite, CSV export, text invoice"), ("Exceptions", "ValidationError → friendly message")]
for i, (t, d) in enumerate(concepts):
    x, y = 5.0 + (i % 2) * 4.0, 1.3 + (i // 2) * 1.4
    card(s, x, y, 3.85, 1.25, t, d, INDIGO if i % 2 == 0 else GREEN, 12)

# ---- 6 Architecture
s = base("Code architecture and implementation", 6, f"{name(1)} (M2)", "Member 2: explain the three layers - screens, logic, database. Logic never imports Tkinter, so it is testable. Show the folder in VS Code / GitHub.")
layers = [("ui/  (screens - Tkinter)", "dashboard, products, stock, billing, invoices, reports  |  app.py = window + sidebar", INDIGO),
          ("Logic", "validation.py  •  models.py  •  inventory.py  •  sales.py  •  reports.py  •  exports.py", GREEN),
          ("database.py  +  stockwise.db (SQLite)", "products  •  sales  •  sale_items  •  stock_movements  - commit or rollback every change", AMBER)]
for i, (t, d, c) in enumerate(layers):
    y = 1.3 + i * 1.5
    rect(s, 0.6, y, 8.0, 1.25, WHITE, c); rect(s, 0.6, y, 0.12, 1.25, c)
    text(s, 0.85, y + 0.08, 7.6, 0.45, t, 17, True, DARK); text(s, 0.85, y + 0.6, 7.6, 0.6, d, 12, False, GREY)
text(s, 0.6, 5.9, 8, 0.9, "Rule: screens call logic, logic calls database. Each member owns different files and commits to GitHub.", 14, True, INDIGO)
owners = [("M1", "app.py, dashboard, theme"), ("M2", "database.py, products screen"), ("M3", "validation.py, search"),
          ("M4", "models.py, inventory.py, stock screen"), ("M5", "sales.py, reports.py, exports.py, billing/invoices/reports screens")]
rect(s, 9.0, 1.3, 3.8, 5.3, LIGHT)
text(s, 9.2, 1.4, 3.4, 0.4, "File owners (proposed)", 15, True, INDIGO)
for i, (m, d) in enumerate(owners):
    text(s, 9.2, 1.95 + i * 0.9, 3.4, 0.85, [f"{m}  {name(int(m[1]) - 1)}", d], 12, False, DARK)

# ---- 7 Testing
s = base("Testing and results", 7, f"{name(4)} (M5)", "Member 5: show the unit-test run, the table of cases (wrong input included), then demo one error live. Explain the bugs we found and fixed.")
for i, (big, small, c) in enumerate([("45", "automated logic tests - all pass", GREEN), (str(len(TESTS['cases'])), "report test cases - all pass (T1-T17)", GREEN), ("20", "screen-handler checks (ui_smoke_test)", INDIGO)]):
    x = 0.6 + i * 4.1
    rect(s, x, 1.25, 3.9, 1.5, WHITE, RGBColor(0xE2, 0xE8, 0xF0)); rect(s, x, 1.25, 0.1, 1.5, c)
    text(s, x + 0.25, 1.3, 1.6, 1.4, big, 44, True, c, anchor=MSO_ANCHOR.MIDDLE); text(s, x + 1.7, 1.3, 2.1, 1.4, small, 13, False, GREY, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.6, 3.0, 6, 0.4, "Examples (wrong input handled)", 16, True, DARK)
ex = [c for c in TESTS["cases"] if c["no"] in ("T3", "T5", "T9", "T11", "T14")]
for i, c in enumerate(ex):
    text(s, 0.6, 3.45 + i * 0.62, 7.2, 0.6, [f"{c['no']}  {c['input']}", f"→ {c['actual'][:78]}   [{c['result']}]"], 11, False, DARK)
card(s, 8.2, 3.0, 4.6, 3.6, "Bugs found and fixed", ["Same product on 2 lines could oversell", "'nan' accepted as a price", "Times saved in UTC", "% in search matched everything", "Checkout now one safe transaction"], AMBER, 13)

# ---- 8 Activities / contributions / learnings
s = base("Activities 3-7, contributions, learning and future scope", 8, f"{name(4)} (M5) + all", "Member 5 introduces; each member names their activity and feature in one sentence. Close with learnings and future scope.")
acts = [("A3 Decomposition", "5 modules, one owner each", 0), ("A4 Data organisation", "4 tables; key look-up vs list", 1), ("A5 Decision tree", "rules for accepting a sale", 2),
        ("A6 Object model", "Product, CartLine, Cart", 3), ("A7 Data story", "charts → restock decision", 4)]
for i, (t, d, m) in enumerate(acts):
    x = 0.6 + i * 2.45
    card(s, x, 1.25, 2.35, 2.0, t, [d, f"Led: {name(m)}"], [INDIGO, GREEN, AMBER, RGBColor(0xDB, 0x27, 0x77), RGBColor(0x08, 0x91, 0xB2)][i], 11)
card(s, 0.6, 3.5, 6.0, 3.2, "What we learned", ["Splitting a big problem into modules", "Validating every input before using it", "Keeping logic separate from the screen", "Using SQLite transactions to keep data safe", "Teamwork with Git and GitHub"], GREEN, 13)
card(s, 6.8, 3.5, 6.0, 3.2, "Future scope", ["Barcode scanning at billing", "GST / tax and PDF invoices", "User logins (owner vs staff)", "Supplier and purchase-order module", "Cloud backup of the database"], INDIGO, 13)

prs.save(OUT)
print("Saved", OUT, "slides:", len(prs.slides))
