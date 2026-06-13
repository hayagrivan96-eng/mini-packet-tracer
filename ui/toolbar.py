"""
ui/toolbar.py
-------------
Top toolbar for Mini Packet Tracer.
Provides buttons for common actions and mode switching.
"""

import tkinter as tk
from tkinter import ttk

from utils.theme import C, F, S


# Toolbar button definitions: (key, label, tooltip)
TOOLBAR_BUTTONS = [
    ("new",        "New",       "New Project (Ctrl+N)"),
    ("open",       "Open",      "Open Project (Ctrl+O)"),
    ("save",       "Save",      "Save Project (Ctrl+S)"),
    ("sep1",       None,        None),
    ("undo",       "Undo",      "Undo (Ctrl+Z)"),
    ("redo",       "Redo",      "Redo (Ctrl+Y)"),
    ("delete",     "Delete",    "Delete Selected (Del)"),
    ("sep2",       None,        None),
    ("zoom_in",    "Zoom In",   "Zoom In (Ctrl++)"),
    ("zoom_out",   "Zoom Out",  "Zoom Out (Ctrl+-)"),
    ("zoom_fit",   "Fit",       "Zoom to Fit"),
    ("sep3",       None,        None),
    ("validate",   "Validate",  "Validate Topology"),
    ("sep4",       None,        None),
    ("design_mode","Design",    "Design Mode"),
    ("sim_mode",   "Simulate",  "Simulation Mode"),
]

# Unicode icons for buttons
ICONS = {
    "new":         "🗋",
    "open":        "📂",
    "save":        "💾",
    "undo":        "↩",
    "redo":        "↪",
    "delete":      "🗑",
    "zoom_in":     "🔍+",
    "zoom_out":    "🔍-",
    "zoom_fit":    "⊡",
    "validate":    "✓",
    "design_mode": "✏",
    "sim_mode":    "▶",
}


class Toolbar(tk.Frame):
    """
    Application toolbar with mode buttons and action shortcuts.
    """

    def __init__(self, parent, callbacks: dict, **kwargs):
        super().__init__(parent, bg=C["toolbar"],
                         height=S["toolbar_h"], **kwargs)
        self.pack_propagate(False)

        self._callbacks    = callbacks
        self._buttons      = {}
        self._active_mode  = "design"

        self._build()

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------

    def _build(self):
        # Left: action buttons
        left = tk.Frame(self, bg=C["toolbar"])
        left.pack(side="left", fill="y")

        for key, label, tooltip in TOOLBAR_BUTTONS:
            if key.startswith("sep"):
                tk.Frame(left, width=1, bg=C["toolbar_hover"]).pack(
                    side="left", fill="y", padx=4, pady=4
                )
                continue

            icon = ICONS.get(key, "")
            text = f"{icon}  {label}" if icon else label

            # Mode buttons get special styling
            is_mode = key in ("design_mode", "sim_mode")
            btn = tk.Button(
                left,
                text=text,
                font=F["toolbar"],
                bg=C["toolbar_active"] if (key == "design_mode") else C["toolbar_btn"],
                fg=C["text_light"],
                activebackground=C["toolbar_hover"],
                activeforeground=C["text_light"],
                relief="flat",
                padx=10, pady=0,
                cursor="hand2",
                command=lambda k=key: self._on_click(k),
            )
            btn.pack(side="left", fill="y", padx=1)

            # Hover bindings
            btn.bind("<Enter>", lambda e, b=btn, k=key: self._on_hover(b, k, True))
            btn.bind("<Leave>", lambda e, b=btn, k=key: self._on_hover(b, k, False))

            self._buttons[key] = btn

        # Right: search box
        right = tk.Frame(self, bg=C["toolbar"])
        right.pack(side="right", fill="y", padx=8)

        tk.Label(right, text="Search:", font=F["toolbar"],
                 bg=C["toolbar"], fg="#90A4AE").pack(side="left")

        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", self._on_search_change)
        search_entry = tk.Entry(
            right, textvariable=self._search_var,
            font=F["body"], width=18,
            relief="flat", bg="#546E7A", fg="white",
            insertbackground="white"
        )
        search_entry.pack(side="left", padx=(4, 0), ipady=4)

        # Zoom display
        self._zoom_var = tk.StringVar(value="100%")
        tk.Label(
            right, textvariable=self._zoom_var,
            font=F["toolbar"], bg=C["toolbar"], fg="#90A4AE"
        ).pack(side="left", padx=(16, 0))

    # ------------------------------------------------------------------
    # Event Handlers
    # ------------------------------------------------------------------

    def _on_click(self, key: str):
        """Dispatch toolbar button click to callback."""
        cb = self._callbacks.get(key)
        if cb:
            cb()

    def _on_hover(self, btn: tk.Button, key: str, entering: bool):
        """Apply hover styling."""
        if key == "design_mode" and self._active_mode == "design":
            return
        if key == "sim_mode" and self._active_mode == "simulation":
            return
        btn.config(bg=C["toolbar_hover"] if entering else C["toolbar_btn"])

    def _on_search_change(self, *args):
        """Trigger search callback when text changes."""
        cb = self._callbacks.get("search")
        if cb:
            cb(self._search_var.get())

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_mode(self, mode: str):
        """Highlight the active mode button."""
        self._active_mode = mode
        for key, btn in self._buttons.items():
            if key == "design_mode":
                btn.config(bg=C["toolbar_active"] if mode == "design" else C["toolbar_btn"])
            elif key == "sim_mode":
                btn.config(bg=C["toolbar_active"] if mode == "simulation" else C["toolbar_btn"])

    def update_zoom(self, percent: int):
        """Update the zoom label."""
        self._zoom_var.set(f"{percent}%")
