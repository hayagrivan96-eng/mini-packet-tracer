"""
ui/workspace.py
---------------
The main topology canvas workspace for Mini Packet Tracer.

Responsibilities:
  - Draw and manage device icons on a scrollable Canvas
  - Handle device placement, movement, and selection
  - Draw connection lines between devices
  - Manage zoom (scale) of the canvas
  - Provide right-click context menus for devices
  - Dispatch events to the rest of the UI via callbacks
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from utils.theme import C, F, S, DEVICE_TYPES, CABLE_TYPES
from utils.helpers import snap_to_grid, new_id, timestamp
from models.device import Device
from models.connection import Connection


# Canvas virtual size (large workspace)
CANVAS_W = 5000
CANVAS_H = 5000

# Device icon half-sizes
ICON_W = 28   # half-width of icon bounding box
ICON_H = 24   # half-height of icon bounding box


class WorkspaceCanvas(tk.Frame):
    """
    The scrollable topology design canvas.
    All device/connection drawing and interaction logic lives here.
    """

    def __init__(self, parent,
                 on_device_selected=None,
                 on_device_double_click=None,
                 on_log=None,
                 on_stats_changed=None,
                 on_simulate=None,
                 **kwargs):
        super().__init__(parent, bg=C["bg"], **kwargs)

        # Callbacks to parent
        self._on_device_selected    = on_device_selected    or (lambda d: None)
        self._on_device_double_click= on_device_double_click or (lambda d: None)
        self._on_log                = on_log                or (lambda m, lv="info": None)
        self._on_stats_changed      = on_stats_changed      or (lambda: None)
        # Direct simulation callback: on_simulate(src_id, dst_id)
        self._on_simulate           = on_simulate           or (lambda s, d: None)

        # --- Data ---
        self.devices:     dict[str, Device]     = {}   # id -> Device
        self.connections: list[Connection]       = []

        # --- UI State ---
        self._mode            = "design"   # "design" or "simulation"
        self._selected_ids:   set[str]     = set()
        self._drag_data:      dict         = {}
        self._connect_mode    = False      # True when placing a cable
        self._connect_src:    str | None   = None
        self._cable_type:     str          = "copper_straight"
        self._place_type:     str | None   = None  # Device type to place next

        # Simulation state machine
        # STATE 1: _sim_src is None  → waiting for source click
        # STATE 2: _sim_src is set   → waiting for destination click
        self._sim_src:        str | None   = None

        self._zoom            = 1.0
        self._snap_grid       = True
        self._canvas_offset   = (0, 0)    # For pan tracking

        # Canvas item -> device_id lookup
        self._item_to_device:  dict[int, str] = {}
        # Connection canvas items
        self._conn_canvas:     dict[str, list[int]] = {}  # conn_id -> [line, label]

        self._build_canvas()
        self._bind_events()

    # ------------------------------------------------------------------
    # Canvas Setup
    # ------------------------------------------------------------------

    def _build_canvas(self):
        """Create the Canvas widget with scrollbars."""
        self._canvas = tk.Canvas(
            self,
            bg=C["canvas_bg"],
            scrollregion=(0, 0, CANVAS_W, CANVAS_H),
            cursor="crosshair",
            highlightthickness=0,
        )

        vsb = ttk.Scrollbar(self, orient="vertical",   command=self._canvas.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal",  command=self._canvas.xview)
        self._canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        vsb.pack(side="right",  fill="y")
        hsb.pack(side="bottom", fill="x")
        self._canvas.pack(side="left", fill="both", expand=True)

        # Draw initial grid
        self._draw_grid()

        # Scroll to center of canvas
        self._canvas.xview_moveto(0.3)
        self._canvas.yview_moveto(0.3)

    def _draw_grid(self):
        """Draw a faint grid on the canvas background."""
        self._canvas.delete("grid")
        cell = S["grid_size"]

        for x in range(0, CANVAS_W, cell):
            color = C["grid_major"] if (x // cell) % 5 == 0 else C["grid"]
            self._canvas.create_line(x, 0, x, CANVAS_H,
                                     fill=color, tags="grid", width=0.5)
        for y in range(0, CANVAS_H, cell):
            color = C["grid_major"] if (y // cell) % 5 == 0 else C["grid"]
            self._canvas.create_line(0, y, CANVAS_W, y,
                                     fill=color, tags="grid", width=0.5)

        self._canvas.lower("grid")

    # ------------------------------------------------------------------
    # Event Binding
    # ------------------------------------------------------------------

    def _bind_events(self):
        c = self._canvas

        # Mouse
        c.bind("<ButtonPress-1>",   self._on_lmb_press)
        c.bind("<B1-Motion>",       self._on_lmb_drag)
        c.bind("<ButtonRelease-1>", self._on_lmb_release)
        c.bind("<ButtonPress-3>",   self._on_rmb_press)
        c.bind("<Double-Button-1>", self._on_double_click)

        # Scroll
        c.bind("<MouseWheel>",      self._on_mousewheel)
        c.bind("<Button-4>",        lambda e: c.yview_scroll(-1, "units"))
        c.bind("<Button-5>",        lambda e: c.yview_scroll(1, "units"))

        # Keyboard
        c.bind("<Delete>",          lambda e: self.delete_selected())
        c.bind("<Escape>",          self._on_escape)
        c.focus_set()

    # ------------------------------------------------------------------
    # Device Placement
    # ------------------------------------------------------------------

    def set_place_mode(self, device_type: str | None):
        """
        Set the device type to place on next canvas click.
        Pass None to exit placement mode.
        """
        self._place_type  = device_type
        self._connect_mode= False
        self._connect_src = None
        if device_type:
            self._canvas.config(cursor="plus")
        else:
            self._canvas.config(cursor="crosshair")

    def set_connect_mode(self, cable_type: str | None):
        """Enter cable-drawing mode with the given cable type."""
        self._cable_type   = cable_type or "copper_straight"
        self._connect_mode = cable_type is not None
        self._connect_src  = None
        self._place_type   = None
        if cable_type:
            self._canvas.config(cursor="tcross")
        else:
            self._canvas.config(cursor="crosshair")

    def add_device(self, device_type: str, cx: float, cy: float) -> Device:
        """Add a new device to the topology at canvas coordinates (cx, cy)."""
        if self._snap_grid:
            cx, cy = snap_to_grid(cx, cy, S["snap"])

        dev = Device(device_type, x=cx, y=cy)
        self.devices[dev.id] = dev
        self._draw_device(dev)

        self._on_log(f"[{timestamp()}] Added {dev.display_name}: {dev.name}", "info")
        self._on_stats_changed()
        return dev

    # ------------------------------------------------------------------
    # Device Drawing
    # ------------------------------------------------------------------

    def _draw_device(self, dev: Device):
        """Draw all canvas elements for a device."""
        # Remove old canvas items if re-drawing
        if dev.canvas_items:
            for item in dev.canvas_items:
                self._canvas.delete(item)
            dev.canvas_items.clear()

        x, y = dev.x, dev.y
        tag   = f"dev_{dev.id}"
        color = dev.color

        items = []

        # --- Draw device icon based on type ---
        drawn = self._draw_icon(dev.device_type, x, y, color, tag)
        items.extend(drawn)

        # --- Device name label ---
        lbl = self._canvas.create_text(
            x, y + ICON_H + 10,
            text=dev.name, font=F["device_label"],
            fill=C["text"], tags=(tag, "device_label"),
            anchor="n"
        )
        items.append(lbl)

        # --- IP label (if configured) ---
        if dev.ip:
            ip_lbl = self._canvas.create_text(
                x, y + ICON_H + 22,
                text=dev.ip, font=F["canvas_label"],
                fill=C["muted"], tags=(tag, "device_label"),
                anchor="n"
            )
            items.append(ip_lbl)

        # Track all items
        dev.canvas_items = items
        for item in items:
            self._item_to_device[item] = dev.id
            self._canvas.addtag_withtag(tag, item)

        # Raise devices above grid and connections
        self._canvas.tag_raise(tag)

    def _draw_icon(self, device_type: str, x: float, y: float,
                   color: str, tag: str) -> list[int]:
        """
        Draw a vector-style icon for the given device type.
        Returns list of canvas item IDs.
        """
        c = self._canvas
        items = []
        w, h = ICON_W, ICON_H

        if device_type == "router":
            # Circle body
            body = c.create_oval(x-w, y-h, x+w, y+h,
                                  fill=color, outline="white", width=2, tags=tag)
            # 4 arrow lines (ports)
            for dx, dy in [(0,-h-8),(0,h+8),(-w-8,0),(w+8,0)]:
                items.append(c.create_line(x,y, x+dx/2,y+dy/2,
                                            fill="white", width=2, tags=tag))
            items.append(c.create_text(x,y, text="R", font=("Segoe UI",11,"bold"),
                                        fill="white", tags=tag))
            items.insert(0, body)

        elif device_type == "switch":
            # Rounded rectangle body
            body = c.create_rectangle(x-w, y-h+6, x+w, y+h-6,
                                       fill=color, outline="white", width=2, tags=tag)
            # Port dots on bottom edge
            for i, px in enumerate([x-14, x-7, x, x+7, x+14]):
                items.append(c.create_rectangle(px-3, y+h-10, px+3, y+h-4,
                                                 fill="white", outline="", tags=tag))
            items.append(c.create_text(x, y-4, text="SW", font=("Segoe UI",9,"bold"),
                                        fill="white", tags=tag))
            items.insert(0, body)

        elif device_type == "hub":
            # Hexagon body
            pts = []
            import math
            for i in range(6):
                angle = math.radians(60*i - 30)
                pts += [x + w*math.cos(angle), y + h*math.sin(angle)]
            body = c.create_polygon(pts, fill=color, outline="white", width=2, tags=tag)
            items.append(c.create_text(x,y, text="HUB", font=("Segoe UI",8,"bold"),
                                        fill="white", tags=tag))
            items.insert(0, body)

        elif device_type == "firewall":
            # Shield shape (polygon)
            pts = [x, y-h,
                   x+w, y-h//2,
                   x+w, y+h//3,
                   x, y+h,
                   x-w, y+h//3,
                   x-w, y-h//2]
            body = c.create_polygon(pts, fill=color, outline="white", width=2, tags=tag)
            items.append(c.create_text(x, y-2, text="FW", font=("Segoe UI",9,"bold"),
                                        fill="white", tags=tag))
            items.insert(0, body)

        elif device_type == "access_point":
            # Circle + wifi arcs
            body = c.create_oval(x-w+8, y-h+8, x+w-8, y+h-8,
                                  fill=color, outline="white", width=2, tags=tag)
            for r_extra in [8, 16]:
                items.append(c.create_arc(x-r_extra, y-r_extra,
                                           x+r_extra, y+r_extra,
                                           start=30, extent=120,
                                           outline=color, width=2, style="arc", tags=tag))
            items.append(c.create_text(x, y, text="AP", font=("Segoe UI",8,"bold"),
                                        fill="white", tags=tag))
            items.insert(0, body)

        elif device_type == "pc":
            # Monitor shape
            monitor = c.create_rectangle(x-w, y-h, x+w, y+4,
                                          fill=color, outline="white", width=2, tags=tag)
            # Screen inner
            items.append(c.create_rectangle(x-w+4, y-h+4, x+w-4, y,
                                             fill="#90CAF9", outline="", tags=tag))
            # Base
            items.append(c.create_rectangle(x-8, y+4, x+8, y+10,
                                             fill=color, outline="white", width=1, tags=tag))
            # Stand foot
            items.append(c.create_rectangle(x-14, y+10, x+14, y+h,
                                             fill=color, outline="white", width=1, tags=tag))
            items.insert(0, monitor)

        elif device_type == "laptop":
            # Lid (screen)
            lid = c.create_rectangle(x-w+4, y-h, x+w-4, y+2,
                                      fill=color, outline="white", width=2, tags=tag)
            # Screen
            items.append(c.create_rectangle(x-w+8, y-h+4, x+w-8, y-2,
                                             fill="#90CAF9", outline="", tags=tag))
            # Base/keyboard
            items.append(c.create_rectangle(x-w, y+2, x+w, y+h-2,
                                             fill=color, outline="white", width=1, tags=tag))
            items.insert(0, lid)

        elif device_type == "server":
            # Tall server rack
            body = c.create_rectangle(x-w+4, y-h, x+w-4, y+h,
                                       fill=color, outline="white", width=2, tags=tag)
            # Drive bay lines
            for dy_off in [-12, -4, 4, 12]:
                items.append(c.create_rectangle(x-w+8, y+dy_off-3, x+w-8, y+dy_off+3,
                                                 fill="#CFD8DC", outline="white", width=1,
                                                 tags=tag))
            items.insert(0, body)

        elif device_type == "printer":
            # Printer box
            body = c.create_rectangle(x-w, y-h+8, x+w, y+h-8,
                                       fill=color, outline="white", width=2, tags=tag)
            # Paper tray
            items.append(c.create_rectangle(x-w+6, y-h-2, x+w-6, y-h+8,
                                             fill="white", outline=color, width=1, tags=tag))
            # Output slot
            items.append(c.create_rectangle(x-w+6, y+h-8, x+w-6, y+h,
                                             fill="white", outline=color, width=1, tags=tag))
            items.insert(0, body)

        elif device_type == "ip_phone":
            # Handset shape (simplified)
            body = c.create_oval(x-w+6, y-h, x+w-6, y+h,
                                  fill=color, outline="white", width=2, tags=tag)
            items.append(c.create_text(x, y, text="☎", font=("Segoe UI",14),
                                        fill="white", tags=tag))
            items.insert(0, body)

        elif device_type == "cloud":
            # Cloud: overlapping circles
            circles = [
                (x-10, y+2, 14),
                (x+10, y+2, 14),
                (x,    y-6, 18),
                (x-20, y+5, 10),
                (x+20, y+5, 10),
            ]
            for cx2, cy2, r in circles:
                items.append(c.create_oval(cx2-r, cy2-r, cx2+r, cy2+r,
                                            fill=color, outline="white", width=1, tags=tag))

        elif device_type == "isp_router":
            # Diamond shape
            pts = [x, y-h, x+w, y, x, y+h, x-w, y]
            body = c.create_polygon(pts, fill=color, outline="white", width=2, tags=tag)
            items.append(c.create_text(x, y, text="ISP", font=("Segoe UI",8,"bold"),
                                        fill="white", tags=tag))
            items.insert(0, body)

        else:
            # Generic: rectangle
            body = c.create_rectangle(x-w, y-h, x+w, y+h,
                                       fill=color, outline="white", width=2, tags=tag)
            items.append(c.create_text(x, y, text="?", font=("Segoe UI",10,"bold"),
                                        fill="white", tags=tag))
            items.insert(0, body)

        return items

    # ------------------------------------------------------------------
    # Connection Drawing
    # ------------------------------------------------------------------

    def add_connection(self, src_id: str, dst_id: str,
                        cable_type: str = "copper_straight") -> Connection | None:
        """Add a new connection between two devices."""
        # Validation
        if src_id == dst_id:
            messagebox.showwarning("Invalid", "Cannot connect a device to itself.")
            return None
        if src_id not in self.devices or dst_id not in self.devices:
            return None
        # Prevent duplicate links
        for conn in self.connections:
            if ({conn.source_id, conn.target_id} == {src_id, dst_id}):
                messagebox.showwarning("Duplicate Link",
                                       "These devices are already connected.")
                return None

        conn = Connection(src_id, dst_id, cable_type=cable_type)
        self.connections.append(conn)
        self._draw_connection(conn)

        src_name = self.devices[src_id].name
        dst_name = self.devices[dst_id].name
        self._on_log(
            f"[{timestamp()}] Connected: {src_name} ↔ {dst_name} "
            f"[{conn.label}]", "info"
        )
        self._on_stats_changed()
        return conn

    def _draw_connection(self, conn: Connection):
        """Draw the connection line on the canvas."""
        src = self.devices.get(conn.source_id)
        dst = self.devices.get(conn.target_id)
        if not (src and dst):
            return

        x1, y1 = src.x, src.y
        x2, y2 = dst.x, dst.y
        color   = conn.color
        dash    = (8, 4) if conn.is_wireless else ()

        # Remove old canvas items for this connection
        for item in self._conn_canvas.get(conn.id, []):
            self._canvas.delete(item)

        line = self._canvas.create_line(
            x1, y1, x2, y2,
            fill=color, width=S["conn_width"],
            dash=dash,
            tags=("connection", f"conn_{conn.id}")
        )
        mx, my = (x1+x2)/2, (y1+y2)/2
        lbl = self._canvas.create_text(
            mx, my - 8,
            text=CABLE_TYPES.get(conn.cable_type, ("",))[0][:4],
            font=F["canvas_label"],
            fill=color,
            tags=("connection", f"conn_{conn.id}")
        )

        self._conn_canvas[conn.id] = [line, lbl]

        # Keep connections below devices
        self._canvas.lower("connection")
        self._canvas.lower("grid")

    def _update_connections_for_device(self, dev_id: str):
        """Redraw all connections involving the given device."""
        for conn in self.connections:
            if conn.involves(dev_id):
                self._draw_connection(conn)

    # ------------------------------------------------------------------
    # Mouse Event Handlers
    # ------------------------------------------------------------------

    def _on_lmb_press(self, event):
        """Left mouse button press on canvas."""
        self._canvas.focus_set()
        cx = self._canvas.canvasx(event.x)
        cy = self._canvas.canvasy(event.y)

        # --- Placement mode ---
        if self._place_type:
            dev = self.add_device(self._place_type, cx, cy)
            self._select_device(dev.id, exclusive=True)
            # Keep placement mode active (user clicks again to place another)
            return

        # --- Find clicked device ---
        hit = self._get_device_at(cx, cy)

        # --- Connection mode ---
        if self._connect_mode:
            if hit:
                if self._connect_src is None:
                    self._connect_src = hit
                    self._select_device(hit, exclusive=True)
                    self._on_log(
                        f"[{timestamp()}] Select destination device...", "info"
                    )
                else:
                    self.add_connection(self._connect_src, hit, self._cable_type)
                    self._connect_src = None
                    self._deselect_all()
            return

        # --- Simulation mode: two-click state machine ---
        if self._mode == "simulation":
            if hit:
                # ── STATE 1: Waiting for source ──────────────────────────
                if self._sim_src is None:
                    self._sim_src = hit
                    self._draw_sim_src_highlight(hit)   # blue ring
                    self._on_log(
                        f"[{timestamp()}] "
                        f"Simulation source: {self.devices[hit].name}. "
                        "Click destination device.", "info"
                    )
                    # Stay in STATE 2 — do NOT reset _sim_src here

                # ── STATE 2: Waiting for destination ─────────────────────
                else:
                    dst_id = hit
                    src_id = self._sim_src   # captured before any reset

                    if dst_id == src_id:
                        self._on_log(
                            f"[{timestamp()}] Source and destination "
                            "cannot be the same device.", "warning"
                        )
                        return  # keep state, let user pick a different dest

                    # Flash destination green briefly
                    self._draw_sim_dst_highlight(dst_id)

                    # Fire simulation via direct callback (not event_generate)
                    self._on_simulate(src_id, dst_id)

                    # Reset state → back to STATE 1
                    self._sim_src = None
                    self._canvas.delete("sim_highlight")
                    self._deselect_all()
            return

        # --- Normal selection / drag ---
        if hit:
            if hit not in self._selected_ids:
                self._select_device(hit, exclusive=True)
            dev = self.devices[hit]
            self._drag_data = {
                "dragging": True,
                "device_id": hit,
                "start_cx": cx,
                "start_cy": cy,
                "start_dx": cx - dev.x,
                "start_dy": cy - dev.y,
            }
        else:
            self._deselect_all()
            # Start rubber-band selection
            self._drag_data = {
                "selecting": True,
                "start_cx": cx,
                "start_cy": cy,
                "rect": self._canvas.create_rectangle(
                    cx, cy, cx, cy,
                    outline=C["select_box"], dash=S["sel_dash"],
                    fill="", tags="sel_rect"
                )
            }

    def _on_lmb_drag(self, event):
        """Left mouse drag."""
        cx = self._canvas.canvasx(event.x)
        cy = self._canvas.canvasy(event.y)

        if self._drag_data.get("dragging"):
            dev_id = self._drag_data["device_id"]
            dev    = self.devices.get(dev_id)
            if not dev:
                return
            dx = self._drag_data["start_dx"]
            dy = self._drag_data["start_dy"]
            new_x, new_y = cx - dx, cy - dy
            if self._snap_grid:
                new_x, new_y = snap_to_grid(new_x, new_y, S["snap"])
            self._move_device(dev, new_x, new_y)

        elif self._drag_data.get("selecting"):
            sx = self._drag_data["start_cx"]
            sy = self._drag_data["start_cy"]
            self._canvas.coords(self._drag_data["rect"], sx, sy, cx, cy)

    def _on_lmb_release(self, event):
        """Left mouse button release."""
        if self._drag_data.get("selecting"):
            # Finish rubber-band selection
            self._canvas.delete("sel_rect")
            # (simplified: just clear)
        elif self._drag_data.get("dragging"):
            dev_id = self._drag_data.get("device_id")
            if dev_id:
                self._on_stats_changed()
        self._drag_data = {}

    def _on_rmb_press(self, event):
        """Right mouse button — context menu."""
        cx = self._canvas.canvasx(event.x)
        cy = self._canvas.canvasy(event.y)
        hit = self._get_device_at(cx, cy)

        if hit:
            self._select_device(hit, exclusive=True)
            self._show_device_context_menu(hit, event.x_root, event.y_root)
        else:
            self._show_canvas_context_menu(event.x_root, event.y_root)

    def _on_double_click(self, event):
        """Double-click on a device opens its properties."""
        cx = self._canvas.canvasx(event.x)
        cy = self._canvas.canvasy(event.y)
        hit = self._get_device_at(cx, cy)
        if hit:
            self._on_device_double_click(self.devices[hit])

    def _on_mousewheel(self, event):
        """Mouse wheel: scroll or zoom (Ctrl+wheel)."""
        if event.state & 0x4:   # Ctrl held
            factor = 1.1 if event.delta > 0 else 0.9
            self.zoom(factor)
        else:
            self._canvas.yview_scroll(-1 * (event.delta // 120), "units")

    def _on_escape(self, event=None):
        """Escape key: cancel current mode / deselect."""
        self._place_type   = None
        self._connect_mode = False
        self._connect_src  = None
        self._sim_src      = None
        self._canvas.delete("sim_highlight")
        self._canvas.config(cursor="crosshair")
        self._deselect_all()
        self._on_log(f"[{timestamp()}] Action cancelled.", "info")

    # ------------------------------------------------------------------
    # Context Menus
    # ------------------------------------------------------------------

    def _show_device_context_menu(self, dev_id: str, rx: int, ry: int):
        dev  = self.devices[dev_id]
        menu = tk.Menu(self._canvas, tearoff=0)
        menu.add_command(label=f"  {dev.name}  ({dev.display_name})", state="disabled")
        menu.add_separator()
        menu.add_command(label="⚙  Properties / Configure",
                         command=lambda: self._on_device_double_click(dev))
        menu.add_command(label="✏  Rename",
                         command=lambda: self._rename_device(dev_id))
        menu.add_separator()
        menu.add_command(label="🗑  Delete Device",
                         command=lambda: self.delete_device(dev_id))
        menu.add_command(label="🔌  Connect to...",
                         command=lambda: self._start_connect_from(dev_id))
        menu.post(rx, ry)

    def _show_canvas_context_menu(self, rx: int, ry: int):
        menu = tk.Menu(self._canvas, tearoff=0)
        menu.add_command(label="Cancel Placement / Connect", command=self._on_escape)
        menu.add_separator()
        menu.add_command(label="Select All", command=self._select_all)
        menu.add_command(label="Clear Selection", command=self._deselect_all)
        menu.post(rx, ry)

    def _rename_device(self, dev_id: str):
        dev  = self.devices[dev_id]
        name = simpledialog.askstring("Rename Device", "New name:",
                                       initialvalue=dev.name,
                                       parent=self._canvas)
        if name and name.strip():
            old_name = dev.name
            dev.name = name.strip()
            self._draw_device(dev)
            self._on_log(f"[{timestamp()}] Renamed '{old_name}' → '{dev.name}'", "info")

    def _start_connect_from(self, dev_id: str):
        """Begin a connection from this device."""
        self._connect_mode = True
        self._connect_src  = dev_id
        self._canvas.config(cursor="tcross")
        dev = self.devices[dev_id]
        self._on_log(
            f"[{timestamp()}] Connecting from {dev.name}. "
            "Click destination device...", "info"
        )

    # ------------------------------------------------------------------
    # Device Movement
    # ------------------------------------------------------------------

    def _move_device(self, dev: Device, new_x: float, new_y: float):
        """Move a device to new canvas coordinates and update connections."""
        dx = new_x - dev.x
        dy = new_y - dev.y
        dev.x, dev.y = new_x, new_y

        tag = f"dev_{dev.id}"
        self._canvas.move(tag, dx, dy)
        self._update_connections_for_device(dev.id)

    # ------------------------------------------------------------------
    # Selection
    # ------------------------------------------------------------------

    def _get_device_at(self, cx: float, cy: float) -> str | None:
        """Return device_id at canvas point, or None."""
        items = self._canvas.find_overlapping(cx-2, cy-2, cx+2, cy+2)
        for item in reversed(items):
            if item in self._item_to_device:
                return self._item_to_device[item]
        return None

    def _select_device(self, dev_id: str, exclusive: bool = False):
        """Select a device, optionally clearing previous selection."""
        if exclusive:
            self._deselect_all()
        if dev_id in self.devices:
            self._selected_ids.add(dev_id)
            dev = self.devices[dev_id]
            # Draw selection highlight
            x, y = dev.x, dev.y
            w, h = ICON_W + 6, ICON_H + 6
            sel_tag = f"sel_{dev_id}"
            self._canvas.delete(sel_tag)
            self._canvas.create_rectangle(
                x-w, y-h, x+w, y+h,
                outline=C["select_box"], width=2,
                fill=C["select_fill"], tags=(sel_tag, "selection"),
                stipple="gray25"
            )
            self._canvas.lower(sel_tag, f"dev_{dev_id}")
            self._on_device_selected(dev)

    def _deselect_all(self):
        """Clear all selections."""
        self._canvas.delete("selection")
        self._selected_ids.clear()
        self._sim_src = None
        self._on_device_selected(None)

    def _select_all(self):
        for dev_id in self.devices:
            self._select_device(dev_id, exclusive=False)

    # ------------------------------------------------------------------
    # Deletion
    # ------------------------------------------------------------------

    def delete_selected(self):
        """Delete all selected devices."""
        for dev_id in list(self._selected_ids):
            self.delete_device(dev_id)

    def delete_device(self, dev_id: str):
        """Delete a device and all its connections."""
        dev = self.devices.get(dev_id)
        if not dev:
            return

        confirmed = messagebox.askyesno(
            "Delete Device",
            f"Delete '{dev.name}' and all its connections?"
        )
        if not confirmed:
            return

        # Remove connections
        to_remove = [c for c in self.connections if c.involves(dev_id)]
        for conn in to_remove:
            self._remove_connection_canvas(conn)
            self.connections.remove(conn)

        # Remove device canvas items
        for item in dev.canvas_items:
            self._canvas.delete(item)
            self._item_to_device.pop(item, None)
        self._canvas.delete(f"dev_{dev_id}")
        self._canvas.delete(f"sel_{dev_id}")

        del self.devices[dev_id]
        self._selected_ids.discard(dev_id)

        self._on_log(f"[{timestamp()}] Deleted device: {dev.name}", "warning")
        self._on_stats_changed()

    def _remove_connection_canvas(self, conn: Connection):
        """Remove a connection's canvas items."""
        for item in self._conn_canvas.get(conn.id, []):
            self._canvas.delete(item)
        self._conn_canvas.pop(conn.id, None)

    def delete_connection(self, conn_id: str):
        """Delete a connection by its ID."""
        conn = next((c for c in self.connections if c.id == conn_id), None)
        if conn:
            self._remove_connection_canvas(conn)
            self.connections.remove(conn)
            self._on_stats_changed()

    # ------------------------------------------------------------------
    # Zoom
    # ------------------------------------------------------------------

    def zoom(self, factor: float):
        """Scale the canvas by factor around center."""
        new_zoom = self._zoom * factor
        new_zoom = max(0.3, min(3.0, new_zoom))
        actual   = new_zoom / self._zoom
        self._zoom = new_zoom

        cx = self._canvas.winfo_width()  / 2
        cy = self._canvas.winfo_height() / 2

        self._canvas.scale("all", cx, cy, actual, actual)
        self._canvas.configure(scrollregion=(0, 0, CANVAS_W * self._zoom,
                                              CANVAS_H * self._zoom))

        # Update stored device positions
        for dev in self.devices.values():
            dev.x = ((dev.x - cx) * actual) + cx
            dev.y = ((dev.y - cy) * actual) + cy

        self.event_generate("<<ZoomChanged>>", data=str(round(self._zoom * 100)))

    def zoom_in(self):
        self.zoom(1.2)

    def zoom_out(self):
        self.zoom(1 / 1.2)

    def zoom_reset(self):
        self.zoom(1.0 / self._zoom)

    @property
    def zoom_percent(self) -> int:
        return round(self._zoom * 100)

    # ------------------------------------------------------------------
    # Mode
    # ------------------------------------------------------------------

    def set_mode(self, mode: str):
        """Switch between 'design' and 'simulation' modes."""
        self._mode         = mode
        self._place_type   = None
        self._connect_mode = False
        self._sim_src      = None
        self._canvas.delete("sim_highlight")
        self._deselect_all()
        self._canvas.config(cursor="crosshair")

    @property
    def mode(self) -> str:
        return self._mode

    # ------------------------------------------------------------------
    # Project Load / Clear
    # ------------------------------------------------------------------

    def load_topology(self, devices: dict, connections: list):
        """Load a complete topology (called after JSON load)."""
        self.clear()
        self.devices     = devices
        self.connections = connections

        for dev in self.devices.values():
            self._draw_device(dev)
        for conn in self.connections:
            self._draw_connection(conn)

        self._on_stats_changed()

    def clear(self):
        """Clear the entire workspace."""
        self._canvas.delete("all")
        self.devices.clear()
        self.connections.clear()
        self._item_to_device.clear()
        self._conn_canvas.clear()
        self._selected_ids.clear()
        self._drag_data    = {}
        self._place_type   = None
        self._connect_mode = False
        self._connect_src  = None
        self._sim_src      = None   # reset simulation state
        Device.reset_counters()

        # Redraw grid
        self._draw_grid()
        self._on_stats_changed()

    def refresh_device(self, dev_id: str):
        """Redraw a single device (e.g. after IP config change)."""
        dev = self.devices.get(dev_id)
        if dev:
            self._draw_device(dev)
            self._update_connections_for_device(dev_id)

    # ------------------------------------------------------------------
    # Snap Grid Toggle
    # ------------------------------------------------------------------

    def toggle_snap(self) -> bool:
        self._snap_grid = not self._snap_grid
        return self._snap_grid

    # ------------------------------------------------------------------
    # Simulation Highlights
    # ------------------------------------------------------------------

    def _draw_sim_src_highlight(self, dev_id: str):
        """Draw a blue pulsing ring around the simulation source device."""
        self._canvas.delete("sim_highlight")
        dev = self.devices.get(dev_id)
        if not dev:
            return
        x, y = dev.x, dev.y
        w, h = ICON_W + 10, ICON_H + 10
        # Outer glow ring (blue)
        self._canvas.create_oval(
            x - w - 4, y - h - 4, x + w + 4, y + h + 4,
            outline="#1565C0", width=3, fill="",
            tags=("sim_highlight",)
        )
        # Inner ring
        self._canvas.create_oval(
            x - w, y - h, x + w, y + h,
            outline="#42A5F5", width=2, fill="",
            tags=("sim_highlight",)
        )
        # "SRC" label above device
        self._canvas.create_text(
            x, y - h - 14,
            text="SOURCE", font=("Segoe UI", 7, "bold"),
            fill="#1565C0",
            tags=("sim_highlight",)
        )

    def _draw_sim_dst_highlight(self, dev_id: str):
        """Draw a green ring around the simulation destination device."""
        dev = self.devices.get(dev_id)
        if not dev:
            return
        x, y = dev.x, dev.y
        w, h = ICON_W + 10, ICON_H + 10
        # Green destination ring
        self._canvas.create_oval(
            x - w - 4, y - h - 4, x + w + 4, y + h + 4,
            outline="#2E7D32", width=3, fill="",
            tags=("sim_highlight",)
        )
        self._canvas.create_text(
            x, y - h - 14,
            text="DEST", font=("Segoe UI", 7, "bold"),
            fill="#2E7D32",
            tags=("sim_highlight",)
        )

    # ------------------------------------------------------------------
    # Search / Highlight
    # ------------------------------------------------------------------

    def highlight_devices(self, device_ids: list[str]):
        """Highlight matched devices, dim others."""
        self._canvas.delete("highlight")
        for dev_id, dev in self.devices.items():
            if dev_id in device_ids:
                x, y = dev.x, dev.y
                w, h = ICON_W + 10, ICON_H + 10
                self._canvas.create_rectangle(
                    x-w, y-h, x+w, y+h,
                    outline="yellow", width=3, fill="",
                    tags=("highlight",)
                )

    def clear_highlights(self):
        self._canvas.delete("highlight")

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_stats(self) -> dict:
        from collections import Counter
        counts = Counter(d.device_type for d in self.devices.values())
        return {
            "total_devices":    len(self.devices),
            "total_connections":len(self.connections),
            "routers":    counts.get("router", 0),
            "switches":   counts.get("switch", 0),
            "pcs":        counts.get("pc", 0) + counts.get("laptop", 0),
            "servers":    counts.get("server", 0),
            "zoom":       self.zoom_percent,
            "mode":       self._mode,
        }
