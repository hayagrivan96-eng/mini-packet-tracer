"""
utils/helpers.py
----------------
General-purpose helper utilities for Mini Packet Tracer.
"""

import math
import uuid
from datetime import datetime


def new_id() -> str:
    """Generate a short unique identifier."""
    return uuid.uuid4().hex[:12]


def timestamp() -> str:
    """Return current time as HH:MM:SS string."""
    return datetime.now().strftime("%H:%M:%S")


def datestamp() -> str:
    """Return current datetime as a string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def snap_to_grid(x: float, y: float, grid: int = 20) -> tuple[float, float]:
    """Snap (x, y) coordinates to the nearest grid intersection."""
    return (round(x / grid) * grid, round(y / grid) * grid)


def distance(x1: float, y1: float, x2: float, y2: float) -> float:
    """Euclidean distance between two points."""
    return math.hypot(x2 - x1, y2 - y1)


def midpoint(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float]:
    """Return the midpoint of a line segment."""
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def center_window(window, width: int, height: int):
    """Center a Tk window on the screen."""
    window.update_idletasks()
    sw = window.winfo_screenwidth()
    sh = window.winfo_screenheight()
    x = (sw - width) // 2
    y = (sh - height) // 2
    window.geometry(f"{width}x{height}+{x}+{y}")


def clamp(value, lo, hi):
    """Clamp value between lo and hi."""
    return max(lo, min(hi, value))


def interpolate_points(x1, y1, x2, y2, t: float) -> tuple[float, float]:
    """
    Linear interpolation from (x1,y1) to (x2,y2) at t in [0,1].
    Returns the point at fraction t along the segment.
    """
    return (x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)


def path_points(waypoints: list[tuple], t: float) -> tuple[float, float]:
    """
    Return the position at fraction t along a multi-segment path.
    waypoints: list of (x, y) tuples.
    t: 0.0 = start, 1.0 = end.
    """
    if len(waypoints) < 2:
        return waypoints[0] if waypoints else (0, 0)

    # Calculate total path length
    lengths = []
    total = 0.0
    for i in range(len(waypoints) - 1):
        d = distance(*waypoints[i], *waypoints[i + 1])
        lengths.append(d)
        total += d

    if total == 0:
        return waypoints[0]

    target = t * total
    cumulative = 0.0
    for i, seg_len in enumerate(lengths):
        if cumulative + seg_len >= target:
            seg_t = (target - cumulative) / seg_len if seg_len > 0 else 0
            return interpolate_points(*waypoints[i], *waypoints[i + 1], seg_t)
        cumulative += seg_len

    return waypoints[-1]


def make_default_interfaces(device_type: str) -> list[dict]:
    """
    Return a default list of interface dicts for the given device type.
    Each dict: {name, type, status, connected_to, ip, mask}
    """
    templates = {
        "router": [
            {"name": "GigE0/0", "type": "Ethernet", "status": "down",  "connected_to": None, "ip": "", "mask": ""},
            {"name": "GigE0/1", "type": "Ethernet", "status": "down",  "connected_to": None, "ip": "", "mask": ""},
            {"name": "Serial0/0","type": "Serial",   "status": "down",  "connected_to": None, "ip": "", "mask": ""},
        ],
        "switch": [
            {"name": f"Fa0/{i}", "type": "FastEthernet", "status": "down", "connected_to": None, "ip": "", "mask": ""}
            for i in range(24)
        ],
        "hub": [
            {"name": f"Port{i}", "type": "Ethernet", "status": "down", "connected_to": None, "ip": "", "mask": ""}
            for i in range(8)
        ],
        "firewall": [
            {"name": "Eth0/0 (Inside)",  "type": "Ethernet", "status": "down", "connected_to": None, "ip": "", "mask": ""},
            {"name": "Eth0/1 (Outside)", "type": "Ethernet", "status": "down", "connected_to": None, "ip": "", "mask": ""},
            {"name": "Eth0/2 (DMZ)",     "type": "Ethernet", "status": "down", "connected_to": None, "ip": "", "mask": ""},
        ],
        "access_point": [
            {"name": "Eth0",     "type": "Ethernet",  "status": "down", "connected_to": None, "ip": "", "mask": ""},
            {"name": "Wlan0",    "type": "Wireless",  "status": "down", "connected_to": None, "ip": "", "mask": ""},
        ],
        "server": [
            {"name": "NIC0", "type": "Ethernet", "status": "down", "connected_to": None, "ip": "", "mask": ""},
            {"name": "NIC1", "type": "Ethernet", "status": "down", "connected_to": None, "ip": "", "mask": ""},
        ],
    }
    default = [
        {"name": "NIC0", "type": "Ethernet", "status": "down", "connected_to": None, "ip": "", "mask": ""}
    ]
    return templates.get(device_type, default)
