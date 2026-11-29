"""A tiny stand-in for Tkinter so the UI code can be smoke-tested on a machine
that has no display / no Tk. It records behaviour; it draws nothing.
(Only used by ui_smoke_test.py when real Tkinter is unavailable.)"""
import itertools
import sys
import types


class Widget:
    def __init__(self, parent=None, *args, **kw):
        self._opts = dict(kw)
        self.parent = parent

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: None          # pack, grid, bind, tkraise, ...

    def configure(self, *_a, **kw):
        self._opts.update(kw)

    config = configure

    def __setitem__(self, key, value):
        self._opts[key] = value

    def __getitem__(self, key):
        return self._opts.get(key, ())

    def cget(self, key):
        return self._opts.get(key, "")

    def winfo_screenwidth(self):
        return 1920

    def winfo_screenheight(self):
        return 1080

    def winfo_width(self):
        return 800

    def winfo_height(self):
        return 400


class Tk(Widget):
    pass


class Toplevel(Widget):
    def destroy(self):
        pass


class StringVar:
    def __init__(self, master=None, value=""):
        self._v, self._cbs = value, []

    def get(self):
        return self._v

    def set(self, value):
        self._v = value
        for cb in self._cbs:
            cb()

    def trace_add(self, _mode, callback):
        self._cbs.append(lambda: callback())


class BooleanVar(StringVar):
    def __init__(self, master=None, value=False):
        super().__init__(master, value)


class Treeview(Widget):
    _ids = itertools.count(1)

    def __init__(self, parent=None, *a, **kw):
        super().__init__(parent, *a, **kw)
        self.rows, self._sel = {}, []

    def insert(self, _parent, _index, values=(), tags=(), **kw):
        iid = f"I{next(self._ids)}"
        self.rows[iid] = tuple(str(v) for v in values)
        return iid

    def delete(self, *iids):
        for i in iids:
            self.rows.pop(i, None)
        self._sel = [i for i in self._sel if i in self.rows]

    def get_children(self, *_):
        return tuple(self.rows)

    def selection(self):
        return tuple(self._sel)

    def selection_set(self, iid):
        self._sel = [iid]

    def selection_remove(self, *iids):
        self._sel = [i for i in self._sel if i not in iids]

    def item(self, iid, option=None):
        return self.rows[iid] if option == "values" else {}


class Messages:
    """Records every pop-up instead of showing it."""
    log = []

    @classmethod
    def _rec(cls, kind):
        def fn(title="", message="", **kw):
            cls.log.append((kind, title, message))
            return True
        return fn


def install():
    """Register fake 'tkinter', 'tkinter.ttk', 'tkinter.messagebox', 'tkinter.filedialog'."""
    tk = types.ModuleType("tkinter")
    ttk = types.ModuleType("tkinter.ttk")
    mb = types.ModuleType("tkinter.messagebox")
    fd = types.ModuleType("tkinter.filedialog")
    for name in ("Frame", "Label", "Button", "Canvas", "Text", "Menu", "Entry"):
        setattr(tk, name, type(name, (Widget,), {}))
    tk.Tk, tk.Toplevel, tk.StringVar, tk.TclError = Tk, Toplevel, StringVar, Exception
    tk.BooleanVar = BooleanVar
    tk.ttk, tk.messagebox, tk.filedialog = ttk, mb, fd
    for name in ("Frame", "Label", "Entry", "Combobox", "Spinbox", "Button", "Radiobutton", "Checkbutton", "Separator",
                 "Scrollbar", "Notebook", "Style"):
        setattr(ttk, name, type(name, (Widget,), {}))
    ttk.Treeview = Treeview
    for kind in ("showinfo", "showerror", "showwarning", "askyesno"):
        setattr(mb, kind, Messages._rec(kind))
    fd.asksaveasfilename = lambda **kw: ""
    sys.modules.update({"tkinter": tk, "tkinter.ttk": ttk, "tkinter.messagebox": mb, "tkinter.filedialog": fd})
