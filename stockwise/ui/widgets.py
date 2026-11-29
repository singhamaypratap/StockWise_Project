"""Reusable UI building blocks: cards, KPI tiles, buttons, tables and charts."""
import functools
import sqlite3
import tkinter as tk
from tkinter import ttk

from . import theme as t


# ------------------------------------------------------------------ helpers
def guarded(method):
    """Decorator for button handlers.
    Friendly errors (ValueError / ValidationError) are shown in the status bar
    instead of crashing the program."""
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except ValueError as err:
            self.app.notify(str(err), "error")
        except sqlite3.Error as err:
            self.app.notify(f"Database problem: {err}", "error")
    return wrapper


def make_button(parent, text, command, kind="primary", padx=16):
    colours = {
        "primary": (t.ACCENT, "white", t.ACCENT_DARK),
        "secondary": ("#E8ECF7", t.TEXT, "#D5DCF0"),
        "danger": ("#FEE2E2", t.DANGER, "#FECACA"),
        "success": (t.SUCCESS, "white", "#15803D"),
    }
    bg, fg, hover = colours[kind]
    btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, activebackground=hover,
                    activeforeground=fg, relief="flat", bd=0, padx=padx, pady=7,
                    font=t.F_BOLD, cursor="hand2", highlightthickness=0)
    btn.bind("<Enter>", lambda _e: btn.configure(bg=hover))
    btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
    return btn


def card(parent, **grid_or_pack):
    frame = tk.Frame(parent, bg=t.CARD, highlightbackground=t.BORDER, highlightthickness=1)
    return frame


def section_title(parent, text, bg=t.CARD):
    return tk.Label(parent, text=text, bg=bg, fg=t.TEXT, font=t.F_H2)


def field(parent, row, column, label, variable, width=20, columnspan=1):
    """Label above an Entry, placed on a grid."""
    tk.Label(parent, text=label, bg=t.CARD, fg=t.MUTED, font=t.F_SMALL).grid(
        row=row, column=column, sticky="w", padx=(0, 10), pady=(8, 0), columnspan=columnspan)
    entry = ttk.Entry(parent, textvariable=variable, width=width)
    entry.grid(row=row + 1, column=column, sticky="ew", padx=(0, 10), pady=(2, 0), columnspan=columnspan)
    return entry


# -------------------------------------------------------------------- KPI
class KpiCard(tk.Frame):
    """A statistic tile: coloured strip, small title, big number, hint line."""
    def __init__(self, parent, title, accent=t.ACCENT):
        super().__init__(parent, bg=t.CARD, highlightbackground=t.BORDER, highlightthickness=1)
        tk.Frame(self, bg=accent, width=5).pack(side="left", fill="y")
        body = tk.Frame(self, bg=t.CARD)
        body.pack(side="left", fill="both", expand=True, padx=14, pady=10)
        tk.Label(body, text=title.upper(), bg=t.CARD, fg=t.MUTED, font=(t.FONT, 8, "bold")).pack(anchor="w")
        self.value = tk.Label(body, text="0", bg=t.CARD, fg=t.TEXT, font=t.F_KPI)
        self.value.pack(anchor="w")
        self.hint = tk.Label(body, text="", bg=t.CARD, fg=t.MUTED, font=t.F_SMALL)
        self.hint.pack(anchor="w")

    def set(self, value, hint="", colour=None):
        self.value.configure(text=str(value), fg=colour or t.TEXT)
        self.hint.configure(text=hint)


