"""
models/connection.py
--------------------
Connection (link) data model for Mini Packet Tracer.
Represents a cable/link between two devices on the topology.
"""

from utils.helpers import new_id
from utils.theme import CABLE_TYPES


class Connection:
    """
    Represents a network link between two devices.

    Attributes:
        id (str):           Unique connection identifier
        source_id (str):    Source device ID
        target_id (str):    Target device ID
        cable_type (str):   One of the CABLE_TYPES keys
        source_port (str):  Interface name on source device (optional)
        target_port (str):  Interface name on target device (optional)
        canvas_items(list): Canvas item IDs for the drawn line (managed by workspace)
    """

    def __init__(self, source_id: str, target_id: str,
                 cable_type: str = "copper_straight",
                 source_port: str = "", target_port: str = "",
                 conn_id: str = None):
        self.id          = conn_id or new_id()
        self.source_id   = source_id
        self.target_id   = target_id
        self.cable_type  = cable_type
        self.source_port = source_port
        self.target_port = target_port
        self.canvas_items = []   # Managed by WorkspaceCanvas (line + label)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def color(self) -> str:
        """Return the line color for this cable type."""
        return CABLE_TYPES.get(self.cable_type, ("", "#607D8B"))[1]

    @property
    def label(self) -> str:
        """Return the display label for this cable type."""
        return CABLE_TYPES.get(self.cable_type, (self.cable_type, ""))[0]

    @property
    def is_wireless(self) -> bool:
        return self.cable_type == "wireless"

    def involves(self, device_id: str) -> bool:
        """Return True if this connection involves the given device."""
        return self.source_id == device_id or self.target_id == device_id

    def other_end(self, device_id: str) -> str | None:
        """Return the device ID at the other end of this connection."""
        if self.source_id == device_id:
            return self.target_id
        if self.target_id == device_id:
            return self.source_id
        return None

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "id":          self.id,
            "source_id":   self.source_id,
            "target_id":   self.target_id,
            "cable_type":  self.cable_type,
            "source_port": self.source_port,
            "target_port": self.target_port,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Connection":
        return cls(
            source_id   = data["source_id"],
            target_id   = data["target_id"],
            cable_type  = data.get("cable_type", "copper_straight"),
            source_port = data.get("source_port", ""),
            target_port = data.get("target_port", ""),
            conn_id     = data.get("id"),
        )

    def __repr__(self) -> str:
        return f"<Connection {self.source_id[:6]}->{self.target_id[:6]} [{self.cable_type}]>"
