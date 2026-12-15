"""Shared colors and typography for the transfer function editor."""

from tkinter import font, ttk

SURFACE = "#ffffff"
INK = "#162e48"
MUTED = "#49617a"
BORDER = "#ccd9e5"
ACCENT = "#006c68"
NAVY = "#112b46"


def configure_style(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    root.configure(background="#edf3f8")
    default = font.nametofont("TkDefaultFont", root=root)
    bold = default.copy()
    bold.configure(weight="bold")
    heading = bold.copy()
    size = default.cget("size")
    heading.configure(size=size + (4 if size > 0 else -5))
    # Keep named fonts alive for the lifetime of the window.
    root.editor_fonts = (bold, heading)

    style.configure(".", background=SURFACE, foreground=INK)
    style.configure("Header.TLabel", background=NAVY, foreground=SURFACE, font=heading)
    style.configure("Section.TLabel", font=bold)
    style.configure("Hint.TLabel", foreground=MUTED)
    style.configure("TNotebook", borderwidth=0, background="#edf3f8", tabmargins=0)
    style.configure("TNotebook.Tab", padding=(16, 8), font=bold, borderwidth=0)
    style.map("TNotebook.Tab", background=[("selected", SURFACE), ("active", "#dce9ef"),
                                           ("!selected", "#edf3f8")],
              foreground=[("selected", ACCENT), ("!selected", MUTED)])
    style.configure("TLabelframe", bordercolor=BORDER, relief="solid")
    style.configure("TLabelframe.Label", font=bold)
    for name in ("TEntry", "TSpinbox"):
        style.configure(name, padding=5, bordercolor=BORDER, lightcolor=SURFACE,
                        darkcolor=SURFACE, fieldbackground=SURFACE)
        style.map(name, bordercolor=[("focus", ACCENT)],
                  fieldbackground=[("disabled", "#edf3f8")])
    for name, normal, hover, pressed, ink, edge in (
        ("TButton", SURFACE, "#e6f4f3", "#cfe7e6", INK, BORDER),
        ("Primary.TButton", ACCENT, "#00817a", "#004e4b", SURFACE, ACCENT),
        ("Secondary.TButton", "#def3f0", "#caeae6", "#b4dcd7", "#005652", "#def3f0"),
    ):
        style.configure(name, padding=(10, 6), width=0, relief="flat", font=bold,
                        foreground=ink, bordercolor=edge, focuscolor=ink)
        colors = [("pressed", pressed), ("active", hover)]
        for option in ("background", "lightcolor", "darkcolor"):
            style.configure(name, **{option: normal})
            style.map(name, **{option: colors})
    for key, value in dict(relief="flat", highlightThickness=1, highlightBackground=BORDER,
                           highlightColor=ACCENT, foreground=INK, background="#f6f9fc",
                           selectBackground=ACCENT, selectForeground=SURFACE,
                           font="TkDefaultFont").items():
        root.option_add("*Listbox." + key, value)