# ------------------------------------------------------------------ table
class Table(tk.Frame):
    """Treeview with scrollbar, zebra stripes and status colours.
    columns = [(key, heading, width, anchor), ...]"""
    def __init__(self, parent, columns, height=10):
        super().__init__(parent, bg=t.CARD)
        self.col_keys = [c[0] for c in columns]
        self.tree = ttk.Treeview(self, columns=self.col_keys, show="headings", height=height,
                                 selectmode="browse")
        for key, heading, width, anchor in columns:
            self.tree.heading(key, text=heading)
            self.tree.column(key, width=width, minwidth=40, anchor=anchor, stretch=True)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.tag_configure("even", background=t.CARD)
        self.tree.tag_configure("odd", background=t.ROW_ALT)
        self.tree.tag_configure("low", background=t.LOW_BG)
        self.tree.tag_configure("out", background=t.OUT_BG)
        self._count = 0

    def clear(self):
        self.tree.delete(*self.tree.get_children())
        self._count = 0

    def add(self, values, iid=None, tag=None):
        stripe = "odd" if self._count % 2 else "even"
        tags = (tag,) if tag else (stripe,)
        if iid is None:
            self.tree.insert("", "end", values=values, tags=tags)
        else:
            self.tree.insert("", "end", iid=str(iid), values=values, tags=tags)
        self._count += 1

    def selected(self):
        sel = self.tree.selection()
        return sel[0] if sel else None

    def bind_select(self, callback):
        self.tree.bind("<<TreeviewSelect>>", lambda _e: callback())

    def bind_double(self, callback):
        self.tree.bind("<Double-1>", lambda _e: callback())


# ----------------------------------------------------------------- charts
class BarChart(tk.Canvas):
    """Simple bar chart drawn on a Canvas (no extra libraries needed).
    horizontal=False -> vertical columns (good for dates)
    horizontal=True  -> horizontal bars (good for long category names)"""
    def __init__(self, parent, horizontal=False, colour=t.ACCENT, height=220, formatter=None):
        super().__init__(parent, height=height, bg=t.CARD, highlightthickness=0)
        self.horizontal = horizontal
        self.colour = colour
        self.formatter = formatter or (lambda v: f"{v:,.0f}")
        self.labels = []
        self.values = []
        self.bind("<Configure>", lambda _e: self.redraw())

    def set_data(self, labels, values):
        self.labels, self.values = list(labels), [float(v) for v in values]
        self.redraw()

    def redraw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 40 or h < 40:
            return
        if not self.values or max(self.values) <= 0:
            self.create_text(w / 2, h / 2, text="No sales data yet", fill=t.MUTED, font=t.F_BODY)
            return
        peak = max(self.values)
        n = len(self.values)
        if self.horizontal:
            label_w, right_pad = 130, 80
            row_h = (h - 16) / n
            bar_h = min(26, row_h * 0.62)
            for i, (lab, val) in enumerate(zip(self.labels, self.values)):
                y = 8 + i * row_h + row_h / 2
                bar_w = max(3, (w - label_w - right_pad) * val / peak)
                self.create_text(label_w - 10, y, text=lab[:20], anchor="e", fill=t.TEXT, font=t.F_SMALL)
                self.create_rectangle(label_w, y - bar_h / 2, label_w + bar_w, y + bar_h / 2,
                                      fill=self.colour, outline="")
                self.create_text(label_w + bar_w + 8, y, text=self.formatter(val), anchor="w",
                                 fill=t.MUTED, font=t.F_SMALL)
        else:
            top, bottom, side = 26, 26, 12
            slot = (w - 2 * side) / n
            bar_w = min(48, slot * 0.6)
            base = h - bottom
            self.create_line(side, base, w - side, base, fill=t.BORDER)
            for i, (lab, val) in enumerate(zip(self.labels, self.values)):
                cx = side + slot * i + slot / 2
                bar_h = (base - top) * val / peak
                self.create_rectangle(cx - bar_w / 2, base - bar_h, cx + bar_w / 2, base,
                                      fill=self.colour if val > 0 else t.BORDER, outline="")
                if val > 0:
                    self.create_text(cx, base - bar_h - 8, text=self.formatter(val),
                                     fill=t.MUTED, font=(t.FONT, 8))
                self.create_text(cx, base + 13, text=lab, fill=t.MUTED, font=(t.FONT, 8))
