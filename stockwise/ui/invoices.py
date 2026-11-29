"""Invoice history screen (Member 5)."""
import tkinter as tk
from tkinter import ttk, filedialog

from .. import sales, exports
from ..config import money
from . import theme as t
from .page import Page
from .widgets import Table, make_button, card, section_title, guarded


class InvoicesPage(Page):
    title = "Invoice History"
    subtitle = "Every bill ever generated - search, review and re-save."

    def build(self):
        body = self.body
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)
        self.search = tk.StringVar()
        left = card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        bar = tk.Frame(left, bg=t.CARD)
        bar.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(bar, text="Search invoice / customer", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL).pack(side="left")
        ttk.Entry(bar, textvariable=self.search, width=22).pack(side="left", padx=8)
        self.search.trace_add("write", lambda *_: self.refresh())
        make_button(bar, "Export CSV", self.export, "secondary").pack(side="right")
        self.table = Table(left, [("inv", "Invoice", 90, "w"), ("date", "Date & time", 140, "w"),
                                  ("cust", "Customer", 110, "w"), ("pay", "Payment", 70, "w"),
                                  ("units", "Units", 50, "center"), ("total", "Total", 90, "e")], height=16)
        self.table.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.table.bind_select(self.show_selected)

        right = card(body)
        right.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        section_title(right, "Invoice details").pack(anchor="w", padx=16, pady=(14, 6))
        self.text = tk.Text(right, font=("Consolas", 9), bg="#F8FAFC", fg=t.TEXT,
                            relief="flat", padx=10, pady=8, wrap="none", height=10, width=40)
        self.text.pack(fill="both", expand=True, padx=16)
        self.text.insert("1.0", "Select an invoice to see its details.")
        self.text.configure(state="disabled")
        make_button(right, "Save invoice as text", self.save_text, "secondary").pack(fill="x", padx=16, pady=14)

    def show_selected(self):
        iid = self.table.selected()
        if iid is None:
            return
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", exports.invoice_text(int(iid)))
        self.text.configure(state="disabled")

    @guarded
    def save_text(self):
        iid = self.table.selected()
        if iid is None:
            raise ValueError("Select an invoice first.")
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile=f"INV-{int(iid):05d}.txt",
                                            filetypes=[("Text file", "*.txt")])
        if path:
            exports.save_invoice_text(int(iid), path)
            self.app.notify(f"Invoice saved to {path}", "success")

    @guarded
    def export(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="stockwise_sales.csv",
                                            filetypes=[("CSV file", "*.csv")])
        if path:
            exports.export_sales_csv(path)
            self.app.notify(f"Sales exported to {path}", "success")

    def refresh(self):
        self.table.clear()
        for s in sales.sales_history(self.search.get()):
            self.table.add((s["invoice_no"], s["sale_date"], s["customer_name"] or "Walk-in",
                            s["payment_method"], s["units"], money(s["total"])), iid=s["sale_id"])
