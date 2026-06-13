"""
utils/theme.py
--------------
Color palette, font definitions, and size constants for Mini Packet Tracer.
Engineering-focused neutral palette — clean and professional.
"""

# ---------------------------------------------------------------------------
# Color Palette
# ---------------------------------------------------------------------------
C = {
    # Application chrome
    "bg":              "#ECEFF1",   # Main window background
    "bg_dark":         "#B0BEC5",   # Darker gray for separators
    "panel":           "#FFFFFF",   # Panel / card background
    "panel_alt":       "#F5F5F5",   # Alternate panel row
    "toolbar":         "#37474F",   # Top toolbar background (dark slate)
    "toolbar_btn":     "#455A64",
    "toolbar_hover":   "#546E7A",
    "toolbar_active":  "#1565C0",   # Active toolbar button (blue)
    "sidebar":         "#263238",   # Left palette dark background
    "sidebar_section": "#37474F",
    "sidebar_item":    "#455A64",
    "sidebar_hover":   "#546E7A",
    "sidebar_sel":     "#1565C0",

    # Workspace canvas
    "canvas_bg":       "#F8F9FA",   # Light neutral canvas
    "grid":            "#E0E0E0",   # Fine grid lines
    "grid_major":      "#BDBDBD",   # Major grid lines (every 5 cells)
    "select_box":      "#1565C0",   # Selection rectangle stroke
    "select_fill":     "#E3F2FD",   # Selection fill (semi-transparent look)

    # Device colors (per type)
    "dev_router":      "#1565C0",   # Blue
    "dev_switch":      "#2E7D32",   # Green
    "dev_hub":         "#6A1B9A",   # Purple
    "dev_firewall":    "#B71C1C",   # Red
    "dev_ap":          "#00695C",   # Teal (Access Point)
    "dev_pc":          "#37474F",   # Dark slate
    "dev_laptop":      "#546E7A",   # Slate
    "dev_server":      "#BF360C",   # Deep orange
    "dev_printer":     "#4E342E",   # Brown
    "dev_phone":       "#1A237E",   # Indigo
    "dev_cloud":       "#78909C",   # Blue-gray
    "dev_isp":         "#E65100",   # Orange
    "dev_generic":     "#607D8B",   # Default

    # Connection line colors
    "cable_copper":    "#F57F17",   # Amber / straight-through
    "cable_cross":     "#6A1B9A",   # Purple / crossover
    "cable_fiber":     "#00838F",   # Cyan / fiber
    "cable_serial":    "#E65100",   # Orange / serial
    "cable_wireless":  "#1565C0",   # Blue / wireless (dashed)

    # Packet simulation
    "packet_ping":     "#F44336",   # Red packet dot
    "packet_data":     "#2196F3",   # Blue data packet
    "packet_arp":      "#FF9800",   # Orange ARP
    "packet_trail":    "#FFCDD2",   # Light red trail

    # Status / semantic
    "success":         "#2E7D32",
    "warning":         "#F57F17",
    "error":           "#C62828",
    "info":            "#1565C0",
    "muted":           "#757575",

    # Text
    "text":            "#212121",
    "text_light":      "#FFFFFF",
    "text_muted":      "#757575",
    "text_panel":      "#37474F",

    # Borders
    "border":          "#CFD8DC",
    "border_focus":    "#1565C0",
}

# ---------------------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------------------
F = {
    "heading":     ("Segoe UI", 12, "bold"),
    "subheading":  ("Segoe UI", 10, "bold"),
    "body":        ("Segoe UI", 9),
    "body_sm":     ("Segoe UI", 8),
    "label":       ("Segoe UI", 9),
    "label_bold":  ("Segoe UI", 9, "bold"),
    "mono":        ("Courier New", 9),
    "mono_sm":     ("Courier New", 8),
    "toolbar":     ("Segoe UI", 8),
    "sidebar":     ("Segoe UI", 9),
    "sidebar_sec": ("Segoe UI", 8, "bold"),
    "device_label":("Segoe UI", 8),
    "canvas_label":("Segoe UI", 7),
    "status":      ("Segoe UI", 8),
}

# ---------------------------------------------------------------------------
# Sizes
# ---------------------------------------------------------------------------
S = {
    "toolbar_h":    38,
    "palette_w":    180,
    "panel_w":      260,
    "status_h":     24,
    "grid_size":    20,      # Grid cell size in pixels
    "device_w":     60,      # Device icon bounding box
    "device_h":     60,
    "snap":         20,      # Snap-to-grid size
    "conn_width":   2,       # Connection line width
    "sel_dash":     (4, 2),  # Selection box dash pattern
    "toolbar_icon": 18,
}

# Cable type display names and colors
CABLE_TYPES = {
    "copper_straight": ("Copper Straight-Through", C["cable_copper"]),
    "copper_cross":    ("Copper Cross-Over",        C["cable_cross"]),
    "fiber":           ("Fiber Optic",              C["cable_fiber"]),
    "serial":          ("Serial",                   C["cable_serial"]),
    "wireless":        ("Wireless",                 C["cable_wireless"]),
}

# Device type definitions: (display_name, color, category)
DEVICE_TYPES = {
    "router":       ("Router",        C["dev_router"],   "Network"),
    "switch":       ("Switch",        C["dev_switch"],   "Network"),
    "hub":          ("Hub",           C["dev_hub"],       "Network"),
    "firewall":     ("Firewall",      C["dev_firewall"], "Network"),
    "access_point": ("Access Point",  C["dev_ap"],       "Network"),
    "pc":           ("PC",            C["dev_pc"],        "End"),
    "laptop":       ("Laptop",        C["dev_laptop"],   "End"),
    "server":       ("Server",        C["dev_server"],   "End"),
    "printer":      ("Printer",       C["dev_printer"],  "End"),
    "ip_phone":     ("IP Phone",      C["dev_phone"],    "End"),
    "cloud":        ("Cloud",         C["dev_cloud"],    "WAN"),
    "isp_router":   ("ISP Router",    C["dev_isp"],      "WAN"),
}
