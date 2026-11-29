"""Dashboard screen (Member 1)."""
import tkinter as tk

from .. import reports, inventory, seed
from ..config import money
from . import theme as t
from .page import Page
from .widgets import KpiCard, Table, BarChart, make_button, card, section_title, guarded


class DashboardPage(Page):
    title = "Dashboard"
    subtitle = "Your store at a glance - stock health and sales performance."

    def build(self):
        body = self.body
        body.columnconfigure((0, 1, 2, 3, 4), weight=1, uniform="k")
        body.rowconfigure(2, weight=1)
        self.kpis = {}
        specs = [("products", "Total products", t.ACCENT), ("revenue", "Total revenue", t.SUCCESS),
                 ("low", "Low-stock products", t.WARNING), ("units", "Units sold", t.INFO),
                 ("value", "Inventory value", "#7C3AED")]
        for col, (key, title, colour) in enumerate(specs):
            kpi = KpiCard(body, title, colour)
            kpi.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 6, 0 if col == 4 else 6))
            self.kpis[key] = kpi

        # empty-shop banner with demo-data button (shown only when there are no products)
        self.banner = tk.Frame(body, bg="#EEF2FF", highlightbackground="#C7D2FE", highlightthickness=1)
        tk.Label(self.banner, text="Your shop is empty. Add products on the Products page - or load sample data to explore StockWise.",
                 bg="#EEF2FF", fg=t.TEXT, font=t.F_BODY).pack(side="left", padx=14, pady=10)
        make_button(self.banner, "Load demo data", self.load_demo).pack(side="right", padx=14, pady=8)

        chart_card = card(body)
        chart_card.grid(row=2, column=0, columnspan=3, sticky="nsew", pady=(14, 0), padx=(0, 7))
        section_title(chart_card, "Sales - last 7 days").pack(anchor="w", padx=16, pady=(14, 0))
        self.trend = BarChart(chart_card, colour=t.ACCENT, formatter=lambda v: f"{v:,.0f}")
        self.trend.pack(fill="both", expand=True, padx=12, pady=10)

        alert_card = card(body)
        alert_card.grid(row=2, column=3, columnspan=2, sticky="nsew", pady=(14, 0), padx=(7, 0))
        section_title(alert_card, "Products needing restocking").pack(anchor="w", padx=16, pady=(14, 6))
        self.low_table = Table(alert_card, [("name", "Product", 170, "w"), ("qty", "Qty", 50, "center"),
                                            ("reorder", "Reorder at", 80, "center")], height=7)
        self.low_table.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        recent = card(body)
        recent.grid(row=3, column=0, columnspan=5, sticky="nsew", pady=(14, 0))
        body.rowconfigure(3, weight=1)
        section_title(recent, "Recent invoices").pack(anchor="w", padx=16, pady=(12, 6))
        self.recent_table = Table(recent, [("inv", "Invoice", 110, "w"), ("date", "Date & time", 160, "w"),
                                           ("cust", "Customer", 160, "w"), ("pay", "Payment", 90, "w"),
                                           ("total", "Total", 110, "e")], height=4)
        self.recent_table.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    @guarded
    def load_demo(self):
        if seed.load_demo_data():
            self.app.notify("Demo data loaded: 15 products and two weeks of sample invoices.", "success")
            self.app.refresh_all()

    def refresh(self):
        s = reports.dashboard_summary()
        self.kpis["products"].set(s["products"], f"{s['units_on_hand']:,} units in stock")
        self.kpis["revenue"].set(money(s["revenue"]), f"{s['bills']} bills - avg {money(s['average_bill'])}")
        self.kpis["low"].set(s["low_stock"], f"{s['out_of_stock']} out of stock",
                             t.DANGER if s["low_stock"] else None)
        self.kpis["units"].set(f"{s['units_sold']:,}", "across all invoices")
        self.kpis["value"].set(money(s["inventory_value"]), "at current prices")
        if s["products"] == 0:
            self.banner.grid(row=1, column=0, columnspan=5, sticky="ew", pady=(12, 0))
        else:
            self.banner.grid_forget()
        days = reports.daily_sales(7)
        self.trend.set_data([d[0] for d in days], [d[1] for d in days])
        self.low_table.clear()
        for p in inventory.low_stock_products()[:12]:
            self.low_table.add((p.name, p.quantity, p.reorder_level), tag="out" if p.quantity == 0 else "low")
        self.recent_table.clear()
        for r in reports.recent_invoices(6):
            self.recent_table.add((r["invoice_no"], r["sale_date"], r["customer_name"] or "Walk-in",
                                   r["payment_method"], money(r["total"])))
