"""Input widgets for poles and zeros."""

import tkinter as tk
from tkinter import ttk, messagebox


class FactorListFrame(ttk.LabelFrame):
    """Common actions for both factor editors."""

    def __init__(self, master, title, on_change):
        super().__init__(master, text=title, padding=8)
        self.on_change = on_change
        self.values = []
        self.row = ttk.Frame(self)
        self.row.pack(fill="x")
        ttk.Button(self.row, text="Remove selected", command=self.remove).pack(side="right")
        ttk.Button(self.row, text="Add", style="Secondary.TButton",
                   command=self.add).pack(side="right", padx=6)
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, pady=(6, 0))
        scroll = ttk.Scrollbar(body)
        scroll.pack(side="right", fill="y")
        self.listbox = tk.Listbox(body, height=1, exportselection=False,
                                  yscrollcommand=scroll.set)
        self.listbox.pack(fill="both", expand=True)
        scroll.configure(command=self.listbox.yview)
        self.listbox.bind("<Delete>", lambda event: self.remove())

    def remove(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        self.listbox.delete(idx)
        self.values.pop(idx)
        self.on_change()

    def clear(self):
        self.values = []
        self.listbox.delete(0, 'end')
        self.on_change()


class RealListFrame(FactorListFrame):
    """Edit time constants for real first-order factors."""

    def __init__(self, master, title, on_change):
        super().__init__(master, title, on_change)
        row = self.row
        ttk.Label(row, text="τ [s]").pack(side='left')
        self.entry = ttk.Entry(row, width=10)
        self.entry.pack(side='left', padx=4)
        self.entry.bind("<Return>", lambda event: self.add())

    def add_value(self, val):
        self.values.append(val)
        self.listbox.insert('end', f"τ = {val:g} s")
        self.listbox.see("end")
        self.on_change()

    def add(self):
        txt = self.entry.get().strip().replace(',', '.')
        if not txt:
            return
        try:
            val = float(txt)
        except ValueError:
            messagebox.showerror("Error", f"Invalid value: {txt}")
            return
        if val == 0:
            messagebox.showerror("Error", "tau must be nonzero.")
            return
        self.add_value(val)
        self.entry.delete(0, 'end')


class ComplexListFrame(FactorListFrame):
    """Edit natural frequency and damping ratio pairs for second-order factors."""

    def __init__(self, master, title, on_change):
        super().__init__(master, title, on_change)
        row = self.row
        ttk.Label(row, text="ωₙ [rad/s]").pack(side='left')
        self.entry_wn = ttk.Entry(row, width=8)
        self.entry_wn.pack(side='left', padx=4)
        ttk.Label(row, text="ζ").pack(side='left')
        self.entry_zeta = ttk.Entry(row, width=8)
        self.entry_zeta.pack(side='left', padx=4)
        self.entry_wn.bind("<Return>", lambda event: self.entry_zeta.focus_set())
        self.entry_zeta.bind("<Return>", lambda event: self.add())

    def add_value(self, wn, zeta):
        self.values.append((wn, zeta))
        self.listbox.insert('end', f"ωₙ = {wn:g} rad/s,  ζ = {zeta:g}")
        self.listbox.see("end")
        self.on_change()

    def add(self):
        try:
            wn = float(self.entry_wn.get().strip().replace(',', '.'))
            zeta = float(self.entry_zeta.get().strip().replace(',', '.'))
        except ValueError:
            messagebox.showerror("Error", "wn and zeta must be numbers.")
            return
        if wn <= 0:
            messagebox.showerror("Error", "wn must be positive.")
            return
        self.add_value(wn, zeta)
        self.entry_wn.delete(0, 'end')
        self.entry_zeta.delete(0, 'end')
