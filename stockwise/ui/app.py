"""Main application window (Member 1 - Integration & Navigation).

The window has a dark sidebar (navigation), a content area that shows one
page at a time, and a status bar that displays success / error messages.
"""
import ctypes
import sys
import tkinter as tk
import traceback

from . import __version__, config
from .database import initialize_database
from .ui import theme as t
from .ui.billing import BillingPage
from .ui.dashboard import DashboardPage
from .ui.invoices import InvoicesPage
from .ui.products import ProductsPage
from .ui.reports import ReportsPage
from .ui.stock import StockPage

PAGES = [("dashboard", "Dashboard", DashboardPage), ("products", "Products", ProductsPage),
         ("stock", "Stock Control", StockPage), ("billing", "Billing", BillingPage),
         ("invoices", "Invoices", InvoicesPage), ("reports", "Reports", ReportsPage)]


class StockWiseApp(tk.Tk):
    def __init__(self):
        super().__init__()
        initialize_database()                       # creates stockwise.db on first launch
        self.title("StockWise - Inventory & Sales Management")
        # fit small laptop screens (e.g. 1366x768) and centre the window
        width = min(1280, self.winfo_screenwidth() - 40)
        height = min(800, self.winfo_screenheight() - 90)
        left = max(0, (self.winfo_screenwidth() - width) // 2)
        self.geometry(f"{width}x{height}+{left}+10")
        self.minsize(min(1100, width), min(680, height))
        self.configure(bg=t.BG)
        t.apply_style(self)
        self.nav_buttons = {}
        self.pages = {}
        self.current = None
        self._notice_job = None
        self._build_sidebar()
        content = tk.Frame(self, bg=t.BG)
        content.pack(side="right", fill="both", expand=True)
        self.status = tk.Label(content, text="", anchor="w", bg=t.BG, fg=t.MUTED, font=t.F_BOLD, padx=26, pady=8)
        self.status.pack(side="bottom", fill="x")
        self.stage = tk.Frame(content, bg=t.BG)
        self.stage.pack(fill="both", expand=True)
        for key, _label, page_class in PAGES:
            page = page_class(self.stage, self)
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.pages[key] = page
        self._bind_shortcuts()
        self.show("dashboard")
        self.report_callback_exception = self._unexpected_error

    # ----------------------------------------------------------- layout
    def _build_sidebar(self):
        bar = tk.Frame(self, bg=t.SIDEBAR, width=230)
        bar.pack(side="left", fill="y")
        bar.pack_propagate(False)
        tk.Label(bar, text="▦ STOCKWISE", bg=t.SIDEBAR, fg="white",
                 font=(t.FONT, 17, "bold")).pack(anchor="w", padx=22, pady=(26, 0))
        tk.Label(bar, text="Inventory & Sales", bg=t.SIDEBAR, fg="#94A3B8",
                 font=t.F_SMALL).pack(anchor="w", padx=24, pady=(0, 26))
        for key, label, _cls in PAGES:
            btn = tk.Label(bar, text=f"   {label}", anchor="w", bg=t.SIDEBAR, fg="#CBD5E1",
                           font=(t.FONT, 11, "bold"), padx=14, pady=11, cursor="hand2")
            btn.pack(fill="x", padx=12, pady=2)
            btn.bind("<Button-1>", lambda _e, k=key: self.show(k))
            btn.bind("<Enter>", lambda _e, b=btn, k=key: b.configure(bg=t.SIDEBAR_ACTIVE if k == self.current else t.SIDEBAR_HOVER))
            btn.bind("<Leave>", lambda _e, b=btn, k=key: b.configure(bg=t.SIDEBAR_ACTIVE if k == self.current else t.SIDEBAR))
            self.nav_buttons[key] = btn
        tk.Label(bar, text=f"v{__version__}  •  Python + Tkinter + SQLite", bg=t.SIDEBAR, fg="#64748B",
                 font=(t.FONT, 8)).pack(side="bottom", anchor="w", padx=22, pady=16)
        tk.Label(bar, text="Bennett University\n2026CSAE100 - G26", bg=t.SIDEBAR, fg="#64748B",
                 font=(t.FONT, 8), justify="left").pack(side="bottom", anchor="w", padx=22)

    # ------------------------------------------------------- keyboard shortcuts
    def _bind_shortcuts(self):
        """Ctrl+1..6 open the screens in sidebar order; Ctrl+F jumps to product search."""
        for number, (key, _label, _cls) in enumerate(PAGES, start=1):
            for seq in (f"<Control-Key-{number}>", f"<Control-KP_{number}>"):
                self.bind_all(seq, lambda _e, k=key: self.show(k))
        for seq in ("<Control-f>", "<Control-F>"):
            self.bind_all(seq, lambda _e: self._focus_search())
        self.after(300, self.focus_force)          # make sure the window receives key presses

    def _focus_search(self):
        self.show("products")
        self.pages["products"].focus_search()

    # ------------------------------------------------------- navigation
    def show(self, key):
        self.current = key
        for k, btn in self.nav_buttons.items():
            btn.configure(bg=t.SIDEBAR_ACTIVE if k == key else t.SIDEBAR, fg="white" if k == key else "#CBD5E1")
        page = self.pages[key]
        page.refresh()
        page.lift()

    def refresh_all(self):
        """Call after any data change so every screen shows fresh numbers."""
        for page in self.pages.values():
            page.refresh()

    # ------------------------------------------------------ status bar
    def notify(self, message, kind="info"):
        colours = {"success": ("#DCFCE7", "#166534"), "error": ("#FEE2E2", "#991B1B"),
                   "info": (t.BG, t.MUTED)}
        bg, fg = colours.get(kind, colours["info"])
        prefix = {"success": "✔  ", "error": "⚠  ", "info": ""}.get(kind, "")
        self.status.configure(text=prefix + message, bg=bg, fg=fg)
        if self._notice_job:
            self.after_cancel(self._notice_job)
        self._notice_job = self.after(9000, lambda: self.status.configure(text="", bg=t.BG))

    def _unexpected_error(self, exc, val, tb):
        text = "".join(traceback.format_exception(exc, val, tb))
        try:
            with open(config.app_folder() / "stockwise_error.log", "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            pass
        self.notify(f"Unexpected error: {val}. Details saved in stockwise_error.log", "error")


def enable_high_dpi():
    """Make text sharp on Windows laptops with display scaling."""
    if sys.platform.startswith("win"):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # type: ignore[attr-defined]
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()  # type: ignore[attr-defined]
            except Exception:
                pass


def main():
    enable_high_dpi()
    app = StockWiseApp()
    app.mainloop()
