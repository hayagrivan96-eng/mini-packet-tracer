"""
simulation/engine.py
--------------------
Packet animation engine for Mini Packet Tracer.
Animates packet dots traveling along connection paths on the canvas.
"""

from utils.helpers import path_points, timestamp
from utils.theme import C
from models.packet import Packet, PacketStatus
from simulation.routing import Router


PACKET_RADIUS = 7       # Radius of the animated packet dot in pixels
ANIM_STEPS    = 60      # Number of animation frames per hop segment
ANIM_DELAY_MS = 16      # Milliseconds between frames (~60fps)


class SimulationEngine:
    """
    Manages packet simulation and canvas animation.

    Usage:
        engine = SimulationEngine(canvas, devices, connections, log_callback)
        engine.send_packet(src_id, dst_id)
    """

    def __init__(self, canvas, devices: dict, connections: list,
                 log_callback=None, stats_callback=None):
        self.canvas          = canvas
        self.devices         = devices
        self.connections     = connections
        self.log             = log_callback or (lambda msg, level="info": None)
        self.update_stats    = stats_callback or (lambda: None)
        self._active_packets = []   # Currently animating Packet objects
        self.packets_sent    = 0
        self.packets_delivered = 0

    def send_packet(self, src_id: str, dst_id: str,
                    pkt_type: str = "ICMP") -> Packet:
        """
        Create a packet and begin animating it from src to dst.
        Returns the Packet object.
        """
        packet = Packet(src_id, dst_id, pkt_type=pkt_type)

        # Find path
        path = Router.find_path(src_id, dst_id, self.devices, self.connections)
        if not path:
            packet.mark_unreachable()
            self.log(
                f"[{timestamp()}] PACKET {pkt_type} {self._dev_name(src_id)} → "
                f"{self._dev_name(dst_id)}: No route to host.",
                "error"
            )
            return packet

        packet.path = path
        packet.hops = len(path) - 1
        self.packets_sent += 1

        self.log(
            f"[{timestamp()}] Sending {pkt_type} packet: "
            f"{self._dev_name(src_id)} → {self._dev_name(dst_id)} "
            f"({len(path)-1} hops)",
            "info"
        )

        # Build the list of canvas waypoints
        waypoints = self._path_waypoints(path)
        if not waypoints:
            packet.mark_unreachable()
            return packet

        # Draw initial packet dot at source
        sx, sy = waypoints[0]
        color = self._packet_color(pkt_type)
        dot = self.canvas.create_oval(
            sx - PACKET_RADIUS, sy - PACKET_RADIUS,
            sx + PACKET_RADIUS, sy + PACKET_RADIUS,
            fill=color, outline="white", width=1.5,
            tags=("packet", packet.id)
        )
        packet.canvas_item = dot
        self._active_packets.append(packet)

        # Begin animation
        self._animate_packet(packet, waypoints, step=0)
        return packet

    def _animate_packet(self, packet: Packet, waypoints: list, step: int):
        """Recursive animation step — moves packet dot along waypoints."""
        total_steps = ANIM_STEPS * (len(waypoints) - 1)
        if step > total_steps:
            self._on_packet_arrived(packet)
            return

        t = step / total_steps if total_steps > 0 else 1.0
        px, py = path_points(waypoints, t)

        # Move the canvas dot
        if packet.canvas_item and self.canvas.winfo_exists():
            try:
                r = PACKET_RADIUS
                self.canvas.coords(
                    packet.canvas_item,
                    px - r, py - r, px + r, py + r
                )
                self.canvas.lift(packet.canvas_item)
            except Exception:
                return

        # Schedule next frame
        delay = ANIM_DELAY_MS
        self.canvas.after(
            delay,
            lambda: self._animate_packet(packet, waypoints, step + 1)
        )

    def _on_packet_arrived(self, packet: Packet):
        """Called when a packet reaches its destination."""
        packet.mark_delivered()
        packet.delivered_at = timestamp()
        self.packets_delivered += 1

        # Remove canvas dot
        self._cleanup_packet(packet)

        self.log(
            f"[{timestamp()}] ✓ {packet.pkt_type} delivered: "
            f"{self._dev_name(packet.src_device_id)} → "
            f"{self._dev_name(packet.dst_device_id)} "
            f"in {packet.hops} hops.",
            "success"
        )
        self.update_stats()

    def _cleanup_packet(self, packet: Packet):
        """Remove packet dot from canvas and active list."""
        if packet.canvas_item:
            try:
                self.canvas.delete(packet.canvas_item)
            except Exception:
                pass
            packet.canvas_item = None
        if packet in self._active_packets:
            self._active_packets.remove(packet)

    def clear_all_packets(self):
        """Remove all animated packets from canvas."""
        for pkt in list(self._active_packets):
            self._cleanup_packet(pkt)

    def _path_waypoints(self, path: list[str]) -> list[tuple]:
        """Convert a list of device IDs to canvas (x, y) waypoints."""
        points = []
        for dev_id in path:
            dev = self.devices.get(dev_id)
            if dev:
                points.append((dev.x, dev.y))
        return points

    def _dev_name(self, dev_id: str) -> str:
        dev = self.devices.get(dev_id)
        return dev.name if dev else dev_id[:8]

    @staticmethod
    def _packet_color(pkt_type: str) -> str:
        colors = {
            "ICMP":  C["packet_ping"],
            "ARP":   C["packet_arp"],
            "DATA":  C["packet_data"],
            "PING":  C["packet_ping"],
        }
        return colors.get(pkt_type, C["packet_data"])

    def simulate_ping(self, src_id: str, dst_id: str) -> dict:
        """
        Simulate a ping and return result dict synchronously (no animation).
        Used for text-only ping results.
        """
        path = Router.find_path(src_id, dst_id, self.devices, self.connections)
        src_dev = self.devices.get(src_id)
        dst_dev = self.devices.get(dst_id)

        result = {
            "success":   path is not None,
            "path":      path or [],
            "hops":      len(path) - 1 if path else 0,
            "src_name":  src_dev.name if src_dev else "?",
            "dst_name":  dst_dev.name if dst_dev else "?",
            "src_ip":    src_dev.ip if src_dev else "",
            "dst_ip":    dst_dev.ip if dst_dev else "",
        }
        return result
