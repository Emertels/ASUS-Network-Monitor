"""
ASUS Router Discovery & Network Scanner
Completely silent / hidden subprocesses (no console or PowerShell pop-ups).
"""

import socket
import subprocess
import re
import concurrent.futures
import urllib.request
import urllib.error

# Windows flag to suppress any console window from popping up
CREATE_NO_WINDOW = 0x08000000

def get_default_gateway() -> str:
    """Finds the default gateway IP instantly on Windows (< 1ms)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.1)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        parts = local_ip.split(".")
        return f"{parts[0]}.{parts[1]}.{parts[2]}.1"
    except Exception:
        return "192.168.1.1"

def probe_asus_device(ip: str, port: int = 80, timeout: float = 0.8) -> dict | None:
    """Probes an IP to see if it is an ASUS router / AiMesh node."""
    url = f"http://{ip}:{port}/"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content = resp.read().decode("utf-8", errors="ignore")
            server = resp.headers.get("Server", "").lower()

            is_asus = False
            role_key = "role_other"

            content_lower = content.lower()
            server_lower = server.lower()
            if "main_login.asp" in content_lower or "asus login" in content_lower or "asus router" in content_lower:
                is_asus = True
                role_key = "role_main"
            elif "aimesh router detect" in content_lower or ("message.htm" in content_lower and "asus" in content_lower):
                is_asus = True
                role_key = "role_node"
            elif "asus" in server_lower or ("asus" in content_lower and ("wireless" in content_lower or "router" in content_lower)):
                is_asus = True
                role_key = "role_asus"

            if is_asus:
                return {
                    "ip": ip,
                    "port": port,
                    "role_key": role_key,
                    "url": f"http://{ip}:{port}"
                }
    except Exception:
        pass
    return None

def scan_subnet(base_ip: str = None) -> list[dict]:
    """Scans the /24 subnet for ASUS routers."""
    if not base_ip:
        base_ip = get_default_gateway()

    parts = base_ip.split(".")
    subnet_prefix = f"{parts[0]}.{parts[1]}.{parts[2]}"

    candidates = [f"{subnet_prefix}.{i}" for i in range(1, 255)]
    found = []

    gw = get_default_gateway()
    gw_info = probe_asus_device(gw)
    if gw_info:
        gw_info["role_key"] = "role_main"
        found.append(gw_info)

    def worker(ip):
        if ip == gw:
            return None
        return probe_asus_device(ip)

    with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
        results = executor.map(worker, candidates)
        for res in results:
            if res and res["ip"] not in [x["ip"] for x in found]:
                found.append(res)

    return found
