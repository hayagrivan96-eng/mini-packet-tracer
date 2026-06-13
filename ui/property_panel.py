"""
ui/property_panel.py
--------------------
Right-side properties/configuration panel for Mini Packet Tracer.

Contains:
  Tab 1: Device Info
  Tab 2: Network Settings (IP config)
  Tab 3: Interfaces
  Tab 4: Device Details / Notes
  + Statistics panel below tabs
  + Event Log panel at bottom
"""

import tkinter as tk
from tkinter import ttk, messagebox

from utils.theme import C, F, S
from utils.validators import validate_ip_config
from utils.helpers import timestamp


class PropertyPanel(tk.Frame):
    """
    Right-side panel showing device properties and event log.
    """

    def __init__(self, parent, on_device_updated=None, **kwargs):
        super().__init__(parent, bg=C["panel"], width=S["panel_w"], **kwargs)
        self.pack_propagate(False)

        self._on_device_updated = on_device_updated or (lambda dev: None)
        self._current_device    = None   # Currently displayed Device

        self._build_ui()

    # ------------------------------------------------------------------
    # Build UI
    # ------------------------------------------------------------------

    def _build_ui(self):
        # Panel header
        tk.Label(
            self, text="PROPERTIES",
            font=("Segoe UI", 8, "bold"),
            bg=C["sidebar_section"], fg="#90A4AE",
            padx=8, pady=6
        ).pack(fill="x")

        # Notebook (tabs)
        self._nb = ttk.Notebook(self)
        self._nb.pack(fill="x", padx=2, pady=2)

        self._tab_info       = tk.Frame(self._nb, bg=C["panel"])
        self._tab_network    = tk.Frame(self._nb, bg=C["panel"])
        self._tab_interfaces = tk.Frame(self._nb, bg=C["panel"])
        self._tab_details    = tk.Frame(self._nb, bg=C["panel"])

        self._nb.add(self._tab_info,       text="Info")
        self._nb.add(self._tab_network,    text="Network")
        self._nb.add(self._tab_interfaces, text="Ports")
        self._nb.add(self._tab_details,    text="Details")

        self._build_info_tab()
        self._build_network_tab()
        self._build_interfaces_tab()
        self._build_details_tab()

        # Separator
        ttk.Separator(self).pack(fill="x", padx=4, pady=4)

        # Statistics section
        self._build_stats()

        # Separator
        ttk.Separator(self).pack(fill="x", padx=4, pady=4)

        # Event log section (takes remaining vertical space)
        self._build_event_log()

        # Start with empty state
        self.show_empty()

    # ------------------------------------------------------------------
    # Tab 1: Device Info
    # ------------------------------------------------------------------

    def _build_info_tab(self):
        f = self._tab_info
        f.columnconfigure(1, weight=1)

        fields = [
            ("Device Name:", "info_name"),
            ("Device Type:", "info_type"),
            ("Status:",      "info_status"),
            ("Device ID:",   "info_id"),
        ]
        self._info_labels = {}

        for row, (label_text, key) in enumerate(fields):
            tk.Label(f, text=label_text, font=F["label_bold"],
                     bg=C["panel"], fg=C["text_panel"], anchor="e"
                     ).grid(row=row, column=0, sticky="e", padx=(8,4), pady=4)
            lbl = tk.Label(f, text="—", font=F["label"],
                           bg=C["panel"], fg=C["text"], anchor="w",
                           wraplength=130)
            lbl.grid(row=row, column=1, sticky="w", padx=(0,8), pady=4)
            self._info_labels[key] = lbl

    # ------------------------------------------------------------------
    # Tab 2: Network Settings
    # ------------------------------------------------------------------

    def _build_network_tab(self):
        f = self._tab_network
        f.columnconfigure(1, weight=1)

        net_fields = [
            ("IP Address:",    "ip"),
            ("Subnet Mask:",   "mask"),
            ("Default GW:",    "gateway"),
            ("DNS Server:",    "dns"),
        ]
        self._net_vars = {}

        for row, (label_text, key) in enumerate(net_fields):
            tk.Label(f, text=label_text, font=F["label_bold"],
                     bg=C["panel"], fg=C["text_panel"], anchor="e"
                     ).grid(row=row, column=0, sticky="e", padx=(8,4), pady=4)

            var = tk.StringVar()
            entry = tk.Entry(f, textvariable=var, font=F["mono"],
                             width=16, relief="solid", bd=1,
                             fg=C["text"], bg="#FAFAFA",
                             insertbackground=C["text"])
            entry.grid(row=row, column=1, sticky="ew", padx=(0,8), pady=4, ipady=2)
            self._net_vars[key] = var

        # Apply button
        apply_btn = tk.Button(
            f, text="Apply IP Config",
            font=F["label_bold"], bg=C["info"], fg="white",
            relief="flat", padx=8, pady=4, cursor="hand2",
            activebackground="#0D47A1",
            command=self._apply_ip_config
        )
        apply_btn.grid(row=len(net_fields), column=0, columnspan=2,
                       padx=8, pady=8, sticky="ew")

    # ------------------------------------------------------------------
    # Tab 3: Interfaces / Ports
    # ------------------------------------------------------------------

    def _build_interfaces_tab(self):
        f = self._tab_interfaces

        self._iface_tree = ttk.Treeview(
            f, columns=("name", "type", "status"),
            show="headings", height=8, selectmode="browse"
        )
        self._iface_tree.heading("name",   text="Interface")
        self._iface_tree.heading("type",   text="Type")
        self._iface_tree.heading("status", text="Status")
        self._iface_tree.column("name",   width=90)
        self._iface_tree.column("type",   width=70)
        self._iface_tree.column("status", width=50)

        vsb = ttk.Scrollbar(f, orient="vertical", command=self._iface_tree.yview)
        self._iface_tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y", pady=4)
        self._iface_tree.pack(fill="both", expand=True, padx=4, pady=4)

        self._iface_tree.tag_configure("up",   foreground=C["success"])
        self._iface_tree.tag_configure("down", foreground=C["muted"])

    # ------------------------------------------------------------------
    # Tab 4: Details / Notes
    # ------------------------------------------------------------------

    def _build_details_tab(self):
        f = self._tab_details

        # Connected devices
        tk.Label(f, text="Connected Devices:", font=F["label_bold"],
                 bg=C["panel"], fg=C["text_panel"]).pack(anchor="w", padx=8, pady=(8,2))
        self._connected_list = tk.Text(
            f, height=4, font=F["body_sm"], state="disabled",
            bg="#FAFAFA", relief="solid", bd=1, wrap="word"
        )
        self._connected_list.pack(fill="x", padx=8, pady=(0,6))

        # Notes
        tk.Label(f, text="Notes:", font=F["label_bold"],
                 bg=C["panel"], fg=C["text_panel"]).pack(anchor="w", padx=8, pady=(0,2))
        self._notes_text = tk.Text(
            f, height=5, font=F["body"], relief="solid", bd=1,
            bg="#FAFAFA", fg=C["text"], wrap="word",
            insertbackground=C["text"]
        )
        self._notes_text.pack(fill="x", padx=8, pady=(0,4))

        tk.Button(
            f, text="Save Notes",
            font=F["label"], bg=C["info"], fg="white",
            relief="flat", padx=8, pady=3, cursor="hand2",
            command=self._save_notes
        ).pack(anchor="e", padx=8, pady=4)

    # ------------------------------------------------------------------
    # Statistics Section
    # ------------------------------------------------------------------

    def _build_stats(self):
        stats_frame = tk.Frame(self, bg=C["panel"])
        stats_frame.pack(fill="x", padx=4)

        tk.Label(stats_frame, text="TOPOLOGY STATISTICS",
                 font=("Segoe UI", 7, "bold"),
                 bg=C["panel"], fg="#90A4AE"
                 ).pack(anchor="w", padx=4, pady=(0, 4))

        self._stat_vars = {}

        stat_defs = [
            ("total_devices",    "Total Devices"),
            ("routers",          "Routers"),
            ("switches",         "Switches"),
            ("pcs",              "PCs / Laptops"),
            ("servers",          "Servers"),
            ("total_connections","Connections"),
        ]

        grid = tk.Frame(stats_frame, bg=C["panel"])
        grid.pack(fill="x", padx=4)
        grid.columnconfigure(1, weight=1)

        for row, (key, label) in enumerate(stat_defs):
            tk.Label(grid, text=label + ":", font=F["body_sm"],
                     bg=C["panel"], fg=C["muted"], anchor="w"
                     ).grid(row=row, column=0, sticky="w", padx=(0,8))
            var = tk.StringVar(value="0")
            tk.Label(grid, textvariable=var, font=F["label_bold"],
                     bg=C["panel"], fg=C["text_panel"], anchor="w"
                     ).grid(row=row, column=1, sticky="w")
            self._stat_vars[key] = var

    def update_stats(self, stats: dict):
        """Update the statistics display."""
        for key, var in self._stat_vars.items():
            var.set(str(stats.get(key, 0)))

    # ------------------------------------------------------------------
    # Event Log Section
    # ------------------------------------------------------------------

    def _build_event_log(self):
        log_frame = tk.Frame(self, bg=C["panel"])
        log_frame.pack(fill="both", expand=True, padx=4, pady=(0,4))

        header_row = tk.Frame(log_frame, bg=C["panel"])
        header_row.pack(fill="x", pady=(0, 2))

        tk.Label(header_row, text="EVENT LOG",
                 font=("Segoe UI", 7, "bold"),
                 bg=C["panel"], fg="#90A4AE"
                 ).pack(side="left", padx=4)

        tk.Button(
            header_row, text="Clear",
            font=F["body_sm"], bg=C["panel"], fg=C["muted"],
            relief="flat", pady=0, cursor="hand2",
            command=self.clear_log
        ).pack(side="right", padx=4)

        self._log_text = tk.Text(
            log_frame, height=10,
            font=F["mono_sm"], state="disabled",
            bg="#1E272E", fg="#CFD8DC",
            relief="flat", wrap="word",
            insertbackground="white"
        )
        vsb = ttk.Scrollbar(log_frame, orient="vertical", command=self._log_text.yview)
        self._log_text.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self._log_text.pack(fill="both", expand=True)

        # Color tags for log levels
        self._log_text.tag_configure("info",    foreground="#90CAF9")
        self._log_text.tag_configure("success", foreground="#A5D6A7")
        self._log_text.tag_configure("warning", foreground="#FFCC80")
        self._log_text.tag_configure("error",   foreground="#EF9A9A")

    def log(self, message: str, level: str = "info"):
        """Append a message to the event log."""
        self._log_text.config(state="normal")
        self._log_text.insert("end", message + "\n", level)
        self._log_text.see("end")
        self._log_text.config(state="disabled")

    def clear_log(self):
        """Clear the event log."""
        self._log_text.config(state="normal")
        self._log_text.delete("1.0", "end")
        self._log_text.config(state="disabled")

    # ------------------------------------------------------------------
    # Display Device
    # ------------------------------------------------------------------

    def show_device(self, device):
        """Populate all tabs with the given Device's data."""
        self._current_device = device

        # Tab 1: Info
        self._info_labels["info_name"].config(text=device.name)
        self._info_labels["info_type"].config(text=device.display_name)
        self._info_labels["info_status"].config(
            text="Configured" if device.is_configured() else "Unconfigured",
            fg=C["success"] if device.is_configured() else C["warning"]
        )
        self._info_labels["info_id"].config(text=device.id[:12])

        # Tab 2: Network
        self._net_vars["ip"].set(device.ip)
        self._net_vars["mask"].set(device.mask)
        self._net_vars["gateway"].set(device.gateway)
        self._net_vars["dns"].set(device.dns)

        # Tab 3: Interfaces
        self._populate_interfaces(device)

        # Tab 4: Details
        self._populate_details(device)

    def show_empty(self):
        """Show placeholder text when no device is selected."""
        self._current_device = None
        for lbl in self._info_labels.values():
            lbl.config(text="—", fg=C["muted"])
        for var in self._net_vars.values():
            var.set("")
        for row in self._iface_tree.get_children():
            self._iface_tree.delete(row)
        self._connected_list.config(state="normal")
        self._connected_list.delete("1.0", "end")
        self._connected_list.config(state="disabled")
        self._notes_text.delete("1.0", "end")

    def _populate_interfaces(self, device):
        """Fill the interfaces Treeview."""
        for row in self._iface_tree.get_children():
            self._iface_tree.delete(row)
        for iface in device.interfaces[:24]:  # Limit display
            status = iface.get("status", "down")
            self._iface_tree.insert(
                "", "end",
                values=(iface.get("name", ""), iface.get("type", ""), status),
                tags=(status,)
            )

    def _populate_details(self, device):
        """Fill the details tab."""
        # Connected devices list (just show count/placeholder)
        self._connected_list.config(state="normal")
        self._connected_list.delete("1.0", "end")
        self._connected_list.config(state="disabled")

        # Notes
        self._notes_text.delete("1.0", "end")
        if device.notes:
            self._notes_text.insert("1.0", device.notes)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _apply_ip_config(self):
        """Validate and apply IP configuration to current device."""
        if not self._current_device:
            messagebox.showinfo("No Device", "Select a device first.")
            return

        ip      = self._net_vars["ip"].get().strip()
        mask    = self._net_vars["mask"].get().strip()
        gateway = self._net_vars["gateway"].get().strip()
        dns     = self._net_vars["dns"].get().strip()

        errors = validate_ip_config(ip, mask, gateway, dns)
        if errors:
            messagebox.showwarning("Validation Error", "\n".join(errors))
            return

        dev = self._current_device
        dev.ip      = ip
        dev.mask    = mask
        dev.gateway = gateway
        dev.dns     = dns

        self._info_labels["info_status"].config(
            text="Configured" if dev.is_configured() else "Unconfigured",
            fg=C["success"] if dev.is_configured() else C["warning"]
        )

        self._on_device_updated(dev)
        self.log(
            f"[{timestamp()}] IP config applied to {dev.name}: "
            f"{ip}/{mask}", "success"
        )

    def _save_notes(self):
        """Save notes from text widget to current device."""
        if not self._current_device:
            return
        self._current_device.notes = self._notes_text.get("1.0", "end-1c").strip()
        self.log(f"[{timestamp()}] Notes saved for {self._current_device.name}.", "info")

    def update_connected_devices(self, device, connections: list, devices: dict):
        """Update the connected devices list for the selected device."""
        if not device:
            return
        connected = []
        for conn in connections:
            other_id = conn.other_end(device.id)
            if other_id and other_id in devices:
                other = devices[other_id]
                connected.append(f"  • {other.name} ({other.display_name}) [{conn.label}]")

        self._connected_list.config(state="normal")
        self._connected_list.delete("1.0", "end")
        self._connected_list.insert("1.0", "\n".join(connected) if connected else "  No connections")
        self._connected_list.config(state="disabled")
