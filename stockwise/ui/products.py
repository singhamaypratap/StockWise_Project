"""Product management screen (Member 2 - CRUD, Member 3 - search & validation)."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from .. import inventory, exports
from ..config import money, CURRENCY
from . import theme as t
from .page import Page
from .widgets import Table, make_button, card, section_title, field, guarded


class ProductsPage(Page):
    title = "Products"
    subtitle = "Add, search, update and remove the items you sell."

    def build(self):
        body = self.body
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self.selected_id = None
        self.v = {k: tk.StringVar() for k in ("name", "category", "price", "quantity", "reorder")}

        # ---------- left: form ----------
        form = card(body)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        section_title(form, "Product details").pack(anchor="w", padx=16, pady=(14, 0))
        grid = tk.Frame(form, bg=t.CARD)
        grid.pack(fill="x", padx=16, pady=(0, 6))
        grid.columnconfigure(0, weight=1)
        self.id_label = tk.Label(grid, text="New product (ID is assigned automatically)", bg=t.CARD,
                                 fg=t.MUTED, font=t.F_SMALL)
        self.id_label.grid(row=0, column=0, sticky="w", pady=(8, 0))
        field(grid, 1, 0, "Product name", self.v["name"], 28)
        field(grid, 3, 0, "Category", self.v["category"], 28)
        field(grid, 5, 0, f"Unit price ({CURRENCY})", self.v["price"], 28)
        field(grid, 7, 0, "Available quantity", self.v["quantity"], 28)
        field(grid, 9, 0, "Reorder level (alert at or below)", self.v["reorder"], 28)
        btns = tk.Frame(form, bg=t.CARD)
        btns.pack(fill="x", padx=16, pady=(14, 4))
        make_button(btns, "Add product", self.add).grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=3)
        make_button(btns, "Update selected", self.update_selected, "secondary").grid(row=0, column=1, sticky="ew", pady=3)
        make_button(btns, "Delete selected", self.delete, "danger").grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=3)
        make_button(btns, "Clear form", self.clear_form, "secondary").grid(row=1, column=1, sticky="ew", pady=3)
        btns.columnconfigure((0, 1), weight=1)
        tk.Label(form, text="Tip: click a row in the table to edit it.", bg=t.CARD, fg=t.MUTED,
                 font=t.F_SMALL).pack(anchor="w", padx=16, pady=(6, 16))

        # ---------- right: search + table ----------
        right = card(body)
        right.grid(row=0, column=1, sticky="nsew")
        bar = tk.Frame(right, bg=t.CARD)
        bar.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(bar, text="Search", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL).pack(side="left")
        self.search = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.search, width=24)
        self.search_entry = entry
        entry.pack(side="left", padx=(6, 12))
        self.search.trace_add("write", lambda *_: self.refresh())
        tk.Label(bar, text="Category", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL).pack(side="left")
        self.category = tk.StringVar(value="All")
        self.category_box = ttk.Combobox(bar, textvariable=self.category, values=["All"], width=14, state="readonly")
        self.category_box.pack(side="left", padx=(6, 12))
        self.category_box.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        self.low_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(bar, text="Low stock only", variable=self.low_only, command=self.refresh).pack(side="left")
        make_button(bar, "Export CSV", self.export, "secondary").pack(side="right")

        self.table = Table(right, [("id", "ID", 50, "center"), ("name", "Product", 220, "w"),
                                   ("cat", "Category", 110, "w"), ("price", "Unit price", 90, "e"),
                                   ("qty", "Quantity", 80, "center"), ("reorder", "Reorder", 70, "center"),
                                   ("value", "Stock value", 100, "e"), ("status", "Status", 90, "w")], height=14)
        self.table.pack(fill="both", expand=True, padx=16)
        self.table.bind_select(self.on_select)
        self.total_label = tk.Label(right, text="", bg=t.CARD, fg=t.TEXT, font=t.F_BOLD)
        self.total_label.pack(anchor="e", padx=18, pady=10)

    # ---------------------------------------------------------- actions
    def values(self):
        return [self.v[k].get() for k in ("name", "category", "price", "quantity", "reorder")]

    @guarded
    def add(self):
        pid = inventory.add_product(*self.values())
        self.app.notify(f"Product added (ID {pid}).", "success")
        self.clear_form()
        self.app.refresh_all()

    @guarded
    def update_selected(self):
        if self.selected_id is None:
            raise ValueError("Select a product in the table first.")
        inventory.update_product(self.selected_id, *self.values())
        self.app.notify("Product updated.", "success")
        self.app.refresh_all()

    @guarded
    def delete(self):
        if self.selected_id is None:
            raise ValueError("Select a product in the table first.")
        product = inventory.get_product(self.selected_id)
        if messagebox.askyesno("Delete product", f"Delete '{product.name}' permanently?"):
            inventory.delete_product(self.selected_id)
            self.app.notify("Product deleted.", "success")
            self.clear_form()
            self.app.refresh_all()

    def clear_form(self):
        self.selected_id = None
        for var in self.v.values():
            var.set("")
        self.id_label.configure(text="New product (ID is assigned automatically)")
        chosen = self.table.selected()
        if chosen is not None:
            self.table.tree.selection_remove(chosen)

    def on_select(self):
        iid = self.table.selected()
        if iid is None:
            return
        p = inventory.get_product(iid)
        self.selected_id = p.product_id
        self.id_label.configure(text=f"Editing product ID {p.product_id}")
        for key, val in zip(("name", "category", "price", "quantity", "reorder"),
                            (p.name, p.category, p.price, p.quantity, p.reorder_level)):
            self.v[key].set(str(val))

    @guarded
    def export(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="stockwise_products.csv",
                                            filetypes=[("CSV file", "*.csv")])
        if path:
            exports.export_products_csv(path)
            self.app.notify(f"Products exported to {path}", "success")

    def focus_search(self):
        """Put the cursor in the search box (Ctrl+F)."""
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")

    def refresh(self):
        cats = ["All"] + inventory.list_categories()
        self.category_box.configure(values=cats)
        if self.category.get() not in cats:
            self.category.set("All")
        rows = inventory.list_products(self.search.get(), self.category.get(), self.low_only.get())
        self.table.clear()
        for p in rows:
            tag = "out" if p.quantity == 0 else ("low" if p.is_low_stock else None)
            self.table.add((p.product_id, p.name, p.category, money(p.price), p.quantity,
                            p.reorder_level, money(p.stock_value), p.status), iid=p.product_id, tag=tag)
        stats = inventory.inventory_stats()
        self.total_label.configure(
            text=f"Showing {len(rows)} product(s)   |   Total inventory value: {money(stats['inventory_value'])}")
