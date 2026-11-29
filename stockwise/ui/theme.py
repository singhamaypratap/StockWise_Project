"""Colours, fonts and ttk styling (Member 1 - Integration, Dashboard & Navigation)."""
import tkinter as tk
from tkinter import ttk

# ---- colour palette -------------------------------------------------
SIDEBAR = "#0F172A"
SIDEBAR_HOVER = "#1E293B"
SIDEBAR_ACTIVE = "#4F46E5"
BG = "#F4F6FB"
CARD = "#FFFFFF"
BORDER = "#E2E8F0"
TEXT = "#0F172A"
MUTED = "#64748B"
ACCENT = "#4F46E5"
ACCENT_DARK = "#4338CA"
SUCCESS = "#16A34A"
WARNING = "#D97706"
DANGER = "#DC2626"
INFO = "#0891B2"
ROW_ALT = "#F8FAFC"
LOW_BG = "#FEF3C7"
OUT_BG = "#FEE2E2"

FONT = "Segoe UI"
F_BODY = (FONT, 10)
F_BOLD = (FONT, 10, "bold")
F_SMALL = (FONT, 9)
F_H1 = (FONT, 20, "bold")
F_H2 = (FONT, 13, "bold")
F_KPI = (FONT, 22, "bold")
F_MONO = ("Consolas", 10)


def apply_style(root):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("Treeview", rowheight=28, font=F_BODY, background=CARD,
                    fieldbackground=CARD, foreground=TEXT, borderwidth=0)
    style.configure("Treeview.Heading", font=F_BOLD, background="#EEF2FF",
                    foreground=TEXT, relief="flat", padding=(8, 7))
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])
    style.map("Treeview.Heading", background=[("active", "#E0E7FF")])
    style.configure("TEntry", padding=6, fieldbackground="white")
    style.configure("TCombobox", padding=5, fieldbackground="white")
    style.configure("TCheckbutton", background=CARD, font=F_BODY)
    style.configure("TRadiobutton", background=CARD, font=F_BODY)
    style.configure("Vertical.TScrollbar", background="#CBD5E1", troughcolor=BG, borderwidth=0)
