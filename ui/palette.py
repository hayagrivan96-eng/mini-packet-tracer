"""
ui/palette.py
-------------
Left device palette panel for Mini Packet Tracer.
Displays categorized device and cable type buttons.
Users click a device to enter placement mode, or click a cable to enter connection mode.
"""

import tkinter as tk
from tkinter import ttk
import math

from utils.theme import C, F, S, DEVICE_TYPES, CABLE_TYPES


# Palette category order
PALETTE_SECTIONS = [
    ("NETWORK DEVICES", [
        "router", "switch", "hub", "firewall", "access_point"
    ]),
    ("END DEVICES", [
        "pc", "laptop", "server", "printer", "ip_phone"
    ]),
    ("WAN DEVICES", [
        "cloud", "isp_router"
    ]),
    ("CONNECTIONS", [
        "copper_straight", "copper_cross", "fiber", "serial", "wireless"
    ]),
]

CABLE_ORDER = {"copper_straight", "copper_cross", "fiber", "serial", "wireless"}


class DevicePalette(tk.Frame):
    """
    Left sidebar palette with device categories and cable types.
    Fires callbacks when user selects a device type or cable type.
    """

    def __init__(self, parent,
                 on_device_select=None,
                 on_cable_select=None,
                 **kwargs):
        super().__init__(parent, bg=C["sidebar"], width=S["palette_w"], **kwargs)
        self.pack_propagate(False)

        self._on_device_select = on_device_select or (lambda t: None)
        self._on_cable_select  = on_cable_select  or (lambda t: None)
        self._active_btn       = None   # Currently highlighted button

        self._build_ui()

    # ------------------------------------------------------------------
    # Build UI
    # ------------------------------------------------------------------

    def _build_ui(self):
        # Header label
        tk.Label(
            self, text="DEVICE PALETTE",
            font=("Segoe UI", 8, "bold"),
            bg=C["sidebar"], fg="#78909C",
            padx=8, pady=8
        ).pack(anchor="w")

        # Thin divider
        tk.Frame(self, height=1, bg=C["sidebar_section"]).pack(fill="x")

        # Scrollable content
        canvas = tk.Canvas(self, bg=C["sidebar"], highlightthickness=0)
        vsb    = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self._inner = tk.Frame(canvas, bg=C["sidebar"])
        cw = canvas.create_window((0, 0), window=self._inner, anchor="nw")

        def _on_inner_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _on_canvas_configure(event):
            canvas.itemconfig(cw, width=event.width)

        self._inner.bind("<Configure>", _on_inner_configure)
        canvas.bind("<Configure>", _on_canvas_configure)
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(-1*(e.delta//120), "units"))

        # Build each section
        for section_title, items in PALETTE_SECTIONS:
            self._make_section(section_title, items)

        # Pointer tool at bottom
        self._make_pointer_tool()

    def _make_section(self, title: str, items: list):
        """Create a labeled section of palette items."""
        # Section header
        hdr = tk.Frame(self._inner, bg=C["sidebar_section"])
        hdr.pack(fill="x", pady=(6, 0))

        tk.Label(
            hdr, text=title,
            font=F["sidebar_sec"],
            bg=C["sidebar_section"], fg="#90A4AE",
            padx=8, pady=4
        ).pack(anchor="w")

        # Items
        for item_key in items:
            self._make_palette_item(item_key)

    def _make_palette_item(self, item_key: str):
        """Create a single clickable palette item with a mini icon."""
        is_cable = item_key in CABLE_ORDER

        if is_cable:
            label_text, color = CABLE_TYPES.get(item_key, (item_key, "#607D8B"))
        else:
            info = DEVICE_TYPES.get(item_key, (item_key, "#607D8B", ""))
            label_text, color = info[0], info[1]

        # Item frame
        frame = tk.Frame(self._inner, bg=C["sidebar_item"], cursor="hand2")
        frame.pack(fill="x", padx=2, pady=1)

        # Mini icon canvas
        icon_canvas = tk.Canvas(frame, width=32, height=32,
                                 bg=C["sidebar_item"], highlightthickness=0)
        icon_canvas.pack(side="left", padx=(6, 4), pady=4)
        self._draw_mini_icon(icon_canvas, item_key, color, is_cable)

        # Label
        lbl = tk.Label(
            frame, text=label_text,
            font=F["sidebar"],
            bg=C["sidebar_item"], fg=C["text_light"],
            anchor="w", wraplength=110, justify="left"
        )
        lbl.pack(side="left", fill="x", expand=True)

        # Hover effects
        def on_enter(e, f=frame, l=lbl, ic=icon_canvas):
            f.config(bg=C["sidebar_hover"])
            l.config(bg=C["sidebar_hover"])
            ic.config(bg=C["sidebar_hover"])

        def on_leave(e, f=frame, l=lbl, ic=icon_canvas, key=item_key):
            active = self._active_btn == key
            bg = C["sidebar_sel"] if active else C["sidebar_item"]
            f.config(bg=bg); l.config(bg=bg); ic.config(bg=bg)

        def on_click(e, key=item_key, ic_type=is_cable):
            self._set_active(key)
            if ic_type:
                self._on_cable_select(key)
            else:
                self._on_device_select(key)

        for widget in (frame, lbl, icon_canvas):
            widget.bind("<Enter>",           on_enter)
            widget.bind("<Leave>",           on_leave)
            widget.bind("<ButtonPress-1>",   on_click)

        # Store reference for active highlighting
        frame._item_key = item_key
        frame._lbl      = lbl
        frame._ic       = icon_canvas
        self._inner.__dict__.setdefault("_item_frames", {})[item_key] = frame

    def _make_pointer_tool(self):
        """Add a 'Select' / Pointer tool at the bottom."""
        tk.Frame(self._inner, height=1, bg=C["sidebar_section"]).pack(
            fill="x", pady=(8, 0)
        )
        frame = tk.Frame(self._inner, bg=C["sidebar_sel"], cursor="hand2")
        frame.pack(fill="x", padx=2, pady=(1, 4))

        lbl = tk.Label(
            frame, text="✥  Select / Move",
            font=F["sidebar"],
            bg=C["sidebar_sel"], fg=C["text_light"],
            anchor="w", padx=8, pady=6
        )
        lbl.pack(fill="x")

        def on_click(e):
            self._set_active(None)
            self._on_device_select(None)
            self._on_cable_select(None)

        frame.bind("<ButtonPress-1>", on_click)
        lbl.bind("<ButtonPress-1>",   on_click)

    def _set_active(self, key: str | None):
        """Highlight the active palette item."""
        frames = getattr(self._inner, "_item_frames", {})

        # Reset previous
        if self._active_btn in frames:
            prev = frames[self._active_btn]
            for w in (prev, prev._lbl, prev._ic):
                w.config(bg=C["sidebar_item"])

        self._active_btn = key

        # Highlight new
        if key and key in frames:
            curr = frames[key]
            for w in (curr, curr._lbl, curr._ic):
                w.config(bg=C["sidebar_sel"])

    def deactivate(self):
        """Clear active selection (called when mode exits)."""
        self._set_active(None)

    # ------------------------------------------------------------------
    # Mini Icon Drawing
    # ------------------------------------------------------------------

    def _draw_mini_icon(self, canvas: tk.Canvas, key: str,
                         color: str, is_cable: bool):
        """Draw a small representative icon on the 32x32 palette canvas."""
        cx, cy = 16, 16   # center

        if is_cable:
            # Draw a line with the cable color
            dash = (4, 2) if key == "wireless" else ()
            canvas.create_line(4, 16, 28, 16, fill=color, width=3, dash=dash)
            if key == "wireless":
                canvas.create_arc(8, 8, 24, 24, start=30, extent=120,
                                   outline=color, width=2, style="arc")
            return

        if key == "router":
            canvas.create_oval(4, 4, 28, 28, fill=color, outline="white", width=1)
            canvas.create_text(cx, cy, text="R", font=("Segoe UI", 9, "bold"),
                                fill="white")
        elif key == "switch":
            canvas.create_rectangle(3, 8, 29, 24, fill=color, outline="white", width=1)
            canvas.create_text(cx, cy, text="SW", font=("Segoe UI", 7, "bold"),
                                fill="white")
        elif key == "hub":
            pts = []
            for i in range(6):
                a = math.radians(60*i - 30)
                pts += [cx + 12*math.cos(a), cy + 12*math.sin(a)]
            canvas.create_polygon(pts, fill=color, outline="white", width=1)
            canvas.create_text(cx, cy, text="H", font=("Segoe UI", 8, "bold"),
                                fill="white")
        elif key == "firewall":
            canvas.create_polygon(
                [cx, 4, cx+12, 10, cx+12, 22, cx, 28, cx-12, 22, cx-12, 10],
                fill=color, outline="white", width=1
            )
            canvas.create_text(cx, cy, text="FW", font=("Segoe UI", 6, "bold"),
                                fill="white")
        elif key == "access_point":
            canvas.create_oval(10, 10, 22, 22, fill=color, outline="white", width=1)
            canvas.create_arc(6, 6, 26, 26, start=30, extent=120,
                               outline=color, width=1.5, style="arc")
        elif key == "pc":
            canvas.create_rectangle(4, 4, 28, 20, fill=color, outline="white", width=1)
            canvas.create_rectangle(12, 20, 20, 24, fill=color, outline="white", width=1)
            canvas.create_rectangle(8, 24, 24, 28, fill=color, outline="white", width=1)
        elif key == "laptop":
            canvas.create_rectangle(6, 6, 26, 18, fill=color, outline="white", width=1)
            canvas.create_rectangle(4, 18, 28, 26, fill=color, outline="white", width=1)
        elif key == "server":
            canvas.create_rectangle(8, 2, 24, 30, fill=color, outline="white", width=1)
            for y in [8, 16, 24]:
                canvas.create_line(10, y, 22, y, fill="white", width=1)
        elif key == "printer":
            canvas.create_rectangle(4, 10, 28, 24, fill=color, outline="white", width=1)
            canvas.create_rectangle(8, 4, 24, 10, fill="white", outline=color, width=1)
        elif key == "ip_phone":
            canvas.create_oval(6, 4, 26, 28, fill=color, outline="white", width=1)
            canvas.create_text(cx, cy, text="☎", font=("Segoe UI", 12), fill="white")
        elif key == "cloud":
            for (ox, oy, r) in [(-4, 2, 7), (4, 2, 7), (0, -3, 9)]:
                canvas.create_oval(cx+ox-r, cy+oy-r, cx+ox+r, cy+oy+r,
                                    fill=color, outline="white", width=1)
        elif key == "isp_router":
            canvas.create_polygon([cx, 4, cx+12, cy, cx, cy+12, cx-12, cy],
                                   fill=color, outline="white", width=1)
            canvas.create_text(cx, cy, text="ISP", font=("Segoe UI", 6, "bold"),
                                fill="white")
        else:
            canvas.create_rectangle(6, 6, 26, 26, fill=color, outline="white", width=1)
