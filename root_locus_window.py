"""Interactive root-locus window."""

import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from root_locus import RootLocus


def _curve_data(paths):
    """NaN separators lift the plotting pen between independent paths."""
    if not paths:
        return np.array([], dtype=complex)
    return np.concatenate([np.append(path, complex(np.nan, np.nan)) for path in paths])


class RootLocusWindow(tk.Toplevel):
    def __init__(self, parent, tf):
        model = RootLocus(tf)
        model.closed_loop_poles(tf.K)
        end_gain = np.copysign(max(10.0, abs(tf.K)), tf.K)
        points = model.branch_paths(end_gain)
        super().__init__(parent)
        self.guides = []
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
        self.both = tk.BooleanVar(self, value=True)
        ttk.Checkbutton(controls, text="Show RL and CRL", variable=self.both,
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
        self.draw_range(self.model.branch_paths(self.end_gain))
        self.show_gain(self.slider.get())

    def draw_range(self, points):
        for artist in self.guides:
            artist.remove()
        self.guides.clear()
        sweeps = [(self.curve, self.end_gain, points)]
        self.other_curve.set_visible(self.both.get())
        if self.both.get():
            sweeps.append((self.other_curve, -self.end_gain,
                           self.model.branch_paths(-self.end_gain)))
        for line, gain, paths in sweeps:
            direct = self.model.is_direct(gain)
            name = "RL" if direct else "CRL"
            line.set_label(f"{name} (GUI K {'>' if gain > 0 else '<'} 0)")
            line.set_color("tab:red" if direct else "tab:blue")
            data = _curve_data(paths)
            line.set_data(data.real, data.imag)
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
        for line, gain, paths in sweeps:
            color = line.get_color()
            for path in paths:
                self.add_arrows(path, color)
            center, angles = self.model.asymptotes(gain)
            for angle in angles:
                tip = center + 4 * half_span * np.exp(1j * angle)
                guide, = self.ax.plot([center, tip.real], [0, tip.imag], "--",
                                      color=color, alpha=0.55, lw=1, zorder=1)
                self.guides.append(guide)
        labels = [line for line in self.ax.lines if line.get_visible()
                  and not line.get_label().startswith("_")]
        self.ax.legend(handles=labels, fontsize=8)
        self.range_label.configure(text=f"K range: 0 to {self.end_gain:g}")

    def add_arrows(self, path, color):
        # Mark each real or complex stretch in order of increasing gain magnitude.
        real = np.abs(path.imag) <= 1e-7 * np.maximum(1, np.abs(path))
        for stretch in np.split(path, np.flatnonzero(real[1:] != real[:-1]) + 1):
            distances = np.cumsum(abs(np.diff(stretch)))
            if not distances.size or distances[-1] < 1e-8:
                continue
            idx = np.searchsorted(distances, distances[-1] * 0.5)
            direction = stretch[idx + 1] - stretch[idx]
            point = stretch[idx]
            arrow, = self.ax.plot(point.real, point.imag, linestyle="none",
                                  marker=(3, 0, np.degrees(np.angle(direction)) - 90),
                                  markersize=6, color=color, zorder=3)
            self.guides.append(arrow)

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
                points = self.model.branch_paths(end_gain)
                self.end_gain = end_gain
                self.slider.configure(to=end_gain)
                self.draw_range(points)
            self.slider.set(gain)
            self.show_gain(gain)
        except (ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
            messagebox.showerror("Root locus", str(exc), parent=self)
