"""
models/packet.py
----------------
Packet model for the simulation engine in Mini Packet Tracer.
Represents a packet traveling through the network topology.
"""

from utils.helpers import new_id, timestamp


class PacketStatus:
    """Enumeration of packet delivery statuses."""
    IN_TRANSIT  = "In Transit"
    DELIVERED   = "Delivered"
    DROPPED     = "Dropped"
    UNREACHABLE = "Unreachable"
    TIMEOUT     = "Timeout"


class Packet:
    """
    Represents a network packet being simulated.

    Attributes:
        id (str):           Unique packet identifier
        pkt_type (str):     "ICMP", "ARP", "DATA", etc.
        src_device_id (str): Source device ID
        dst_device_id (str): Destination device ID
        path (list):        List of device IDs the packet traverses
        status (str):       Current packet status (PacketStatus)
        hops (int):         Number of hops taken
        ttl (int):          Time-to-live counter
        canvas_item (int):  Canvas item ID for animation dot
    """

    def __init__(self, src_device_id: str, dst_device_id: str,
                 pkt_type: str = "ICMP", ttl: int = 64):
        self.id            = new_id()
        self.pkt_type      = pkt_type
        self.src_device_id = src_device_id
        self.dst_device_id = dst_device_id
        self.path          = []       # [device_id, device_id, ...]
        self.status        = PacketStatus.IN_TRANSIT
        self.hops          = 0
        self.ttl           = ttl
        self.canvas_item   = None     # Managed by simulation engine
        self.sent_at       = timestamp()
        self.delivered_at  = None

    def mark_delivered(self):
        self.status       = PacketStatus.DELIVERED
        self.delivered_at = timestamp()

    def mark_dropped(self):
        self.status = PacketStatus.DROPPED

    def mark_unreachable(self):
        self.status = PacketStatus.UNREACHABLE

    def to_dict(self) -> dict:
        return {
            "id":             self.id,
            "type":           self.pkt_type,
            "src":            self.src_device_id,
            "dst":            self.dst_device_id,
            "path":           self.path,
            "status":         self.status,
            "hops":           self.hops,
            "ttl":            self.ttl,
            "sent_at":        self.sent_at,
            "delivered_at":   self.delivered_at,
        }

    def __repr__(self) -> str:
        return (f"<Packet {self.pkt_type} "
                f"{self.src_device_id[:6]}->{self.dst_device_id[:6]} "
                f"[{self.status}]>")
