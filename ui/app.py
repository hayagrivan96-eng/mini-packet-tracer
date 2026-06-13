"""
ui/app.py
---------
Main application window for Mini Packet Tracer.
Wires together: menu bar, toolbar, palette, workspace, property panel, status bar.
"""

import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog

from utils.theme import C, F, S
from utils.helpers import center_window, timestamp
from utils.validators import validate_ip_config
from simulation.engine import SimulationEngine
from simulation.routing import Router
from storage.json_manager import JsonManager
from ui.workspace import WorkspaceCanvas
from ui.palette import DevicePalette
from ui.property_panel import PropertyPanel
from ui.toolbar import Toolbar


APP_NAME    = "Mini Packet Tracer"
APP_VERSION = "1.0.0"
FILE_EXT    = ".ptjson"


class MiniPacketTracerApp:
    """
    Main application controller for Mini Packet Tracer.
    """

    def __init__(self, root: tk.Tk):
        self.root         = root
        self._project_file   = None
        self._project_name   = "Untitled"
        self._unsaved        = False
        self._mode           = "design"    # "design" | "simulation"

        self._configure_window()
        self._apply_theme()
        self._build_layout()    # Build layout FIRST so self.workspace exists
        self._build_menu()      # Then build menu (uses lambdas for workspace refs)
        self._wire_callbacks()
        self._bind_shortcuts()

        # Simulation engine (init after workspace exists)
        self._sim_engine = SimulationEngine(
            canvas      = self.workspace._canvas,
            devices     = self.workspace.devices,
            connections = self.workspace.connections,
            log_callback    = self.panel.log,
            stats_callback  = self._refresh_stats,
        )

        self._update_title()
        self._refresh_stats()
        self.panel.log(f"[{timestamp()}] Mini Packet Tracer v{APP_VERSION} started.", "success")
        self.panel.log(f"[{timestamp()}] Design Mode active. Add devices from palette.", "info")

    # ------------------------------------------------------------------
    # Window Configuration
    # ------------------------------------------------------------------

    def _configure_window(self):
        self.root.title(APP_NAME)
        self.root.configure(bg=C["bg"])

        w, h = 1400, 850
        center_window(self.root, w, h)
        self.root.minsize(1000, 650)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _apply_theme(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure("TNotebook",         background=C["panel"], tabmargins=[0,0,0,0])
        style.configure("TNotebook.Tab",     background=C["bg"], foreground=C["muted"],
                         font=F["body_sm"], padding=[8, 4])
        style.map("TNotebook.Tab",
                  background=[("selected", C["panel"])],
                  foreground=[("selected", C["info"])])
        style.configure("Treeview",          background=C["panel"],
                         fieldbackground=C["panel"], font=F["body_sm"], rowheight=20)
        style.configure("Treeview.Heading",  background=C["bg"], font=F["label_bold"])
        style.configure("TScrollbar",        background=C["bg_dark"], troughcolor=C["bg"])

    # ------------------------------------------------------------------
    # Menu Bar
    # ------------------------------------------------------------------

    def _build_menu(self):
        menu = tk.Menu(self.root, font=F["body"])

        # --- File ---
        file_m = tk.Menu(menu, tearoff=0)
        file_m.add_command(label="New Project",     command=self._new_project, accelerator="Ctrl+N")
        file_m.add_command(label="Open Project…",   command=self._open_project, accelerator="Ctrl+O")
        file_m.add_command(label="Save Project",    command=self._save_project, accelerator="Ctrl+S")
        file_m.add_command(label="Save As…",        command=self._save_project_as)
        file_m.add_separator()
        file_m.add_command(label="Export JSON Summary…", command=self._export_json)
        file_m.add_separator()
        file_m.add_command(label="Exit",            command=self._on_close)
        menu.add_cascade(label="File", menu=file_m)

        # --- Edit ---
        edit_m = tk.Menu(menu, tearoff=0)
        edit_m.add_command(label="Delete Selected", command=self._delete_selected, accelerator="Del")
        edit_m.add_separator()
        edit_m.add_command(label="Select All",      command=lambda: self.workspace._select_all())
        edit_m.add_command(label="Deselect All",    command=lambda: self.workspace._deselect_all())
        edit_m.add_separator()
        edit_m.add_checkbutton(label="Snap to Grid",
                               command=self._toggle_snap,
                               variable=tk.BooleanVar(value=True))
        menu.add_cascade(label="Edit", menu=edit_m)

        # --- View ---
        view_m = tk.Menu(menu, tearoff=0)
        view_m.add_command(label="Zoom In",  command=lambda: self.workspace.zoom_in(),  accelerator="Ctrl++")
        view_m.add_command(label="Zoom Out", command=lambda: self.workspace.zoom_out(), accelerator="Ctrl+-")
        view_m.add_command(label="Zoom 100%",command=lambda: self.workspace.zoom_reset())
        menu.add_cascade(label="View", menu=view_m)

        # --- Simulation ---
        sim_m = tk.Menu(menu, tearoff=0)
        sim_m.add_command(label="Design Mode",      command=lambda: self._set_mode("design"))
        sim_m.add_command(label="Simulation Mode",  command=lambda: self._set_mode("simulation"))
        sim_m.add_separator()
        sim_m.add_command(label="Send Ping\u2026",       command=lambda: self._send_ping_dialog())
        sim_m.add_command(label="Trace Route\u2026",     command=lambda: self._traceroute_dialog())
        sim_m.add_separator()
        sim_m.add_command(label="Clear All Packets",command=lambda: self._clear_packets())
        sim_m.add_command(label="Validate Topology",command=lambda: self._validate_topology())
        menu.add_cascade(label="Simulation", menu=sim_m)

        # --- Tools ---
        tools_m = tk.Menu(menu, tearoff=0)
        tools_m.add_command(label="Network Scan",        command=lambda: self._network_scan())
        tools_m.add_command(label="Duplicate IP Check",  command=lambda: self._dup_ip_check())
        tools_m.add_separator()
        tools_m.add_command(label="Clear Event Log",     command=lambda: self.panel.clear_log())
        menu.add_cascade(label="Tools", menu=tools_m)

        # --- Help ---
        help_m = tk.Menu(menu, tearoff=0)
        help_m.add_command(label="User Guide",            command=self._show_help)
        help_m.add_command(label="Keyboard Shortcuts",    command=self._show_shortcuts)
        help_m.add_separator()
        help_m.add_command(label="About Mini Packet Tracer", command=self._show_about)
        menu.add_cascade(label="Help", menu=help_m)

        self.root.config(menu=menu)

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def _build_layout(self):
        """Build the main three-column layout."""

        # --- Main row (palette + workspace + panel) ---
        main = tk.Frame(self.root, bg=C["bg"])
        main.pack(fill="both", expand=True)

        # Left: Device Palette
        self.palette = DevicePalette(
            main,
            on_device_select=self._on_palette_device_select,
            on_cable_select=self._on_palette_cable_select,
        )
        self.palette.pack(side="left", fill="y")

        tk.Frame(main, width=1, bg="#263238").pack(side="left", fill="y")

        # Right: Property Panel (pack before workspace so it's on the far right)
        self.panel = PropertyPanel(
            main,
            on_device_updated=self._on_device_updated,
        )
        self.panel.pack(side="right", fill="y")

        tk.Frame(main, width=1, bg="#263238").pack(side="right", fill="y")

        # Center: Workspace Canvas
        self.workspace = WorkspaceCanvas(
            main,
            on_device_selected    = self._on_device_selected,
            on_device_double_click= self._on_device_double_click,
            on_log                = lambda m, lv="info": None,   # patched below
            on_stats_changed      = self._refresh_stats,
            on_simulate           = self._run_simulation,  # direct callback
        )
        self.workspace.pack(side="left", fill="both", expand=True)

        # Patch workspace log callback now that panel exists
        self.workspace._on_log = self.panel.log

        # --- Toolbar (above main, after workspace so callbacks resolve) ---
        self.toolbar = Toolbar(self.root, callbacks=self._toolbar_callbacks())
        self.toolbar.pack(fill="x", before=main)

        # Thin divider
        div = tk.Frame(self.root, height=1, bg="#263238")
        div.pack(fill="x", before=main)

        # --- Status Bar ---
        self._build_status_bar()

    def _build_status_bar(self):
        """Build the bottom status bar."""
        bar = tk.Frame(self.root, bg=C["sidebar_section"], height=S["status_h"])
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        self._status_vars = {}
        status_defs = [
            ("mode",       "Mode: Design"),
            ("selected",   "Selected: None"),
            ("devices",    "Devices: 0"),
            ("connections","Links: 0"),
            ("zoom",       "Zoom: 100%"),
        ]

        for key, default in status_defs:
            var = tk.StringVar(value=default)
            self._status_vars[key] = var
            tk.Label(bar, textvariable=var,
                     font=F["status"], bg=C["sidebar_section"], fg="#90A4AE",
                     padx=12, pady=3
                     ).pack(side="left")
            tk.Frame(bar, width=1, bg="#455A64").pack(side="left", fill="y", pady=3)

        # Zoom events from workspace
        self.workspace.bind("<<ZoomChanged>>",
                            lambda e: self._update_status("zoom", f"Zoom: {e.data}%"))

    # ------------------------------------------------------------------
    # Toolbar Callbacks Dictionary
    # ------------------------------------------------------------------

    def _toolbar_callbacks(self) -> dict:
        return {
            "new":         self._new_project,
            "open":        self._open_project,
            "save":        self._save_project,
            "undo":        lambda: None,
            "redo":        lambda: None,
            "delete":      self._delete_selected,
            "zoom_in":     lambda: self.workspace.zoom_in(),
            "zoom_out":    lambda: self.workspace.zoom_out(),
            "zoom_fit":    lambda: self.workspace.zoom_reset(),
            "validate":    self._validate_topology,
            "design_mode": lambda: self._set_mode("design"),
            "sim_mode":    lambda: self._set_mode("simulation"),
            "search":      self._on_search,
        }

    # ------------------------------------------------------------------
    # Wire Callbacks  (simulation now uses direct on_simulate callback)
    # ------------------------------------------------------------------

    def _wire_callbacks(self):
        """No-op — simulation wired via on_simulate constructor callback."""
        pass

    # ------------------------------------------------------------------
    # Palette Callbacks
    # ------------------------------------------------------------------

    def _on_palette_device_select(self, device_type: str | None):
        if device_type:
            self.workspace.set_place_mode(device_type)
            self._update_status("mode", f"Mode: Place {device_type.replace('_',' ').title()}")
        else:
            self.workspace.set_place_mode(None)
            self._update_status("mode", f"Mode: {self._mode.title()}")

    def _on_palette_cable_select(self, cable_type: str | None):
        if cable_type:
            self.workspace.set_connect_mode(cable_type)
            self._update_status("mode", f"Mode: Connect [{cable_type.replace('_',' ')}]")
        else:
            self.workspace.set_connect_mode(None)

    # ------------------------------------------------------------------
    # Device Selection / Double-click
    # ------------------------------------------------------------------

    def _on_device_selected(self, device):
        if device:
            self.panel.show_device(device)
            self.panel.update_connected_devices(
                device, self.workspace.connections, self.workspace.devices
            )
            self._update_status("selected", f"Selected: {device.name}")
        else:
            self.panel.show_empty()
            self._update_status("selected", "Selected: None")

    def _on_device_double_click(self, device):
        """Open the IP configuration dialog for a device."""
        self._show_ip_config_dialog(device)

    def _on_device_updated(self, device):
        """Called when device config changes — redraw on canvas."""
        self.workspace.refresh_device(device.id)
        self._mark_unsaved()

    # ------------------------------------------------------------------
    # Mode Management
    # ------------------------------------------------------------------

    def _set_mode(self, mode: str):
        self._mode = mode
        self.workspace.set_mode(mode)
        self.toolbar.set_mode(mode)
        self._update_status("mode", f"Mode: {mode.title()}")
        self.panel.log(
            f"[{timestamp()}] Switched to {mode.title()} Mode.", "info"
        )

        if mode == "simulation":
            # Update engine references (devices/connections may have changed)
            self._sim_engine.devices     = self.workspace.devices
            self._sim_engine.connections = self.workspace.connections
            self.panel.log(
                f"[{timestamp()}] Simulation Mode: Click source device, "
                "then destination device to send ICMP packet.", "warning"
            )

    # ------------------------------------------------------------------
    # Simulation
    # ------------------------------------------------------------------

    def _run_simulation(self, src_id: str, dst_id: str):
        """
        Direct simulation callback — called by WorkspaceCanvas when
        the user completes a two-click source→destination selection.
        Updates engine device/connection refs and fires the packet.
        """
        # Always sync engine to current topology state
        self._sim_engine.devices     = self.workspace.devices
        self._sim_engine.connections = self.workspace.connections
        self._sim_engine.send_packet(src_id, dst_id, pkt_type="ICMP")
        self._refresh_stats()

    def _send_ping_dialog(self):
        """Show dialog to select source/destination for ping simulation."""
        if len(self.workspace.devices) < 2:
            messagebox.showinfo("Simulation", "Add at least 2 devices to simulate.")
            return

        devs = [(d.id, d.name) for d in self.workspace.devices.values()]
        dialog = _SimDialog(self.root, devs, "Send ICMP Packet")
        if dialog.result:
            src_id, dst_id = dialog.result
            self._sim_engine.devices     = self.workspace.devices
            self._sim_engine.connections = self.workspace.connections
            self._sim_engine.send_packet(src_id, dst_id, pkt_type="ICMP")

    def _traceroute_dialog(self):
        """Show traceroute dialog."""
        if len(self.workspace.devices) < 2:
            messagebox.showinfo("Traceroute", "Add at least 2 devices first.")
            return

        devs = [(d.id, d.name) for d in self.workspace.devices.values()]
        dialog = _SimDialog(self.root, devs, "Traceroute")
        if dialog.result:
            src_id, dst_id = dialog.result
            hops = Router.trace_route(
                src_id, dst_id,
                self.workspace.devices,
                self.workspace.connections
            )
            if hops:
                lines = [f"Traceroute: {self.workspace.devices[src_id].name} → "
                         f"{self.workspace.devices[dst_id].name}\n"]
                for hop in hops:
                    lines.append(
                        f"  Hop {hop['hop']}: {hop['device_name']} "
                        f"({hop['device_type']}) — IP: {hop['ip']}"
                    )
                self.panel.log("\n".join(lines), "success")
                messagebox.showinfo("Traceroute Result", "\n".join(lines))
            else:
                messagebox.showwarning("Traceroute",
                                       "No route found between selected devices.")

    def _clear_packets(self):
        self._sim_engine.clear_all_packets()
        self.panel.log(f"[{timestamp()}] All animated packets cleared.", "info")

    # ------------------------------------------------------------------
    # Topology Validation
    # ------------------------------------------------------------------

    def _validate_topology(self):
        issues = Router.validate_topology(
            self.workspace.devices, self.workspace.connections
        )
        if not issues:
            self.panel.log(f"[{timestamp()}] ✓ Topology validation passed. No issues found.", "success")
            messagebox.showinfo("Validation", "Topology is valid!\nNo issues detected.")
        else:
            msg = "\n".join(f"  • {i}" for i in issues)
            self.panel.log(f"[{timestamp()}] ⚠ Validation issues:\n{msg}", "warning")
            messagebox.showwarning("Validation Issues",
                                   f"Found {len(issues)} issue(s):\n\n" + msg)

    # ------------------------------------------------------------------
    # Project Management
    # ------------------------------------------------------------------

    def _new_project(self):
        if self._unsaved:
            if not messagebox.askyesno("Unsaved Changes",
                                       "You have unsaved changes.\nCreate a new project anyway?"):
                return
        self.workspace.clear()
        self._project_file = None
        self._project_name = "Untitled"
        self._unsaved      = False
        self._update_title()
        self.panel.clear_log()
        self.panel.log(f"[{timestamp()}] New project created.", "success")
        self._refresh_stats()

    def _open_project(self):
        path = filedialog.askopenfilename(
            title="Open Project",
            filetypes=[("PT Project", f"*{FILE_EXT}"), ("All Files", "*.*")]
        )
        if not path:
            return
        try:
            devices, connections, name = JsonManager.load(path)
            self.workspace.load_topology(devices, connections)
            self._project_file = path
            self._project_name = name
            self._unsaved      = False
            self._update_title()
            self.panel.log(
                f"[{timestamp()}] Project '{name}' loaded: "
                f"{len(devices)} devices, {len(connections)} links.", "success"
            )
            self._refresh_stats()
        except Exception as e:
            messagebox.showerror("Open Failed", str(e))

    def _save_project(self):
        if not self._project_file:
            self._save_project_as()
            return
        self._do_save(self._project_file)

    def _save_project_as(self):
        path = filedialog.asksaveasfilename(
            title="Save Project As",
            defaultextension=FILE_EXT,
            filetypes=[("PT Project", f"*{FILE_EXT}"), ("All Files", "*.*")],
            initialfile=self._project_name + FILE_EXT,
        )
        if path:
            self._project_file = path
            self._do_save(path)

    def _do_save(self, path: str):
        try:
            JsonManager.save(
                path,
                self.workspace.devices,
                self.workspace.connections,
                self._project_name,
            )
            self._unsaved = False
            self._update_title()
            self.panel.log(f"[{timestamp()}] Project saved: {path}", "success")
        except Exception as e:
            messagebox.showerror("Save Failed", str(e))

    def _export_json(self):
        path = filedialog.asksaveasfilename(
            title="Export JSON Summary",
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("All Files", "*.*")],
            initialfile="topology_summary.json",
        )
        if path:
            try:
                JsonManager.export_summary(
                    path, self.workspace.devices,
                    self.workspace.connections, self._project_name
                )
                messagebox.showinfo("Export", f"Summary exported to:\n{path}")
            except Exception as e:
                messagebox.showerror("Export Failed", str(e))

    # ------------------------------------------------------------------
    # Tools
    # ------------------------------------------------------------------

    def _network_scan(self):
        """Log adjacency list for all devices."""
        adj = Router.network_scan(self.workspace.devices, self.workspace.connections)
        devs = self.workspace.devices
        lines = [f"[{timestamp()}] Network Scan Results:"]
        for dev_id, neighbors in adj.items():
            dev = devs.get(dev_id)
            if not dev:
                continue
            neighbor_names = [devs[n].name for n in neighbors if n in devs]
            lines.append(f"  {dev.name}: {', '.join(neighbor_names) or '(no connections)'}")
        report = "\n".join(lines)
        self.panel.log(report, "info")
        messagebox.showinfo("Network Scan", report)

    def _dup_ip_check(self):
        """Check for duplicate IP addresses."""
        issues = [i for i in Router.validate_topology(
            self.workspace.devices, self.workspace.connections
        ) if "Duplicate IP" in i]
        if issues:
            msg = "\n".join(issues)
            self.panel.log(f"[{timestamp()}] Duplicate IPs found:\n{msg}", "error")
            messagebox.showwarning("Duplicate IPs", msg)
        else:
            self.panel.log(f"[{timestamp()}] ✓ No duplicate IPs detected.", "success")
            messagebox.showinfo("IP Check", "No duplicate IP addresses found.")

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def _on_search(self, query: str):
        """Highlight devices matching the search query."""
        if not query.strip():
            self.workspace.clear_highlights()
            return
        q = query.strip().lower()
        matched = [
            dev_id for dev_id, dev in self.workspace.devices.items()
            if q in dev.name.lower()
            or q in dev.device_type.lower()
            or q in (dev.ip or "").lower()
        ]
        self.workspace.highlight_devices(matched)

    # ------------------------------------------------------------------
    # IP Configuration Dialog
    # ------------------------------------------------------------------

    def _show_ip_config_dialog(self, device):
        """Open a modal dialog for configuring a device's IP settings."""
        dialog = _IPConfigDialog(self.root, device)
        if dialog.saved:
            self._on_device_updated(device)
            self.panel.show_device(device)
            self.panel.log(
                f"[{timestamp()}] Configured {device.name}: IP={device.ip}", "success"
            )

    # ------------------------------------------------------------------
    # Help Dialogs
    # ------------------------------------------------------------------

    def _show_help(self):
        """Show user guide in a scrollable dialog."""
        win = tk.Toplevel(self.root)
        win.title("User Guide — Mini Packet Tracer")
        win.geometry("560x500")
        win.configure(bg="white")
        win.grab_set()

        text = tk.Text(win, font=F["body"], wrap="word", padx=16, pady=12,
                       bg="white", relief="flat")
        vsb  = ttk.Scrollbar(win, command=text.yview)
        text.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)

        guide = """
MINI PACKET TRACER — USER GUIDE

GETTING STARTED
─────────────────────────────────
1. Select a device from the left palette (e.g., Router, Switch, PC).
2. Click anywhere on the canvas to place the device.
3. To stop placing, click "Select/Move" at the bottom of the palette.
4. To connect devices: select a cable type from the palette, then click
   the source device, then click the destination device.
5. To configure a device: double-click it to open the IP configuration dialog.

DESIGN MODE
─────────────────────────────────
• Add/move/delete devices and connections.
• Right-click a device for a context menu (rename, delete, connect).
• Drag devices to reposition them — connections update automatically.
• Use Ctrl+Scroll or the Zoom buttons to zoom the canvas.

SIMULATION MODE
─────────────────────────────────
• Click "Simulate" in the toolbar or menu.
• Click a source device, then a destination device.
• An ICMP packet will animate along the path.
• Use Simulation → Send Ping for a manual dialog.
• Use Simulation → Trace Route to display the hop path.

IP CONFIGURATION
─────────────────────────────────
• Double-click any device to open its IP configuration.
• Set IP address, subnet mask, default gateway, and DNS.
• Or use the "Network" tab in the right Properties panel.

SAVING / LOADING
─────────────────────────────────
• File → Save (Ctrl+S) saves the topology as a .ptjson file.
• File → Open (Ctrl+O) loads a saved project.
• File → Export JSON Summary exports a human-readable summary.

VALIDATION
─────────────────────────────────
• Simulation → Validate Topology checks for:
  - Duplicate IP addresses
  - Unconnected devices
  - Invalid configurations
"""
        text.insert("1.0", guide)
        text.config(state="disabled")

    def _show_shortcuts(self):
        shortcuts = (
            "KEYBOARD SHORTCUTS\n"
            "──────────────────────────────\n"
            "Ctrl+N    New Project\n"
            "Ctrl+O    Open Project\n"
            "Ctrl+S    Save Project\n"
            "Delete    Delete Selected Device\n"
            "Escape    Cancel / Deselect\n"
            "Ctrl++    Zoom In\n"
            "Ctrl+-    Zoom Out\n"
            "Scroll    Pan Canvas\n"
            "Ctrl+Scroll  Zoom Canvas\n"
            "Dbl-Click   Open Device Config\n"
            "Right-Click  Context Menu\n"
        )
        messagebox.showinfo("Keyboard Shortcuts", shortcuts)

    def _show_about(self):
        messagebox.showinfo(
            "About Mini Packet Tracer",
            f"{APP_NAME}  v{APP_VERSION}\n\n"
            "A lightweight network simulation and topology\n"
            "design tool built with Python and Tkinter.\n\n"
            "Inspired by Cisco Packet Tracer.\n\n"
            "Built with:\n"
            "  • Python 3\n"
            "  • Tkinter / ttk\n"
            "  • JSON project files\n\n"
            "© 2025  Your Name / Organization"
        )

    # ------------------------------------------------------------------
    # Status Bar Helpers
    # ------------------------------------------------------------------

    def _update_status(self, key: str, value: str):
        if key in self._status_vars:
            self._status_vars[key].set(value)

    def _refresh_stats(self):
        stats = self.workspace.get_stats()
        self._update_status("devices",     f"Devices: {stats['total_devices']}")
        self._update_status("connections", f"Links: {stats['total_connections']}")
        self._update_status("zoom",        f"Zoom: {stats['zoom']}%")
        self.panel.update_stats(stats)

    # ------------------------------------------------------------------
    # Toolbar Action Helpers
    # ------------------------------------------------------------------

    def _delete_selected(self):
        self.workspace.delete_selected()

    def _toggle_snap(self):
        is_on = self.workspace.toggle_snap()
        self.panel.log(
            f"[{timestamp()}] Snap to Grid: {'ON' if is_on else 'OFF'}.", "info"
        )

    # ------------------------------------------------------------------
    # Title / Unsaved
    # ------------------------------------------------------------------

    def _update_title(self):
        marker = " *" if self._unsaved else ""
        self.root.title(f"{APP_NAME} — {self._project_name}{marker}")

    def _mark_unsaved(self):
        if not self._unsaved:
            self._unsaved = True
            self._update_title()

    # ------------------------------------------------------------------
    # Keyboard Shortcuts
    # ------------------------------------------------------------------

    def _bind_shortcuts(self):
        r = self.root
        r.bind_all("<Control-n>", lambda e: self._new_project())
        r.bind_all("<Control-o>", lambda e: self._open_project())
        r.bind_all("<Control-s>", lambda e: self._save_project())
        r.bind_all("<Control-plus>",  lambda e: self.workspace.zoom_in())
        r.bind_all("<Control-equal>", lambda e: self.workspace.zoom_in())
        r.bind_all("<Control-minus>", lambda e: self.workspace.zoom_out())

    # ------------------------------------------------------------------
    # Close
    # ------------------------------------------------------------------

    def _on_close(self):
        if self._unsaved:
            ans = messagebox.askyesnocancel(
                "Unsaved Changes",
                "You have unsaved changes. Save before exiting?"
            )
            if ans is None:
                return
            if ans:
                self._save_project()
        self.root.destroy()


