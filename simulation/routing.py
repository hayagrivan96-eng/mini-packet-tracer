"""
simulation/routing.py
---------------------
BFS-based routing algorithm for Mini Packet Tracer.
Finds the shortest path between two devices through the connection graph.
"""

from collections import deque


class Router:
    """
    Implements BFS shortest-path routing over the device connection graph.
    """

    @staticmethod
    def find_path(src_id: str, dst_id: str,
                  devices: dict, connections: list) -> list[str] | None:
        """
        Find shortest path from src_id to dst_id using BFS.

        Args:
            src_id:      Source device ID
            dst_id:      Destination device ID
            devices:     Dict of {device_id: Device}
            connections: List of Connection objects

        Returns:
            List of device IDs from src to dst (inclusive),
            or None if no path exists.
        """
        if src_id == dst_id:
            return [src_id]

        if src_id not in devices or dst_id not in devices:
            return None

        # Build adjacency list from connections
        graph: dict[str, list[str]] = {dev_id: [] for dev_id in devices}
        for conn in connections:
            s, t = conn.source_id, conn.target_id
            if s in graph and t in graph:
                graph[s].append(t)
                graph[t].append(s)

        # BFS
        queue   = deque([[src_id]])
        visited = {src_id}

        while queue:
            path = queue.popleft()
            current = path[-1]

            for neighbor in graph.get(current, []):
                if neighbor == dst_id:
                    return path + [dst_id]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(path + [neighbor])

        return None   # No path found

    @staticmethod
    def find_all_paths(src_id: str, dst_id: str,
                       devices: dict, connections: list,
                       max_depth: int = 15) -> list[list[str]]:
        """
        Find all simple paths from src_id to dst_id using DFS (up to max_depth).
        Returns a list of paths (each path is a list of device IDs).
        """
        if src_id not in devices or dst_id not in devices:
            return []

        graph: dict[str, list[str]] = {dev_id: [] for dev_id in devices}
        for conn in connections:
            s, t = conn.source_id, conn.target_id
            if s in graph and t in graph:
                graph[s].append(t)
                graph[t].append(s)

        all_paths = []

        def dfs(current, target, path, visited):
            if len(path) > max_depth:
                return
            if current == target:
                all_paths.append(list(path))
                return
            for neighbor in graph.get(current, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    path.append(neighbor)
                    dfs(neighbor, target, path, visited)
                    path.pop()
                    visited.discard(neighbor)

        dfs(src_id, dst_id, [src_id], {src_id})
        return all_paths

    @staticmethod
    def build_adjacency(devices: dict, connections: list) -> dict[str, list[str]]:
        """Return the adjacency list for the current topology."""
        graph: dict[str, list[str]] = {dev_id: [] for dev_id in devices}
        for conn in connections:
            s, t = conn.source_id, conn.target_id
            if s in graph and t in graph:
                if t not in graph[s]:
                    graph[s].append(t)
                if s not in graph[t]:
                    graph[t].append(s)
        return graph

    @staticmethod
    def trace_route(src_id: str, dst_id: str,
                    devices: dict, connections: list) -> list[dict]:
        """
        Simulate a traceroute from src to dst.
        Returns a list of hop dicts: {hop, device_id, device_name, ip}
        """
        path = Router.find_path(src_id, dst_id, devices, connections)
        if not path:
            return []

        hops = []
        for i, dev_id in enumerate(path):
            dev = devices.get(dev_id)
            if dev:
                hops.append({
                    "hop":         i,
                    "device_id":   dev_id,
                    "device_name": dev.name,
                    "device_type": dev.device_type,
                    "ip":          dev.ip or "—",
                })
        return hops

    @staticmethod
    def network_scan(devices: dict, connections: list) -> dict[str, list[str]]:
        """
        Return a dict mapping each device_id to its list of directly-connected neighbors.
        """
        return Router.build_adjacency(devices, connections)

    @staticmethod
    def validate_topology(devices: dict, connections: list) -> list[str]:
        """
        Run topology validation checks.
        Returns a list of issue strings (empty = no issues).
        """
        issues = []

        # 1. Check for duplicate IPs
        seen_ips: dict[str, str] = {}
        for dev_id, dev in devices.items():
            if dev.ip.strip():
                if dev.ip in seen_ips:
                    issues.append(
                        f"Duplicate IP {dev.ip}: '{dev.name}' and '{devices[seen_ips[dev.ip]].name}'"
                    )
                else:
                    seen_ips[dev.ip] = dev_id

        # 2. Check for unconnected devices
        connected_ids = set()
        for conn in connections:
            connected_ids.add(conn.source_id)
            connected_ids.add(conn.target_id)
        for dev_id, dev in devices.items():
            if dev_id not in connected_ids:
                issues.append(f"Device '{dev.name}' has no connections.")

        # 3. Dangling connections (referencing non-existent devices)
        dev_ids = set(devices.keys())
        for conn in connections:
            if conn.source_id not in dev_ids:
                issues.append(f"Connection {conn.id[:8]}: source device not found.")
            if conn.target_id not in dev_ids:
                issues.append(f"Connection {conn.id[:8]}: target device not found.")

        return issues
