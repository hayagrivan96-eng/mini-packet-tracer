"""
utils/validators.py
-------------------
Validation utilities for IP addresses, subnet masks, and network configs.
"""

import re


def is_valid_ip(ip: str) -> bool:
    """Return True if ip is a valid IPv4 address (e.g. 192.168.1.1)."""
    if not ip or not ip.strip():
        return False
    parts = ip.strip().split(".")
    if len(parts) != 4:
        return False
    for p in parts:
        if not p.isdigit():
            return False
        if not (0 <= int(p) <= 255):
            return False
    return True


def is_valid_subnet(mask: str) -> bool:
    """Return True if mask is a valid IPv4 subnet mask."""
    if not is_valid_ip(mask):
        return False
    # Convert to integer and check it's a valid contiguous mask
    parts = [int(p) for p in mask.strip().split(".")]
    value = (parts[0] << 24) | (parts[1] << 16) | (parts[2] << 8) | parts[3]
    # Valid mask: once a 0 bit appears, all remaining bits must be 0
    inv = (~value) & 0xFFFFFFFF
    return (inv & (inv + 1)) == 0


def is_valid_hostname(name: str) -> bool:
    """Return True if name is a valid hostname (letters, digits, hyphens)."""
    if not name or not name.strip():
        return False
    pattern = r'^[A-Za-z0-9]([A-Za-z0-9\-]{0,61}[A-Za-z0-9])?$'
    return bool(re.match(pattern, name.strip()))


def validate_ip_config(ip: str, mask: str, gateway: str = "", dns: str = "") -> list[str]:
    """
    Validate a full IP configuration.
    Returns a list of error messages (empty list = all valid).
    """
    errors = []

    if ip.strip() and not is_valid_ip(ip):
        errors.append(f"Invalid IP address: '{ip}'")

    if mask.strip() and not is_valid_subnet(mask):
        errors.append(f"Invalid subnet mask: '{mask}'")

    if gateway.strip() and not is_valid_ip(gateway):
        errors.append(f"Invalid gateway: '{gateway}'")

    if dns.strip() and not is_valid_ip(dns):
        errors.append(f"Invalid DNS server: '{dns}'")

    return errors


def ips_in_same_subnet(ip1: str, ip2: str, mask: str) -> bool:
    """Return True if ip1 and ip2 are in the same subnet given mask."""
    if not (is_valid_ip(ip1) and is_valid_ip(ip2) and is_valid_subnet(mask)):
        return False
    def to_int(ip):
        p = [int(x) for x in ip.split(".")]
        return (p[0] << 24) | (p[1] << 16) | (p[2] << 8) | p[3]
    m = to_int(mask)
    return (to_int(ip1) & m) == (to_int(ip2) & m)


def get_network_address(ip: str, mask: str) -> str:
    """Return the network address for the given IP and mask."""
    if not (is_valid_ip(ip) and is_valid_subnet(mask)):
        return ""
    def to_int(s):
        p = [int(x) for x in s.split(".")]
        return (p[0] << 24) | (p[1] << 16) | (p[2] << 8) | p[3]
    def to_ip(n):
        return f"{(n>>24)&255}.{(n>>16)&255}.{(n>>8)&255}.{n&255}"
    return to_ip(to_int(ip) & to_int(mask))