# ---------------------------------------------------------------------------
# Helper Dialogs
# ---------------------------------------------------------------------------

class _IPConfigDialog(tk.Toplevel):
    """
    Modal dialog for configuring a device's IP address settings.
    """

    def __init__(self, parent, device):
        super().__init__(parent)
        self.device = device
        self.saved  = False

        self.title(f"Configure: {device.name}")
        self.configure(bg="white")
        self.resizable(False, False)
        self.grab_set()
        self.transient(parent)

        self._build()
        self._center(parent)

    def _build(self):
        # Header
        tk.Frame(self, bg=C["info"], height=4).pack(fill="x")

        header = tk.Frame(self, bg="white")
        header.pack(fill="x", padx=16, pady=(12,0))
        tk.Label(header, text=f"⚙  {self.device.name}",
                 font=F["heading"], bg="white", fg=C["text"]).pack(side="left")
        tk.Label(header, text=self.device.display_name,
                 font=F["body_sm"], bg="white", fg=C["muted"]).pack(side="left", padx=8)

        ttk.Separator(self).pack(fill="x", padx=16, pady=8)

        # Form
        form = tk.Frame(self, bg="white")
        form.pack(fill="x", padx=16)
        form.columnconfigure(1, weight=1)

        fields = [
            ("Hostname:",    "hostname",  self.device.name),
            ("IP Address:",  "ip",        self.device.ip),
            ("Subnet Mask:", "mask",      self.device.mask),
            ("Gateway:",     "gateway",   self.device.gateway),
            ("DNS Server:",  "dns",       self.device.dns),
        ]
        self._vars = {}

        for row, (lbl_text, key, default) in enumerate(fields):
            tk.Label(form, text=lbl_text, font=F["label_bold"],
                     bg="white", fg=C["text_panel"], anchor="e", width=14
                     ).grid(row=row, column=0, sticky="e", padx=(0,8), pady=5)
            var = tk.StringVar(value=default or "")
            entry = tk.Entry(form, textvariable=var, font=F["mono"],
                             width=20, relief="solid", bd=1,
                             fg=C["text"], bg="#FAFAFA")
            entry.grid(row=row, column=1, sticky="ew", pady=5, ipady=3)
            self._vars[key] = var

        ttk.Separator(self).pack(fill="x", padx=16, pady=10)

        # Notes
        tk.Label(self, text="Notes:", font=F["label_bold"],
                 bg="white", fg=C["text_panel"], anchor="w"
                 ).pack(anchor="w", padx=16)
        self._notes = tk.Text(self, height=3, font=F["body"],
                               relief="solid", bd=1, bg="#FAFAFA", padx=6, pady=4)
        self._notes.pack(fill="x", padx=16, pady=(4, 8))
        if self.device.notes:
            self._notes.insert("1.0", self.device.notes)

        # Buttons
        btn_row = tk.Frame(self, bg="white")
        btn_row.pack(fill="x", padx=16, pady=(4, 16))

        tk.Button(btn_row, text="Apply",
                  font=F["label_bold"], bg=C["info"], fg="white",
                  relief="flat", padx=16, pady=6, cursor="hand2",
                  command=self._apply
                  ).pack(side="left", padx=(0,8))
        tk.Button(btn_row, text="Cancel",
                  font=F["label"], bg="white", fg=C["muted"],
                  relief="flat", padx=12, pady=6, cursor="hand2",
                  command=self.destroy
                  ).pack(side="left")

    def _apply(self):
        ip      = self._vars["ip"].get().strip()
        mask    = self._vars["mask"].get().strip()
        gateway = self._vars["gateway"].get().strip()
        dns     = self._vars["dns"].get().strip()

        errors = validate_ip_config(ip, mask, gateway, dns)
        if errors:
            messagebox.showwarning("Validation", "\n".join(errors), parent=self)
            return

        hostname = self._vars["hostname"].get().strip()
        if hostname:
            self.device.name = hostname

        self.device.ip      = ip
        self.device.mask    = mask
        self.device.gateway = gateway
        self.device.dns     = dns
        self.device.notes   = self._notes.get("1.0", "end-1c").strip()

        self.saved = True
        self.destroy()

    def _center(self, parent):
        self.update_idletasks()
        w, h = 420, 440
        px = parent.winfo_rootx() + parent.winfo_width() // 2
        py = parent.winfo_rooty() + parent.winfo_height() // 2
        self.geometry(f"{w}x{h}+{px-w//2}+{py-h//2}")


