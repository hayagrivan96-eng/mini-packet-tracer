"""
storage/json_manager.py
-----------------------
Handles saving and loading Mini Packet Tracer topology projects as JSON files.
"""

import json
import os
from datetime import datetime

from models.device import Device
from models.connection import Connection
from utils.helpers import datestamp


APP_VERSION = "1.0.0"


class JsonManager:
    """
    Manages serialization/deserialization of topology projects to/from JSON.
    """

    @staticmethod
    def save(filepath: str, devices: dict, connections: list,
             project_name: str = "Untitled") -> None:
        """
        Save the current topology to a JSON file.

        Args:
            filepath:     Full path to the .ptjson file
            devices:      Dict of {device_id: Device}
            connections:  List of Connection objects
            project_name: Human-readable project name
        """
        data = {
            "app":          "Mini Packet Tracer",
            "version":      APP_VERSION,
            "project_name": project_name,
            "saved_at":     datestamp(),
            "devices":      [dev.to_dict() for dev in devices.values()],
            "connections":  [conn.to_dict() for conn in connections],
        }

        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    @staticmethod
    def load(filepath: str) -> tuple[dict, list, str]:
        """
        Load a topology from a JSON file.

        Returns:
            (devices_dict, connections_list, project_name)
            devices_dict: {device_id: Device}
            connections_list: [Connection, ...]

        Raises:
            FileNotFoundError: If filepath does not exist.
            ValueError: If the file is not a valid project file.
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Project file not found: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            raw = f.read()

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in project file: {e}")

        if data.get("app") != "Mini Packet Tracer":
            raise ValueError("This file is not a Mini Packet Tracer project.")

        # Restore devices
        devices: dict = {}
        Device.reset_counters()
        for dev_data in data.get("devices", []):
            try:
                dev = Device.from_dict(dev_data)
                devices[dev.id] = dev
            except Exception as e:
                raise ValueError(f"Failed to load device: {e}")

        # Restore connections
        connections: list = []
        for conn_data in data.get("connections", []):
            try:
                conn = Connection.from_dict(conn_data)
                # Only include connections where both devices exist
                if conn.source_id in devices and conn.target_id in devices:
                    connections.append(conn)
            except Exception as e:
                raise ValueError(f"Failed to load connection: {e}")

        project_name = data.get("project_name", "Untitled")
        return devices, connections, project_name

    @staticmethod
    def export_summary(filepath: str, devices: dict, connections: list,
                       project_name: str = "Untitled") -> None:
        """
        Export a human-readable JSON summary (separate from the project file).
        """
        from simulation.routing import Router

        summary = {
            "project":         project_name,
            "exported_at":     datestamp(),
            "total_devices":   len(devices),
            "total_links":     len(connections),
            "devices": [
                {
                    "name":   d.name,
                    "type":   d.device_type,
                    "ip":     d.ip or "—",
                    "mask":   d.mask or "—",
                    "gateway":d.gateway or "—",
                    "notes":  d.notes or "",
                }
                for d in devices.values()
            ],
            "connections": [
                {
                    "source":    devices[c.source_id].name if c.source_id in devices else "?",
                    "target":    devices[c.target_id].name if c.target_id in devices else "?",
                    "cable":     c.label,
                }
                for c in connections
            ],
            "validation_issues": Router.validate_topology(devices, connections),
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
