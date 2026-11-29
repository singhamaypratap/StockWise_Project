"""Data models (Member 4 - Object Model & Classes).

Small classes that describe the "things" in a shop: a Product, one line of a
shopping Cart, and a saved Invoice.  Business rules that belong to one object
live inside that object (for example Product.status).
"""
from dataclasses import dataclass, field
from typing import List

from .validation import ValidationError


@dataclass
class Product:
    product_id: int
    name: str
    category: str
    price: float
    quantity: int
    reorder_level: int

    @classmethod
    def from_row(cls, row):
        return cls(row["product_id"], row["name"], row["category"],
                   row["price"], row["quantity"], row["reorder_level"])

    @property
    def stock_value(self) -> float:
        """Money tied up in this product = price x quantity."""
        return round(self.price * self.quantity, 2)

    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.reorder_level

    @property
    def status(self) -> str:
        if self.quantity == 0:
            return "Out of stock"
        if self.is_low_stock:
            return "Low stock"
        return "In stock"


@dataclass
class CartLine:
    product_id: int
    name: str
    unit_price: float
    quantity: int

    @property
    def line_total(self) -> float:
        return round(self.unit_price * self.quantity, 2)


@dataclass
class Cart:
    """Shopping cart held in memory until checkout."""
    lines: List[CartLine] = field(default_factory=list)

    def quantity_of(self, product_id) -> int:
        return sum(l.quantity for l in self.lines if l.product_id == product_id)

    def add(self, product: Product, quantity: int):
        """Add a product. The same product is merged into one line.
        Stock is validated against what is already in the cart."""
        if quantity <= 0:
            raise ValidationError("Sale quantity must be greater than zero.")
        wanted = self.quantity_of(product.product_id) + quantity
        if wanted > product.quantity:
            in_cart = self.quantity_of(product.product_id)
            raise ValidationError(
                f"Not enough stock for {product.name}. Available: {product.quantity}"
                + (f" (you already have {in_cart} in the cart)." if in_cart else "."))
        for line in self.lines:
            if line.product_id == product.product_id:
                line.quantity = wanted
                line.unit_price = product.price
                return
        self.lines.append(CartLine(product.product_id, product.name, product.price, quantity))

    def remove(self, product_id):
        self.lines = [l for l in self.lines if l.product_id != product_id]

    def clear(self):
        self.lines = []

    @property
    def is_empty(self) -> bool:
        return not self.lines

    @property
    def subtotal(self) -> float:
        return round(sum(l.line_total for l in self.lines), 2)

    @property
    def units(self) -> int:
        return sum(l.quantity for l in self.lines)


def totals(subtotal: float, discount_percent: float):
    """Return (discount_amount, grand_total)."""
    discount = round(subtotal * discount_percent / 100.0, 2)
    return discount, round(subtotal - discount, 2)
