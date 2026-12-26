"""
ASUS Router Client - Advanced Telemetry & Diagnostic Engine
Version: 1.0.0
Dual-mode: Web API (HTTP/HTTPS) with ASUS Router App headers and SSH fallback.
Extracts temperatures, CPU usage per core, memory, uptime, WAN IP, ethernet ports,
USB devices, and detailed per-router connected clients across 2.4 GHz, 5 GHz, 6 GHz, and LAN.
"""

import base64
import re
import json
import time
import requests
import urllib.parse

# Official ASUS Router App User-Agent allows full telemetry and bypasses AiMesh slave lock
APP_USER_AGENT = "asusrouter-Android-1.0.0"

class AsusRouterClient:
    def __init__(self, ip: str, port: int = 80, use_https: bool = False, username: str = "", password: str = "", name: str = "", role_key: str = "role_asus", **kwargs):
        # Gracefully handle positional calls: AsusRouterClient(ip, username, password)
        if isinstance(port, str) and not str(port).isdigit():
            username = port
            password = str(use_https) if use_https is not False else ""
            port = kwargs.get("port", 80)
            use_https = kwargs.get("use_https", False)

        self.ip = ip
        self.port = int(port) if str(port).isdigit() else 80
        self.use_https = bool(use_https)
        self.username = username
        self.password = password
        self.name = name or f"ASUS ({ip})"
        self.role_key = role_key
        self.protocol = "https" if self.use_https else "http"
        if (self.protocol == "http" and self.port == 80) or (self.protocol == "https" and self.port == 443):
            self.base_url = f"{self.protocol}://{self.ip}"
        else:
            self.base_url = f"{self.protocol}://{self.ip}:{self.port}"
        
        self.session = requests.Session()
        self.is_authenticated = False
        self.token = ""
        self.lock_seconds = 0
        self.lock_until = 0.0
        self.auth_error = False
        self._auth_retry_after = 0.0
        
        # Telemetry Cache
        self.boot_time = 0
        self.mac_address = ""
        self.prev_cpu_stats = {}
        self._last_good_data = {}
        self._last_usb_devices = []
        self._consecutive_failures = 0

    def reset_state(self):
        self.auth_error = False
        self._auth_retry_after = 0.0
        self.lock_seconds = 0
        self.lock_until = 0.0
        self.is_authenticated = False
        self.token = ""
        self.session.cookies.clear()
        self.prev_cpu_stats.clear()
        self._last_good_data.clear()
        self._consecutive_failures = 0

    def _ssh_wifi_temps(self) -> dict:
        """Stock Asuswrt has no HTTP endpoint for Wi-Fi radio temperatures (only Merlin does).
        When SSH is enabled on the router (Administration > System > Enable SSH) read them with
        `wl phy_tempsense`. Cached for 20 s and backs off for 5 min when SSH is off/refused."""
        now = time.time()
        cache = getattr(self, "_ssh_temp_cache", None)
        if cache and now - cache[0] < 20:
            return cache[1]
        if now < getattr(self, "_ssh_retry_after", 0.0):
            return cache[1] if cache else {}
        temps = {}
        try:
            import paramiko
            cli = paramiko.SSHClient()
            cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            cli.connect(self.ip, port=22, username=self.username, password=self.password,
                        timeout=4, banner_timeout=4, auth_timeout=4,
                        look_for_keys=False, allow_agent=False)
            try:
                cmd = 'for i in 0 1; do n=$(nvram get wl${i}_ifname); [ -n "$n" ] && echo "wl$i $(wl -i $n phy_tempsense 2>/dev/null)"; done'
                _, out, _ = cli.exec_command(cmd, timeout=6)
                text = out.read().decode("utf-8", "ignore")
            finally:
                cli.close()
            for m in re.finditer(r"wl(\d)\s+(\d+)", text):
                temps[int(m.group(1))] = round(int(m.group(2)) / 2.0 + 20.0, 1)
            self._ssh_retry_after = 0.0 if temps else now + 300
        except Exception:
            self._ssh_retry_after = now + 300
        self._ssh_temp_cache = (now, temps)
        return temps

    def check_lock_status(self, force: bool = False) -> int:
        now = time.time()
        if now < self.lock_until:
            self.lock_seconds = max(0, int(self.lock_until - now))
            return self.lock_seconds

        # Only probe Main_Login.asp if we were previously locked or forced
        if not force and self.lock_seconds <= 0 and not self.is_authenticated:
            return 0

        try:
            r = self.session.get(f"{self.base_url}/Main_Login.asp", headers={"User-Agent": APP_USER_AGENT}, timeout=1.5, verify=False)
            m = re.search(r'login_info\s*=\s*tryParseJSON\((.*?)\);', r.text)
            if m:
                info_text = m.group(1).strip("'\"")
                status_match = re.search(r'"error_status":\s*([0-9]+)', info_text)
                err_status = int(status_match.group(1)) if status_match else 0
                # In Asuswrt: error_status 7, 10, or 11 means the account is temporarily locked / cooldown!
                if err_status in (7, 10, 11):
                    lt_match = re.search(r'"lock_time":\s*(-?[0-9]+)', info_text)
                    lt = int(lt_match.group(1)) if lt_match else 60
                    self.lock_seconds = max(0, lt)
                    if self.lock_seconds > 0:
                        self.lock_until = time.time() + self.lock_seconds + 2
                        return self.lock_seconds
                    # If lock_time <= 0 with error_status 10, wait 3s cooldown without infinite loop
                    if err_status == 10:
                        self.lock_seconds = 3
                        self.lock_until = time.time() + 3
                        return 3
        except Exception:
            pass
        self.lock_seconds = 0
        return 0

    def login_web(self) -> bool:
        if not self.username or not self.password:
            return False
        if self.auth_error:
            if time.time() < getattr(self, "_auth_retry_after", 0.0):
                return False
            self.auth_error = False

        locked = self.check_lock_status()
        if locked > 0:
            return False

        login_url = f"{self.base_url}/login.cgi"
        credentials = f"{self.username}:{self.password}"
        encoded_auth = base64.b64encode(credentials.encode("utf-8")).decode("ascii")

        payload = {
            "group_id": "",
            "action_mode": "",
            "action_script": "",
            "action_wait": "5",
            "current_page": "Main_Login.asp",
            "next_page": "index.asp",
            "login_authorization": encoded_auth,
            "login_captcha": ""
        }

        headers = {
            "User-Agent": APP_USER_AGENT,
            "Referer": f"{self.base_url}/Main_Login.asp",
            "Origin": self.base_url,
            "Content-Type": "application/x-www-form-urlencoded"
        }

        try:
            resp = self.session.post(
                login_url,
                data=payload,
                headers=headers,
                timeout=4,
                verify=False,
                allow_redirects=False
            )
            
            # Check for error_status in response (handles string or int: "3", 3, "10", 10, etc.)
            err_match = re.search(r'"error_status"\s*:\s*"?([0-9]+)"?', resp.text)
            if err_match:
                err_code = int(err_match.group(1))
                if err_code == 3:
                    self.auth_error = True
                    self._auth_retry_after = time.time() + 65
                    return False
                if err_code in (7, 10, 11):
                    self.check_lock_status(force=True)
                    if self.lock_seconds <= 0:
                        self.lock_seconds = 60
                        self.lock_until = time.time() + 62
                    return False

            token = resp.cookies.get("asus_token") or self.session.cookies.get("asus_token")
            if not token and "asus_token" in resp.text:
                t_match = re.search(r'"asus_token"\s*:\s*"([a-zA-Z0-9]+)"', resp.text)
                if t_match:
                    token = t_match.group(1)

            if token:
                self.token = token
                self.is_authenticated = True
                self.auth_error = False
                return True

            if "asus_token" in self.session.cookies:
                self.token = self.session.cookies.get("asus_token")
                self.is_authenticated = True
                self.auth_error = False
                return True

        except Exception:
            try:
                self.session.cookies.clear()
                self.session = requests.Session()
            except Exception:
                pass

        self.is_authenticated = False
        return False

    def _get_auth_headers(self) -> dict:
        return {
            "User-Agent": APP_USER_AGENT,
            "Referer": f"{self.base_url}/index.asp",
            "Cookie": f"asus_token={self.token}" if self.token else ""
        }

    def fetch_all_data(self) -> dict:
        """Fetches complete hardware temperatures, CPU cores, WAN IP, Ethernet, USB, clients, and AiMesh topology."""
        data = {
            "online": False,
            "ip": self.ip,
            "mac": self.mac_address,
            "name": self.name,
            "role_key": self.role_key,
            "lock_seconds": self.lock_seconds,
            "auth_error": self.auth_error,
            "model": "RT-AC68U",
            "firmware_version": "N/A",
            "firmware_type": "fw_detecting",
            "uptime_seconds": 0,
            "uptime_str": "--",
            "cpu_temp": None,
            "cpu_temp_str": "--",
            "wifi_2g_temp": None,
            "wifi_2g_temp_str": "--",
            "wifi_5g_temp": None,
            "wifi_5g_temp_str": "--",
            "cpu_cores": {},
            "cpu_load": "--",
            "memory_total": "--",
            "memory_free": "--",
            "memory_used": "--",
            "memory_percent": 0,
            "wan_ip": "",
            "wan_status": "",
            "ethernet_ports": [],
            "usb_devices": [],
            "client_count": 0,
            "clients_list": [],
            "bands_summary": {},
            "all_router_clients": {},
            "aimesh_nodes": [],
            "mesh_signal": ""
        }

        # Check local lockout countdown
        locked = self.check_lock_status()
        if locked > 0:
            data["lock_seconds"] = locked
            return data

        if not self.is_authenticated or not self.token:
            if not self.login_web():
                data["lock_seconds"] = self.lock_seconds
                data["auth_error"] = self.auth_error
                return data

        headers = self._get_auth_headers()

        # 1. Fetch Temperatures via /ajax_coretmp.asp (with retry and timeout robustness for wireless mesh nodes)
        for attempt in range(3):
            try:
                headers = self._get_auth_headers()
                timeout_val = 4.0 if attempt == 0 else 6.5
                r_temp = self.session.get(f"{self.base_url}/ajax_coretmp.asp", headers=headers, timeout=timeout_val, verify=False, allow_redirects=False)
                if r_temp.status_code in (302, 401, 403) or "Main_Login.asp" in r_temp.text or '"error_status":"1"' in r_temp.text or "login.cgi" in r_temp.text:
                    if self.login_web():
                        headers = self._get_auth_headers()
                        r_temp = self.session.get(f"{self.base_url}/ajax_coretmp.asp", headers=headers, timeout=timeout_val, verify=False, allow_redirects=False)

                if r_temp.status_code == 200 and ("curr_cpuTemp" in r_temp.text or "curr_coreTmp" in r_temp.text):
                    data["online"] = True
                    text = r_temp.text

                    cpu_m = re.search(r'curr_cpuTemp\s*=\s*["\']?([0-9.]+)', text)
                    if not cpu_m:
                        cpu_m = re.search(r'curr_coreTmp_(?:pkg|cpu)\s*=\s*["\']?([0-9.]+)', text)
                    if cpu_m:
                        val = float(cpu_m.group(1))
                        data["cpu_temp"] = round(val, 1)
                        data["cpu_temp_str"] = f"{round(val)} °C"

                    w0_m = re.search(r'curr_coreTmp_(?:wl0_raw|wl0|2(?:_raw)?)\s*=\s*["\']?([0-9.]+)', text)
                    if w0_m:
                        val = float(w0_m.group(1))
                        data["wifi_2g_temp"] = round(val, 1)
                        data["wifi_2g_temp_str"] = f"{round(val)} °C"

                    w1_m = re.search(r'curr_coreTmp_(?:wl1_raw|wl1|5(?:_raw)?)\s*=\s*["\']?([0-9.]+)', text)
                    if w1_m:
                        val = float(w1_m.group(1))
                        data["wifi_5g_temp"] = round(val, 1)
                        data["wifi_5g_temp_str"] = f"{round(val)} °C"

                    w2_m = re.search(r'curr_coreTmp_(?:wl2_raw|wl2|52(?:_raw)?|6(?:_raw)?|6g)\s*=\s*["\']?([0-9.]+)', text)
                    if w2_m:
                        val = float(w2_m.group(1))
                        data["wifi_6g_temp"] = round(val, 1)
                        data["wifi_6g_temp_str"] = f"{round(val)} °C"

                    w3_m = re.search(r'curr_coreTmp_(?:wl3_raw|wl3|60(?:_raw)?|7(?:_raw)?|7g)\s*=\s*["\']?([0-9.]+)', text)
                    if w3_m:
                        val = float(w3_m.group(1))
                        data["wifi_7g_temp"] = round(val, 1)
                        data["wifi_7g_temp_str"] = f"{round(val)} °C"
                    break
            except Exception:
                if attempt < 2:
                    time.sleep(0.15 * (attempt + 1))

        # 1b. Stock firmware: no Wi-Fi temps over HTTP -> optional SSH fallback (`wl phy_tempsense`)
        if data.get("online") and data.get("cpu_temp") is not None \
                and data.get("wifi_2g_temp") is None and data.get("wifi_5g_temp") is None:
            try:
                ssh_t = self._ssh_wifi_temps()
                for idx, key in ((0, "wifi_2g_temp"), (1, "wifi_5g_temp")):
                    if idx in ssh_t:
                        data[key] = ssh_t[idx]
                        data[key + "_str"] = f"{round(ssh_t[idx])} °C"
            except Exception:
                pass

        # 2. Fetch Real-time CPU Cores & Memory via /cpu_ram_status.asp (official Asuswrt endpoint)
        try:
            headers = self._get_auth_headers()
            r_cpuram = self.session.get(f"{self.base_url}/cpu_ram_status.asp", headers=headers, timeout=5.0, verify=False, allow_redirects=False)
            if r_cpuram.status_code in (302, 401, 403) or "Main_Login.asp" in r_cpuram.text:
                if self.login_web():
                    headers = self._get_auth_headers()
                    r_cpuram = self.session.get(f"{self.base_url}/cpu_ram_status.asp", headers=headers, timeout=5.0, verify=False, allow_redirects=False)

            if r_cpuram.status_code == 200 and ("cpuInfo" in r_cpuram.text or "memInfo" in r_cpuram.text):
                data["online"] = True
                text = r_cpuram.text

                # Parse CPU cores with regex (handles Asuswrt custom format)
                totals = {m.group(1): int(m.group(2)) for m in re.finditer(r'cpu(\d+)_total[\'":\s]+(\d+)', text)}
                usages = {m.group(1): int(m.group(2)) for m in re.finditer(r'cpu(\d+)_usage[\'":\s]+(\d+)', text)}

                cores = {}
                for k in sorted(totals.keys(), key=int):
                    tot = totals[k]
                    use = usages.get(k, 0)
                    if k in self.prev_cpu_stats:
                        prev_tot, prev_use = self.prev_cpu_stats[k]
                        diff_tot = tot - prev_tot
                        diff_use = use - prev_use
                        pct = int(100 * diff_use / diff_tot) if diff_tot > 0 else 0
                    else:
                        pct = int(100 * use / tot) if tot > 0 else 0
                    self.prev_cpu_stats[k] = (tot, use)
                    cores[f"Core {k}"] = min(100, max(0, pct))
                if cores:
                    data["cpu_cores"] = cores

                # Parse RAM from cpu_ram_status.asp
                mem_tot_m = re.search(r'mem_total[\'":\s]+(\d+)', text)
                mem_free_m = re.search(r'mem_free[\'":\s]+(\d+)', text)
                mem_used_m = re.search(r'mem_used[\'":\s]+(\d+)', text)
                if mem_tot_m and mem_free_m and mem_used_m:
                    m_tot_kb = int(mem_tot_m.group(1))
                    m_free_kb = int(mem_free_m.group(1))
                    m_used_kb = int(mem_used_m.group(1))
                    tot_mb = round(m_tot_kb / 1024)
                    free_mb = round(m_free_kb / 1024)
                    used_mb = round(m_used_kb / 1024)
                    pct = round((used_mb / tot_mb) * 100) if tot_mb > 0 else 0
                    data["memory_total"] = f"{tot_mb} MB"
                    data["memory_free"] = f"{free_mb} MB"
                    data["memory_used"] = f"{used_mb} MB"
                    data["memory_percent"] = pct
        except Exception:
            pass

        # Fallback for CPU cores via /appGet.cgi?hook=cpu_usage() if not populated
        if not data.get("cpu_cores"):
            try:
                r_cpu = self.session.get(f"{self.base_url}/appGet.cgi?hook=cpu_usage()", headers=headers, timeout=2.5, verify=False)
                if r_cpu.status_code == 200 and "cpu" in r_cpu.text:
                    text = r_cpu.text
                    totals = {m.group(1): int(m.group(2)) for m in re.finditer(r'cpu(\d+)_total[\'":\s]+(\d+)', text)}
                    usages = {m.group(1): int(m.group(2)) for m in re.finditer(r'cpu(\d+)_usage[\'":\s]+(\d+)', text)}
                    cores = {}
                    for k in sorted(totals.keys(), key=int):
                        tot = totals[k]
                        use = usages.get(k, 0)
                        if k in self.prev_cpu_stats:
                            prev_tot, prev_use = self.prev_cpu_stats[k]
                            diff_tot = tot - prev_tot
                            diff_use = use - prev_use
                            pct = int(100 * diff_use / diff_tot) if diff_tot > 0 else 0
                        else:
                            pct = int(100 * use / tot) if tot > 0 else 0
                        self.prev_cpu_stats[k] = (tot, use)
                        cores[f"Core {k}"] = min(100, max(0, pct))
                    if cores:
                        data["cpu_cores"] = cores
            except Exception:
                pass

        # 3. Fetch System Info (Load Average & Memory) via /ajax_sysinfo.asp
        try:
            r_sys = self.session.get(f"{self.base_url}/ajax_sysinfo.asp", headers=headers, timeout=3, verify=False)
            if r_sys.status_code == 200:
                data["online"] = True
                text = r_sys.text
                
                cpu_m = re.search(r'cpu_stats_arr\s*=\s*\[([^\]]+)\]', text)
                if cpu_m:
                    loads = [x.strip(' "\'') for x in cpu_m.group(1).split(',')]
                    if len(loads) >= 3:
                        data["cpu_load"] = f"{loads[0]}, {loads[1]}, {loads[2]}"

                mem_m = re.search(r'mem_stats_arr\s*=\s*\[([^\]]+)\]', text)
                if mem_m:
                    stats = [x.strip(' "\'') for x in mem_m.group(1).split(',')]
                    if len(stats) >= 2:
                        tot = float(stats[0])
                        free = float(stats[1])
                        used = tot - free
                        data["memory_total"] = f"{tot} MB"
                        data["memory_free"] = f"{free} MB"
                        data["memory_used"] = f"{round(used, 1)} MB"
                        data["memory_percent"] = int((used / tot) * 100) if tot > 0 else 0
        except Exception:
            pass

        # 4. Fetch Router Identity, Firmware & Uptime via /state.js
        try:
            r_state = self.session.get(f"{self.base_url}/state.js", headers=headers, timeout=3, verify=False)
            if r_state.status_code == 200 and "var productid" in r_state.text:
                data["online"] = True
                st = r_state.text

                mod_m = re.search(r'var\s+productid\s*=\s*[\'"]([^\'"]+)', st)
                if mod_m:
                    data["model"] = mod_m.group(1)

                fw_m = re.search(r'var\s+buildno\s*=\s*[\'"]([^\'"]+)', st)
                ext_m = re.search(r'var\s+extendno\s*=\s*[\'"]([^\'"]+)', st)
                fw_full = ""
                if fw_m and ext_m:
                    fw_full = f"{fw_m.group(1)}_{ext_m.group(1)}"
                elif fw_m:
                    fw_full = fw_m.group(1)
                
                if fw_full:
                    data["firmware_version"] = fw_full
                    if re.search(r'38[0-9]\.[0-9]+', fw_full) or "merlin" in fw_full.lower() or "386.14" in fw_full or "388." in fw_full:
                        data["firmware_type"] = "Asuswrt-Merlin"
                    else:
                        data["firmware_type"] = "ASUS Oficial (Stock)"

                # Parse exact uptime seconds
                up_m = re.search(r'var\s+uptimeStr(?:_update)?\s*=\s*[\'"]([^\'"]+)', st)
                if up_m:
                    up_raw = up_m.group(1)
                    sec_m = re.search(r'([0-9]+)\s*secs', up_raw)
                    if sec_m:
                        total_secs = int(sec_m.group(1))
                        data["uptime_seconds"] = total_secs
                        days = total_secs // 86400
                        hours = (total_secs % 86400) // 3600
                        mins = (total_secs % 3600) // 60
                        secs = total_secs % 60
                        if days > 0:
                            data["uptime_str"] = f"{days}d {hours}h {mins}m {secs}s"
                        else:
                            data["uptime_str"] = f"{hours}h {mins}m {secs}s"
                    else:
                        data["uptime_str"] = up_raw

                # WAN IP & Internet Link from state.js
                wan_m = re.search(r'wan0_ipaddr\s*=\s*[\'"]?([0-9.]+)', st)
                if wan_m:
                    w_ip = wan_m.group(1).strip()
                    if w_ip and w_ip != "0.0.0.0":
                        data["wan_ip"] = w_ip

                link_m = re.search(r'var\s+link_internet\s*=\s*[\'"]?([0-9]+)', st)
                wan_st_m = re.search(r'var\s+wan0_state_t\s*=\s*[\'"]?([0-9]+)', st)
                has_internet = False
                if link_m and int(link_m.group(1)) > 0:
                    has_internet = True
                elif wan_st_m and int(wan_st_m.group(1)) == 2:
                    has_internet = True
                elif data.get("wan_ip") and data["wan_ip"] not in ("0.0.0.0", "", "--"):
                    has_internet = True

                data["has_internet"] = has_internet
                data["wan_status"] = "Conectado" if has_internet else "Desconectado"
        except Exception:
            pass

        # 5. Fetch WAN IP & Status directly via nvram hook
        try:
            r_wan = self.session.get(f"{self.base_url}/appGet.cgi?hook=nvram_get(wan0_ipaddr)", headers=headers, timeout=2.5, verify=False)
            if r_wan.status_code == 200:
                wan_obj = json.loads(r_wan.text)
                w_ip = wan_obj.get("wan0_ipaddr", "").strip()
                if w_ip and w_ip != "0.0.0.0":
                    data["wan_ip"] = w_ip
                    data["has_internet"] = True
                    data["wan_status"] = "Conectado"
        except Exception:
            pass

        # 6. Fetch Ethernet & WAN Ports Speed via /ajax_ethernet_ports.asp
        try:
            r_eth = self.session.get(f"{self.base_url}/ajax_ethernet_ports.asp", headers=headers, timeout=2.5, verify=False)
            if r_eth.status_code == 200:
                m_eth = re.search(r'get_wan_lan_status\s*=\s*(\{.*?\});', r_eth.text)
                if m_eth:
                    parsed = json.loads(m_eth.group(1))
                    speeds = parsed.get("portSpeed", {})
                    ports_list = []
                    # WAN
                    w_code = speeds.get("WAN 0", speeds.get("WAN", "X"))
                    w_active = w_code in ["G", "M", "2.5G", "10G", "10M"]
                    w_desc = "1 Gbps" if w_code == "G" else ("100 Mbps" if w_code == "M" else ("2.5 Gbps" if w_code == "2.5G" else ("10 Gbps" if w_code == "10G" else "unplugged")))
                    ports_list.append({"port": "WAN", "status": w_desc, "active": w_active})
                    if not w_active:
                        data["has_internet"] = False
                        data["wan_status"] = "Desconectado"

                    # LAN 1-4
                    for i in range(1, 5):
                        k = f"LAN {i}"
                        l_code = speeds.get(k, "X")
                        l_desc = "1 Gbps" if l_code == "G" else ("100 Mbps" if l_code == "M" else "unplugged")
                        ports_list.append({"port": f"LAN {i}", "status": l_desc, "active": l_code in ["G", "M"]})
                    data["ethernet_ports"] = ports_list
        except Exception:
            pass

        # 7. Fetch Connected USB Devices via /require/modules/diskList.js or /diskList.js
        try:
            r_disk = None
            for p_path in ("/require/modules/diskList.js", "/diskList.js"):
                try:
                    headers = self._get_auth_headers()
                    resp = self.session.get(f"{self.base_url}{p_path}", headers=headers, timeout=5.0, verify=False, allow_redirects=False)
                    if resp.status_code in (302, 401, 403) or "Main_Login.asp" in resp.text:
                        if self.login_web():
                            headers = self._get_auth_headers()
                            resp = self.session.get(f"{self.base_url}{p_path}", headers=headers, timeout=5.0, verify=False, allow_redirects=False)
                    if resp.status_code == 200 and ("foreign_disks" in resp.text or "claimed_disks" in resp.text or "allUsbStatusArray" in resp.text or "pool_names" in resp.text):
                        r_disk = resp
                        break
                except Exception:
                    continue

            if r_disk and r_disk.status_code == 200:
                js_text = r_disk.text

                def _parse_js_arr(func_name: str) -> list:
                    m = re.search(r'function\s+' + func_name + r'\s*\(\)\s*\{\s*return\s*\[(.*?)\];', js_text)
                    if not m:
                        return []
                    raw = m.group(1).strip()
                    if not raw:
                        return []
                    tokens = re.findall(r'["\'](.*?)["\']', raw)
                    if not tokens and raw:
                        tokens = [x.strip() for x in raw.split(',') if x.strip()]
                    return [re.sub(r'\s+', ' ', urllib.parse.unquote(t)).strip() for t in tokens]

                # 1. Disk & volume information
                f_disks = _parse_js_arr('foreign_disks')
                f_models = _parse_js_arr('foreign_disk_model_info')
                f_interfaces = _parse_js_arr('foreign_disk_interface_names')
                f_pool_nums = _parse_js_arr('foreign_disk_pool_number')
                p_names = _parse_js_arr('pool_names')

                if not f_disks and not f_models:
                    f_disks = _parse_js_arr('claimed_disks') or _parse_js_arr('available_disks')
                    f_models = _parse_js_arr('claimed_disk_model_info') or _parse_js_arr('available_disk_model_info')
                    f_interfaces = _parse_js_arr('claimed_disk_interface_names') or _parse_js_arr('available_disk_interface_names')
                    f_pool_nums = _parse_js_arr('claimed_disk_pool_number') or _parse_js_arr('available_disk_pool_number')

                # 2. Port speeds from allUsbStatusArray (e.g. [["1", "storage", "5000"], ["2", "storage", "480"]])
                speed_matches = re.findall(r'\[\s*["\'](\d+)["\']\s*,\s*["\'][^"\']+["\']\s*,\s*["\'](\d+)["\']\s*\]', js_text)
                port_speeds = {port: speed for port, speed in speed_matches}

                usb_devs = []
                all_part_idx = 0
                num_disks = max(len(f_disks), len(f_models), len(f_interfaces))

                for i in range(num_disks):
                    port_id = f_interfaces[i] if i < len(f_interfaces) else str(i + 1)
                    port_num = port_id[0] if port_id else str(i + 1)

                    speed = port_speeds.get(port_num, "")
                    if speed:
                        try:
                            spd_val = int(speed)
                            port_label = "USB 3.0" if spd_val >= 5000 else "USB 2.0"
                        except ValueError:
                            port_label = "USB 3.0" if port_num == "1" else "USB 2.0"
                    else:
                        port_label = "USB 3.0" if port_num == "1" else "USB 2.0"

                    model = f_models[i] if i < len(f_models) and f_models[i] else (f_disks[i] if i < len(f_disks) else "")

                    # Determine partition names for this disk
                    p_num = 1
                    if i < len(f_pool_nums):
                        try:
                            p_num = int(f_pool_nums[i])
                            if p_num <= 0:
                                p_num = 1
                        except ValueError:
                            p_num = 1

                    disk_partitions = []
                    p_count = 0
                    while p_count < p_num and all_part_idx < len(p_names):
                        p_name = p_names[all_part_idx]
                        if p_name and p_name not in disk_partitions:
                            disk_partitions.append(p_name)
                        p_count += 1
                        all_part_idx += 1

                    part_label = " / ".join(disk_partitions) if disk_partitions else ""

                    # Unified format: "Nome_do_HD (Modelo)"
                    if part_label and model:
                        if part_label.lower() == model.lower():
                            display_name = model
                        else:
                            display_name = f"{part_label} ({model})"
                    elif part_label:
                        display_name = part_label
                    elif model:
                        display_name = model
                    else:
                        display_name = "Dispositivo USB"

                    usb_devs.append({"type": port_label, "name": display_name, "port": port_num, "partition": part_label, "model": model})

                # Check non-storage USB devices (e.g. USB printers, modems)
                pr_mfg = _parse_js_arr('printer_manufacturers')
                pr_models = _parse_js_arr('printer_models')
                for idx, pm in enumerate(pr_models):
                    mfg = pr_mfg[idx] if idx < len(pr_mfg) else ""
                    name = f"{mfg} {pm}".strip() if mfg else pm
                    if name:
                        usb_devs.append({"type": "USB Impressora", "name": name, "port": ""})

                md_mfg = _parse_js_arr('modem_manufacturers')
                md_models = _parse_js_arr('modem_models')
                for idx, mm in enumerate(md_models):
                    mfg = md_mfg[idx] if idx < len(md_mfg) else ""
                    name = f"{mfg} {mm}".strip() if mfg else mm
                    if name:
                        usb_devs.append({"type": "USB Modem", "name": name, "port": ""})

                # Sort USB devices so USB 2.0 appears first, then USB 3.0
                usb_devs.sort(key=lambda u: (0 if "2.0" in u.get("type", "") else 1, u.get("port", "")))
                if usb_devs:
                    self._last_usb_devices = usb_devs
                    data["usb_devices"] = usb_devs
                elif self._last_usb_devices and data.get("online", False):
                    data["usb_devices"] = self._last_usb_devices
            elif self._last_usb_devices and data.get("online", False):
                data["usb_devices"] = self._last_usb_devices
        except Exception:
            if getattr(self, "_last_usb_devices", None) and data.get("online", False):
                data["usb_devices"] = self._last_usb_devices
        except Exception:
            pass

        # 8. Fetch AiMesh Topology via /appGet.cgi?hook=get_cfg_clientlist()
        router_map = {}
        try:
            r_topo = self.session.get(f"{self.base_url}/appGet.cgi?hook=get_cfg_clientlist()", headers=headers, timeout=3, verify=False)
            if r_topo.status_code == 200 and "get_cfg_clientlist" in r_topo.text:
                topo = json.loads(r_topo.text)
                nodes = topo.get("get_cfg_clientlist", [])
                data["aimesh_nodes"] = nodes
                for n in nodes:
                    mac = n.get("mac", "").upper()
                    ip = n.get("ip", "")
                    fwver = n.get("fwver", "").replace("3.0.0.4.", "")
                    alias = n.get("alias", "")
                    router_map[mac] = {
                        "alias": alias,
                        "ip": ip,
                        "mac": mac,
                        "fwver": fwver,
                        "ssid_2g": n.get("ap2g_ssid", ""),
                        "ssid_5g": n.get("ap5g_ssid", ""),
                        "clients": [],
                        "bands": {}
                    }
                    if str(n.get("level", "")) == "0":
                        self.mac_address = mac
                        data["mac"] = mac
                        data["ssid_2g"] = n.get("ap2g_ssid", "")
                        data["ssid_5g"] = n.get("ap5g_ssid", "")
                        if fwver:
                            data["firmware_version"] = fwver
                            if "386.14" in fwver or "388." in fwver or "merlin" in fwver.lower():
                                data["firmware_type"] = "Asuswrt-Merlin"
        except Exception:
            pass

        # 9. Fetch and Categorize Connected Clients via /update_clients.asp
        try:
            r_cl = self.session.get(f"{self.base_url}/update_clients.asp", headers=headers, timeout=3, verify=False)
            if r_cl.status_code == 200 and "fromNetworkmapd" in r_cl.text:
                start_idx = r_cl.text.find("fromNetworkmapd : [")
                brace_start = r_cl.text.find("{", start_idx)
                brace_end = r_cl.text.find("}]", brace_start)
                raw_clients = json.loads(r_cl.text[brace_start:brace_end+1])

                router_macs = set(router_map.keys()) if router_map else {self.mac_address.upper()}

                for mac, info in raw_clients.items():
                    if not isinstance(info, dict) or mac.upper() in router_macs:
                        continue
                    if str(info.get("isOnline")) == "1":
                        name = info.get("nickName") or info.get("name") or mac
                        ip = info.get("ip", "")
                        rssi = info.get("rssi", "")
                        is_wl = str(info.get("isWL", "0"))
                        pap = str(info.get("amesh_papMac", "")).upper()

                        # Determine Wi-Fi Band or LAN Cable
                        if is_wl == "1":
                            band = "2.4 GHz"
                        elif is_wl in ["2", "3"]:
                            band = "5 GHz"
                        elif is_wl == "4":
                            band = "6 GHz"
                        elif is_wl == "0":
                            band = "Cabo (LAN)"
                        else:
                            band = f"Wi-Fi ({is_wl})"

                        c_entry = {
                            "name": name,
                            "ip": ip,
                            "mac": mac,
                            "band": band,
                            "rssi": f"{rssi} dBm" if rssi else ""
                        }

                        # Assign to target router
                        target_mac = pap if pap in router_map else (self.mac_address.upper() if self.mac_address else list(router_map.keys())[0] if router_map else None)
                        if target_mac and target_mac in router_map:
                            router_map[target_mac]["clients"].append(c_entry)
                            router_map[target_mac]["bands"][band] = router_map[target_mac]["bands"].get(band, 0) + 1

                data["all_router_clients"] = router_map
                # Set own clients if found
                my_mac = self.mac_address.upper()
                if my_mac in router_map:
                    data["clients_list"] = router_map[my_mac]["clients"]
                    data["bands_summary"] = router_map[my_mac]["bands"]
                    data["client_count"] = len(data["clients_list"])
        except Exception:
            pass

        # 10. Fetch LED Status via nvram hook (led_disable and AllLED for Stealth Mode)
        try:
            r_led = self.session.get(f"{self.base_url}/appGet.cgi?hook=nvram_get(led_disable)", headers=headers, timeout=2.5, verify=False)
            if r_led.status_code == 200:
                led_obj = json.loads(r_led.text)
                val = led_obj.get("led_disable", "").strip()
                if val in ["0", "1"]:
                    data["led_supported"] = True
                    # led_disable == "0": LEDs are ON (Ligados)
                    # led_disable == "1": LEDs are OFF (Desligados / Modo Furtivo)
                    data["led_enabled"] = (val == "0")
                else:
                    # Fallback check for AllLED / led_val
                    r_all = self.session.get(f"{self.base_url}/appGet.cgi?hook=nvram_get(AllLED)", headers=headers, timeout=2.5, verify=False)
                    if r_all.status_code == 200:
                        all_obj = json.loads(r_all.text)
                        val_all = all_obj.get("AllLED", "").strip()
                        if val_all in ["0", "1"]:
                            data["led_supported"] = True
                            data["led_enabled"] = (val_all == "1")
                        else:
                            data["led_supported"] = False
                            data["led_enabled"] = False
                    else:
                        data["led_supported"] = False
                        data["led_enabled"] = False
        except Exception:
            data["led_supported"] = False
            data["led_enabled"] = False

        if getattr(self, "_last_led_toggle_time", 0) > 0 and (time.time() - self._last_led_toggle_time) < 5.0:
            data["led_supported"] = True
            data["led_enabled"] = getattr(self, "_local_led_state", True)

        if data["online"] and data.get("cpu_temp") is not None:
            self._last_good_data = dict(data)
            self._consecutive_failures = 0
        else:
            self._consecutive_failures += 1
            if self._consecutive_failures <= 25 and self._last_good_data:
                # Retain last known telemetry during transient network/wifi latency for wireless mesh nodes
                for k in ["online", "cpu_temp", "cpu_temp_str", "wifi_2g_temp", "wifi_2g_temp_str", 
                          "wifi_5g_temp", "wifi_5g_temp_str", "wifi_6g_temp", "wifi_6g_temp_str",
                          "wifi_7g_temp", "wifi_7g_temp_str", "cpu_cores", "cpu_load", 
                          "memory_total", "memory_free", "memory_used", "memory_percent",
                          "uptime_str", "uptime_seconds", "firmware_version", "firmware_type",
                          "model", "client_count", "ethernet_ports", "usb_devices"]:
                    if k in self._last_good_data and (data.get(k) in (None, "--", 0, {}, [], False) or not data.get(k)):
                        data[k] = self._last_good_data[k]

        return data

    def set_led_status(self, enabled: bool) -> bool:
        """Toggles router front LEDs on or off using Asuswrt start_apply.htm restart_leds."""
        if not self.is_authenticated:
            self.login_web()
        headers = self._get_auth_headers()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        headers["Referer"] = f"{self.base_url}/Advanced_System_Content.asp"
        headers["Origin"] = self.base_url

        # In Asuswrt:
        # enabled=True (LEDs Ligados): led_disable = '0', AllLED = '1', btn_led_mode = '0', led_val = '1'
        # enabled=False (LEDs Desligados/Stealth): led_disable = '1', AllLED = '0', btn_led_mode = '1', led_val = '0'
        led_dis = "0" if enabled else "1"
        all_led = "1" if enabled else "0"
        btn_led = "0" if enabled else "1"
        led_v = "1" if enabled else "0"

        payload = {
            "productid": "RT-AC68U",
            "current_page": "Advanced_System_Content.asp",
            "next_page": "Advanced_System_Content.asp",
            "action_mode": "apply",
            "action_script": "restart_time;restart_leds;",
            "action_wait": "2",
            "led_disable": led_dis,
            "AllLED": all_led,
            "btn_led_mode": btn_led,
            "led_val": led_v
        }
        try:
            # 1. Trigger service via applyapp.cgi
            self.session.post(f"{self.base_url}/applyapp.cgi", data={"rc_service": "restart_leds", "action_mode": "apply"}, headers=headers, timeout=3, verify=False)
            self.session.post(f"{self.base_url}/applyapp.cgi", data={"rc_service": "start_ctrl_led", "led_val": led_v}, headers=headers, timeout=3, verify=False)
        except Exception:
            pass

        try:
            r = self.session.post(f"{self.base_url}/start_apply.htm", data=payload, headers=headers, timeout=6, verify=False)
            if r.status_code == 200:
                self._local_led_state = enabled
                self._last_led_toggle_time = time.time()
                return True
            r2 = self.session.post(f"{self.base_url}/apply.cgi", data=payload, headers=headers, timeout=6, verify=False)
            if r2.status_code == 200:
                self._local_led_state = enabled
                self._last_led_toggle_time = time.time()
                return True
            return False
        except Exception:
            return False

    def reboot(self) -> bool:
        """Triggers a software reboot of the Asus router via apply.cgi / applyapp.cgi."""
        # Always ensure fresh authentication for critical system action
        if not self.is_authenticated or not self.token:
            self.login_web()

        headers = self._get_auth_headers()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        headers["Origin"] = self.base_url
        headers["Referer"] = f"{self.base_url}/index.asp"

        # 1. Native Asuswrt form payload (matches state.js rebootForm)
        payload_native = {
            "action_mode": "reboot",
            "action_script": "",
            "action_wait": "70"
        }

        # 2. Service-level payload for modern Asuswrt & Merlin (applyapp.cgi)
        payload_service = {
            "rc_service": "reboot",
            "action_mode": "apply",
            "action_script": "reboot",
            "action_wait": "70"
        }

        # 3. Explicit action_mode & action_script
        payload_explicit = {
            "action_mode": "reboot",
            "action_script": "reboot",
            "action_wait": "70",
            "current_page": "index.asp",
            "next_page": "index.asp"
        }

        endpoints = [
            (f"{self.base_url}/apply.cgi", payload_native),
            (f"{self.base_url}/applyapp.cgi", payload_service),
            (f"{self.base_url}/apply.cgi", payload_explicit),
            (f"{self.base_url}/applyapp.cgi", payload_native)
        ]

        for url, data in endpoints:
            try:
                r = self.session.post(url, data=data, headers=headers, timeout=5, verify=False)
                # Successful reboot dispatch typically returns 200 or drops connection as daemon restarts
                if r.status_code == 200 and "Main_Login.asp" not in r.text and '"error_status":"1"' not in r.text:
                    return True
                # If session token expired, perform re-login and retry once
                if "Main_Login.asp" in r.text or '"error_status":"1"' in r.text or r.status_code == 401:
                    if self.login_web():
                        headers = self._get_auth_headers()
                        headers["Content-Type"] = "application/x-www-form-urlencoded"
                        headers["Origin"] = self.base_url
                        headers["Referer"] = f"{self.base_url}/index.asp"
                        r_retry = self.session.post(url, data=data, headers=headers, timeout=5, verify=False)
                        if r_retry.status_code == 200:
                            return True
            except Exception:
                # Connection reset or socket drop immediately after post indicates reboot initiated!
                return True

        return False

    def get_full_status(self) -> dict:
        return self.fetch_all_data()
