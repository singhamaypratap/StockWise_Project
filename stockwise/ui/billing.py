"""Sales & billing screen (Member 5)."""
import tkinter as tk
from tkinter import ttk, filedialog

from .. import inventory, sales, exports, config
from ..config import money
from ..models import Cart, totals
from ..validation import parse_int, parse_percent
from . import theme as t
from .page import Page
from .widgets import Table, make_button, card, section_title, field, guarded


class BillingPage(Page):
    title = "Billing"
    subtitle = "Pick products, build a cart, check out and print the invoice."

    def build(self):
        body = self.body
        body.columnconfigure((0, 1), weight=1, uniform="b")
        body.rowconfigure(0, weight=1)
        self.cart = Cart()
        self.search = tk.StringVar()
        self.qty = tk.StringVar(value="1")
        self.customer = tk.StringVar()
        self.payment = tk.StringVar(value=config.PAYMENT_METHODS[0])
        self.discount = tk.StringVar(value="0")

        # ---------- left: product picker ----------
        left = card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        section_title(left, "1. Select product").pack(anchor="w", padx=16, pady=(14, 6))
        bar = tk.Frame(left, bg=t.CARD)
        bar.pack(fill="x", padx=16)
        tk.Label(bar, text="Search", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL).pack(side="left")
        ttk.Entry(bar, textvariable=self.search, width=26).pack(side="left", padx=8)
        self.search.trace_add("write", lambda *_: self.refresh_products())
        self.picker = Table(left, [("id", "ID", 45, "center"), ("name", "Product", 190, "w"),
                                   ("price", "Price", 80, "e"), ("avail", "Available", 70, "center")], height=12)
        self.picker.pack(fill="both", expand=True, padx=16, pady=10)
        self.picker.bind_double(self.add_to_cart)
        add_row = tk.Frame(left, bg=t.CARD)
        add_row.pack(fill="x", padx=16, pady=(0, 16))
        tk.Label(add_row, text="Quantity", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL).pack(side="left")
        qty_entry = ttk.Entry(add_row, textvariable=self.qty, width=7)
        qty_entry.pack(side="left", padx=8)
        qty_entry.bind("<Return>", lambda _e: self.add_to_cart())
        make_button(add_row, "Add to cart", self.add_to_cart).pack(side="left")
        tk.Label(add_row, text="(or double-click a product)", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL).pack(side="left", padx=10)

        # ---------- right: cart + checkout ----------
        right = card(body)
        right.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        section_title(right, "2. Cart & checkout").pack(anchor="w", padx=16, pady=(14, 6))
        self.cart_table = Table(right, [("name", "Product", 170, "w"), ("qty", "Qty", 45, "center"),
                                        ("price", "Rate", 80, "e"), ("total", "Line total", 95, "e")], height=7)
        self.cart_table.pack(fill="both", expand=True, padx=16)
        row = tk.Frame(right, bg=t.CARD)
        row.pack(fill="x", padx=16, pady=(8, 0))
        make_button(row, "Remove selected", self.remove_line, "secondary").pack(side="left")
        make_button(row, "Clear cart", self.clear_cart, "danger").pack(side="left", padx=8)

        form = tk.Frame(right, bg=t.CARD)
        form.pack(fill="x", padx=16)
        form.columnconfigure((0, 1, 2), weight=1)
        field(form, 0, 0, "Customer (optional)", self.customer, 16)
        tk.Label(form, text="Payment", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL).grid(row=0, column=1, sticky="w", pady=(8, 0))
        ttk.Combobox(form, textvariable=self.payment, values=list(config.PAYMENT_METHODS), state="readonly",
                     width=10).grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=(2, 0))
        field(form, 0, 2, "Discount %", self.discount, 8)
        self.discount.trace_add("write", lambda *_: self.update_totals())

        sums = tk.Frame(right, bg=t.CARD)
        sums.pack(fill="x", padx=16, pady=(12, 0))
        self.sub_label = tk.Label(sums, text="", bg=t.CARD, fg=t.MUTED, font=t.F_BODY)
        self.sub_label.pack(anchor="e")
        self.disc_label = tk.Label(sums, text="", bg=t.CARD, fg=t.MUTED, font=t.F_BODY)
        self.disc_label.pack(anchor="e")
        self.total_label = tk.Label(sums, text="", bg=t.CARD, fg=t.TEXT, font=(t.FONT, 20, "bold"))
        self.total_label.pack(anchor="e")
        make_button(right, "Checkout & generate invoice", self.checkout, "success").pack(fill="x", padx=16, pady=(8, 16))
        self.update_totals()

    # ---------------------------------------------------------- actions
    @guarded
    def add_to_cart(self):
        iid = self.picker.selected()
        if iid is None:
            raise ValueError("Select a product from the list first.")
        qty = parse_int(self.qty.get(), "Quantity", minimum=1)
        self.cart.add(inventory.get_product(iid), qty)
        self.qty.set("1")
        self.render_cart()

    @guarded
    def remove_line(self):
        iid = self.cart_table.selected()
        if iid is None:
            raise ValueError("Select a cart line to remove.")
        self.cart.remove(int(iid))
        self.render_cart()

    def clear_cart(self):
        self.cart.clear()
        self.render_cart()

    def render_cart(self):
        self.cart_table.clear()
        for line in self.cart.lines:
            self.cart_table.add((line.name, line.quantity, money(line.unit_price), money(line.line_total)),
                                iid=line.product_id)
        self.update_totals()

    def update_totals(self):
        try:
            percent = parse_percent(self.discount.get())
        except ValueError:
            percent = 0.0
        discount, total = totals(self.cart.subtotal, percent)
        self.sub_label.configure(text=f"Subtotal ({self.cart.units} item(s)):  {money(self.cart.subtotal)}")
        self.disc_label.configure(text=f"Discount ({percent:g}%):  -{money(discount)}")
        self.total_label.configure(text=f"Total  {money(total)}")

    @guarded
    def checkout(self):
        sale_id = sales.create_sale(self.cart, self.customer.get(), self.payment.get(), self.discount.get())
        self.cart.clear()
        self.customer.set("")
        self.discount.set("0")
        self.render_cart()
        self.app.notify(f"Sale completed - invoice INV-{sale_id:05d} saved and stock updated.", "success")
        self.app.refresh_all()
        show_invoice(self.app, sale_id)

    def refresh_products(self):
        self.picker.clear()
        for p in inventory.list_products(self.search.get()):
            tag = "out" if p.quantity == 0 else ("low" if p.is_low_stock else None)
            self.picker.add((p.product_id, p.name, money(p.price), p.quantity), iid=p.product_id, tag=tag)

    def refresh(self):
        self.refresh_products()
        # stock may have changed elsewhere: drop cart lines that no longer fit
        for line in list(self.cart.lines):
            try:
                if inventory.get_product(line.product_id).quantity < line.quantity:
                    self.cart.remove(line.product_id)
            except ValueError:
                self.cart.remove(line.product_id)
        self.render_cart()


def show_invoice(app, sale_id):
    """Pop-up window with the formatted invoice and a Save button."""
    win = tk.Toplevel(app)
    win.title("Invoice")
    win.configure(bg=t.BG)
    win.geometry("620x560")
    win.transient(app)
    text = tk.Text(win, font=t.F_MONO, bg="white", fg=t.TEXT, relief="flat", padx=14, pady=12, wrap="none")
    text.pack(fill="both", expand=True, padx=14, pady=(14, 8))
    text.insert("1.0", exports.invoice_text(sale_id))
    text.configure(state="disabled")
    bar = tk.Frame(win, bg=t.BG)
    bar.pack(fill="x", padx=14, pady=(0, 14))

    def save():
        path = filedialog.asksaveasfilename(parent=win, defaultextension=".txt",
                                            initialfile=f"INV-{sale_id:05d}.txt",
                                            filetypes=[("Text file", "*.txt")])
        if path:
            exports.save_invoice_text(sale_id, path)
            app.notify(f"Invoice saved to {path}", "success")

    make_button(bar, "Save as text file", save, "secondary").pack(side="left")
    make_button(bar, "Close", win.destroy).pack(side="right")
    win.lift()
    return win
