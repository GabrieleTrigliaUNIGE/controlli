"""Interactive root-locus window."""

import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from root_locus import RootLocus


def _curve_data(model, end_gain):
    """NaN separators lift the plotting pen between independent paths."""
    paths = model.branch_paths(end_gain)
    if not paths:
        return np.array([], dtype=complex)
    return np.concatenate([np.append(path, complex(np.nan, np.nan)) for path in paths])


class RootLocusWindow(tk.Toplevel):
    def __init__(self, parent, tf):
        model = RootLocus(tf)
        model.closed_loop_poles(tf.K)
        end_gain = np.copysign(max(10.0, abs(tf.K)), tf.K)
        points = _curve_data(model, end_gain)
        super().__init__(parent)
        self.model = model
        self.end_gain = end_gain
        self.title("Root Locus")
        controls = ttk.Frame(self, padding=8)
        controls.pack(side="bottom", fill="x")
        ttk.Label(controls, text="Gain K").grid(row=0, column=0)
        self.gain = tk.StringVar(self, value=str(tf.K))
        entry = ttk.Entry(controls, textvariable=self.gain, width=12)
        entry.grid(row=0, column=1, padx=4)
        entry.bind("<Return>", self.apply_gain)
        ttk.Button(controls, text="Apply", command=self.apply_gain).grid(row=0, column=2)
        self.both = tk.BooleanVar(self, value=False)
        ttk.Checkbutton(controls, text="Show both gain signs", variable=self.both,
                        command=self.refresh_range).grid(row=1, column=3, sticky="w")
        self.range_label = ttk.Label(controls)
        self.range_label.grid(row=1, column=0, columnspan=3)
        self.slider = ttk.Scale(controls, from_=0, to=end_gain)
        self.slider.grid(row=0, column=3, sticky="ew", padx=8)
        controls.columnconfigure(3, weight=1)
        self.result = tk.StringVar(self)
        ttk.Label(controls, textvariable=self.result, wraplength=500).grid(
            row=2, column=0, columnspan=4, sticky="w")
        figure = Figure(figsize=(6, 4.5), constrained_layout=True)
        self.ax = figure.subplots()
        self.ax.axhline(0, color="0.6", linewidth=0.8)
        self.ax.axvline(0, color="0.6", linewidth=0.8)
        self.curve, = self.ax.plot([], [], "-", lw=1.6, color="tab:purple", label="Selected gain range")
        self.other_curve, = self.ax.plot([], [], "-", lw=1.6, color="tab:cyan",
                                         label="Opposite gain range", visible=False)
        for roots, marker, name in [(model.poles, "x", "Open-loop poles"),
                                    (model.zeros, "o", "Open-loop zeros")]:
            self.ax.plot(roots.real, roots.imag, linestyle="none", marker=marker,
                         fillstyle="none", markersize=8, label=name)
        self.selected, = self.ax.plot([], [], "o", color="#232323", fillstyle="none",
                                      markersize=10, label="Selected poles")
        self.ax.set(xlabel="Real part", ylabel="Imaginary part", title="Unity negative feedback")
        self.ax.set_aspect("equal", adjustable="box")
        self.ax.grid(alpha=0.25)

        self.canvas = FigureCanvasTkAgg(figure, master=self)
        toolbar = NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False)
        toolbar.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        widget = self.canvas.get_tk_widget()
        if self.tk.call("tk", "windowingsystem") == "x11":
            # Use the binding itself for direction across Tk versions.
            widget.bind("<Button-4>", lambda event: self.x11_zoom(event, 0.8))
            widget.bind("<Button-5>", lambda event: self.x11_zoom(event, 1.25))
        else:
            self.canvas.mpl_connect("scroll_event", self.on_scroll)
        for label, factor in (("Zoom +", 0.65), ("Zoom −", 1 / 0.65)):
            ttk.Button(toolbar, text=label, width=7,
                       command=lambda f=factor: self.zoom(f)).pack(side="left")
        self.slider.set(tf.K)
        self.slider.configure(command=self.slide)
        self.draw_range(points)
        self.show_gain(tf.K)
        self.update_idletasks()
        self.geometry(f"{self.winfo_reqwidth()}x{self.winfo_reqheight()}")

    def zoom(self, factor, x=None, y=None):
        for center, get_limits, set_limits in ((x, self.ax.get_xlim, self.ax.set_xlim),
                                               (y, self.ax.get_ylim, self.ax.set_ylim)):
            lo, hi = get_limits()
            if center is None:
                center = (lo + hi) / 2
            set_limits(center + factor * (lo - center), center + factor * (hi - center))
        self.canvas.draw_idle()

    def x11_zoom(self, event, factor):
        point = (event.x, self.canvas.figure.bbox.height - event.y)
        if self.ax.bbox.contains(*point):
            self.zoom(factor, *self.ax.transData.inverted().transform(point))

    def on_scroll(self, event):
        if event.inaxes is self.ax and event.step:
            self.zoom(0.8 ** event.step, event.xdata, event.ydata)

    def refresh_range(self):
        self.draw_range(_curve_data(self.model, self.end_gain))
        self.show_gain(self.slider.get())

    def draw_range(self, points):
        self.curve.set_label("K < 0" if self.end_gain < 0 else "K > 0")
        self.other_curve.set_visible(self.both.get())
        self.other_curve.set_label("K > 0" if self.end_gain < 0 else "K < 0")
        if self.both.get():
            other = _curve_data(self.model, -self.end_gain)
            self.other_curve.set_data(other.real, other.imag)
        self.curve.set_color("tab:red" if self.end_gain < 0 else "tab:blue")
        self.other_curve.set_color("tab:blue" if self.end_gain < 0 else "tab:red")
        self.ax.legend(handles=[line for line in self.ax.lines if line.get_visible()
                                and not line.get_label().startswith("_")], fontsize=8)
        self.curve.set_data(points.real, points.imag)
        self.selected.set_data([], [])
        self.ax.relim(visible_only=True)
        self.ax.autoscale()
        # Pad the shorter data range so even a real-axis locus has a full grid.
        x_min, x_max = self.ax.get_xlim()
        y_min, y_max = self.ax.get_ylim()
        half_span = max(x_max - x_min, y_max - y_min) / 2
        x_center = (x_min + x_max) / 2
        y_center = (y_min + y_max) / 2
        self.ax.set_xlim(x_center - half_span, x_center + half_span)
        self.ax.set_ylim(y_center - half_span, y_center + half_span)
        self.range_label.configure(text=f"K range: 0 to {self.end_gain:g}")

    def show_gain(self, gain):
        try:
            poles = self.model.closed_loop_poles(gain)
        except ValueError as exc:
            self.selected.set_data([], [])
            self.result.set(str(exc))
        else:
            self.selected.set_data(poles.real, poles.imag)
            values = ", ".join(f"{p.real:.5g}{p.imag:+.5g}j" for p in poles)
            self.result.set("Finite closed-loop poles: " + (values or "none"))
        self.canvas.draw_idle()

    def slide(self, value):
        gain = float(value)
        self.gain.set(f"{gain:.10g}")
        self.show_gain(gain)

    def apply_gain(self, event=None):
        try:
            gain = float(self.gain.get().strip().replace(",", "."))
            if not np.isfinite(gain):
                raise ValueError("Enter a finite gain.")
            if gain != 0 and not 0 <= gain / self.end_gain <= 1:
                end_gain = np.copysign(max(abs(gain), 10), gain)
                points = _curve_data(self.model, end_gain)
                self.end_gain = end_gain
                self.slider.configure(to=end_gain)
                self.draw_range(points)
            self.slider.set(gain)
            self.show_gain(gain)
        except (ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
            messagebox.showerror("Root locus", str(exc), parent=self)
