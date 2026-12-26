"""
Configuration Manager for ASUS Router Thermal Monitor
"""

import copy
import json
import os
import sys
import time

try:
    import winreg
except ImportError:
    winreg = None

BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
APP_REG_NAME = "ASUS_ROG_Thermal_Monitor"
RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"

from asus_scanner import get_default_gateway

DEFAULT_CONFIG = {
    "username": "admin",
    "password": "",
    "refresh_seconds": 1,
    "theme": "rog_dark",
    "widget_mode": False,
    "widget_position": None,
    "routers": [
        {
            "ip": "192.168.1.23",
            "role_key": "role_main",
            "default_name_key": "default_name_main",
            "custom_name": "",
            "enabled": True
        },
        {
            "ip": "192.168.1.223",
            "role_key": "role_node",
            "default_name_key": "default_name_node",
            "custom_name": "",
            "enabled": True
        }
    ],
    "language": "pt_BR",
    # System startup & general settings
    "start_with_windows": False,
    "startup_mode": "normal",  # "normal", "minimized", "widget"
    "minimize_to_tray_on_close": False,
    "notify_on_minimize": True,
    "center_on_open": True,
    "show_tray_icon": True,
    "thermal_alerts_enabled": True,
    "thermal_alert_threshold": 70,
    "thermal_alert_frequency": "1h",  # "1h" (a cada hora), "24h" (uma vez por dia), or "once" (uma única vez)
    "alert_cpu_enabled": True,
    "alert_cpu_threshold": 70,
    "alert_wifi2_enabled": True,
    "alert_wifi2_threshold": 60,
    "alert_wifi5_enabled": True,
    "alert_wifi5_threshold": 60,
    "show_mac": True,
    "show_wan": True,
    "show_mesh_signal": True,
    "show_tooltips": True,
    "show_ssid": True,
    "show_usb_model": True,
    "show_router_role": True,
    "show_clients": True,
    "temperature_unit": "C",  # "C" or "F"
    "cards_per_row": 2,  # 2 (Grade / Lado a lado - Padrão), 1 (Lista / Um embaixo do outro)
    # Floating Mini-Widget customizations
    "widget_width": 340,  # 340 (Padrão ROG), 380 (Compacto), 430 (Expandido)
    "widget_show_border": True,
    "widget_show_temps": True,
    "widget_show_bars": True,
    "widget_show_alias": True,
    "widget_show_ip": True,  # Show router IP on widget (controlled via Settings)
    "widget_show_usb": False,  # Show connected USB devices on widget (controlled via Settings)
    "widget_usb_layout": "stacked",  # "stacked" (Um embaixo do outro - Padrão) or "side_by_side" (Lado a Lado)
    "widget_ip_masked": False,  # Masked dots vs revealed IP toggle state on widget
    "widget_header_collapsed": False,  # Auto-hide / collapse widget controls header bar
    "widget_show_header_tooltips": True,  # Show tooltips on top-right action buttons of the widget
    "widget_show_telemetry_tooltips": False,  # Show tooltips on widget telemetry (Temps, RAM, CPU)
    "widget_show_individual_cores": False,  # Show individual CPU cores on widget (Core 1, Core 2...)
    "widget_opacity": 95,
    "widget_always_on_top": True,
    "widget_behind_windows": False,
    "widget_remember_pos": True
}

# Backup copy kept in %APPDATA% so credentials survive moving the portable .exe,
# read-only folders or a corrupted config.json next to the executable.
APPDATA_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "ASUS Network Monitor")
APPDATA_CONFIG_FILE = os.path.join(APPDATA_DIR, "config.json")


