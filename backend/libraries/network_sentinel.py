"""
Network & Wi-Fi Sentinel (C3)
Provides local Wi-Fi diagnostics, LAN/Public IP lookup, ARP connected-device scan,
and fast local port checks with zero extra dependencies.
"""

import re
import socket
import subprocess
import urllib.request
import json
from typing import Dict, List


def get_wifi_status() -> Dict[str, str]:
    """Parses active Wi-Fi SSID and signal strength via `netsh wlan show interfaces`."""
    info = {"state": "unknown", "ssid": "", "signal": ""}
    try:
        res = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        for line in res.stdout.splitlines():
            if ":" not in line:
                continue
            key, val = line.split(":", 1)
            k = key.strip().lower()
            v = val.strip()
            if k == "state":
                info["state"] = v
            elif k == "ssid" and not info["ssid"]:
                info["ssid"] = v
            elif k == "signal":
                info["signal"] = v
    except Exception:
        pass
    return info


def get_ip_info() -> Dict[str, str]:
    """Returns local LAN IP and public IP (with graceful offline fallback)."""
    local_ip = "Unavailable"
    public_ip = "Offline / Unavailable"

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(1.0)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        try:
            local_ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            pass

    try:
        req = urllib.request.Request(
            "https://api.ipify.org?format=json",
            headers={"User-Agent": "Priya-Sentinel/1.0"},
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("ip"):
                public_ip = data["ip"]
    except Exception:
        pass

    return {"local_ip": local_ip, "public_ip": public_ip}


def scan_arp_devices() -> List[Dict[str, str]]:
    """Scans local ARP table for active LAN devices, filtering out multicast/broadcast."""
    devices = []
    try:
        res = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=5)
        for line in res.stdout.splitlines():
            match = re.search(r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F-]{17})\s+(dynamic|static)", line)
            if not match:
                continue
            ip, mac, kind = match.groups()
            first_octet = int(ip.split(".")[0])
            if first_octet >= 224 or ip.endswith(".255"):
                continue
            devices.append({"ip": ip, "mac": mac, "type": kind})
    except Exception:
        pass
    return devices


def check_common_ports(ports: List[int] = None) -> List[int]:
    """Checks common local service ports on 127.0.0.1."""
    target_ports = ports or [8000, 5432, 3000, 8080]
    open_ports = []
    for port in target_ports:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.15)
                if s.connect_ex(("127.0.0.1", port)) == 0:
                    open_ports.append(port)
        except Exception:
            pass
    return open_ports


def run_network_sentinel(query: str = "") -> str:
    """Executes Wi-Fi, IP, ARP device, and port diagnostics and returns a spoken summary."""
    q = (query or "").lower()
    wifi = get_wifi_status()
    ips = get_ip_info()

    parts = []
    if wifi.get("ssid"):
        parts.append(f"Connected to Wi-Fi '{wifi['ssid']}' at {wifi.get('signal') or 'unknown'} signal.")
    elif wifi.get("state"):
        parts.append(f"Wi-Fi interface state is {wifi['state']}.")

    parts.append(f"Local IP is {ips['local_ip']}, and public IP is {ips['public_ip']}.")

    if "device" in q or "arp" in q or "scan" in q or "network" in q or "who" in q:
        devices = scan_arp_devices()
        parts.append(f"Detected {len(devices)} active devices on your local network.")

    if "port" in q or "scan" in q or "network" in q:
        open_ports = check_common_ports()
        if open_ports:
            parts.append(f"Listening local ports: {', '.join(map(str, open_ports))}.")
        else:
            parts.append("No monitored local service ports are currently open.")

    return " ".join(parts)
