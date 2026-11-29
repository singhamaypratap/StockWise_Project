"""Base class for every screen."""
import tkinter as tk

from . import theme as t


class Page(tk.Frame):
    title = "Page"
    subtitle = ""

    def __init__(self, parent, app):
        super().__init__(parent, bg=t.BG)
        self.app = app
        head = tk.Frame(self, bg=t.BG)
        head.pack(fill="x", padx=26, pady=(20, 10))
        tk.Label(head, text=self.title, bg=t.BG, fg=t.TEXT, font=t.F_H1).pack(anchor="w")
        tk.Label(head, text=self.subtitle, bg=t.BG, fg=t.MUTED, font=t.F_BODY).pack(anchor="w")
        self.body = tk.Frame(self, bg=t.BG)
        self.body.pack(fill="both", expand=True, padx=26, pady=(0, 14))
        self.build()

    def build(self):          # overridden by each page
        pass

    def refresh(self):        # overridden by each page
        pass