def _log(msg: str) -> None:
    try:
        os.makedirs(APPDATA_DIR, exist_ok=True)
        with open(os.path.join(APPDATA_DIR, "app.log"), "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def _default_config() -> dict:
    """Fresh defaults; the main router is the real default gateway instead of a fixed IP."""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    try:
        gw = get_default_gateway()
        if gw:
            cfg["routers"] = [{
                "ip": gw,
                "role_key": "role_main",
                "default_name_key": "default_name_main",
                "custom_name": "",
                "enabled": True,
            }]
    except Exception as e:
        _log(f"default gateway detection failed: {e}")
    return cfg


def _read_config_file(path: str) -> dict:
    with open(path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("config root is not a JSON object")
    return data


def load_config() -> dict:
    candidates = [p for p in (CONFIG_FILE, APPDATA_CONFIG_FILE) if os.path.isfile(p)]
    candidates.sort(key=lambda p: os.path.getmtime(p), reverse=True)  # newest wins
    for path in candidates:
        try:
            data = _read_config_file(path)
            return {**copy.deepcopy(DEFAULT_CONFIG), **data}
        except Exception as e:
            _log(f"could not read {path}: {e}")
            try:
                os.replace(path, path + ".corrupt")  # keep it instead of silently losing it
            except Exception:
                pass
    return _default_config()


def _atomic_write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def save_config(config: dict) -> None:
    try:
        text = json.dumps(config, indent=4, ensure_ascii=False, default=str)
    except Exception as e:
        _log(f"could not serialize config: {e}")
        return
    saved = False
    for path in (CONFIG_FILE, APPDATA_CONFIG_FILE):
        try:
            _atomic_write(path, text)
            saved = True
        except Exception as e:
            _log(f"could not write {path}: {e}")
    if not saved:
        _log("config was NOT saved anywhere")

def clear_all_data() -> dict:
    """Completely wipes saved username, password, cached routers and session state, resetting to active gateway."""
    try:
        gw = get_default_gateway()
    except Exception:
        gw = "192.168.1.23"
    
    reset_data = {
        "username": "",
        "password": "",
        "refresh_seconds": 1,
        "theme": "rog_dark",
        "widget_mode": False,
        "widget_position": None,
        "routers": [
            {
                "ip": gw,
                "role_key": "role_main",
                "default_name_key": "default_name_main",
                "custom_name": "",
                "enabled": True
            }
        ],
        "language": "pt_BR",
        "start_with_windows": False,
        "startup_mode": "normal",
        "minimize_to_tray_on_close": False,
        "center_on_open": True,
        "show_tray_icon": True,
        "thermal_alerts_enabled": True,
        "thermal_alert_threshold": 70,
        "thermal_alert_frequency": "1h",
        "alert_cpu_enabled": True,
        "alert_cpu_threshold": 70,
        "alert_wifi2_enabled": True,
        "alert_wifi2_threshold": 60,
        "alert_wifi5_enabled": True,
        "alert_wifi5_threshold": 60,
        "show_mac": True,
    "show_wan": True,
    "show_mesh_signal": True,
    "show_tooltips": True,
        "show_ssid": True,
        "show_usb_model": True,
        "show_router_role": True,
        "show_clients": True,
        "temperature_unit": "C",
        "cards_per_row": 2,
        "widget_width": 340,
        "widget_show_border": True,
        "widget_show_temps": True,
        "widget_show_bars": True,
        "widget_show_alias": True,
        "widget_show_ip": True,
        "widget_show_usb": False,
        "widget_usb_layout": "stacked",
        "widget_header_collapsed": False,
        "widget_show_header_tooltips": True,
        "widget_show_telemetry_tooltips": False,
        "widget_show_individual_cores": False,
        "widget_opacity": 95,
        "widget_always_on_top": True,
        "widget_remember_pos": True
    }
    set_windows_autostart(False)
    save_config(reset_data)
    return reset_data

def set_windows_autostart(enable: bool) -> bool:
    """Enables or disables Windows Startup via HKCU CurrentVersion\\Run."""
    if winreg is None:
        return False
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE | winreg.KEY_READ)
        if enable:
            main_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "ui_main.py"))
            py_exe = sys.executable.replace("python.exe", "pythonw.exe")
            if not os.path.exists(py_exe):
                py_exe = sys.executable
            cmd = f'"{py_exe}" "{main_script}"'
            winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, APP_REG_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"Error setting registry autostart: {e}")
        return False

def is_windows_autostart() -> bool:
    """Checks whether the application is registered to start with Windows."""
    if winreg is None:
        return False
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ)
        val, _ = winreg.QueryValueEx(key, APP_REG_NAME)
        winreg.CloseKey(key)
        return bool(val)
    except FileNotFoundError:
        return False
    except Exception:
        return False
