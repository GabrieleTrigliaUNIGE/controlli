"""Main window and parameter input."""

import tkinter as tk
from tkinter import ttk, messagebox

from root_locus_window import RootLocusWindow
from widgets import ComplexListFrame, RealListFrame
from plot_windows import open_bode_window, open_nyquist_window
from transfer_function import TransferFunction, make_freq_vector
from ui_theme import NAVY, configure_style


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bode & Nyquist")
        configure_style(self)
        self.gain = tk.StringVar(self, "1")
        self.exponent = tk.StringVar(self, "0")
        self.preview = tk.StringVar(self)
        self._build_ui()
        for value in (self.gain, self.exponent):
            value.trace_add("write", self._refresh_preview)
        self._refresh_preview()
        self.update_idletasks()
        width, height = self.winfo_reqwidth(), self.winfo_reqheight()
        self.minsize(width, height)
        self.geometry(f"{max(width, 600)}x{max(height, min(520, self.winfo_screenheight() - 100))}")

    def _build_ui(self):
        actions = ttk.Frame(self, padding=(16, 12))
        actions.pack(side="bottom", fill="x")
        ttk.Button(actions, text="Load example", command=self.load_example).pack(side="left")
        ttk.Button(actions, text="Exit", command=self.destroy).pack(side="left", padx=6)
        ttk.Button(actions, text="Generate plots", style="Primary.TButton",
                   command=self.generate).pack(side="right")
        ttk.Button(actions, text="Root Locus", style="Secondary.TButton",
                   command=self.open_root_locus).pack(side="right", padx=(8, 6))

        header = tk.Frame(self, bg=NAVY, padx=18, pady=12)
        header.pack(fill="x")
        icon = tk.Canvas(header, width=32, height=28, bg=NAVY, highlightthickness=0)
        icon.pack(side="left", padx=(0, 10))
        icon.create_line(1, 21, 10, 21, 21, 6, 31, 6, width=3, fill="#51e0cc")
        ttk.Label(header, text="Transfer function", style="Header.TLabel").pack(anchor="w")
        # A read-only entry lets users select and copy even very long expressions.
        tk.Entry(header, textvariable=self.preview, state="readonly", width=1,
                 readonlybackground=NAVY, foreground="#b7f4eb", font="TkFixedFont",
                 relief="flat", highlightthickness=0).pack(fill="x", pady=(4, 0))

        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=14, pady=10)
        settings, zeros, poles = (ttk.Frame(tabs, padding=12) for _ in range(3))
        for page, title in ((settings, "Parameters"), (zeros, "Zeros"), (poles, "Poles")):
            tabs.add(page, text=title)
        tabs.enable_traversal()
        self._build_settings(settings)
        self.frame_rz, self.frame_cz = self._build_factors(zeros, "zeros")
        self.frame_rp, self.frame_cp = self._build_factors(poles, "poles")

    def _build_factors(self, page, name):
        real = RealListFrame(page, f"Real {name}   ·   1 + τs", self._refresh_preview)
        pair = ComplexListFrame(page, f"Complex {name}   ·   1 + 2ζs/ωₙ + (s/ωₙ)²",
                                self._refresh_preview)
        real.pack(fill="both", expand=True, pady=(0, 8))
        pair.pack(fill="both", expand=True)
        return real, pair

    def _build_settings(self, page):
        page.columnconfigure((0, 1), weight=1, uniform="fields")
        ttk.Label(page, text="Model parameters", style="Section.TLabel").grid(
            row=0, column=0, sticky="w", pady=(4, 10))
        self.entry_K = ttk.Entry(page, width=10, textvariable=self.gain)
        self.spin_g = ttk.Spinbox(page, from_=-5, to=5, width=5, textvariable=self.exponent)
        ttk.Separator(page).grid(row=3, columnspan=2, sticky="ew", pady=16)
        ttk.Label(page, text="Frequency range", style="Section.TLabel").grid(
            row=4, column=0, sticky="w", pady=(0, 8))
        self.auto_range = tk.BooleanVar(self, True)
        ttk.Checkbutton(page, text="Automatic", variable=self.auto_range,
                        command=self._toggle_range).grid(row=4, column=1, sticky="e", pady=(0, 8))
        self.entry_wmin = ttk.Entry(page, width=10, state="disabled")
        self.entry_wmax = ttk.Entry(page, width=10, state="disabled")
        for row, col, title, field in (
            (1, 0, "Gain K", self.entry_K), (1, 1, "Exponent g in s^g", self.spin_g),
            (5, 0, "Minimum ω [rad/s]", self.entry_wmin),
            (5, 1, "Maximum ω [rad/s]", self.entry_wmax),
        ):
            pad = (0, 8) if col == 0 else (8, 0)
            ttk.Label(page, text=title, style="Hint.TLabel").grid(
                row=row, column=col, sticky="w", padx=pad)
            field.grid(row=row + 1, column=col, sticky="ew", padx=pad, pady=(4, 0))

    def _refresh_preview(self, *_):
        try:
            self.preview.set(self._read_model().to_string())
        except (ValueError, ArithmeticError):
            self.preview.set("Enter a numeric gain and an integer exponent.")

    def _toggle_range(self):
        state = 'disabled' if self.auto_range.get() else 'normal'
        self.entry_wmin.config(state=state)
        self.entry_wmax.config(state=state)

    def load_example(self):
        self.gain.set("100")
        self.exponent.set("-2")
        self.frame_rz.clear()
        self.frame_rz.add_value(0.1)
        self.frame_rp.clear()
        self.frame_cz.clear()
        self.frame_cp.clear()
        self.frame_cp.add_value(50.0, 0.2)

    def _read_model(self):
        K = float(self.gain.get().strip().replace(',', '.'))
        g = int(self.exponent.get())
        return TransferFunction(
            K=K, g=g,
            real_zeros=self.frame_rz.values,
            real_poles=self.frame_rp.values,
            complex_zeros=self.frame_cz.values,
            complex_poles=self.frame_cp.values,
        )

    def _build_tf(self, allow_zero_gain=False):
        try:
            tf = self._read_model()
        except ValueError:
            messagebox.showerror("Error", "Check the values of K and g.")
            return None
        if tf.K == 0 and not allow_zero_gain:
            messagebox.showerror("Error", "K must be nonzero.")
            return None
        return tf

    def _build_freq_vector(self, tf):
        if self.auto_range.get():
            return make_freq_vector(tf)
        try:
            wmin = float(self.entry_wmin.get().strip().replace(',', '.'))
            wmax = float(self.entry_wmax.get().strip().replace(',', '.'))
        except ValueError:
            messagebox.showerror("Error", "Invalid frequency range.")
            return None
        if wmin <= 0 or wmax <= wmin:
            messagebox.showerror("Error", "The range must satisfy 0 < w_min < w_max.")
            return None
        return make_freq_vector(tf, wmin, wmax)

    def open_root_locus(self):
        tf = self._build_tf(allow_zero_gain=True)
        if tf is not None:
            try:
                RootLocusWindow(self, tf)
            except (ValueError, ArithmeticError) as exc:
                messagebox.showerror("Root locus", str(exc), parent=self)

    def generate(self):
        tf = self._build_tf()
        if tf is None:
            return
        w = self._build_freq_vector(tf)
        if w is None:
            return

        open_bode_window(self, tf, w)
        open_nyquist_window(self, tf, w)
