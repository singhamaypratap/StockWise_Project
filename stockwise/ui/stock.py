"""Stock control screen (Member 4 - stock-in / stock-out / adjustments)."""
import tkinter as tk
from tkinter import ttk

from .. import inventory
from . import theme as t
from .page import Page
from .widgets import Table, make_button, card, section_title, field, guarded


class StockPage(Page):
    title = "Stock Control"
    subtitle = "Receive stock, remove stock, correct counts - every change is recorded."

    def build(self):
        body = self.body
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self.product_var = tk.StringVar()
        self.type_var = tk.StringVar(value="IN")
        self.qty_var = tk.StringVar()
        self.note_var = tk.StringVar()
        self.filter_var = tk.StringVar(value="All products")
        self.id_map = {}

        left = tk.Frame(body, bg=t.BG)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        form = card(left)
        form.pack(fill="x")
        section_title(form, "Record stock movement").pack(anchor="w", padx=16, pady=(14, 4))
        inner = tk.Frame(form, bg=t.CARD)
        inner.pack(fill="x", padx=16)
        inner.columnconfigure(0, weight=1)
        tk.Label(inner, text="Product", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL).grid(row=0, column=0, sticky="w", pady=(6, 0))
        self.product_box = ttk.Combobox(inner, textvariable=self.product_var, state="readonly", width=32)
        self.product_box.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.product_box.bind("<<ComboboxSelected>>", lambda _e: self.show_current())
        self.current = tk.Label(inner, text="Current stock: -", bg=t.CARD, fg=t.ACCENT, font=t.F_BOLD)
        self.current.grid(row=2, column=0, sticky="w", pady=(6, 4))
        types = tk.Frame(inner, bg=t.CARD)
        types.grid(row=3, column=0, sticky="w", pady=(4, 0))
        for text, value in (("Stock In", "IN"), ("Stock Out", "OUT"), ("Adjust to count", "ADJUST")):
            ttk.Radiobutton(types, text=text, value=value, variable=self.type_var,
                            command=self.update_hint).pack(side="left", padx=(0, 12))
        self.hint = tk.Label(inner, text="", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL, wraplength=280, justify="left")
        self.hint.grid(row=4, column=0, sticky="w", pady=(2, 0))
        field(inner, 5, 0, "Quantity", self.qty_var, 12)
        field(inner, 7, 0, "Note (supplier, reason...)", self.note_var, 32)
        make_button(form, "Record movement", self.apply).pack(fill="x", padx=16, pady=(16, 16))
        self.update_hint()

        alerts = card(left)
        alerts.pack(fill="both", expand=True, pady=(14, 0))
        section_title(alerts, "Low-stock alerts").pack(anchor="w", padx=16, pady=(12, 6))
        self.alert_table = Table(alerts, [("name", "Product", 150, "w"), ("qty", "Qty", 45, "center"),
                                          ("re", "Min", 45, "center")], height=6)
        self.alert_table.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        right = card(body)
        right.grid(row=0, column=1, sticky="nsew")
        bar = tk.Frame(right, bg=t.CARD)
        bar.pack(fill="x", padx=16, pady=(14, 8))
        section_title(bar, "Stock movement history").pack(side="left")
        self.filter_box = ttk.Combobox(bar, textvariable=self.filter_var, state="readonly", width=30)
        self.filter_box.pack(side="right")
        self.filter_box.bind("<<ComboboxSelected>>", lambda _e: self.refresh_history())
        self.history = Table(right, [("date", "Date & time", 140, "w"), ("product", "Product", 170, "w"),
                                     ("type", "Type", 70, "center"), ("qty", "Change", 70, "center"),
                                     ("bal", "Balance", 70, "center"), ("note", "Note", 190, "w")], height=16)
        self.history.pack(fill="both", expand=True, padx=16, pady=(0, 16))

    def update_hint(self):
        texts = {"IN": "Adds the quantity to current stock (new delivery).",
                 "OUT": "Removes the quantity (damage, loss, own use). Cannot go below zero.",
                 "ADJUST": "Type the COUNTED quantity - stock is set to this number."}
        self.hint.configure(text=texts[self.type_var.get()])

    def selected_id(self):
        label = self.product_var.get()
        if not label:
            raise ValueError("Choose a product first.")
        return self.id_map[label]

    def show_current(self):
        try:
            p = inventory.get_product(self.selected_id())
            self.current.configure(text=f"Current stock: {p.quantity} unit(s)   (reorder at {p.reorder_level})")
        except ValueError:
            self.current.configure(text="Current stock: -")

    @guarded
    def apply(self):
        pid = self.selected_id()
        new_qty = inventory.adjust_stock(pid, self.type_var.get(), self.qty_var.get(), self.note_var.get())
        self.qty_var.set("")
        self.note_var.set("")
        self.app.notify(f"Stock updated. New quantity: {new_qty}.", "success")
        self.app.refresh_all()

    def refresh(self):
        products = inventory.list_products()
        self.id_map = {f"{p.product_id} - {p.name}": p.product_id for p in products}
        labels = list(self.id_map)
        self.product_box.configure(values=labels)
        if self.product_var.get() not in self.id_map:
            self.product_var.set("")
        self.filter_box.configure(values=["All products"] + labels)
        if self.filter_var.get() not in self.id_map and self.filter_var.get() != "All products":
            self.filter_var.set("All products")
        self.show_current()
        self.alert_table.clear()
        for p in inventory.low_stock_products()[:15]:
            self.alert_table.add((p.name, p.quantity, p.reorder_level), tag="out" if p.quantity == 0 else "low")
        self.refresh_history()

    def refresh_history(self):
        label = self.filter_var.get()
        pid = self.id_map.get(label) if label != "All products" else None
        self.history.clear()
        for m in inventory.movement_history(pid, 300):
            change = f"+{m['quantity']}" if (m["movement_type"] == "IN" or
                                             (m["movement_type"] == "ADJUST" and m["quantity"] > 0)) else (
                     f"-{abs(m['quantity'])}")
            self.history.add((m["movement_date"], m["product_name"], m["movement_type"], change,
                              "" if m["balance_after"] is None else m["balance_after"], m["note"] or ""))
