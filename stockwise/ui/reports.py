"""Reports & analytics screen (Member 5)."""
from .. import reports, inventory
from ..config import money
from . import theme as t
from .page import Page
from .widgets import KpiCard, Table, BarChart, card, section_title


class ReportsPage(Page):
    title = "Reports & Analytics"
    subtitle = "Understand what sells, what earns and what needs attention."

    def build(self):
        body = self.body
        body.columnconfigure((0, 1, 2, 3), weight=1, uniform="r")
        body.rowconfigure(1, weight=1)
        body.rowconfigure(2, weight=1)
        self.kpis = {}
        for col, (key, title, colour) in enumerate([("revenue", "Total revenue", t.SUCCESS),
                                                    ("bills", "Total bills", t.ACCENT),
                                                    ("units", "Total units sold", t.INFO),
                                                    ("avg", "Average bill", "#7C3AED")]):
            k = KpiCard(body, title, colour)
            k.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 6, 0 if col == 3 else 6))
            self.kpis[key] = k

        c1 = card(body)
        c1.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(14, 0), padx=(0, 7))
        section_title(c1, "Revenue by category").pack(anchor="w", padx=16, pady=(12, 0))
        self.cat_chart = BarChart(c1, horizontal=True, colour=t.ACCENT, formatter=money, height=150)
        self.cat_chart.pack(fill="both", expand=True, padx=12, pady=8)

        c2 = card(body)
        c2.grid(row=1, column=2, columnspan=2, sticky="nsew", pady=(14, 0), padx=(7, 0))
        section_title(c2, "Top-selling products (units)").pack(anchor="w", padx=16, pady=(12, 0))
        self.top_chart = BarChart(c2, horizontal=True, colour=t.INFO, height=150)
        self.top_chart.pack(fill="both", expand=True, padx=12, pady=8)

        c3 = card(body)
        c3.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(14, 0), padx=(0, 7))
        section_title(c3, "Category-wise sales").pack(anchor="w", padx=16, pady=(12, 6))
        self.cat_table = Table(c3, [("cat", "Category", 140, "w"), ("bills", "Bills", 60, "center"),
                                    ("units", "Units sold", 80, "center"), ("rev", "Revenue", 110, "e")], height=5)
        self.cat_table.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        c4 = card(body)
        c4.grid(row=2, column=2, columnspan=2, sticky="nsew", pady=(14, 0), padx=(7, 0))
        section_title(c4, "Inventory statistics").pack(anchor="w", padx=16, pady=(12, 6))
        self.stats_table = Table(c4, [("k", "Measure", 180, "w"), ("v", "Value", 130, "e")], height=5)
        self.stats_table.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    def refresh(self):
        s = reports.sales_summary()
        self.kpis["revenue"].set(money(s["revenue"]), "all time")
        self.kpis["bills"].set(s["bills"], "invoices generated")
        self.kpis["units"].set(f"{s['units_sold']:,}", "items sold")
        self.kpis["avg"].set(money(s["average_bill"]), "per invoice")
        cats = reports.category_report()
        self.cat_chart.set_data([c["category"] for c in cats], [c["revenue"] for c in cats])
        top = reports.top_products(5)
        self.top_chart.set_data([p["product_name"] for p in top], [p["units"] for p in top])
        self.cat_table.clear()
        for c in cats:
            self.cat_table.add((c["category"], c["bills"], c["units"], money(c["revenue"])))
        st = inventory.inventory_stats()
        self.stats_table.clear()
        for k, v in [("Products in catalogue", st["products"]), ("Units on hand", f"{st['units_on_hand']:,}"),
                     ("Total inventory value", money(st["inventory_value"])),
                     ("Low-stock products", st["low_stock"]), ("Out-of-stock products", st["out_of_stock"])]:
            self.stats_table.add((k, v))
