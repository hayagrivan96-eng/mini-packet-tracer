"""
models/device.py
----------------
Device data model for Mini Packet Tracer.
Represents a network device placed on the topology canvas.
"""

from utils.helpers import new_id, make_default_interfaces
from utils.theme import DEVICE_TYPES


class Device:
    """
    Represents a single network device (router, switch, PC, etc.)
    on the topology canvas.

    Attributes:
        id (str):            Unique device identifier
        device_type (str):   Key into DEVICE_TYPES dict
        name (str):          Display name / hostname
        x, y (float):        Canvas center coordinates
        ip (str):            IP address
        mask (str):          Subnet mask
        gateway (str):       Default gateway
        dns (str):           DNS server
        notes (str):         Freeform notes
        interfaces (list):   List of interface dicts
        canvas_items (list): Canvas item IDs (managed by workspace)
        selected (bool):     Whether device is currently selected
    """

    _type_counters: dict = {}   # For auto-naming: {"router": 1, "switch": 2, ...}

    def __init__(self, device_type: str, x: float = 100, y: float = 100,
                 device_id: str = None, name: str = None):
        self.id           = device_id or new_id()
        self.device_type  = device_type
        self.x            = x
        self.y            = y
        self.selected     = False
        self.canvas_items = []   # Managed by WorkspaceCanvas

        # Auto-naming
        if name:
            self.name = name
        else:
            count = Device._type_counters.get(device_type, 0) + 1
            Device._type_counters[device_type] = count
            prefix = self._default_prefix(device_type)
            self.name = f"{prefix}{count}"

        # IP configuration
        self.ip      = ""
        self.mask    = "255.255.255.0"
        self.gateway = ""
        self.dns     = ""
        self.notes   = ""

        # Interfaces
        self.interfaces = make_default_interfaces(device_type)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def display_name(self) -> str:
        """Return the human-readable device type label."""
        return DEVICE_TYPES.get(self.device_type, (self.device_type,))[0]

    @property
    def color(self) -> str:
        """Return the device type color."""
        return DEVICE_TYPES.get(self.device_type, ("", "#607D8B"))[1]

    @property
    def center(self) -> tuple[float, float]:
        """Return (x, y) center coordinates."""
        return (self.x, self.y)

    def is_configured(self) -> bool:
        """Return True if the device has an IP address configured."""
        return bool(self.ip.strip())

    def get_free_interface(self) -> dict | None:
        """Return the first interface that has no connection, or None."""
        for iface in self.interfaces:
            if iface.get("connected_to") is None:
                return iface
        return None

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        """Serialize device to a dict for JSON storage."""
        return {
            "id":          self.id,
            "device_type": self.device_type,
            "name":        self.name,
            "x":           self.x,
            "y":           self.y,
            "ip":          self.ip,
            "mask":        self.mask,
            "gateway":     self.gateway,
            "dns":         self.dns,
            "notes":       self.notes,
            "interfaces":  self.interfaces,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Device":
        """Deserialize a Device from a dict (loaded from JSON)."""
        dev = cls(
            device_type=data["device_type"],
            x=data.get("x", 100),
            y=data.get("y", 100),
            device_id=data.get("id"),
            name=data.get("name"),
        )
        dev.ip         = data.get("ip", "")
        dev.mask       = data.get("mask", "255.255.255.0")
        dev.gateway    = data.get("gateway", "")
        dev.dns        = data.get("dns", "")
        dev.notes      = data.get("notes", "")
        dev.interfaces = data.get("interfaces", make_default_interfaces(dev.device_type))
        return dev

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _default_prefix(device_type: str) -> str:
        prefixes = {
            "router":       "Router",
            "switch":       "Switch",
            "hub":          "Hub",
            "firewall":     "FW",
            "access_point": "AP",
            "pc":           "PC",
            "laptop":       "Laptop",
            "server":       "Server",
            "printer":      "Printer",
            "ip_phone":     "Phone",
            "cloud":        "Cloud",
            "isp_router":   "ISP",
        }
        return prefixes.get(device_type, "Device")

    @classmethod
    def reset_counters(cls):
        """Reset auto-naming counters (call on new project)."""
        cls._type_counters.clear()

    def __repr__(self) -> str:
        return f"<Device {self.name} ({self.device_type}) id={self.id[:8]}>"