class _SimDialog(tk.Toplevel):
    """
    Dialog for selecting source and destination devices for simulation.
    """

    def __init__(self, parent, device_list: list[tuple], title: str):
        super().__init__(parent)
        self.device_list = device_list
        self.result      = None

        self.title(title)
        self.configure(bg="white")
        self.resizable(False, False)
        self.grab_set()
        self.transient(parent)

        self._build()
        self._center(parent)
        self.wait_window()

    def _build(self):
        tk.Label(self, text="Source Device:", font=F["label_bold"],
                 bg="white").pack(padx=16, pady=(16,4), anchor="w")
        names = [f"{name} (id={dev_id[:8]})" for dev_id, name in self.device_list]
        self._src_var = tk.StringVar(value=names[0] if names else "")
        ttk.Combobox(self, textvariable=self._src_var,
                     values=names, state="readonly", width=30
                     ).pack(padx=16, pady=(0,10))

        tk.Label(self, text="Destination Device:", font=F["label_bold"],
                 bg="white").pack(padx=16, pady=(0,4), anchor="w")
        self._dst_var = tk.StringVar(value=names[1] if len(names) > 1 else "")
        ttk.Combobox(self, textvariable=self._dst_var,
                     values=names, state="readonly", width=30
                     ).pack(padx=16, pady=(0,16))

        btn_row = tk.Frame(self, bg="white")
        btn_row.pack(padx=16, pady=(0,16))
        tk.Button(btn_row, text="Send", font=F["label_bold"],
                  bg=C["info"], fg="white", relief="flat", padx=16, pady=6,
                  command=self._on_send).pack(side="left", padx=(0,8))
        tk.Button(btn_row, text="Cancel", font=F["label"],
                  bg="white", fg=C["muted"], relief="flat", padx=12, pady=6,
                  command=self.destroy).pack(side="left")

    def _on_send(self):
        try:
            src_idx = [n for _, n in self.device_list].index(
                self._src_var.get().split(" (id=")[0]
            )
            dst_idx = [n for _, n in self.device_list].index(
                self._dst_var.get().split(" (id=")[0]
            )
            src_id = self.device_list[src_idx][0]
            dst_id = self.device_list[dst_idx][0]
            if src_id == dst_id:
                messagebox.showwarning("Invalid", "Source and destination must differ.", parent=self)
                return
            self.result = (src_id, dst_id)
            self.destroy()
        except (ValueError, IndexError):
            messagebox.showerror("Error", "Could not identify selected devices.", parent=self)

    def _center(self, parent):
        self.update_idletasks()
        w, h = 340, 220
        px = parent.winfo_rootx() + parent.winfo_width() // 2
        py = parent.winfo_rooty() + parent.winfo_height() // 2
        self.geometry(f"{w}x{h}+{px-w//2}+{py-h//2}")
