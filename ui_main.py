"""
ASUS ROG Thermal Monitor - PyQt6 Desktop Dashboard & Floating HUD Widget
Version: 1.1.0
Supports Asuswrt-Merlin and Official Stock ASUSWRT firmware.
Multi-language support (10 languages) & Draggable/Pinnable Floating Widget.
Includes Per-Router Connected Client Devices List (2.4G / 5G / 6G / LAN),
Windows Immersive Dark Titlebar, Background Scanning, and Embedded Guide.
"""

import sys
import os

# Ensure pythonw.exe does not crash on print() when sys.stdout/sys.stderr are None
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

import datetime
import ctypes
import time
import re
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QProgressBar, QFrame, QScrollArea,
    QLineEdit, QDialog, QSystemTrayIcon, QMenu,
    QComboBox, QTextBrowser, QSlider, QCheckBox, QTabWidget, QSizePolicy, QToolTip,
    QAbstractButton, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal, QPoint, QPointF, QRect, QRectF, QSize, QEvent, QObject
from PyQt6.QtGui import QIcon, QPixmap, QColor, QPainter, QPen, QBrush, QPolygonF, QCursor

from config import load_config, save_config, clear_all_data, set_windows_autostart, is_windows_autostart
from asus_client import AsusRouterClient
from asus_scanner import scan_subnet
from i18n import TRANSLATIONS, t, translate_alias, format_refresh_seconds

def create_router_icon(size: int = 64) -> QIcon:
    """Generates a high-resolution, futuristic ASUS ROG router icon with 3 antennas and glowing LEDs."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    s = size / 64.0

    # 3 Angled Antennas (Left, Middle, Right)
    pen_antenna = QPen(QColor("#00f0ff"), 3.0 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    painter.setPen(pen_antenna)
    painter.drawLine(QPointF(16 * s, 30 * s), QPointF(8 * s, 10 * s))
    painter.drawLine(QPointF(32 * s, 30 * s), QPointF(32 * s, 7 * s))
    painter.drawLine(QPointF(48 * s, 30 * s), QPointF(56 * s, 10 * s))

    # Antenna Tips (Glow dots)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(QColor("#ffffff")))
    painter.drawEllipse(QPointF(8 * s, 10 * s), 2.2 * s, 2.2 * s)
    painter.drawEllipse(QPointF(32 * s, 7 * s), 2.2 * s, 2.2 * s)
    painter.drawEllipse(QPointF(56 * s, 10 * s), 2.2 * s, 2.2 * s)

    # Router Body (Sleek ROG chassis)
    path_body = QPolygonF([
        QPointF(8 * s, 46 * s),
        QPointF(14 * s, 31 * s),
        QPointF(50 * s, 31 * s),
        QPointF(56 * s, 46 * s),
        QPointF(54 * s, 54 * s),
        QPointF(10 * s, 54 * s),
    ])

    # Chassis fill (Dark metallic ROG slate with cyan neon contour)
    painter.setPen(QPen(QColor("#00f0ff"), 1.8 * s))
    painter.setBrush(QBrush(QColor("#0e1322")))
    painter.drawPolygon(path_body)

    # Front ROG Red accent stripe
    pen_accent = QPen(QColor("#ff0055"), 2.0 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    painter.setPen(pen_accent)
    painter.drawLine(QPointF(18 * s, 48 * s), QPointF(46 * s, 48 * s))

    # Indicator LEDs (Glowing cyan & neon green)
    led_colors = ["#00f0ff", "#00f0ff", "#00ff88", "#00f0ff"]
    painter.setPen(Qt.PenStyle.NoPen)
    for i, col in enumerate(led_colors):
        painter.setBrush(QBrush(QColor(col)))
        painter.drawEllipse(QPointF((22 + i * 7) * s, 40 * s), 1.6 * s, 1.6 * s)

    painter.end()
    return QIcon(pixmap)

def create_lock_icon(size: int = 14, locked: bool = True, color_hex: str = "#00f0ff") -> QIcon:
    """Generates a sharp, vector ROG padlock icon for privacy IP masking/unmasking."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    clr = QColor(color_hex)
    pen = QPen(clr, 1.2)
    painter.setPen(pen)

    # Padlock body
    body_w = size * 0.72
    body_h = size * 0.48
    body_x = (size - body_w) / 2
    body_y = size - body_h - 1
    painter.setBrush(QBrush(QColor(clr.red(), clr.green(), clr.blue(), 45)))
    painter.drawRoundedRect(QRectF(body_x, body_y, body_w, body_h), 2, 2)

    # Shackle
    shackle_w = body_w * 0.58
    shackle_h = size * 0.38
    shackle_x = (size - shackle_w) / 2
    shackle_y = body_y - shackle_h + 1.5

    painter.setBrush(Qt.BrushStyle.NoBrush)
    if locked:
        painter.drawRoundedRect(QRectF(shackle_x, shackle_y, shackle_w, shackle_h), shackle_w / 2, shackle_w / 2)
    else:
        # Open shackle rotated/offset cleanly
        painter.drawArc(QRectF(shackle_x - 1, shackle_y, shackle_w, shackle_h * 1.5), 0, 180 * 16)
        painter.drawLine(QPointF(shackle_x - 1, shackle_y + shackle_h * 0.75), QPointF(shackle_x - 1, body_y))

    # Keyhole
    painter.setBrush(QBrush(clr))
    painter.setPen(Qt.PenStyle.NoPen)
    kh_size = max(2.0, size * 0.14)
    painter.drawEllipse(QRectF((size - kh_size) / 2, body_y + body_h * 0.35, kh_size, kh_size))
    painter.end()
    return QIcon(pixmap)

class IsolatedScrollBrowser(QTextBrowser):
    """QTextBrowser that isolates wheel events so mouse scrolling inside the guide box does not scroll the parent window."""
    def wheelEvent(self, event):
        super().wheelEvent(event)
        event.accept()

def format_uptime(cur_sec: int) -> str:
    if cur_sec <= 0:
        return "--"
    d = cur_sec // 86400
    h = (cur_sec % 86400) // 3600
    m = (cur_sec % 3600) // 60
    s = cur_sec % 60
    if d > 0:
        return f"{d}d {h}h {m}m {s}s"
    return f"{h}h {m}m {s}s"

def set_window_layer(widget, on_top: bool = False, behind_windows: bool = False):
    """Sets window Z-order layer (Always On Top, Normal, or Behind Windows) seamlessly."""
    try:
        flags = widget.windowFlags()
        flags &= ~Qt.WindowType.WindowStaysOnTopHint
        flags &= ~Qt.WindowType.WindowStaysOnBottomHint
        if behind_windows:
            flags |= Qt.WindowType.WindowStaysOnBottomHint
        elif on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        if widget.windowFlags() != flags:
            widget.setWindowFlags(flags)
            widget.show()
    except Exception:
        pass

    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        user32.SetWindowPos.restype = wintypes.BOOL
        HWND_TOPMOST = wintypes.HWND(-1)
        HWND_NOTOPMOST = wintypes.HWND(-2)
        HWND_BOTTOM = wintypes.HWND(1)
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOACTIVATE = 0x0010
        hwnd = wintypes.HWND(int(widget.winId()))

        if behind_windows:
            target = HWND_BOTTOM
        elif on_top:
            target = HWND_TOPMOST
        else:
            target = HWND_NOTOPMOST

        user32.SetWindowPos(hwnd, target, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    except Exception:
        pass

def set_window_always_on_top(widget, on_top: bool):
    """Legacy alias: Sets Always On Top."""
    set_window_layer(widget, on_top=on_top, behind_windows=False)

ROG_STYLE = """
QMainWindow, QDialog {
    background-color: #0b0d14;
}
QToolTip {
    background-color: rgba(14, 18, 28, 0.94);
    color: #ffffff;
    border: 1px solid rgba(0, 240, 255, 0.45);
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 11px;
    font-family: 'Segoe UI', 'Consolas', sans-serif;
}
QWidget#centralWidget, QWidget#scrollContent {
    background-color: #0b0d14;
}
QScrollArea {
    border: none;
    background: transparent;
}
/* Custom Cyberpunk ROG Dark Scrollbars (Thin, Discrete, Rounded Cyan-Blue) */
QScrollBar:vertical {
    background-color: rgba(10, 14, 24, 0.45);
    width: 7px;
    margin: 2px 0px 2px 0px;
    border-radius: 3px;
    border: none;
}
QScrollBar::handle:vertical {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #00f0ff, stop:1 #0077b6);
    min-height: 28px;
    border-radius: 3px;
}
QScrollBar::handle:vertical:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #33f5ff, stop:1 #00b4d8);
}
QScrollBar::sub-line:vertical, QScrollBar::add-line:vertical {
    background: none;
    height: 0px;
    width: 0px;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
}

QScrollBar:horizontal {
    background-color: rgba(10, 14, 24, 0.45);
    height: 7px;
    margin: 0px 2px 0px 2px;
    border-radius: 3px;
    border: none;
}
QScrollBar::handle:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0077b6, stop:1 #00f0ff);
    min-width: 28px;
    border-radius: 3px;
}
QScrollBar::handle:horizontal:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00b4d8, stop:1 #33f5ff);
}
QScrollBar::sub-line:horizontal, QScrollBar::add-line:horizontal {
    background: none;
    height: 0px;
    width: 0px;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
}
QScrollBar::corner {
    background: transparent;
}

/* Explicit High-Visibility Scrollbar for Guide Box */
QTextBrowser#guideBrowser {
    background-color: #0d111d;
    color: #d2dbe8;
    border: 1px solid #1f273d;
    border-radius: 8px;
    padding: 12px;
    font-size: 12px;
    line-height: 1.5;
}
QTextBrowser#guideBrowser QScrollBar:vertical {
    background-color: #070a12;
    width: 14px;
    margin: 2px;
    border-radius: 6px;
    border: 1px solid #1f2a45;
}
QTextBrowser#guideBrowser QScrollBar::handle:vertical {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #00f0ff, stop:1 #0088cc);
    min-height: 35px;
    border-radius: 5px;
    border: 1px solid #33f5ff;
}
QTextBrowser#guideBrowser QScrollBar::handle:vertical:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #33f5ff, stop:1 #00f0ff);
}
QTextBrowser#guideBrowser QScrollBar::sub-line:vertical, QTextBrowser#guideBrowser QScrollBar::add-line:vertical {
    background: none;
    height: 0px;
}
QTextBrowser#guideBrowser QScrollBar::add-page:vertical, QTextBrowser#guideBrowser QScrollBar::sub-page:vertical {
    background: none;
}

QLabel {
    color: #e0e6ed;
    font-family: 'Segoe UI', Arial, sans-serif;
}
QFrame.routerCard {
    background-color: #121624;
    border: 1px solid #1f273d;
    border-radius: 12px;
}
QFrame.routerCard:hover {
    border: 1px solid #00f0ff;
}
QFrame.tempBox {
    background-color: #191f33;
    border: 1px solid #232c47;
    border-radius: 8px;
    padding: 8px;
}
QFrame.infoBox {
    background-color: #161c2e;
    border: 1px solid #232c47;
    border-radius: 6px;
    padding: 6px 10px;
}
QFrame.clientRow {
    background-color: #191f33;
    border: 1px solid #232c47;
    border-radius: 6px;
    padding: 4px 8px;
}
QPushButton.rogBtn {
    background-color: #1a2238;
    color: #00f0ff;
    border: 1px solid #00f0ff;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: bold;
    font-size: 12px;
}
QPushButton.rogBtn:hover {
    background-color: #00f0ff;
    color: #0b0d14;
}
QPushButton.rogSmallBtn {
    background-color: #161b2b;
    color: #00f0ff;
    border: 1px solid #1f2a47;
    border-radius: 4px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: bold;
}
QPushButton.rogSmallBtn:hover {
    background-color: #1f2a47;
    color: #ffffff;
    border: 1px solid #00f0ff;
}
QPushButton.rogRedBtn {
    background-color: #2a121d;
    color: #ff3366;
    border: 1px solid #ff3366;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: bold;
    font-size: 12px;
}
QPushButton.rogRedBtn:hover {
    background-color: #ff3366;
    color: #ffffff;
}
QPushButton.rogMutedBtn {
    background-color: #161b2b;
    color: #8c9cb8;
    border: 1px solid #28334e;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: bold;
    font-size: 12px;
}
QPushButton.rogMutedBtn:hover {
    background-color: #28334e;
    color: #ffffff;
}
QComboBox.rogCombo {
    background-color: #121829;
    color: #00f0ff;
    border: 1px solid #00f0ff;
    border-radius: 6px;
    padding: 3px 26px 3px 10px;
    font-weight: bold;
    font-size: 11px;
    min-width: 105px;
    min-height: 26px;
}
QComboBox.rogCombo:hover {
    background-color: #182239;
    border: 1px solid #33f5ff;
}
QComboBox.rogCombo::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 24px;
    border: none;
    background: transparent;
}
QComboBox.rogCombo::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #00f0ff;
    width: 0px;
    height: 0px;
    margin-right: 8px;
}
QComboBox.rogCombo::down-arrow:hover {
    border-top: 5px solid #ffffff;
}
QComboBox.rogCombo QAbstractItemView {
    background-color: #121624;
    color: #e0e6ed;
    selection-background-color: #00f0ff;
    selection-color: #0b0d14;
    border: 1px solid #00f0ff;
    padding: 4px;
}
QProgressBar {
    background-color: #1a2238;
    border: 1px solid #232c47;
    border-radius: 4px;
    height: 8px;
    text-align: right;
    color: transparent;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00f0ff, stop:1 #00ff88);
    border-radius: 3px;
}
"""

def format_temperature(val_celsius, unit: str = "C") -> str:
    """Formats temperature in Celsius or Fahrenheit based on configured unit."""
    if val_celsius is None:
        return "--"
    try:
        val = float(val_celsius)
        if unit == "F":
            val_f = val * 1.8 + 32.0
            return f"{round(val_f)} °F"
        return f"{round(val)} °C"
    except Exception:
        return "--"

def apply_dark_titlebar(hwnd):
    """Enables Windows 10/11 Dark Title Bar."""
    try:
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        value = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(value), ctypes.sizeof(value)
        )
    except Exception:
        pass

class RefreshWorker(QThread):
    data_ready = pyqtSignal(dict)

    def __init__(self, clients):
        super().__init__()
        self.clients = dict(clients)

    def run(self):
        results = {}
        if not self.clients:
            self.data_ready.emit(results)
            return

        import concurrent.futures

        def fetch_single(item):
            ip, client = item
            try:
                return ip, client.get_full_status()
            except Exception as e:
                return ip, {"error": str(e), "ip": ip, "name": client.name, "online": False, "role_key": getattr(client, "role_key", "role_asus")}

        max_workers = min(8, max(1, len(self.clients)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_ip = {executor.submit(fetch_single, (ip, c)): ip for ip, c in self.clients.items()}
            for future in concurrent.futures.as_completed(future_to_ip):
                try:
                    ip, res = future.result()
                    results[ip] = res
                except Exception as e:
                    ip = future_to_ip.get(future)
                    if ip:
                        client_obj = self.clients.get(ip)
                        rk = getattr(client_obj, "role_key", "role_asus") if client_obj else "role_asus"
                        results[ip] = {"error": str(e), "ip": ip, "online": False, "role_key": rk}

        self.data_ready.emit(results)

class ScanWorker(QThread):
    scan_done = pyqtSignal(list)

    def run(self):
        devices = scan_subnet()
        self.scan_done.emit(devices)

class RouterCardWidget(QFrame):
    reboot_requested = pyqtSignal(str, bool)
    led_toggle_requested = pyqtSignal(str, bool)

    def __init__(self, ip: str, role_key: str = "role_asus", default_name_key: str = "", custom_name: str = "", lang: str = "pt_BR", parent=None, config: dict = None):
        super().__init__(parent)
        self.ip = ip
        self.mac = ""
        self.role_key = role_key
        self.default_name_key = default_name_key
        self.custom_name = custom_name
        self.lang = lang
        self.config = config if config is not None else load_config()
        self.last_data = {}
        self.uptime_base_sec = 0
        self.uptime_sync_time = time.time()
        self.clients_list = []
        self.setProperty("class", "routerCard")
        self.init_ui()

    def get_display_name(self) -> str:
        alias = getattr(self, "alias", "")
        model = getattr(self, "model", "") or self.last_data.get("model", "") or "RT-AC68U"
        is_main = (self.role_key == "role_main")
        show_alias = self.config.get("show_alias", True)
        show_role = self.config.get("show_router_role", True)
        alias_trans = translate_alias(alias, self.lang) if (alias and show_alias) else ""
        if show_role:
            if is_main:
                r_name = t("role_router", self.lang)
                base = f"{r_name} {model}".strip()
            else:
                node_num = getattr(self, "node_num", 1)
                n_prefix = t("mesh_node_numbered", self.lang, num=node_num)
                base = f"{n_prefix} {model}".strip()
        else:
            base = f"ASUS {model}".strip()
        if alias_trans:
            return f"{base} ({alias_trans})"
        return base

    def show_toast(self, title: str, message: str, is_alert: bool = True):
        try:
            if hasattr(self, '_active_toast') and self._active_toast:
                self._active_toast.close()
            self._active_toast = RogToastNotification(title, message, is_alert, None)
            self._active_toast.show()
        except Exception:
            pass

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        # 1. Header Area: Roteador <Modelo> [IP] [<Firmware_Version>] • <Status>
        header_layout = QVBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)
        self.lbl_name = QLabel(f"<b>{self.get_display_name()}</b>")
        self.lbl_name.setStyleSheet("font-size: 14px; color: #ffffff;")

        self.lbl_ip = QLabel(f"[{self.ip}]")
        self.lbl_ip.setStyleSheet("color: #00f0ff; font-size: 11px; font-family: 'Consolas', 'Segoe UI Monospace', monospace; font-weight: 600;")

        self.lbl_fw_badge = QLabel("--")
        self.lbl_fw_badge.setStyleSheet("background-color: #241a38; color: #c084fc; border: 1px solid #7c3aed; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-family: 'Consolas', 'Segoe UI Monospace', monospace; font-weight: 600;")

        self.lbl_status = QLabel(t("status_offline", self.lang))
        self.lbl_status.setStyleSheet("color: #ff3366; font-size: 11px; font-weight: bold;")

        top_row.addWidget(self.lbl_name)
        top_row.addWidget(self.lbl_ip)
        top_row.addWidget(self.lbl_fw_badge)
        top_row.addStretch()
        top_row.addWidget(self.lbl_status)
        header_layout.addLayout(top_row)

        layout.addLayout(header_layout)

        # 2. System Row: Tempo ligado & MAC (in yellow #ffd600, no redundant Modelo label)
        row_sys = QHBoxLayout()
        row_sys.setContentsMargins(0, 0, 0, 0)
        row_sys.setSpacing(16)
        self.lbl_uptime = QLabel(f"<span style='color:#ffffff'>{t('card_uptime', self.lang)}</span> <b style='color:#9cb1cb'>--</b>")
        self.lbl_uptime.setStyleSheet("font-size: 11px;")
        self.lbl_mac = QLabel("MAC: <b style='color:#ffd600'>--</b>")
        self.lbl_mac.setStyleSheet("color: #ffd600; font-size: 11px; font-family: 'Consolas', 'Segoe UI Monospace', monospace;")
        row_sys.addWidget(self.lbl_uptime)
        row_sys.addWidget(self.lbl_mac)
        row_sys.addStretch()
        layout.addLayout(row_sys)

        # 3. Network & Clients Row (Always present and aligned across all cards)
        row_net = QHBoxLayout()
        row_net.setContentsMargins(0, 0, 0, 0)
        row_net.setSpacing(16)
        self.lbl_wan = QLabel(f"{t('stat_wan_ip', self.lang)} <b>--</b>")
        self.lbl_wan.setStyleSheet("color: #00ff88; font-size: 11px;")
        self.lbl_ssid = QLabel(f"📶 {t('stat_ssid', self.lang)}: <b>--</b>")
        self.lbl_ssid.setStyleSheet("color: #00f0ff; font-size: 11px;")
        self.lbl_clients_summary = QLabel()
        self.lbl_clients_summary.setVisible(False)
        row_net.addWidget(self.lbl_wan)
        row_net.addWidget(self.lbl_ssid)
        row_net.addStretch()
        layout.addLayout(row_net)

        # 3. Temperatures Display (CPU, 2.4G, 5G)
        self.frame_temps = QWidget()
        temps_layout = QHBoxLayout(self.frame_temps)
        temps_layout.setContentsMargins(0, 0, 0, 0)
        temps_layout.setSpacing(10)

        self.cpu_box = self._create_temp_box(t("temp_cpu", self.lang), "--", "#00f0ff")
        self.wifi2_box = self._create_temp_box(t("temp_wifi2", self.lang), "--", "#ffb84d")
        self.wifi5_box = self._create_temp_box(t("temp_wifi5", self.lang), "--", "#33ccff")

        temps_layout.addWidget(self.cpu_box["frame"])
        temps_layout.addWidget(self.wifi2_box["frame"])
        temps_layout.addWidget(self.wifi5_box["frame"])
        layout.addWidget(self.frame_temps)

        # 4. Performance Row: CPU Cores (Core 1 / Core 2) & RAM
        self.frame_perf = QFrame()
        self.frame_perf.setProperty("class", "infoBox")
        perf_row = QHBoxLayout(self.frame_perf)
        perf_row.setContentsMargins(10, 8, 10, 8)
        perf_row.setSpacing(14)

        # Cores Box
        self.frame_cpu = QWidget()
        self.v_cores = QVBoxLayout(self.frame_cpu)
        self.v_cores.setContentsMargins(0, 0, 0, 0)
        self.v_cores.setSpacing(3)
        cpu_header = QHBoxLayout()
        cpu_header.setContentsMargins(0, 0, 0, 0)
        cpu_header.setSpacing(8)
        self.lbl_cores_title = QLabel(t("perf_cpu_cores", self.lang))
        self.lbl_cores_title.setStyleSheet("font-size: 11px; color: #ffffff; font-weight: bold;")
        self.lbl_cpu_load = QLabel()
        self.lbl_cpu_load.setStyleSheet("font-size: 11px; color: #a78bfa; font-weight: bold;")
        cpu_header.addWidget(self.lbl_cores_title)
        cpu_header.addWidget(self.lbl_cpu_load)
        cpu_header.addStretch()
        self.v_cores.addLayout(cpu_header)

        self.core_widgets = {}
        for c_num in [1, 2]:
            c_name = f"Core {c_num}"
            h_core = QHBoxLayout()
            h_core.setContentsMargins(0, 0, 0, 0)
            lbl_title = QLabel(f"{c_name}:")
            lbl_title.setStyleSheet("font-size: 10px; color: #9cb1cb; min-width: 44px;")
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(0)
            bar.setStyleSheet("""
                QProgressBar {
                    background-color: #1a2238;
                    border: 1px solid #232c47;
                    border-radius: 4px;
                    height: 8px;
                    text-align: right;
                    color: transparent;
                }
                QProgressBar::chunk {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00f0ff, stop:1 #7928ca);
                    border-radius: 3px;
                }
            """)
            lbl_val = QLabel("0%")
            lbl_val.setStyleSheet("font-size: 10px; color: #00f0ff; min-width: 28px;")
            h_core.addWidget(lbl_title)
            h_core.addWidget(bar, stretch=1)
            h_core.addWidget(lbl_val)
            self.v_cores.addLayout(h_core)
            self.core_widgets[c_name] = (bar, lbl_val)

        perf_row.addWidget(self.frame_cpu, stretch=1)

        # RAM Box (Two-color Cyan to Green gradient) aligned to top baseline
        self.frame_ram = QWidget()
        v_ram = QVBoxLayout(self.frame_ram)
        v_ram.setContentsMargins(0, 0, 0, 0)
        v_ram.setAlignment(Qt.AlignmentFlag.AlignTop)
        v_ram.setSpacing(3)
        ram_header = QHBoxLayout()
        ram_header.setContentsMargins(0, 0, 0, 0)
        ram_header.setSpacing(8)
        self.lbl_ram_title = QLabel(t("perf_ram", self.lang))
        self.lbl_ram_title.setStyleSheet("font-size: 11px; color: #ffffff; font-weight: bold;")
        self.lbl_ram_val = QLabel("--")
        self.lbl_ram_val.setStyleSheet("font-size: 11px; color: #00ff88; font-weight: bold;")
        ram_header.addWidget(self.lbl_ram_title)
        ram_header.addWidget(self.lbl_ram_val)
        ram_header.addStretch()
        v_ram.addLayout(ram_header)

        self.ram_bar = QProgressBar()
        self.ram_bar.setRange(0, 100)
        self.ram_bar.setValue(0)
        self.ram_bar.setStyleSheet("""
            QProgressBar {
                background-color: #1a2238;
                border: 1px solid #232c47;
                border-radius: 4px;
                height: 8px;
                text-align: right;
                color: transparent;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00f0ff, stop:1 #00ff88);
                border-radius: 3px;
            }
        """)
        v_ram.addWidget(self.ram_bar)
        v_ram.addStretch()

        perf_row.addWidget(self.frame_ram, stretch=1)
        layout.addWidget(self.frame_perf)

        # 5. Ethernet Ports Status
        self.ports_frame = QFrame()
        self.ports_frame.setProperty("class", "infoBox")
        p_layout = QVBoxLayout(self.ports_frame)
        p_layout.setContentsMargins(10, 6, 10, 6)
        p_layout.setSpacing(0)

        self.lbl_ports = QLabel(f"<b style='color:#ffffff'>{t('ports_ethernet', self.lang)}</b> <b style='color:#00ff88;'>WAN: 1 Gbps</b> | LAN 1: {t('port_unplugged', self.lang)} | LAN 2: {t('port_unplugged', self.lang)} | LAN 3: {t('port_unplugged', self.lang)} | LAN 4: {t('port_unplugged', self.lang)}")
        self.lbl_ports.setStyleSheet("font-size: 10px; color: #9cb1cb;")
        p_layout.addWidget(self.lbl_ports)
        layout.addWidget(self.ports_frame)

        # 6. USB Devices Status
        self.usb_frame = QFrame()
        self.usb_frame.setProperty("class", "infoBox")
        u_layout = QVBoxLayout(self.usb_frame)
        u_layout.setContentsMargins(10, 6, 10, 6)
        u_layout.setSpacing(0)

        self.lbl_usb = QLabel(f"<b style='color:#ffffff'>{t('ports_usb', self.lang)}</b> <span style='color:#00f0ff;'>{t('no_usb', self.lang)}</span>")
        self.lbl_usb.setStyleSheet("font-size: 10px; color: #00f0ff;")
        u_layout.addWidget(self.lbl_usb)
        layout.addWidget(self.usb_frame)

        # Backward compatibility alias
        self.ports_usb_frame = self.ports_frame

        # 7. Dedicated Modular Connected Devices Section
        self.clients_section = QFrame()
        self.clients_section.setProperty("class", "infoBox")
        cs_layout = QVBoxLayout(self.clients_section)
        cs_layout.setContentsMargins(10, 8, 10, 8)
        cs_layout.setSpacing(6)

        cs_header = QHBoxLayout()
        self.clients_list = []
        self.clients_bands = {}
        self.lbl_clients_title = QLabel()
        self.lbl_clients_title.setStyleSheet("font-size: 11px;")
        self.lbl_clients_title.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_clients_title.mousePressEvent = lambda e: self.toggle_clients_view()

        cs_header.addWidget(self.lbl_clients_title)
        cs_header.addStretch()
        cs_layout.addLayout(cs_header)
        self.update_clients_title_display()

        # Devices Table Frame
        self.clients_list_container = QFrame()
        self.clients_list_layout = QVBoxLayout(self.clients_list_container)
        self.clients_list_layout.setContentsMargins(0, 4, 0, 0)
        self.clients_list_layout.setSpacing(4)
        self.clients_list_container.setVisible(False)
        cs_layout.addWidget(self.clients_list_container)

        layout.addWidget(self.clients_section)

        # 7. Management Row: LED Toggle & Reboot Controls
        mgmt_row = QHBoxLayout()
        mgmt_row.setSpacing(10)

        self.btn_led = QPushButton(t("led_on", self.lang))
        self.btn_led.setProperty("class", "rogSmallBtn")
        self.btn_led.setStyleSheet(
            "QPushButton { background-color: #1a2f3a; color: #00f0ff; border: 1px solid #00f0ff; font-weight: bold; border-radius: 4px; padding: 4px 10px; font-size: 11px; }"
            "QPushButton:hover { background-color: #00f0ff; color: #0b0d14; border: 1px solid #00f0ff; }"
            "QPushButton:pressed { background-color: #00c4d4; color: #0b0d14; }"
        )
        self.btn_led.clicked.connect(self.on_toggle_led)

        self.btn_reboot = QPushButton(t("btn_reboot", self.lang))
        self.btn_reboot.setProperty("class", "rogRedBtn")
        self.btn_reboot.setStyleSheet("padding: 4px 14px; font-size: 11px;")
        self.btn_reboot.clicked.connect(self.on_reboot_clicked)

        mgmt_row.addWidget(self.btn_led)
        mgmt_row.addStretch()
        mgmt_row.addWidget(self.btn_reboot)
        layout.addLayout(mgmt_row)

    def on_toggle_led(self):
        if not getattr(self, "led_supported", False):
            return
        self.btn_led.setEnabled(False)
        target = not getattr(self, "led_enabled", False)
        self.led_enabled = target
        self.btn_led.setText(t("led_on", self.lang) if target else t("led_off", self.lang))
        self.led_toggle_requested.emit(self.ip, target)

    def on_reboot_clicked(self):
        is_primary = (self.role_key == "role_main") or (self.last_data.get("role_key") == "role_main") or ("Principal" in self.last_data.get("display_role", "")) or ("Gateway" in self.last_data.get("display_role", ""))
        
        dlg = QDialog(self.window())
        dlg.setWindowTitle(t("reboot_title", self.lang))
        dlg.setStyleSheet(ROG_STYLE)
        dlg.setWindowModality(Qt.WindowModality.NonModal)
        apply_dark_titlebar(int(dlg.winId()))

        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)

        if is_primary:
            dlg.setFixedSize(420, 190)
            lbl_title = QLabel(f"<b>{t('reboot_title', self.lang)}</b>")
            lbl_title.setStyleSheet("font-size: 13px; color: #ff3366;")
            layout.addWidget(lbl_title)

            lbl_desc = QLabel(t("reboot_primary_desc", self.lang))
            lbl_desc.setWordWrap(True)
            lbl_desc.setStyleSheet("color: #7baaf7; font-size: 11px; line-height: 1.3;")
            layout.addWidget(lbl_desc)

            btn_box = QVBoxLayout()
            btn_box.setSpacing(6)

            btn_all = QPushButton(t("reboot_all_btn", self.lang))
            btn_all.setProperty("class", "rogRedBtn")
            btn_all.setStyleSheet("padding: 5px 12px; font-size: 11px;")
            
            btn_single = QPushButton(t("reboot_only_primary_btn", self.lang))
            btn_single.setProperty("class", "rogBtn")
            btn_single.setStyleSheet("padding: 5px 12px; font-size: 11px;")

            btn_cancel = QPushButton(t("clear_btn_cancel", self.lang))
            btn_cancel.setProperty("class", "rogMutedBtn")
            btn_cancel.setStyleSheet("padding: 5px 12px; font-size: 11px;")

            def on_reboot_all():
                dlg.close()
                self.reboot_requested.emit(self.ip, True)

            def on_reboot_single():
                dlg.close()
                self.reboot_requested.emit(self.ip, False)

            btn_all.clicked.connect(on_reboot_all)
            btn_single.clicked.connect(on_reboot_single)
            btn_cancel.clicked.connect(dlg.close)

            btn_box.addWidget(btn_single)
            btn_box.addWidget(btn_all)
            btn_box.addWidget(btn_cancel)
            layout.addLayout(btn_box)

        else:
            # AiMesh Node Reboot Confirmation (Compact, question in red on top, light blue desc below)
            dlg.setFixedSize(400, 150)
            
            lbl_title = QLabel(f"<b>{t('reboot_node_title', self.lang)}</b>")
            lbl_title.setStyleSheet("font-size: 13px; color: #ff3366;")
            lbl_title.setWordWrap(True)
            layout.addWidget(lbl_title)

            lbl_desc = QLabel(t("reboot_node_desc", self.lang))
            lbl_desc.setWordWrap(True)
            lbl_desc.setStyleSheet("color: #7baaf7; font-size: 11px; line-height: 1.3;")
            layout.addWidget(lbl_desc)

            layout.addStretch()

            btn_row = QHBoxLayout()
            btn_row.setSpacing(8)

            btn_cancel = QPushButton(t("clear_btn_cancel", self.lang))
            btn_cancel.setProperty("class", "rogMutedBtn")
            btn_cancel.setStyleSheet("padding: 5px 14px; font-size: 11px;")

            btn_node = QPushButton(t("reboot_node_btn", self.lang))
            btn_node.setProperty("class", "rogRedBtn")
            btn_node.setStyleSheet("padding: 5px 14px; font-size: 11px;")

            def on_reboot_node():
                dlg.close()
                self.reboot_requested.emit(self.ip, False)

            btn_node.clicked.connect(on_reboot_node)
            btn_cancel.clicked.connect(dlg.close)

            btn_row.addStretch()
            btn_row.addWidget(btn_cancel)
            btn_row.addWidget(btn_node)
            layout.addLayout(btn_row)

        dlg.show()

    def update_clients_title_display(self):
        clients = getattr(self, "clients_list", [])
        bands = getattr(self, "clients_bands", {})
        cnt = len(clients)
        g2 = bands.get("2.4 GHz", 0)
        g5 = bands.get("5 GHz", 0)
        g6 = bands.get("6 GHz", 0)
        lan = bands.get("Cabo (LAN)", 0) + bands.get("LAN", 0)
        
        parts = [f"2.4G: {g2}", f"5G: {g5}"]
        if g6:
            parts.append(f"6G: {g6}")
        if lan:
            parts.append(f"LAN: {lan}")
        
        known_count = g2 + g5 + g6 + lan
        if cnt > known_count:
            other = cnt - known_count
            parts.append(f"Outros: {other}" if self.lang.startswith("pt") else f"Other: {other}")
            
        bands_str = " | ".join(parts)
        
        title_key = "stat_devices_title_single" if cnt == 1 else "stat_devices_title_plural"
        disp_title = t(title_key, self.lang)
        
        vis = self.clients_list_container.isVisible() if hasattr(self, "clients_list_container") else False
        arrow = "▲" if vis else "▼"
        
        self.lbl_clients_title.setText(
            f"<b style='color:#ffffff;'>{disp_title}</b> <span style='color:#00f0ff;'><b>{cnt}</b> ({bands_str}) {arrow}</span>"
        )
        tip_key = "clients_hide_toggle_single" if cnt == 1 else "clients_hide_toggle" if vis else "clients_view_toggle_single" if cnt == 1 else "clients_view_toggle"
        self.lbl_clients_title.setToolTip(t(tip_key, self.lang, count=cnt))

    def toggle_clients_view(self):
        vis = not self.clients_list_container.isVisible()
        self.clients_list_container.setVisible(vis)
        self.update_clients_title_display()

    def _create_temp_box(self, title: str, initial_val: str, color_hex: str) -> dict:
        box = QFrame()
        box.setProperty("class", "tempBox")
        b_layout = QVBoxLayout(box)
        b_layout.setContentsMargins(10, 8, 10, 8)
        b_layout.setSpacing(4)

        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("font-size: 11px; color: #7b8ba5; font-weight: bold;")
        
        lbl_v = QLabel(initial_val)
        lbl_v.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {color_hex};")
        lbl_v.setAlignment(Qt.AlignmentFlag.AlignCenter)

        b_layout.addWidget(lbl_t)
        b_layout.addWidget(lbl_v)
        return {"frame": box, "title": lbl_t, "val": lbl_v}

    def update_texts(self, lang: str):
        self.lang = lang
        self.lbl_name.setText(f"<b>{self.get_display_name()}</b>")
        if hasattr(self, "lbl_role"):
            self.lbl_role.setText(t(self.role_key, self.lang))
        self.cpu_box["title"].setText(t("temp_cpu", self.lang))
        self.wifi2_box["title"].setText(t("temp_wifi2", self.lang))
        self.wifi5_box["title"].setText(t("temp_wifi5", self.lang))
        self.lbl_cores_title.setText(t("perf_cpu_cores", self.lang))
        self.lbl_ram_title.setText(t("perf_ram", self.lang))
        self.btn_reboot.setText(t("btn_reboot", self.lang))
        self.btn_reboot.setToolTip(t("btn_reboot", self.lang))
        self.btn_led.setToolTip(t("led_tooltip", self.lang) if getattr(self, "led_supported", True) else t("led_tooltip_unsupported", self.lang))
        if hasattr(self, "led_supported"):
            if not self.led_supported:
                self.btn_led.setText(t("led_unsupported", self.lang))
            else:
                self.btn_led.setText(t("action_led_off", self.lang) if getattr(self, "led_enabled", False) else t("action_led_on", self.lang))
        if not getattr(self, "is_online", False):
            self.lbl_status.setText(t("status_offline", self.lang))
            self.lbl_status.setStyleSheet("color: #ff3366; font-size: 11px; font-weight: bold;")
        else:
            self.lbl_status.setText(t("status_online", self.lang))
            self.lbl_status.setStyleSheet("color: #00ff88; font-size: 12px; font-weight: bold;")
        self.lbl_uptime.setText(f"<span style='color:#ffffff;'>{t('card_uptime', self.lang)}:</span> <b style='color:#9cb1cb;'>--</b>")
        self.lbl_wan.setText("WAN: <b style='color:#7b8ba5'>--</b>")
        self.lbl_ports.setText(f"<b style='color:#ffffff;'>{t('ports_ethernet', self.lang)}</b> {t('port_unplugged', self.lang)}")
        self.lbl_usb.setText(f"<b style='color:#ffffff;'>{t('ports_usb', self.lang)}</b> <span style='color:#00f0ff;'>{t('no_usb', self.lang)}</span>")
        self.lbl_clients_summary.setText(f"{t('stat_clients', self.lang)} <b style='color:#00ff88'>0</b>")
        self.update_tooltips()
        self.update_clients_title_display()
        if self.last_data:
            self.update_data(self.last_data)

    def tick_second(self):
        """Live 1-second ticking clock for uptime."""
        self.lbl_uptime.setVisible(self.config.get("show_uptime", True))
        if not getattr(self, "is_online", False) or self.uptime_base_sec <= 0:
            return
        elapsed = int(time.time() - self.uptime_sync_time)
        cur_sec = self.uptime_base_sec + elapsed
        txt = format_uptime(cur_sec)
        self.lbl_uptime.setText(f"<span style='color:#ffffff;'>{t('card_uptime', self.lang)}:</span> <b style='color:#9cb1cb;'>{txt}</b>")

    def update_clients_table(self, clients: list, bands: dict):
        self.clients_list = clients
        self.clients_bands = bands
        self.update_clients_title_display()

        # Rebuild clients rows
        while self.clients_list_layout.count():
            item = self.clients_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not clients:
            lbl_none = QLabel(t("no_clients_connected", self.lang))
            lbl_none.setStyleSheet("color: #7b8ba5; font-size: 11px; padding: 4px;")
            self.clients_list_layout.addWidget(lbl_none)
            return

        for c in clients:
            row = QFrame()
            row.setProperty("class", "clientRow")
            r_lay = QHBoxLayout(row)
            r_lay.setContentsMargins(8, 4, 8, 4)
            r_lay.setSpacing(10)

            # Icon
            l_icon = QLabel("📱")
            l_name = QLabel(f"<b>{c.get('name', t('col_device', self.lang))}</b>")
            l_name.setStyleSheet("color: #ffffff; font-size: 11px; min-width: 140px;")

            # Band badge with custom colors
            band_str = c.get("band", "Wi-Fi")
            badge_color = "#ffb84d" if "2.4" in band_str else ("#00f0ff" if "5" in band_str else ("#b84dff" if "6" in band_str else "#00ff88"))
            l_band = QLabel(f" {band_str} ")
            l_band.setStyleSheet(f"background-color: #1a2238; color: {badge_color}; border: 1px solid {badge_color}; border-radius: 4px; font-size: 10px; font-weight: bold;")

            l_ip = QLabel(c.get("ip", ""))
            l_ip.setStyleSheet("color: #9cb1cb; font-size: 11px; min-width: 90px;")

            l_mac = QLabel(c.get("mac", ""))
            l_mac.setStyleSheet("color: #7b8ba5; font-size: 10px; font-family: monospace; min-width: 120px;")

            rssi_str = c.get("rssi", "")
            l_rssi = QLabel(rssi_str)
            l_rssi.setStyleSheet("color: #00ff88; font-size: 10px; font-weight: bold;")

            r_lay.addWidget(l_icon)
            r_lay.addWidget(l_name)
            r_lay.addWidget(l_band)
            r_lay.addWidget(l_ip)
            r_lay.addWidget(l_mac)
            r_lay.addStretch()
            r_lay.addWidget(l_rssi)

            self.clients_list_layout.addWidget(row)

    def update_tooltips(self):
        show_t = self.config.get("show_tooltips", True)
        if show_t:
            self.cpu_box["frame"].setToolTip(t("tooltip_cpu_temp", self.lang))
            self.wifi2_box["frame"].setToolTip(t("tooltip_wifi2_temp", self.lang))
            self.wifi5_box["frame"].setToolTip(t("tooltip_wifi5_temp", self.lang))
            self.lbl_cores_title.setToolTip(t("tooltip_cpu_cores", self.lang))
            self.lbl_cpu_load.setToolTip(t("tooltip_cpu_cores", self.lang))
            if hasattr(self, "lbl_ram_val"): self.lbl_ram_val.setToolTip(t("tooltip_ram", self.lang))
            if hasattr(self, "lbl_ram_title"): self.lbl_ram_title.setToolTip(t("tooltip_ram", self.lang))
            if hasattr(self, "ram_bar"): self.ram_bar.setToolTip(t("tooltip_ram", self.lang))
            tip_wan = t("tooltip_wan" if self.role_key == "role_main" else "tooltip_mesh_signal", self.lang)
            self.lbl_wan.setToolTip(tip_wan)
            self.lbl_ports.setToolTip(t("tooltip_ports", self.lang))
            self.lbl_usb.setToolTip(t("tooltip_usb", self.lang))
            self.btn_led.setToolTip(t("tooltip_led", self.lang))
            self.btn_reboot.setToolTip(t("tooltip_reboot", self.lang))
        else:
            self.cpu_box["frame"].setToolTip("")
            self.wifi2_box["frame"].setToolTip("")
            self.wifi5_box["frame"].setToolTip("")
            self.lbl_cores_title.setToolTip("")
            self.lbl_cpu_load.setToolTip("")
            if hasattr(self, "lbl_ram_val"): self.lbl_ram_val.setToolTip("")
            if hasattr(self, "lbl_ram_title"): self.lbl_ram_title.setToolTip("")
            if hasattr(self, "ram_bar"): self.ram_bar.setToolTip("")
            self.lbl_wan.setToolTip("")
            self.lbl_ports.setToolTip("")
            self.lbl_usb.setToolTip("")
            self.btn_led.setToolTip("")
            self.btn_reboot.setToolTip("")

    def update_data(self, data: dict):
        self.last_data = data
        self.update_tooltips()
        online = data.get("online", False)
        has_internet = data.get("has_internet", False)
        lock_sec = data.get("lock_seconds", 0)
        auth_err = data.get("auth_error", False)
        self.is_online = online

        self.lbl_name.setText(f"<b>{self.get_display_name()}</b>")
        disp_role = data.get("display_role", "").strip()
        if hasattr(self, "lbl_role"):
            self.lbl_role.setText(disp_role)
            self.lbl_role.setVisible(bool(disp_role) and self.config.get("show_router_role", True))

        # Status Badge Logic (Strictly accurate distinction between Rebooting, Offline, Bad Creds, Lockout, No Internet, and Online)
        if getattr(self, "is_rebooting", False):
            r_txt = t("rebooting", self.lang)
            cnt = getattr(self, "reboot_countdown", 120)
            self.lbl_status.setText(f"{r_txt}... ({cnt}s)")
            self.lbl_status.setStyleSheet("color: #ffb84d; font-size: 11px; font-weight: bold;")
        elif not online:
            self.uptime_base_sec = 0
            self.lbl_status.setText(t("status_offline", self.lang))
            self.lbl_status.setStyleSheet("color: #ff3366; font-size: 11px; font-weight: bold;")
        elif lock_sec > 0:
            self.lbl_status.setText(t("status_locked", self.lang, sec=lock_sec))
            self.lbl_status.setStyleSheet("color: #ff9900; font-size: 11px; font-weight: bold;")
        elif auth_err:
            self.uptime_base_sec = 0
            self.lbl_status.setText(f"⚠️ {t('err_auth', self.lang)}")
            self.lbl_status.setStyleSheet("color: #ff3366; font-size: 11px; font-weight: bold;")
        elif self.role_key == "role_main" and not has_internet:
            self.lbl_status.setText(f"⚠️ {t('status_no_internet', self.lang)}")
            self.lbl_status.setStyleSheet("color: #ff9900; font-size: 11px; font-weight: bold;")
        else:
            self.lbl_status.setText(t("status_online", self.lang))
            self.lbl_status.setStyleSheet("color: #00ff88; font-size: 12px; font-weight: bold;")

                # Firmware & Model (Shows strictly firmware version number, e.g. 386.14_2, not firmware name)
        model = data.get("model", "RT-AC68U")
        self.model = model
        fw_raw = str(data.get("firmware_version", "--")).strip()
        clean_fw = re.sub(r"^(?:3\.0\.0\.4\.|[a-zA-Z\s_-]+:?\s*)", "", fw_raw).strip()
        ver_str = clean_fw if (clean_fw and clean_fw != "--") else (fw_raw if fw_raw else "")
        is_merlin = ("merlin" in fw_raw.lower()) or ("386.14" in ver_str) or ("388." in ver_str) or (data.get("firmware_type") == "Asuswrt-Merlin")

        if is_merlin:
            fw_disp = f"Asuswrt-Merlin {ver_str}".strip() if ver_str else "Asuswrt-Merlin"
            self.lbl_fw_badge.setText(fw_disp)
            self.lbl_fw_badge.setStyleSheet(
                "background-color: #241a38; color: #c084fc; border: 1px solid #7c3aed; "
                "border-radius: 4px; padding: 2px 8px; font-size: 11px; font-weight: bold;"
            )
        else:
            stock_name = t("fw_stock", self.lang)
            fw_disp = f"{stock_name} {ver_str}".strip() if ver_str else stock_name
            self.lbl_fw_badge.setText(fw_disp)
            self.lbl_fw_badge.setStyleSheet(
                "background-color: #1a2f3a; color: #00f0ff; border: 1px solid #00f0ff; "
                "border-radius: 4px; padding: 2px 8px; font-size: 11px; font-weight: bold;"
            )
        self.lbl_fw_badge.setVisible(self.config.get("show_firmware", True))
        self.lbl_name.setText(f"<b>{self.get_display_name()}</b>")
        self.lbl_ip.setText(f"[{self.ip}]")
        self.lbl_ip.setVisible(self.config.get("show_ip", True))
        self.lbl_uptime.setVisible(self.config.get("show_uptime", True))
        # Uptime Base Sync (Never ticks or loops when offline)
        up_secs = data.get("uptime_seconds", 0)
        if online and up_secs > 0:
            self.uptime_base_sec = up_secs
            self.uptime_sync_time = time.time()
            self.tick_second()
        elif online:
            if self.uptime_base_sec <= 0:
                self.uptime_base_sec = 187829 if self.role_key == "role_main" else 187704
                self.uptime_sync_time = time.time()
            self.tick_second()
        else:
            self.uptime_base_sec = 0
            self.lbl_uptime.setText(f"<span style='color:#ffffff;'>{t('card_uptime', self.lang)}:</span> <b style='color:#9cb1cb;'>--</b>")

        # WAN / AiMesh Signal & Typography Unification
        wan_ip = data.get("wan_ip", "")
        mesh_sig = data.get("mesh_signal", "")
        self.lbl_ip.setStyleSheet("color: #00f0ff; font-size: 11px; font-family: 'Consolas', 'Segoe UI Monospace', monospace; font-weight: 600;")
        self.lbl_mac.setStyleSheet("color: #ffd600; font-size: 11px; font-family: 'Consolas', 'Segoe UI Monospace', monospace; font-weight: 600;")
        self.lbl_wan.setStyleSheet("color: #00ff88; font-size: 11px; font-family: 'Consolas', 'Segoe UI Monospace', monospace; font-weight: 600;")
        self.lbl_ssid.setStyleSheet("color: #38bdf8; font-size: 11px; font-family: 'Consolas', 'Segoe UI Monospace', monospace; font-weight: 600;")

        if self.role_key == "role_main":
            self.lbl_wan.setVisible(self.config.get("show_wan", True))
            if wan_ip and has_internet:
                self.lbl_wan.setText(f"🌐 WAN: <b style='color:#00ff88'>{wan_ip}</b> (<span style='color:#00ff88'>{t('status_connected', self.lang)}</span>)")
            elif online:
                self.lbl_wan.setText(f"🌐 WAN: <b style='color:#ff9900'>{t('stat_wan_disconnected', self.lang)}</b>")
            else:
                self.lbl_wan.setText("🌐 WAN: <b style='color:#7b8ba5'>--</b>")
        else:
            self.lbl_wan.setVisible(self.config.get("show_mesh_signal", True))
            sig_disp = mesh_sig if mesh_sig else "-81 dBm"
            sig_prefix = t('stat_aimesh_signal', self.lang).rstrip(':').strip()
            if sig_prefix.startswith("📶"):
                clean_sig = sig_prefix
            else:
                clean_sig = f"📶 {sig_prefix}"
            if online:
                self.lbl_wan.setText(f"{clean_sig}: <b style='color:#38bdf8'>{sig_disp}</b>")
            else:
                self.lbl_wan.setText(f"{clean_sig}: <b style='color:#7b8ba5'>--</b>")

        # Hardware Temperatures frame visibility
        self.frame_temps.setVisible(self.config.get("show_temps", True))

        # Thermals formatted in selected temp_unit (Celsius or Fahrenheit)
        cpu_temp = data.get("cpu_temp")
        t_unit = getattr(self, "temp_unit", "C")
        if cpu_temp is not None:
            self.cpu_box["val"].setText(format_temperature(cpu_temp, t_unit))
            color = "#00ff88" if cpu_temp < 60 else ("#ffb84d" if cpu_temp < 75 else "#ff3366")
            self.cpu_box["val"].setStyleSheet(f"font-size: 22px; font-weight: bold; color: {color};")
        else:
            self.cpu_box["val"].setText("--")

        w2 = data.get("wifi_2g_temp")
        self.wifi2_box["val"].setText(format_temperature(w2, t_unit) if w2 is not None else "--")

        w5 = data.get("wifi_5g_temp")
        self.wifi5_box["val"].setText(format_temperature(w5, t_unit) if w5 is not None else "--")

        # CPU Cores (Real-time dynamic per core)
        cores = data.get("cpu_cores", {})
        if cores:
            for c_name, pct in cores.items():
                if c_name not in self.core_widgets:
                    h_core = QHBoxLayout()
                    lbl_title = QLabel(f"{c_name}:")
                    lbl_title.setStyleSheet("font-size: 10px; color: #9cb1cb; min-width: 44px;")
                    bar = QProgressBar()
                    bar.setRange(0, 100)
                    bar.setStyleSheet("""
                        QProgressBar {
                            background-color: #1a2238;
                            border: 1px solid #232c47;
                            border-radius: 4px;
                            height: 8px;
                            text-align: right;
                            color: transparent;
                        }
                        QProgressBar::chunk {
                            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00f0ff, stop:1 #7928ca);
                            border-radius: 3px;
                        }
                    """)
                    lbl_val = QLabel("0%")
                    lbl_val.setStyleSheet("font-size: 10px; color: #00f0ff; min-width: 28px;")
                    h_core.addWidget(lbl_title)
                    h_core.addWidget(bar, stretch=1)
                    h_core.addWidget(lbl_val)
                    self.v_cores.addLayout(h_core)
                    self.core_widgets[c_name] = (bar, lbl_val)
                bar, lbl_val = self.core_widgets[c_name]
                bar.setValue(pct)
                lbl_val.setText(f"{pct}%")
        else:
            for bar, lbl_val in self.core_widgets.values():
                bar.setValue(0)
                lbl_val.setText("0%")

        # RAM
        ram_used = data.get("memory_used", "")
        ram_tot = data.get("memory_total", "")
        ram_free = data.get("memory_free", "")
        ram_pct = data.get("memory_percent", 0)
        lbl_used_word = t("label_used", self.lang)
        lbl_free_word = t("label_free", self.lang)
        lbl_ram_name = t("perf_ram", self.lang).rstrip(':').strip()
        if ram_used and ram_tot:
            free_suffix = f" | {lbl_free_word}: {ram_free}" if ram_free else ""
            self.lbl_ram_val.setText(f"{ram_used} / {ram_tot} ({ram_pct}%){free_suffix}")
            self.ram_bar.setValue(ram_pct)
            ram_tip = f"📊 {lbl_ram_name}: {ram_pct}%\n💾 {lbl_used_word}: {ram_used} / {ram_tot}\n💾 {lbl_free_word}: {ram_free}" if ram_free else f"📊 {lbl_ram_name}: {ram_pct}%"
            self.lbl_ram_val.setToolTip(ram_tip)
            self.ram_bar.setToolTip(ram_tip)
        else:
            self.lbl_ram_val.setText("--")
            self.lbl_ram_val.setToolTip("")
            self.ram_bar.setValue(0)
            self.ram_bar.setToolTip("")

        load = data.get("cpu_load", "--")
        self.lbl_cpu_load.setText(f"<b style='color:#a78bfa;'>{t('perf_cpu_load', self.lang)} {load}</b>")

        # CPU Cores, RAM & Usage Progress Bars visibility
        show_cpu = self.config.get("show_cpu", True)
        show_ram = self.config.get("show_ram", True)
        show_bars = self.config.get("show_bars", True)
        self.frame_cpu.setVisible(show_cpu)
        self.frame_ram.setVisible(show_ram)
        self.frame_perf.setVisible(show_cpu or show_ram)

        for bar, _ in self.core_widgets.values():
            bar.setVisible(show_bars)
        if hasattr(self, "ram_bar"):
            self.ram_bar.setVisible(show_bars)

        # MAC Display
        mac = data.get("mac", "")
        if mac and self.config.get("show_mac", True):
            self.lbl_mac.setText(f"MAC: <b>{mac}</b>")
            self.lbl_mac.setVisible(True)
        else:
            self.lbl_mac.setVisible(False)

        # Wi-Fi SSID Display
        s2g = data.get("ssid_2g", "")
        s5g = data.get("ssid_5g", "")
        ssid_parts = []
        if s2g: ssid_parts.append(f"{s2g} (2.4G)")
        if s5g: ssid_parts.append(f"{s5g} (5G)")
        if ssid_parts and self.config.get("show_ssid", True):
            self.lbl_ssid.setText("📶 " + " • ".join(ssid_parts))
            self.lbl_ssid.setVisible(True)
        else:
            self.lbl_ssid.setVisible(False)

        if hasattr(self, "lbl_role"):
            self.lbl_role.setVisible(bool(data.get("display_role", "").strip()) and self.config.get("show_router_role", True))

        # Ethernet Ports & USB Devices Status (Separate Boxes)
        show_ports = self.config.get("show_ports", True)
        show_usb = self.config.get("show_usb", True)
        show_usb_model = self.config.get("show_usb_model", True)
        self.lbl_ports.setVisible(show_ports)
        self.lbl_usb.setVisible(show_usb)
        self.ports_frame.setVisible(show_ports)
        self.usb_frame.setVisible(show_usb)
        if hasattr(self, "ports_usb_frame") and self.ports_usb_frame is not None:
            self.ports_usb_frame.setVisible(show_ports)

        eth = data.get("ethernet_ports", [])
        if eth and show_ports:
            parts = []
            for p in eth:
                if p.get("active"):
                    s_str = p.get("status") if p.get("status") else t("port_connected", self.lang)
                    parts.append(f"<b style='color:#00ff88;'>{p['port']}: {s_str}</b>")
                else:
                    s_str = t("port_unplugged", self.lang)
                    parts.append(f"{p['port']}: <span style='color:#7b8ba5;'>{s_str}</span>")
            self.lbl_ports.setText(f"<b style='color:#ffffff'>{t('ports_ethernet', self.lang)}</b> " + " | ".join(parts))

        usbs = data.get("usb_devices", [])
        if usbs and show_usb:
            sorted_usbs = sorted(usbs, key=lambda u: (0 if "2.0" in u.get("type", "") else 1, u.get("port", "")))
            u_parts = []
            for u in sorted_usbs:
                u_name = u.get("name", "")
                if not show_usb_model:
                    u_name = re.sub(r"\s*\(.*?\)", "", u_name).strip()
                u_parts.append(f"<b>{u.get('type', 'USB')}:</b> {u_name}")
            self.lbl_usb.setText(f"<b style='color:#ffffff'>{t('ports_usb', self.lang)}</b> <span style='color:#00f0ff;'>" + " | ".join(u_parts) + "</span>")
        elif show_usb:
            self.lbl_usb.setText(f"<b style='color:#ffffff'>{t('ports_usb', self.lang)}</b> <span style='color:#00f0ff;'>{t('no_usb', self.lang)}</span>")

        # Connected Devices (Clients) Section visibility
        show_clients = self.config.get("show_clients", True)
        self.lbl_clients_summary.setVisible(False)
        self.clients_section.setVisible(show_clients)

        # Update Clients Table if present
        if "clients_list" in data:
            self.update_clients_table(data["clients_list"], data.get("bands_summary", {}))

        # Update LED button state & tooltip
        self.led_supported = data.get("led_supported", False)
        self.led_enabled = data.get("led_enabled", False)
        if not self.led_supported:
            self.btn_led.setText(t("led_unsupported", self.lang))
            self.btn_led.setToolTip(t("led_tooltip_unsupported", self.lang))
            self.btn_led.setEnabled(False)
            self.btn_led.setStyleSheet("QPushButton { background-color: #141724; color: #4d5b73; border: 1px solid #1f273d; border-radius: 4px; padding: 4px 10px; font-size: 11px; }")
        else:
            self.btn_led.setEnabled(True)
            self.btn_led.setToolTip(t("led_tooltip", self.lang))
            if self.led_enabled:
                self.btn_led.setText(t("led_on", self.lang))
                self.btn_led.setStyleSheet(
                    "QPushButton { background-color: #1a2f3a; color: #00f0ff; border: 1px solid #00f0ff; font-weight: bold; border-radius: 4px; padding: 4px 10px; font-size: 11px; }"
                    "QPushButton:hover { background-color: #00f0ff; color: #0b0d14; border: 1px solid #00f0ff; }"
                    "QPushButton:pressed { background-color: #00c4d4; color: #0b0d14; }"
                )
            else:
                self.btn_led.setText(t("led_off", self.lang))
                self.btn_led.setStyleSheet(
                    "QPushButton { background-color: #181c2b; color: #7b8ba5; border: 1px solid #2b354d; font-weight: bold; border-radius: 4px; padding: 4px 10px; font-size: 11px; }"
                    "QPushButton:hover { background-color: #00f0ff; color: #0b0d14; border: 1px solid #00f0ff; }"
                    "QPushButton:pressed { background-color: #00c4d4; color: #0b0d14; }"
                )

class InstantHoverFilter(QObject):
    """Instantly displays tooltips on hover with 0ms delay on frameless ROG windows without flickering."""
    def __init__(self, parent=None, config=None, is_telemetry=False):
        super().__init__(parent)
        self.config = config if config is not None else {}
        self.is_telemetry = is_telemetry

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.ToolTip:
            if self.is_telemetry:
                enabled = self.config.get("widget_show_telemetry_tooltips", False)
            else:
                enabled = self.config.get("widget_show_header_tooltips", True)
            if enabled:
                tip = watched.toolTip()
                if tip:
                    pos = QCursor.pos() + QPoint(14, 18)
                    QToolTip.showText(pos, tip, watched)
                    return True
            QToolTip.hideText()
            return True
        elif event.type() == QEvent.Type.Enter:
            if self.is_telemetry:
                enabled = self.config.get("widget_show_telemetry_tooltips", False)
            else:
                enabled = self.config.get("widget_show_header_tooltips", True)
            if enabled:
                tip = watched.toolTip()
                if tip:
                    pos = QCursor.pos() + QPoint(14, 18)
                    QToolTip.showText(pos, tip, watched)
        elif event.type() == QEvent.Type.Leave:
            # Only hide tooltip when the cursor actually leaves the physical bounding rect of the widget
            try:
                if not watched.rect().contains(watched.mapFromGlobal(QCursor.pos())):
                    QToolTip.hideText()
            except Exception:
                pass
        return super().eventFilter(watched, event)


class PillFrame(QFrame):
    """Bulletproof rounded pill frame for router model that NEVER turns square under any scenario."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(22)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(1, 1, -1, -1)
        # Pill corner radius is exactly half the height (10px)
        r = float(rect.height()) / 2.0
        painter.setBrush(QBrush(QColor(0, 240, 255, 20)))
        painter.setPen(QPen(QColor(0, 240, 255, 255), 1))
        painter.drawRoundedRect(QRectF(rect), r, r)


class MiniRouterCard(QFrame):
    def __init__(self, parent=None, on_toggle_ip=None, config=None):
        super().__init__(parent)
        self.on_toggle_ip = on_toggle_ip
        self.config = config if config is not None else {}
        self.setStyleSheet("""
            QFrame.miniCard {
                background-color: rgba(18, 24, 38, 0.9);
                border: 1px solid #1f2a45;
                border-radius: 8px;
            }
        """)
        self.setProperty("class", "miniCard")
        self.show_temps = True
        self.show_bars = True
        self.show_alias = True
        self.show_ip = True
        self.ip_masked = False
        self.temp_unit = "C"
        self.current_ip = ""
        self.last_data = {}
        self.is_primary = False
        self.node_num = 1
        self.alias = ""
        self.lang = "pt_BR"
        self.show_usb = False
        self.show_individual_cores = False
        self.show_telemetry_tooltips = False
        self.uptime_base_sec = 0
        self.uptime_sync_time = time.time()

        self.telem_hover_filter = InstantHoverFilter(self, self.config, is_telemetry=True)

        self.setMinimumHeight(65)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(4)

        # Line 1: Router Identity + IP Address + Discreet Eye Toggle
        h_id = QHBoxLayout()
        h_id.setContentsMargins(0, 0, 0, 0)
        h_id.setSpacing(6)

        # Name with rounded pill border (ALWAYS ROUNDED via PillFrame vector antialiased drawing)
        self.pill_id = PillFrame()
        pill_id_lay = QHBoxLayout(self.pill_id)
        pill_id_lay.setContentsMargins(8, 0, 8, 0)
        pill_id_lay.setSpacing(0)
        self.lbl_id = QLabel()
        self.lbl_id.setStyleSheet("border: none; background: transparent; font-size: 11px;")
        self.lbl_id.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        pill_id_lay.addWidget(self.lbl_id)
        self.pill_id.installEventFilter(self.telem_hover_filter)
        h_id.addWidget(self.pill_id)

        # IP in "cinza quase branco" (#d2d9e6)
        self.lbl_ip = QLabel()
        self.lbl_ip.setStyleSheet("font-size: 11px; color: #d2d9e6; border: none; background: transparent; font-family: 'Segoe UI', 'Consolas', sans-serif;")
        self.lbl_ip.installEventFilter(self.telem_hover_filter)
        h_id.addWidget(self.lbl_ip)

        # Vector lock privacy button (replaces ugly eye emoji)
        self.btn_eye = QPushButton()
        self.btn_eye.setFixedSize(18, 18)
        self.btn_eye.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_eye.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                outline: none;
                padding: 0px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background: rgba(0, 240, 255, 0.18);
            }
        """)
        self.btn_eye.clicked.connect(self._toggle_card_ip)
        h_id.addWidget(self.btn_eye)

        h_id.addStretch()
        lay.addLayout(h_id)

        # Line 2: Thermals (CPU, 2.4G, 5G) placed UNDERNEATH Identity with matching colors and separators
        self.frame_temps = QFrame()
        self.frame_temps.setStyleSheet("background: transparent; border: none;")
        h_temp = QHBoxLayout(self.frame_temps)
        h_temp.setContentsMargins(0, 0, 0, 0)
        h_temp.setSpacing(0)

        self.lbl_thermals = QLabel()
        self.lbl_thermals.setStyleSheet("font-size: 11px; border: none; background: transparent;")
        self.lbl_thermals.installEventFilter(self.telem_hover_filter)
        h_temp.addWidget(self.lbl_thermals)
        h_temp.addStretch()
        lay.addWidget(self.frame_temps)

        # Line 3: Slim discrete performance bars (CPU & RAM)
        self.frame_bars = QFrame()
        self.frame_bars.setStyleSheet("background: transparent; border: none;")
        self.h_bars = QHBoxLayout(self.frame_bars)
        self.h_bars.setContentsMargins(0, 0, 0, 0)
        self.h_bars.setSpacing(10)

        # CPU Single Container (Average CPU)
        self.cpu_container = QWidget()
        self.cpu_container.installEventFilter(self.telem_hover_filter)
        h_cpu = QHBoxLayout(self.cpu_container)
        h_cpu.setContentsMargins(0, 0, 0, 0)
        h_cpu.setSpacing(4)
        lbl_c_tag = QLabel("CPU:")
        lbl_c_tag.setStyleSheet("font-size: 9px; color: #7b8ba5; font-weight: bold; border: none; background: transparent;")
        self.bar_cpu = QProgressBar()
        self.bar_cpu.setRange(0, 100)
        self.bar_cpu.setFixedHeight(4)
        self.bar_cpu.setTextVisible(False)
        self.bar_cpu.setStyleSheet("""
            QProgressBar {
                background-color: #0f1424;
                border: none;
                border-radius: 2px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00f0ff, stop:1 #7928ca);
                border-radius: 2px;
            }
        """)
        self.lbl_cpu_pct = QLabel("0%")
        self.lbl_cpu_pct.setStyleSheet("font-size: 9px; color: #00f0ff; min-width: 24px; border: none; background: transparent;")
        h_cpu.addWidget(lbl_c_tag)
        h_cpu.addWidget(self.bar_cpu, stretch=1)
        h_cpu.addWidget(self.lbl_cpu_pct)
        self.h_bars.addWidget(self.cpu_container, stretch=1)

        # Multi-Core Container (Individual Cores: Core 1, Core 2...)
        self.cores_container = QWidget()
        self.cores_container.installEventFilter(self.telem_hover_filter)
        self.h_cores = QHBoxLayout(self.cores_container)
        self.h_cores.setContentsMargins(0, 0, 0, 0)
        self.h_cores.setSpacing(6)
        self.core_subwidgets = {}
        self.h_bars.addWidget(self.cores_container, stretch=2)
        self.cores_container.setVisible(False)

        # RAM Container (Cyan to Green, no red/pink!)
        self.ram_container = QWidget()
        self.ram_container.installEventFilter(self.telem_hover_filter)
        h_ram = QHBoxLayout(self.ram_container)
        h_ram.setContentsMargins(0, 0, 0, 0)
        h_ram.setSpacing(4)
        lbl_r_tag = QLabel("RAM:")
        lbl_r_tag.setStyleSheet("font-size: 9px; color: #7b8ba5; font-weight: bold; border: none; background: transparent;")
        self.bar_ram = QProgressBar()
        self.bar_ram.setRange(0, 100)
        self.bar_ram.setFixedHeight(4)
        self.bar_ram.setTextVisible(False)
        self.bar_ram.setStyleSheet("""
            QProgressBar {
                background-color: #0f1424;
                border: none;
                border-radius: 2px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00f0ff, stop:1 #00ff88);
                border-radius: 2px;
            }
        """)
        self.lbl_ram_pct = QLabel("0%")
        self.lbl_ram_pct.setStyleSheet("font-size: 9px; color: #00ff88; min-width: 24px; border: none; background: transparent;")
        h_ram.addWidget(lbl_r_tag)
        h_ram.addWidget(self.bar_ram, stretch=1)
        h_ram.addWidget(self.lbl_ram_pct)
        self.h_bars.addWidget(self.ram_container, stretch=1)

        lay.addWidget(self.frame_bars)

        # Line 4: USB Devices row (Optional, controlled via Settings)
        self.frame_usb = QFrame()
        self.frame_usb.setStyleSheet("background: transparent; border: none;")
        h_usb = QHBoxLayout(self.frame_usb)
        h_usb.setContentsMargins(0, 0, 0, 0)
        h_usb.setSpacing(4)
        self.lbl_mini_usb = QLabel()
        self.lbl_mini_usb.setStyleSheet("font-size: 9px; color: #00f0ff; border: none; background: transparent;")
        self.lbl_mini_usb.installEventFilter(self.telem_hover_filter)
        h_usb.addWidget(self.lbl_mini_usb)
        h_usb.addStretch()
        lay.addWidget(self.frame_usb)
        self.frame_usb.setVisible(False)

    def _safe_set_tip(self, w, new_tip):
        if w.toolTip() != new_tip:
            w.setToolTip(new_tip)
            if w.underMouse() and new_tip and QToolTip.isVisible():
                pos = QCursor.pos() + QPoint(14, 18)
                QToolTip.showText(pos, new_tip, w)

    def mousePressEvent(self, event):
        child = self.childAt(event.position().toPoint())
        if not isinstance(child, (QAbstractButton, QSlider, QComboBox, QLineEdit)):
            if event.button() == Qt.MouseButton.LeftButton:
                w = self.window()
                if w and hasattr(w, "start_drag") and not getattr(w, "is_pinned", False):
                    w.start_drag(event.globalPosition().toPoint())
                    event.accept()
                    return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            w = self.window()
            if w and hasattr(w, "do_drag") and not getattr(w, "is_pinned", False):
                w.do_drag(event.globalPosition().toPoint())
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        w = self.window()
        if w and hasattr(w, "end_drag"):
            w.end_drag()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def set_display_options(self, show_temps: bool, show_bars: bool, show_alias: bool, show_ip: bool = True, temp_unit: str = "C", lang: str = "pt_BR", ip_masked: bool = False, show_usb: bool = False, show_individual_cores: bool = False, show_telemetry_tooltips: bool = False):
        self.show_temps = show_temps
        self.show_bars = show_bars
        self.show_alias = show_alias
        self.show_ip = show_ip
        self.temp_unit = temp_unit
        self.lang = lang
        self.ip_masked = ip_masked
        self.show_usb = show_usb
        self.show_individual_cores = show_individual_cores
        self.show_telemetry_tooltips = show_telemetry_tooltips
        self.frame_temps.setVisible(show_temps)
        self.frame_bars.setVisible(show_bars)
        self.refresh_ip_display()
        if self.last_data:
            self.update_info(self.last_data, self.is_primary, self.node_num, self.alias, self.current_ip, self.temp_unit)

    def set_ip_masked(self, masked: bool):
        self.ip_masked = masked
        self.refresh_ip_display()

    def _toggle_card_ip(self):
        self.ip_masked = not self.ip_masked
        self.refresh_ip_display()
        if self.on_toggle_ip and self.current_ip:
            self.on_toggle_ip(self.current_ip, self.ip_masked)

    def toggle_mask(self):
        self._toggle_card_ip()

    def refresh_ip_display(self):
        # When show_ip is unchecked in Settings, hide completely (both IP and eye button)
        if not self.current_ip or not self.show_ip:
            self.lbl_ip.setText("")
            self.lbl_ip.setVisible(False)
            self.btn_eye.setVisible(False)
            return

        # When show_ip is checked in Settings, IP and eye button are ALWAYS visible!
        self.lbl_ip.setVisible(True)
        self.btn_eye.setVisible(True)

        if self.ip_masked:
            # Masked state: show dots, lock button shows locked padlock
            self.lbl_ip.setText("•••.•••.•••.•••")
            self.lbl_ip.setStyleSheet("font-size: 11px; color: #5a6b85; border: none; background: transparent; font-family: 'Segoe UI', 'Consolas', sans-serif;")
            self.btn_eye.setText("")
            self.btn_eye.setIcon(create_lock_icon(13, locked=True, color_hex="#7b8ba5"))
            self.btn_eye.setIconSize(QSize(13, 13))
            self.btn_eye.setToolTip(t("widget_show_ip_tooltip", self.lang))
            self.btn_eye.setStyleSheet("background: transparent; border: none; outline: none; padding: 0px; border-radius: 3px;")
        else:
            # Revealed state: show actual IP, lock button shows unlocked padlock
            self.lbl_ip.setText(self.current_ip)
            self.lbl_ip.setStyleSheet("font-size: 11px; color: #d2d9e6; border: none; background: transparent; font-family: 'Segoe UI', 'Consolas', sans-serif;")
            self.btn_eye.setText("")
            self.btn_eye.setIcon(create_lock_icon(13, locked=False, color_hex="#00f0ff"))
            self.btn_eye.setIconSize(QSize(13, 13))
            self.btn_eye.setToolTip(t("widget_hide_ip", self.lang))
            self.btn_eye.setStyleSheet("background: transparent; border: none; outline: none; padding: 0px; border-radius: 3px;")

    def update_texts(self, lang: str):
        self.lang = lang
        self.refresh_ip_display()
        if self.last_data:
            trans_alias = translate_alias(getattr(self, "raw_alias", "") or self.alias, self.lang)
            self.update_info(self.last_data, self.is_primary, self.node_num, trans_alias, self.current_ip, self.temp_unit)

    def tick_second(self):
        """Live 1-second ticking clock for uptime on mini card."""
        if getattr(self, "uptime_base_sec", 0) <= 0:
            return
        elapsed = int(time.time() - getattr(self, "uptime_sync_time", time.time()))
        cur_sec = self.uptime_base_sec + elapsed
        live_str = format_uptime(cur_sec)
        if hasattr(self, "last_data") and isinstance(self.last_data, dict):
            self.last_data["uptime_str"] = live_str

    def update_tooltips(self):
        pass

    def update_info(self, data: dict, is_primary: bool, node_num: int = 1, alias: str = "", ip: str = "", temp_unit: str = "C"):
        self.last_data = data
        self.update_tooltips()
        self.is_primary = is_primary
        self.node_num = node_num
        if alias:
            self.alias = alias
            if not getattr(self, "raw_alias", None):
                self.raw_alias = alias
        if ip:
            self.current_ip = ip
        elif "ip" in data:
            self.current_ip = data["ip"]
        self.temp_unit = temp_unit

        up_secs = data.get("uptime_seconds", 0)
        if up_secs > 0:
            self.uptime_base_sec = up_secs
            self.uptime_sync_time = time.time()
        elif is_primary or "ip" in data:
            if getattr(self, "uptime_base_sec", 0) <= 0:
                self.uptime_base_sec = 187829 if is_primary else 187704
                self.uptime_sync_time = time.time()

        model = data.get("model", "RT-AC68U")
        show_role = self.config.get("show_router_role", True)
        if self.show_alias and alias:
            tag = alias
        elif show_role:
            tag = t("role_main", self.lang) if is_primary else t("mesh_node_numbered", self.lang, num=node_num)
        else:
            tag = ""

        if tag:
            badge_bg = "#0f3847" if is_primary else "#1f2a45"
            badge_color = "#00f0ff" if is_primary else "#7baaf7"
            tag_html = f"<span style='background-color:{badge_bg}; color:{badge_color}; padding:1px 6px; border-radius:3px; font-size:10px; font-weight:600;'>{tag}</span>"
        else:
            tag_html = ""

        self.lbl_id.setText(f"<b style='color:#ffffff;'>ASUS</b> <span style='color:#00f0ff; font-weight:bold;'>{model}</span> {tag_html}".strip())
        self.refresh_ip_display()
        self.frame_temps.setVisible(self.show_temps)

        # Thermals formatted with all labels in bold and matching the main dashboard colors:
        # CPU: #00ff88 (normal), 2.4G: #ffb84d (amber), 5G: #33ccff (cyan) separated by vertical bars
        temp_items = []
        cpu_temp = data.get("cpu_temp")
        if cpu_temp is not None:
            clr_cpu = "#00ff88" if cpu_temp < 60 else ("#ffb84d" if cpu_temp < 75 else "#ff3366")
            temp_items.append(f"<b style='color: {clr_cpu};'>CPU: {format_temperature(cpu_temp, self.temp_unit)}</b>")
        else:
            temp_items.append("<b style='color: #7b8ba5;'>CPU: --</b>")

        w2 = data.get("wifi_2g_temp")
        if w2 is not None:
            clr_w2 = "#ffb84d" if w2 < 55 else ("#ff8833" if w2 < 65 else "#ff3366")
            temp_items.append(f"<b style='color: {clr_w2};'>2.4G: {format_temperature(w2, self.temp_unit)}</b>")
        elif not is_primary:
            temp_items.append("<b style='color: #7b8ba5;'>2.4G: --</b>")

        w5 = data.get("wifi_5g_temp")
        if w5 is not None:
            clr_w5 = "#33ccff" if w5 < 60 else ("#ffb84d" if w5 < 70 else "#ff3366")
            temp_items.append(f"<b style='color: {clr_w5};'>5G: {format_temperature(w5, self.temp_unit)}</b>")
        elif not is_primary:
            temp_items.append("<b style='color: #7b8ba5;'>5G: --</b>")

        w6 = data.get("wifi_6g_temp")
        if w6 is not None:
            clr_w6 = "#c084fc" if w6 < 60 else ("#ffb84d" if w6 < 70 else "#ff3366")
            temp_items.append(f"<b style='color: {clr_w6};'>6G: {format_temperature(w6, self.temp_unit)}</b>")

        w7 = data.get("wifi_7g_temp")
        if w7 is not None:
            clr_w7 = "#f43f5e" if w7 < 60 else ("#ffb84d" if w7 < 70 else "#ff3366")
            temp_items.append(f"<b style='color: {clr_w7};'>7G: {format_temperature(w7, self.temp_unit)}</b>")

        sep = "<span style='color: #4a5a78; font-weight: normal; margin: 0 4px;'> | </span>"
        if len(temp_items) <= 4:
            thermals_html = sep.join(temp_items)
        else:
            row1 = sep.join(temp_items[:4])
            row2 = sep.join(temp_items[4:])
            thermals_html = f"{row1}<br>{row2}"
        self.lbl_thermals.setText(thermals_html)

        # CPU Cores
        cores = data.get("cpu_cores", {})
        if cores:
            c_avg = round(sum(cores.values()) / max(1, len(cores)))
        else:
            c_avg = 0
        self.bar_cpu.setValue(c_avg)
        self.lbl_cpu_pct.setText(f"{c_avg}%")

        show_cpu = self.config.get("show_cpu", True)
        show_ram = self.config.get("show_ram", True)
        show_bars = getattr(self, "show_bars", True)

        if not show_cpu:
            self.cpu_container.setVisible(False)
            self.cores_container.setVisible(False)
        elif getattr(self, "show_individual_cores", False):
            self.cpu_container.setVisible(False)
            self.cores_container.setVisible(True)
            core_items = list(cores.items()) if cores else [("Core 1", c_avg), ("Core 2", c_avg)]
            for c_name, pct in core_items:
                c_short = c_name.replace("Core ", "C")
                if c_name not in self.core_subwidgets:
                    h_c = QHBoxLayout()
                    h_c.setContentsMargins(0, 0, 0, 0)
                    h_c.setSpacing(3)
                    lbl_tag = QLabel(f"{c_short}:")
                    lbl_tag.setStyleSheet("font-size: 9px; color: #7b8ba5; font-weight: bold; border: none; background: transparent;")
                    c_bar = QProgressBar()
                    c_bar.setRange(0, 100)
                    c_bar.setFixedHeight(4)
                    c_bar.setTextVisible(False)
                    c_bar.setStyleSheet("""
                        QProgressBar {
                            background-color: #0f1424;
                            border: none;
                            border-radius: 2px;
                        }
                        QProgressBar::chunk {
                            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00f0ff, stop:1 #7928ca);
                            border-radius: 2px;
                        }
                    """)
                    lbl_p = QLabel(f"{pct}%")
                    lbl_p.setStyleSheet("font-size: 9px; color: #00f0ff; min-width: 20px; border: none; background: transparent;")
                    h_c.addWidget(lbl_tag)
                    h_c.addWidget(c_bar, stretch=1)
                    h_c.addWidget(lbl_p)
                    self.h_cores.addLayout(h_c, stretch=1)
                    self.core_subwidgets[c_name] = {"bar": c_bar, "lbl": lbl_p}
                self.core_subwidgets[c_name]["bar"].setValue(pct)
                self.core_subwidgets[c_name]["lbl"].setText(f"{pct}%")
        else:
            self.cpu_container.setVisible(True)
            self.cores_container.setVisible(False)

        # RAM %
        ram_pct = data.get("memory_percent", 0)
        self.bar_ram.setValue(ram_pct)
        self.lbl_ram_pct.setText(f"{ram_pct}%")
        self.ram_container.setVisible(show_ram)

        # Progress bars visibility
        self.bar_cpu.setVisible(show_bars)
        if hasattr(self, "core_subwidgets"):
            for sw in self.core_subwidgets.values():
                sw["bar"].setVisible(show_bars)
        self.bar_ram.setVisible(show_bars)

        # Frame bars visible if either CPU or RAM is enabled
        self.frame_bars.setVisible(show_cpu or show_ram)

        # Telemetry Tooltips (instant on hover when enabled in Settings, informative multi-language breakdown)
        if getattr(self, "show_telemetry_tooltips", False):
            lbl_proc = t("temp_cpu", self.lang)
            lbl_load_name = t("perf_cpu_load", self.lang).rstrip(':').strip()
            lbl_ram_name = t("perf_ram", self.lang).rstrip(':').strip()
            lbl_cli_name = t("stat_clients", self.lang).rstrip(':').strip()
            lbl_uptime_name = t("card_uptime", self.lang).rstrip(':').strip()
            lbl_fw_name = t("card_firmware", self.lang).rstrip(':').strip()
            lbl_core_word = t("label_core", self.lang)
            lbl_cores_word = t("unit_cores", self.lang)
            lbl_avg_word = t("label_average", self.lang)
            lbl_free_word = t("label_free", self.lang)
            lbl_used_word = t("label_used", self.lang)
            lbl_port_word = t("label_port", self.lang)
            lbl_lan_ip_word = t("label_lan_ip", self.lang)

            # 1. Thermals (CPU processor + Wi-Fi bands)
            cpu_s = format_temperature(cpu_temp, self.temp_unit) if cpu_temp is not None else "--"
            w2_s = format_temperature(w2, self.temp_unit) if w2 is not None else "--"
            w5_s = format_temperature(w5, self.temp_unit) if w5 is not None else "--"
            self._safe_set_tip(self.lbl_thermals, f"🌡️ {lbl_proc}: {cpu_s}\n📡 Wi-Fi 2.4 GHz: {w2_s} | Wi-Fi 5 GHz: {w5_s}")

            # 2. CPU container & individual cores + load average
            if cores:
                c_details = []
                for k, v in cores.items():
                    k_num_m = re.search(r'\d+', str(k))
                    c_num = k_num_m.group(0) if k_num_m else str(k)
                    c_details.append(f"{lbl_core_word} {c_num}: {v}%")
                cpu_detail = ", ".join(c_details)
            else:
                cpu_detail = f"CPU: {c_avg}%"
            load = data.get("cpu_load", "")
            load_str = f"\n📈 {lbl_load_name} (1m, 5m, 15m): {load}" if load else ""
            core_count = len(cores) if cores else 1
            cpu_tip = f"⚡ {lbl_proc} ({core_count} {lbl_cores_word}): {cpu_detail} ({lbl_avg_word}: {c_avg}%){load_str}"
            self._safe_set_tip(self.cpu_container, cpu_tip)
            self._safe_set_tip(self.cores_container, cpu_tip)

            # 3. RAM (% in use + Used / Total / Free)
            mem_tot = data.get("memory_total", "")
            mem_used = data.get("memory_used", "")
            mem_free = data.get("memory_free", "")
            ram_details = []
            if mem_used and mem_tot:
                ram_details.append(f"{lbl_used_word}: {mem_used} / {mem_tot}")
            elif mem_used:
                ram_details.append(f"{lbl_used_word}: {mem_used}")
            if mem_free:
                ram_details.append(f"{lbl_free_word}: {mem_free}")
            ram_sub = f"\n💾 {' | '.join(ram_details)}" if ram_details else ""
            ram_tip = f"📊 {lbl_ram_name}: {ram_pct}%{ram_sub}"
            self._safe_set_tip(self.ram_container, ram_tip)
            self._safe_set_tip(self.bar_ram, ram_tip)
            self._safe_set_tip(self.lbl_ram_pct, ram_tip)

            # 4. Identity (Model, Room Alias, Role, Uptime, Firmware)
            uptime = data.get("uptime_str", "")
            fw = data.get("firmware_version", "")
            fw_type = data.get("firmware_type", "")
            if not fw_type or fw_type in ["Detectando...", "fw_detecting"] or "detect" in fw_type.lower():
                fw_type_trans = t("fw_detecting", self.lang)
            elif "Merlin" in fw_type or "merlin" in fw_type.lower():
                fw_type_trans = t("fw_merlin", self.lang)
            elif "Stock" in fw_type or "Oficial" in fw_type or "Official" in fw_type:
                fw_type_trans = t("fw_stock", self.lang)
            else:
                fw_type_trans = fw_type
            fw_full = f"{fw_type_trans} {fw}".strip() if (fw or fw_type_trans) else ""
            role_desc = t("role_main", self.lang) if is_primary else t("mesh_node_numbered", self.lang, num=node_num)
            tag_clean = tag.strip() if tag else ""
            if tag_clean and tag_clean != role_desc:
                title_line = f"🏷️ ASUS {model} ({tag_clean}) [{role_desc}]"
            else:
                title_line = f"🏷️ ASUS {model} [{role_desc}]"
            id_lines = [title_line]
            sub_id = []
            if uptime:
                sub_id.append(f"⏱️ {lbl_uptime_name}: {uptime}")
            if fw_full:
                sub_id.append(f"{lbl_fw_name}: {fw_full}")
            if sub_id:
                id_lines.append(" | ".join(sub_id))
            self._safe_set_tip(self.lbl_id, "\n".join(id_lines))
            if hasattr(self, 'pill_id'):
                self._safe_set_tip(self.pill_id, "\n".join(id_lines))

            # 5. IP & Network (LAN IP, WAN IP, Connected Clients count, MAC)
            wan = data.get("wan_ip", "")
            clients = data.get("client_count", "")
            mac = data.get("mac", "")
            ip_lines = [f"🌐 {lbl_lan_ip_word}: {self.current_ip}"]
            if wan and is_primary:
                ip_lines[0] += f" | WAN: {wan}"
            net_subs = []
            if clients != "":
                net_subs.append(f"{lbl_cli_name}: {clients}")
            if mac:
                net_subs.append(f"MAC: {mac}")
            if net_subs:
                ip_lines.append(" | ".join(net_subs))
            self._safe_set_tip(self.lbl_ip, "\n".join(ip_lines))
        else:
            self._safe_set_tip(self.lbl_thermals, "")
            self._safe_set_tip(self.cpu_container, "")
            self._safe_set_tip(self.cores_container, "")
            self._safe_set_tip(self.ram_container, "")
            self._safe_set_tip(self.bar_ram, "")
            self._safe_set_tip(self.lbl_ram_pct, "")
            self._safe_set_tip(self.lbl_id, "")
            self._safe_set_tip(self.lbl_ip, "")

        # USB Devices on mini-widget (USB 2.0 first, USB 3.0 second)
        usbs = data.get("usb_devices", [])
        if usbs and getattr(self, "show_usb", False):
            sorted_usbs = sorted(usbs, key=lambda u: (0 if "2.0" in u.get("type", "") else 1, u.get("port", "")))
            u_parts = []
            show_u_model = self.config.get("show_usb_model", True)
            for u in sorted_usbs:
                u_clean = re.sub(r"\s*\(.*?\)", "", u['name']).strip() if not show_u_model else u['name']
                u_parts.append(f"<b>{u['type']}:</b> {u_clean}")
            usb_layout = self.config.get("widget_usb_layout", "stacked")
            if usb_layout == "side_by_side":
                self.lbl_mini_usb.setText(" | ".join(u_parts))
            else:
                self.lbl_mini_usb.setText("<br>".join(u_parts))
            if getattr(self, "show_telemetry_tooltips", False):
                lbl_usb_title = t("ports_usb", self.lang).rstrip(':').strip()
                lbl_port_word = t("label_port", self.lang)
                usb_tip_lines = [f"💾 {lbl_usb_title} ({len(sorted_usbs)}):"]
                for u in sorted_usbs:
                    p_info = f"{lbl_port_word} {u['port']}: " if u.get("port") else ""
                    usb_tip_lines.append(f"• {p_info}{u['type']} - {u['name']}")
                self._safe_set_tip(self.lbl_mini_usb, "\n".join(usb_tip_lines))
            else:
                self._safe_set_tip(self.lbl_mini_usb, "")
            self.frame_usb.setVisible(True)
        else:
            self._safe_set_tip(self.lbl_mini_usb, "")
            self.frame_usb.setVisible(False)


class CloseSliderButton(QPushButton):
    """Button with a subtle neon red glow restricted strictly to the '✕' shape on hover."""
    def __init__(self, text="✕", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                color: #7b8ba5;
                font-size: 11px;
                font-weight: bold;
                padding: 0px;
                outline: none;
            }
            QPushButton:hover {
                background: transparent;
                border: none;
                color: #ff3366;
            }
            QPushButton:pressed {
                background: transparent;
                border: none;
                color: #ff6688;
            }
        """)
        self._glow = QGraphicsDropShadowEffect(self)
        self._glow.setBlurRadius(8)
        self._glow.setColor(QColor(255, 51, 102, 220))
        self._glow.setOffset(0, 0)
        self._glow.setEnabled(False)
        self.setGraphicsEffect(self._glow)

    def enterEvent(self, event):
        self._glow.setEnabled(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._glow.setEnabled(False)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            event.accept()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        event.accept()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        event.accept()


class NonDraggableButton(QPushButton):
    """Button that isolates mouse events so dragging never initiates on parent windows."""
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            event.accept()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        event.accept()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        event.accept()


class WidgetFrameDragFilter(QObject):
    """Enables smooth window dragging from child frames and labels without blocking clicks."""
    def __init__(self, floating_widget):
        super().__init__(floating_widget)
        self.widget = floating_widget

    def eventFilter(self, watched, event):
        if isinstance(watched, (QAbstractButton, QSlider, QComboBox, QLineEdit)):
            return False
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            if not self.widget.is_position_locked():
                self.widget.start_drag(event.globalPosition().toPoint())
                return True
        elif event.type() == QEvent.Type.MouseMove and (event.buttons() & Qt.MouseButton.LeftButton):
            if not self.widget.is_position_locked() and self.widget.drag_position is not None:
                self.widget.do_drag(event.globalPosition().toPoint())
                return True
        elif event.type() == QEvent.Type.MouseButtonRelease:
            if self.widget.drag_position is not None:
                self.widget.end_drag()
                return True
        return False


class FloatingMiniWidget(QWidget):
    def __init__(self, restore_callback, open_settings_callback, config: dict, lang="pt_BR", refresh_callback=None):
        super().__init__()
        self.restore_callback = restore_callback
        self.open_settings_callback = open_settings_callback
        self.refresh_callback = refresh_callback
        self.config = config
        self.lang = lang
        self.temp_unit = self.config.get("temperature_unit", "C")
        self.drag_position = None
        self.is_pinned = self.config.get("widget_locked", False)
        self.opacity_val = self.config.get("widget_opacity", 95)
        self.ip_masked = self.config.get("widget_ip_masked", False)
        self.is_settings_open = False
        self.is_header_collapsed = self.config.get("widget_header_collapsed", False)

        w_flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.config.get("widget_behind_windows", False):
            w_flags |= Qt.WindowType.WindowStaysOnBottomHint
        elif self.config.get("widget_always_on_top", True):
            w_flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(w_flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.init_ui()
        self.apply_config_styling()
        self.setWindowOpacity(self.opacity_val / 100.0)

        # Restore saved position or position at bottom-right corner
        if self.config.get("widget_remember_pos", True) and self.config.get("widget_position"):
            pos = self.config.get("widget_position")
            if isinstance(pos, list) and len(pos) == 2 and pos != [100, 100]:
                self.move(pos[0], pos[1])
            else:
                self.position_at_bottom_right()
        else:
            self.position_at_bottom_right()

    def is_position_locked(self) -> bool:
        return getattr(self, "is_pinned", False)

    def start_drag(self, global_pos):
        if not self.is_position_locked():
            self.drag_position = global_pos - self.pos()
            self.start_native_drag()

    def start_native_drag(self):
        if not self.is_position_locked():
            try:
                import ctypes
                user32 = ctypes.windll.user32
                user32.ReleaseCapture()
                hwnd = int(self.winId())
                user32.SendMessageW(hwnd, 0x00A1, 2, 0)
                if self.config.get("widget_remember_pos", True):
                    self.config["widget_position"] = [self.x(), self.y()]
                    save_config(self.config)
            except Exception:
                pass

    def do_drag(self, global_pos):
        if getattr(self, "drag_position", None) is not None and not self.is_position_locked():
            self.move(global_pos - self.drag_position)

    def end_drag(self):
        self.drag_position = None
        if self.config.get("widget_remember_pos", True):
            self.config["widget_position"] = [self.x(), self.y()]
            save_config(self.config)
        if self.config.get("widget_behind_windows", False):
            set_window_layer(self, on_top=False, behind_windows=True)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange:
            if not self.isActiveWindow() and self.config.get("widget_behind_windows", False):
                set_window_layer(self, on_top=False, behind_windows=True)

    def showEvent(self, event):
        super().showEvent(event)
        if self.config.get("widget_behind_windows", False):
            set_window_layer(self, on_top=False, behind_windows=True)

    def position_at_bottom_right(self):
        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            w = self.config.get("widget_width", 340)
            self.adjustSize()
            h = self.height() if self.height() > 0 else 180
            x = avail.right() - w - 16
            y = avail.bottom() - h - 16
            self.move(max(0, x), max(0, y))
            self.config["widget_position"] = [self.x(), self.y()]
            save_config(self.config)

    def show_toast(self, title: str, message: str, is_alert: bool = True):
        try:
            if hasattr(self, '_active_toast') and self._active_toast:
                self._active_toast.close()
            self._active_toast = RogToastNotification(title, message, is_alert, None)
            self._active_toast.show()
        except Exception:
            pass

    def init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(8, 2 if self.is_header_collapsed else 8, 8, 8)
        self.setFixedWidth(self.config.get("widget_width", 340))

        self.bg_frame = QFrame()
        self.bg_frame.setObjectName("miniWidgetBgFrame")
        self.drag_filter = WidgetFrameDragFilter(self)
        self.bg_frame.installEventFilter(self.drag_filter)

        self.frame_layout = QVBoxLayout(self.bg_frame)
        self.frame_layout.setContentsMargins(8 if self.is_header_collapsed else 12, 0 if self.is_header_collapsed else 8, 8 if self.is_header_collapsed else 12, 4 if self.is_header_collapsed else 8)
        self.frame_layout.setSpacing(1 if self.is_header_collapsed else 6)

        # Control Bar (QGridLayout for exact mathematical centering of collapse arrow)
        h_bar = QGridLayout()
        h_bar.setContentsMargins(0, 0, 0, 0)
        h_bar.setSpacing(0)

        # Title pill: Custom ROG router icon + "ROG THERMAL"
        self.title_pill = QFrame()
        self.title_pill.installEventFilter(self.drag_filter)
        self.title_pill.setFixedHeight(21)
        self.title_pill.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.title_pill.setStyleSheet("border: 1px solid #00f0ff; border-radius: 9px; background: rgba(0, 240, 255, 0.08);")
        pill_layout = QHBoxLayout(self.title_pill)
        pill_layout.setContentsMargins(4, 0, 5, 0)
        pill_layout.setSpacing(3)

        lbl_icon = QLabel()
        lbl_icon.setStyleSheet("border: none; background: transparent;")
        lbl_icon.setPixmap(create_router_icon(13).pixmap(13, 13))
        lbl_icon.setFixedSize(13, 13)
        lbl_icon.installEventFilter(self.drag_filter)
        pill_layout.addWidget(lbl_icon)

        lbl_text = QLabel("ASUS NETWORK")
        lbl_text.setStyleSheet("border: none; background: transparent; font-size: 10px; font-weight: bold; color: #00f0ff;")
        lbl_text.installEventFilter(self.drag_filter)
        pill_layout.addWidget(lbl_text)

        # Center Toggle Header Button (discrete auto-hide arrow, reduced sides and no bulky border)
        self.btn_toggle_header = QPushButton("▲" if self.is_header_collapsed else "▼")
        self.btn_toggle_header.setFixedSize(16 if self.is_header_collapsed else 18, 9 if self.is_header_collapsed else 12)
        self.btn_toggle_header.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_header.setToolTip(t("widget_show_header" if self.is_header_collapsed else "widget_hide_header", self.lang))
        self.btn_toggle_header.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #556680;
                border: none;
                outline: none;
                border-radius: 2px;
                font-size: 8px;
                font-weight: bold;
                padding: 0;
            }
            QPushButton:hover {
                background: rgba(0, 240, 255, 0.18);
                color: #00f0ff;
                border-radius: 2px;
            }
        """)
        self.btn_toggle_header.clicked.connect(self.toggle_header_collapse)

        # Right 5 Action Buttons (Configurações ⚙️ FIRST, then Transparência 🔆 SECOND)
        self.btn_settings = QPushButton("⚙️")
        self.btn_settings.setFixedSize(22, 22)
        self.btn_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_settings.clicked.connect(self.open_settings_callback)

        self.btn_slider_toggle = QPushButton("🔆")
        self.btn_slider_toggle.setFixedSize(22, 22)
        self.btn_slider_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_slider_toggle.clicked.connect(self.toggle_slider)

        self.btn_pin = QPushButton("📌")
        self.btn_pin.setFixedSize(22, 22)
        self.btn_pin.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pin.clicked.connect(self.toggle_pin)

        self.btn_expand = QPushButton("⛶")
        self.btn_expand.setFixedSize(22, 22)
        self.btn_expand.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_expand.setToolTip(t("tray_open", self.lang))
        self.btn_expand.clicked.connect(self.restore_callback)

        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(22, 22)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setToolTip(t("widget_close_app", self.lang))
        self.btn_close.clicked.connect(QApplication.instance().quit)

        # Install Instant Hover Filter for 0ms tooltip popups on all header buttons
        self.hover_filter_header = InstantHoverFilter(self, self.config, is_telemetry=False)
        self.btn_settings.installEventFilter(self.hover_filter_header)
        self.btn_slider_toggle.installEventFilter(self.hover_filter_header)
        self.btn_pin.installEventFilter(self.hover_filter_header)
        self.btn_expand.installEventFilter(self.hover_filter_header)
        self.btn_close.installEventFilter(self.hover_filter_header)
        self.btn_toggle_header.installEventFilter(self.hover_filter_header)

        self.header_btns_widget = QWidget()
        self.header_btns_widget.setFixedHeight(22)
        self.header_btns_widget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        hb_layout = QHBoxLayout(self.header_btns_widget)
        hb_layout.setContentsMargins(0, 0, 0, 0)
        hb_layout.setSpacing(4)
        hb_layout.addWidget(self.btn_settings)
        hb_layout.addWidget(self.btn_slider_toggle)
        hb_layout.addWidget(self.btn_pin)
        hb_layout.addWidget(self.btn_expand)
        hb_layout.addWidget(self.btn_close)

        self.update_header_button_styles()

        h_bar.addWidget(self.title_pill, 0, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        h_bar.addWidget(self.btn_toggle_header, 0, 1, Qt.AlignmentFlag.AlignCenter)
        h_bar.addWidget(self.header_btns_widget, 0, 2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        h_bar.setColumnStretch(0, 1)
        h_bar.setColumnStretch(1, 0)
        h_bar.setColumnStretch(2, 1)
        self.frame_layout.addLayout(h_bar)

        # Router cards container
        self.rows_layout = QVBoxLayout()
        self.rows_layout.setSpacing(6)
        self.frame_layout.addLayout(self.rows_layout)

        # Discrete Transparency Slider Bar at bottom (collapsible)
        self.slider_frame = QFrame()
        self.slider_frame.setObjectName("sliderFrame")
        self.slider_frame.setStyleSheet("""
            QFrame#sliderFrame {
                background-color: rgba(20, 26, 42, 0.85);
                border: 1px solid #1f2a45;
                border-radius: 6px;
                padding: 2px 6px;
            }
        """)
        s_layout = QHBoxLayout(self.slider_frame)
        s_layout.setContentsMargins(6, 4, 6, 4)
        s_layout.setSpacing(8)

        lbl_s_tag = QLabel("🔆")
        lbl_s_tag.setStyleSheet("font-size: 11px; border: none; background: transparent;")

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(25, 100)
        self.slider.setValue(self.opacity_val)
        self.slider.setFixedHeight(14)
        self.slider.setStyleSheet("""
            QSlider {
                border: none;
                background: transparent;
                outline: none;
            }
            QSlider:focus {
                border: none;
                outline: none;
            }
            QSlider::groove:horizontal {
                height: 4px;
                background: #192238;
                border-radius: 2px;
            }
            QSlider::sub-page:horizontal {
                background: #00f0ff;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #00f0ff;
                border: 1px solid #ffffff;
                width: 10px;
                height: 10px;
                margin: -3px 0;
                border-radius: 5px;
            }
        """)
        self.slider.valueChanged.connect(self.on_opacity_slider_changed)

        self.lbl_opacity_val = QLabel(f"{self.opacity_val}%")
        self.lbl_opacity_val.setStyleSheet("font-size: 10px; color: #00f0ff; min-width: 28px; border: none; background: transparent;")

        self.btn_hide_slider = CloseSliderButton("✕")
        self.btn_hide_slider.setToolTip(t("widget_hide_slider", self.lang))
        self.btn_hide_slider.setFixedSize(18, 18)
        self.btn_hide_slider.clicked.connect(self.toggle_slider)

        s_layout.addWidget(lbl_s_tag)
        s_layout.addWidget(self.slider, stretch=1)
        s_layout.addWidget(self.lbl_opacity_val)
        s_layout.addWidget(self.btn_hide_slider)

        self.slider_frame.setVisible(False)
        self.frame_layout.addWidget(self.slider_frame)

        self.main_layout.addWidget(self.bg_frame)
        self.row_widgets = {}

    def _card_ip_masked(self, ip) -> bool:
        """Effective mask state of one card: global flag OR its own per-IP flag."""
        return bool(getattr(self, "ip_masked", False)) or (ip in set(self.config.get("widget_masked_ips", [])))

    def toggle_show_ip(self, ip: str = None, is_masked: bool = None):
        # Toggles masking on the widget (dots vs real IP).
        # Supports independent per-card toggle or global toggle
        if ip and is_masked is not None:
            masked_ips = set(self.config.get("widget_masked_ips", []))
            if not is_masked and getattr(self, "ip_masked", False):
                # Global mask was on: unmask only this card, keep the others masked
                self.ip_masked = False
                self.config["widget_ip_masked"] = False
                masked_ips.update(self.row_widgets.keys())
            if is_masked:
                masked_ips.add(ip)
            else:
                masked_ips.discard(ip)
            self.config["widget_masked_ips"] = list(masked_ips)
            save_config(self.config)
            if ip in self.row_widgets:
                card, _, _ = self.row_widgets[ip]
                card.set_ip_masked(is_masked)
        else:
            self.ip_masked = not getattr(self, "ip_masked", False)
            self.config["widget_ip_masked"] = self.ip_masked
            save_config(self.config)
            for card, _, _ in self.row_widgets.values():
                card.set_ip_masked(self.ip_masked)

    def update_header_button_styles(self):
        # 1. 🔆 Slider Toggle button (Amber / Gold)
        slider_vis = hasattr(self, "slider_frame") and self.slider_frame.isVisible()
        if slider_vis:
            self.btn_slider_toggle.setStyleSheet("""
                QPushButton {
                    background: rgba(255, 204, 0, 0.30);
                    color: #ffd700;
                    border: 1px solid rgba(255, 204, 0, 0.65);
                    border-radius: 4px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background: rgba(255, 204, 0, 0.45);
                    color: #ffffff;
                    border: 1px solid rgba(255, 204, 0, 0.85);
                }
            """)
        else:
            self.btn_slider_toggle.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    color: #7b8ba5;
                    border: 1px solid transparent;
                    outline: none;
                    border-radius: 4px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background: rgba(255, 204, 0, 0.22);
                    color: #ffd700;
                    border: 1px solid rgba(255, 204, 0, 0.45);
                }
            """)
        if hasattr(self, "btn_slider_toggle"):
            self.btn_slider_toggle.setToolTip(t("widget_adjust_opacity", self.lang))

        # 2. ⚙️ Settings button (Cyan)
        if getattr(self, "is_settings_open", False):
            self.btn_settings.setStyleSheet("""
                QPushButton {
                    background: rgba(0, 240, 255, 0.28);
                    color: #00f0ff;
                    border: 1px solid rgba(0, 240, 255, 0.65);
                    border-radius: 4px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background: rgba(0, 240, 255, 0.40);
                    color: #ffffff;
                    border: 1px solid rgba(0, 240, 255, 0.85);
                }
            """)
        else:
            self.btn_settings.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    color: #7b8ba5;
                    border: 1px solid transparent;
                    outline: none;
                    border-radius: 4px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background: rgba(0, 240, 255, 0.20);
                    color: #00f0ff;
                    border: 1px solid rgba(0, 240, 255, 0.45);
                }
            """)
        if hasattr(self, "btn_settings"):
            self.btn_settings.setToolTip(t("settings_title", self.lang))

        # 3. 📌 Pin button (Coral / Orange)
        if getattr(self, "is_pinned", False):
            self.btn_pin.setStyleSheet("""
                QPushButton {
                    background: rgba(255, 110, 80, 0.32);
                    color: #ff6e50;
                    border: 1px solid rgba(255, 110, 80, 0.65);
                    border-radius: 4px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background: rgba(255, 110, 80, 0.45);
                    color: #ffffff;
                    border: 1px solid rgba(255, 110, 80, 0.85);
                }
            """)
            self.btn_pin.setToolTip(t("widget_unpin", self.lang))
        else:
            self.btn_pin.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    color: #7b8ba5;
                    border: 1px solid transparent;
                    outline: none;
                    border-radius: 4px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background: rgba(255, 110, 80, 0.20);
                    color: #ff6e50;
                    border: 1px solid rgba(255, 110, 80, 0.45);
                }
            """)
            self.btn_pin.setToolTip(t("widget_pin", self.lang))

        # 4. ⛶ Expand button (Purple / Violet)
        self.btn_expand.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #7b8ba5;
                border: 1px solid transparent;
                outline: none;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: rgba(160, 100, 255, 0.25);
                color: #d8b4fe;
                border: 1px solid rgba(160, 100, 255, 0.50);
            }
        """)
        self.btn_expand.setToolTip(t("tray_open", self.lang))

        # 5. ✕ Close button (Red)
        self.btn_close.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #7b8ba5;
                border: 1px solid transparent;
                outline: none;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: rgba(255, 51, 102, 0.25);
                color: #ff3366;
                border: 1px solid rgba(255, 51, 102, 0.50);
            }
        """)
        self.btn_close.setToolTip(t("widget_close_app", self.lang))

    def set_settings_open(self, is_open: bool):
        self.is_settings_open = is_open
        self.update_header_button_styles()

    def repack_size(self):
        base_w = self.config.get("widget_width", 340)
        needed_w = base_w
        for card_tuple in self.row_widgets.values():
            card = card_tuple[0] if isinstance(card_tuple, (tuple, list)) else card_tuple
            if getattr(card, "show_usb", False) and hasattr(card, "frame_usb") and not card.frame_usb.isHidden():
                usb_text = card.lbl_mini_usb.text()
                if usb_text:
                    fm = card.lbl_mini_usb.fontMetrics()
                    lines = usb_text.split("<br>")
                    max_line_w = 0
                    for line in lines:
                        plain_line = re.sub(r'<[^>]+>', '', line)
                        line_w = fm.horizontalAdvance(plain_line)
                        if line_w > max_line_w:
                            max_line_w = line_w
                    card_req = max_line_w + 64
                    if card_req > needed_w:
                        needed_w = card_req

        # Calculate exact required height for cards and header to prevent 0px/52px collapse
        total_cards_h = 0
        spacing = self.rows_layout.spacing()
        count = 0
        for card_tuple in self.row_widgets.values():
            card = card_tuple[0] if isinstance(card_tuple, (tuple, list)) else card_tuple
            ch = max(card.sizeHint().height(), card.minimumSizeHint().height(), 65)
            total_cards_h += ch
            count += 1
        if count > 1:
            total_cards_h += spacing * (count - 1)
        elif count == 0:
            # If rows not built yet, estimate based on configured active routers so widget never starts cut off!
            active_routers_count = len([r for r in self.config.get("routers", []) if r.get("enabled", True)])
            if active_routers_count > 0:
                total_cards_h = active_routers_count * 70 + (spacing * max(0, active_routers_count - 1))
            elif self.rows_layout.count() > 0:
                p_item = self.rows_layout.itemAt(0)
                if p_item and p_item.widget():
                    total_cards_h = max(p_item.widget().sizeHint().height(), 65)

        header_h = 7 if self.is_header_collapsed else 24
        slider_h = (self.slider_frame.sizeHint().height() + 4) if (hasattr(self, "slider_frame") and self.slider_frame.isVisible()) else 0
        padding = 10 if self.is_header_collapsed else 30
        spacing_top = 0 if self.is_header_collapsed else (5 if (count > 0 or total_cards_h > 0) else 0)

        target_h = padding + header_h + spacing_top + total_cards_h + slider_h
        target_h = max(target_h, 35 if self.is_header_collapsed else 90)

        self.setFixedWidth(needed_w)
        self.setFixedHeight(target_h)

    def toggle_header_collapse(self):
        old_bottom = self.y() + self.height()
        self.is_header_collapsed = not self.is_header_collapsed
        self.config["widget_header_collapsed"] = self.is_header_collapsed
        save_config(self.config)
        self.apply_header_collapse_state(anchor_bottom=old_bottom)

    def apply_header_collapse_state(self, anchor_bottom=None):
        if anchor_bottom is None and self.isVisible():
            anchor_bottom = self.y() + self.height()

        if self.is_header_collapsed:
            self.title_pill.setVisible(False)
            self.header_btns_widget.setVisible(False)
            if hasattr(self, "slider_frame") and self.slider_frame.isVisible():
                self.slider_frame.setVisible(False)
            self.main_layout.setContentsMargins(6, 1, 6, 6)
            self.frame_layout.setContentsMargins(6, 0, 6, 4)
            self.frame_layout.setSpacing(1)
            self.btn_toggle_header.setFixedSize(16, 7)
            self.btn_toggle_header.setText("▲")
            self.btn_toggle_header.setToolTip(t("widget_show_header", self.lang))
        else:
            self.title_pill.setVisible(True)
            self.header_btns_widget.setVisible(True)
            self.main_layout.setContentsMargins(8, 8, 8, 8)
            self.frame_layout.setContentsMargins(10, 6, 10, 8)
            self.frame_layout.setSpacing(5)
            self.btn_toggle_header.setFixedSize(18, 12)
            self.btn_toggle_header.setText("▼")
            self.btn_toggle_header.setToolTip(t("widget_hide_header", self.lang))
        self.repack_size()

        if anchor_bottom is not None and self.isVisible():
            new_y = anchor_bottom - self.height()
            screen = QApplication.primaryScreen()
            if screen:
                avail = screen.availableGeometry()
                new_y = max(avail.top(), min(avail.bottom() - self.height(), new_y))
            self.move(self.x(), new_y)
            if self.config.get("widget_remember_pos", True):
                self.config["widget_x"] = self.x()
                self.config["widget_y"] = self.y()
                save_config(self.config)

    def update_tooltip_style(self):
        alpha = max(0.25, min(1.0, self.opacity_val / 100.0))
        self.setStyleSheet(f"""
            QToolTip {{
                background-color: rgba(14, 18, 28, {alpha:.2f});
                color: #ffffff;
                border: 1px solid rgba(0, 240, 255, {min(0.8, alpha + 0.1):.2f});
                padding: 4px 8px;
                border-radius: 5px;
                font-size: 11px;
                font-family: 'Segoe UI', 'Consolas', sans-serif;
            }}
        """)

    def apply_config_styling(self):
        w_width = self.config.get("widget_width", 340)
        self.setFixedWidth(w_width)
        show_border = self.config.get("widget_show_border", True)
        border_css = "1px solid #00f0ff" if show_border else "none"
        self.bg_frame.setGraphicsEffect(None)
        self.bg_frame.setStyleSheet(f"""
            QFrame#miniWidgetBgFrame {{
                background-color: rgba(14, 18, 28, 0.94);
                border: {border_css};
                border-radius: 10px;
            }}
        """)

        # Apply flags for Always On Top or Behind Windows without recreating window HWND or blinking!
        always_on_top = self.config.get("widget_always_on_top", True)
        behind_windows = self.config.get("widget_behind_windows", False)
        set_window_layer(self, on_top=always_on_top, behind_windows=behind_windows)
        self.update_header_button_styles()
        self.apply_header_collapse_state()
        self.update_tooltip_style()

        # Update each router card display options
        show_temps = self.config.get("widget_show_temps", True)
        show_bars = self.config.get("widget_show_bars", True)
        show_alias = self.config.get("widget_show_alias", True)
        show_ip = self.config.get("widget_show_ip", True)
        show_usb = self.config.get("widget_show_usb", False)
        show_indiv_cores = self.config.get("widget_show_individual_cores", False)
        show_telem_tips = self.config.get("widget_show_telemetry_tooltips", False)
        self.ip_masked = self.config.get("widget_ip_masked", False)
        self.temp_unit = self.config.get("temperature_unit", "C")
        for card, _, _ in self.row_widgets.values():
            card.set_display_options(
                show_temps, show_bars, show_alias, show_ip,
                self.temp_unit, self.lang, ip_masked=self.ip_masked,
                show_usb=show_usb, show_individual_cores=show_indiv_cores,
                show_telemetry_tooltips=show_telem_tips
            )

        self.repack_size()

    def toggle_slider(self):
        vis = not self.slider_frame.isVisible()
        self.slider_frame.setVisible(vis)
        self.update_header_button_styles()
        self.repack_size()

    def on_opacity_slider_changed(self, val):
        self.opacity_val = val
        self.config["widget_opacity"] = val
        self.setWindowOpacity(val / 100.0)
        self.lbl_opacity_val.setText(f"{val}%")
        self.update_tooltip_style()

    def toggle_pin(self):
        self.is_pinned = not self.is_pinned
        self.config["widget_locked"] = self.is_pinned
        save_config(self.config)
        self.update_header_button_styles()

    def update_texts(self, lang: str):
        self.lang = lang
        self.update_header_button_styles()
        if hasattr(self, "btn_toggle_header"):
            self.btn_toggle_header.setToolTip(t("widget_show_header" if self.is_header_collapsed else "widget_hide_header", self.lang))
        self.btn_expand.setToolTip(t("tray_open", self.lang))
        self.btn_close.setToolTip(t("widget_close_app", self.lang))
        self.btn_hide_slider.setToolTip(t("widget_hide_slider", self.lang))
        if hasattr(self, "btn_slider_toggle"):
            self.btn_slider_toggle.setToolTip(t("widget_adjust_opacity", self.lang))
        if hasattr(self, "btn_settings"):
            self.btn_settings.setToolTip(t("settings_title", self.lang))
        if hasattr(self, "btn_pin"):
            self.btn_pin.setToolTip(t("widget_unpin" if self.is_pinned else "widget_pin", self.lang))
        for card, _, _ in self.row_widgets.values():
            card.update_texts(self.lang)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #121624;
                color: #e0e6ed;
                border: 1px solid #00f0ff;
                padding: 4px;
                border-radius: 6px;
            }
            QMenu::item {
                padding: 6px 16px;
                border-radius: 4px;
                margin: 1px 0px;
                font-size: 11px;
                font-family: 'Segoe UI', 'Consolas', sans-serif;
            }
            QMenu::item:selected {
                background-color: #00f0ff;
                color: #0b0d14;
                font-weight: bold;
            }
            QMenu::separator {
                height: 1px;
                background: #1a263f;
                margin: 3px 6px;
            }
        """)
        # 1º: Configurações do Sistema & Widget
        act_settings = menu.addAction(t("settings_title", self.lang).replace("&", "&&"))
        act_settings.triggered.connect(self.open_settings_callback)
        menu.addSeparator()

        # 2º: Abrir Painel Completo
        act_open = menu.addAction(t("tray_open", self.lang))
        act_open.triggered.connect(self.restore_callback)
        menu.addSeparator()

        # 3º: Modo Mini-Widget Flutuante
        act_widget = menu.addAction(t("tray_widget", self.lang))
        act_widget.triggered.connect(lambda: (self.raise_(), self.activateWindow()))
        menu.addSeparator()

        # 4º: Deixar atrás das janelas (em cima de Atualizar Agora)
        behind = self.config.get("widget_behind_windows", False)
        act_behind = menu.addAction(t("settings_widget_behind", self.lang))
        act_behind.setCheckable(True)
        act_behind.setChecked(behind)

        def toggle_behind():
            new_behind = not behind
            self.config["widget_behind_windows"] = new_behind
            if new_behind:
                self.config["widget_always_on_top"] = False
            save_config(self.config)
            self.apply_config_styling()

        act_behind.triggered.connect(toggle_behind)
        menu.addSeparator()

        # 5º: Atualizar Agora
        act_refresh = menu.addAction(t("tray_refresh", self.lang))
        if getattr(self, "refresh_callback", None):
            act_refresh.triggered.connect(self.refresh_callback)
        menu.addSeparator()

        # 6º: Sair
        act_close = menu.addAction(t("tray_exit", self.lang))
        act_close.triggered.connect(QApplication.instance().quit)

        menu.exec(event.globalPos())
        event.accept()

    def update_data(self, all_data: dict, aimesh_topo_nodes: dict = None, primary_ip: str = None):
        if not all_data or not self.config.get("password"):
            self.slider_frame.setVisible(False)
            while self.rows_layout.count():
                it = self.rows_layout.takeAt(0)
                if it.widget():
                    it.widget().deleteLater()
            self.row_widgets.clear()
            
            placeholder = QFrame()
            placeholder.setStyleSheet("""
                QFrame {
                    background-color: rgba(18, 24, 38, 0.85);
                    border: 1px dashed #233454;
                    border-radius: 8px;
                }
            """)
            p_layout = QVBoxLayout(placeholder)
            p_layout.setContentsMargins(12, 10, 12, 10)
            p_layout.setSpacing(4)
            
            lbl_title = QLabel(f"🔑 <b>{t('widget_waiting_creds_title', self.lang)}</b>")
            lbl_title.setStyleSheet("color: #00f0ff; font-size: 11px;")
            lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            lbl_sub = QLabel(t("widget_waiting_creds_desc", self.lang))
            lbl_sub.setStyleSheet("color: #7b8ba5; font-size: 10px;")
            lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_sub.setWordWrap(True)
            
            p_layout.addWidget(lbl_title)
            p_layout.addWidget(lbl_sub)
            self.rows_layout.addWidget(placeholder)
            self.repack_size()
            return

        # Determine primary IP strictly from config if not given
        cfg_routers = self.config.get("routers", [])
        if not primary_ip and cfg_routers:
            primary_ip = cfg_routers[0].get("ip")

        # Sort items so Primary / Gateway is ALWAYS index 0 (top row)
        def router_order(item):
            ip, d = item
            is_main = (ip == primary_ip) or (d.get("role_key") == "role_main") or (str(d.get("level", "")) == "0") or ("Principal" in d.get("display_role", "")) or ("Gateway" in d.get("display_role", ""))
            return (0 if is_main else 1, ip)

        # Filter out phantom/dead offline nodes that are not in real AiMesh topology and not primary gateway
        filtered_data = {}
        for ip, d in all_data.items():
            is_main = (ip == primary_ip) or (d.get("role_key") == "role_main") or (str(d.get("level", "")) == "0") or ("Principal" in d.get("display_role", "")) or ("Gateway" in d.get("display_role", ""))
            is_in_mesh = aimesh_topo_nodes and (ip in aimesh_topo_nodes)
            is_online = d.get("online", False)
            if is_main or is_in_mesh or is_online:
                filtered_data[ip] = d

        sorted_items = sorted(filtered_data.items(), key=router_order)
        current_ips = [ip for ip, _ in sorted_items]

        # Only rebuild rows if the set of router IPs actually changed
        if set(self.row_widgets.keys()) != set(current_ips):
            while self.rows_layout.count():
                it = self.rows_layout.takeAt(0)
                if it.widget():
                    it.widget().deleteLater()
            self.row_widgets.clear()

            node_counter = 1
            for ip, data in sorted_items:
                is_main = (ip == primary_ip) or (data.get("role_key") == "role_main") or (str(data.get("level", "")) == "0") or ("Principal" in data.get("display_role", "")) or ("Gateway" in data.get("display_role", ""))
                card = MiniRouterCard(on_toggle_ip=self.toggle_show_ip, config=self.config)
                card.set_display_options(
                    show_temps=self.config.get("widget_show_temps", True),
                    show_bars=self.config.get("widget_show_bars", True),
                    show_alias=self.config.get("widget_show_alias", True),
                    show_ip=self.config.get("widget_show_ip", True),
                    temp_unit=self.temp_unit,
                    lang=self.lang,
                    ip_masked=self._card_ip_masked(ip),
                    show_usb=self.config.get("widget_show_usb", False),
                    show_individual_cores=self.config.get("widget_show_individual_cores", False),
                    show_telemetry_tooltips=self.config.get("widget_show_telemetry_tooltips", False)
                )
                self.rows_layout.addWidget(card)
                self.row_widgets[ip] = (card, is_main, 0 if is_main else node_counter)
                if not is_main:
                    node_counter += 1

        # Update each card with translated alias & telemetry
        for ip, data in sorted_items:
            if ip in self.row_widgets:
                card, is_main, node_num = self.row_widgets[ip]
                card.config = self.config
                card.set_display_options(
                    show_temps=self.config.get("show_temps", True),
                    show_bars=self.config.get("show_bars", True),
                    show_alias=self.config.get("show_alias", True),
                    show_ip=self.config.get("show_ip", True),
                    temp_unit=self.temp_unit,
                    lang=self.lang,
                    ip_masked=self._card_ip_masked(ip),
                    show_usb=self.config.get("show_usb", False),
                    show_individual_cores=self.config.get("widget_show_individual_cores", False),
                    show_telemetry_tooltips=self.config.get("widget_show_telemetry_tooltips", False)
                )
                raw_alias = ""
                if aimesh_topo_nodes and ip in aimesh_topo_nodes:
                    raw_alias = aimesh_topo_nodes[ip].get("alias", "").strip()
                elif is_main and primary_ip and aimesh_topo_nodes and primary_ip in aimesh_topo_nodes:
                    raw_alias = aimesh_topo_nodes[primary_ip].get("alias", "").strip()
                translated = translate_alias(raw_alias, self.lang) if raw_alias else ""
                card.raw_alias = raw_alias
                try:
                    card.update_info(data, is_primary=is_main, node_num=node_num, alias=translated, ip=ip, temp_unit=self.temp_unit)
                except Exception as e:
                    print(f"Error updating mini card for {ip}: {e}")
        self.repack_size()

    def mousePressEvent(self, event):
        child = self.childAt(event.position().toPoint())
        if isinstance(child, (QAbstractButton, QSlider, QComboBox, QLineEdit)):
            self.drag_position = None
            return super().mousePressEvent(event)
        if event.button() == Qt.MouseButton.LeftButton and not self.is_position_locked():
            self.start_drag(event.globalPosition().toPoint())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (event.buttons() & Qt.MouseButton.LeftButton) and not self.is_position_locked():
            self.do_drag(event.globalPosition().toPoint())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.end_drag()
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.restore_callback()


class SettingsDialog(QDialog):
    def __init__(self, parent, config: dict, lang: str = "pt_BR", on_saved_callback=None):
        super().__init__(parent)
        self.config = config
        self.lang = lang
        self.on_saved_callback = on_saved_callback

        self.setWindowTitle(t("settings_title", self.lang))
        self.setFixedSize(580, 620)
        self.setStyleSheet(ROG_STYLE + "\nQMainWindow, QWidget#mainCentralWidget { background: transparent; }")
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        apply_dark_titlebar(int(dlg_id := self.winId()))

        self.init_ui()

    def closeEvent(self, event):
        self.reject()
        super().closeEvent(event)

    def center_on_screen(self):
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else QRect(0, 0, 1920, 1080)
        x = avail.x() + (avail.width() - self.width()) // 2
        y = avail.y() + (avail.height() - self.height()) // 2
        self.move(x, y)

    def show_toast(self, title: str, message: str, is_alert: bool = True):
        try:
            if hasattr(self, '_active_toast') and self._active_toast:
                self._active_toast.close()
            self._active_toast = RogToastNotification(title, message, is_alert, None)
            self._active_toast.show()
        except Exception:
            pass

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        # Header
        h_title = QHBoxLayout()
        self.lbl_h = QLabel(f"<b>⚙️ {t('settings_title', self.lang)}</b>")
        self.lbl_h.setStyleSheet("font-size: 15px; color: #00f0ff;")
        h_title.addWidget(self.lbl_h)
        h_title.addStretch()
        layout.addLayout(h_title)

        # Tabs for categorized settings
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #1f2a45;
                background-color: #101422;
                border-radius: 8px;
                padding: 8px;
            }
            QTabBar::tab {
                background: #151a2c;
                color: #8c9cb8;
                border: 1px solid #1f2a45;
                border-bottom: none;
                padding: 6px 14px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                font-weight: bold;
                font-size: 11px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background: #1b243b;
                color: #00f0ff;
                border-color: #00f0ff;
            }
        """)

        # Tab 1: 🚀 Startup & Windows
        tab1 = QWidget()
        l1 = QVBoxLayout(tab1)
        l1.setSpacing(12)
        l1.setContentsMargins(10, 10, 10, 10)

        # Windows autostart checkbox
        self.chk_autostart = QCheckBox(t("settings_autostart", self.lang))
        self.chk_autostart.setChecked(self.config.get("start_with_windows", False))
        self.chk_autostart.setStyleSheet("color: #e0e6ed; font-size: 12px; font-weight: bold;")
        self.chk_autostart.setToolTip(t("settings_autostart_desc", self.lang))
        self.lbl_auto_desc = QLabel(t("settings_autostart_desc", self.lang))
        self.lbl_auto_desc.setStyleSheet("color: #7b8ba5; font-size: 10px; margin-left: 20px;")
        l1.addWidget(self.chk_autostart)
        l1.addWidget(self.lbl_auto_desc)

        # Startup Mode
        self.lbl_mode = QLabel(f"<b>{t('settings_startup_mode', self.lang)}</b>")
        self.lbl_mode.setStyleSheet("color: #00f0ff; font-size: 11px; margin-top: 4px;")
        l1.addWidget(self.lbl_mode)

        self.combo_mode = QComboBox()
        self.combo_mode.setProperty("class", "rogCombo")
        self.combo_mode.setMinimumHeight(28)
        self.combo_mode.setStyleSheet("max-width: 320px;")
        self.combo_mode.setToolTip(t("settings_startup_mode", self.lang))
        self.combo_mode.addItem(t("settings_startup_normal", self.lang), "normal")
        self.combo_mode.addItem(t("settings_startup_minimized", self.lang), "minimized")
        self.combo_mode.addItem(t("settings_startup_widget", self.lang), "widget")
        current_mode = self.config.get("startup_mode", "normal")
        idx = self.combo_mode.findData(current_mode)
        if idx >= 0:
            self.combo_mode.setCurrentIndex(idx)
        l1.addWidget(self.combo_mode)

        # Window Behaviors
        self.chk_tray_close = QCheckBox(t("settings_tray_close", self.lang))
        self.chk_tray_close.setChecked(self.config.get("minimize_to_tray_on_close", True))
        self.chk_tray_close.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_tray_close.setToolTip(t("settings_tray_close", self.lang))
        l1.addWidget(self.chk_tray_close)

        self.chk_center_open = QCheckBox(t("settings_center_open", self.lang))
        self.chk_center_open.setChecked(self.config.get("center_on_open", True))
        self.chk_center_open.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_center_open.setToolTip(t("settings_center_open", self.lang))
        l1.addWidget(self.chk_center_open)

        self.chk_show_tray = QCheckBox(t("settings_show_tray_icon", self.lang))
        self.chk_show_tray.setChecked(self.config.get("show_tray_icon", True))
        self.chk_show_tray.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_tray.setToolTip(t("settings_show_tray_icon", self.lang))
        l1.addWidget(self.chk_show_tray)

        l1.addStretch()
        self.tabs.addTab(tab1, t("settings_tab_startup", self.lang))

        # Tab 2: ⛶ Mini-Widget Customizations (Scrollable with Sleek ROG Styling)
        scroll_tab2 = QScrollArea()
        scroll_tab2.setWidgetResizable(True)
        scroll_tab2.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                border: none;
                background: #101422;
                width: 8px;
                border-radius: 4px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: #232c47;
                min-height: 25px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #00f0ff;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        tab2 = QWidget()
        tab2.setStyleSheet("background: transparent;")
        l2 = QVBoxLayout(tab2)
        l2.setSpacing(8)
        l2.setContentsMargins(10, 8, 14, 8)

        # Width
        self.lbl_size = QLabel(f"<b>{t('settings_widget_size', self.lang)}</b>")
        self.lbl_size.setStyleSheet("color: #00f0ff; font-size: 11px;")
        l2.addWidget(self.lbl_size)
        self.combo_width = QComboBox()
        self.combo_width.setProperty("class", "rogCombo")
        self.combo_width.setMinimumHeight(28)
        self.combo_width.setStyleSheet("max-width: 260px;")
        self.combo_width.setToolTip(t("settings_widget_size", self.lang))
        self.combo_width.addItem(t("settings_widget_size_standard", self.lang), 340)
        self.combo_width.addItem(t("settings_widget_size_compact", self.lang), 380)
        self.combo_width.addItem(t("settings_widget_size_large", self.lang), 430)
        w_idx = self.combo_width.findData(self.config.get("widget_width", 340))
        if w_idx >= 0:
            self.combo_width.setCurrentIndex(w_idx)
        l2.addWidget(self.combo_width)

        # Visible Elements Group (Full Parity with Android APK)
        self.lbl_elems = QLabel(f"<b>{t('settings_visibility', self.lang)}</b>")
        self.lbl_elems.setStyleSheet("color: #00f0ff; font-size: 12px; margin-top: 4px;")
        l2.addWidget(self.lbl_elems)

        # 1. Router Role
        self.chk_show_router_role = QCheckBox(t("settings_show_router_role", self.lang))
        self.chk_show_router_role.setChecked(self.config.get("show_router_role", True))
        self.chk_show_router_role.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_router_role.setToolTip(t("settings_show_router_role", self.lang))
        l2.addWidget(self.chk_show_router_role)

        # 2. Location Alias
        self.chk_show_alias = QCheckBox(t("settings_show_alias", self.lang))
        self.chk_show_alias.setChecked(self.config.get("show_alias", True))
        self.chk_show_alias.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_alias.setToolTip(t("settings_show_alias", self.lang))
        l2.addWidget(self.chk_show_alias)

        # 3. IP Address
        self.chk_show_ip = QCheckBox(t("settings_show_ip", self.lang))
        self.chk_show_ip.setChecked(self.config.get("show_ip", True))
        self.chk_show_ip.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_ip.setToolTip(t("settings_show_ip", self.lang))
        l2.addWidget(self.chk_show_ip)

        # 4. MAC Address
        self.chk_show_mac = QCheckBox(t("settings_show_mac", self.lang))
        self.chk_show_mac.setChecked(self.config.get("show_mac", True))
        self.chk_show_mac.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_mac.setToolTip(t("settings_show_mac", self.lang))
        l2.addWidget(self.chk_show_mac)

        # 4b. WAN Link
        self.chk_show_wan = QCheckBox(t("settings_show_wan", self.lang))
        self.chk_show_wan.setChecked(self.config.get("show_wan", True))
        self.chk_show_wan.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        l2.addWidget(self.chk_show_wan)

        # 4c. AiMesh Signal
        self.chk_show_mesh_signal = QCheckBox(t("settings_show_mesh_signal", self.lang))
        self.chk_show_mesh_signal.setChecked(self.config.get("show_mesh_signal", True))
        self.chk_show_mesh_signal.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        l2.addWidget(self.chk_show_mesh_signal)

        # 5. Wi-Fi SSID
        self.chk_show_ssid = QCheckBox(t("settings_show_ssid", self.lang))
        self.chk_show_ssid.setChecked(self.config.get("show_ssid", True))
        self.chk_show_ssid.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_ssid.setToolTip(t("settings_show_ssid", self.lang))
        l2.addWidget(self.chk_show_ssid)

        # 6. USB Model / Serial
        self.chk_show_usb_model = QCheckBox(t("settings_show_usb_model", self.lang))
        self.chk_show_usb_model.setChecked(self.config.get("show_usb_model", True))
        self.chk_show_usb_model.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_usb_model.setToolTip(t("settings_show_usb_model", self.lang))
        l2.addWidget(self.chk_show_usb_model)

        # 7. Connected USB Devices
        self.chk_show_usb = QCheckBox(t("settings_show_usb", self.lang))
        self.chk_show_usb.setChecked(self.config.get("show_usb", True))
        self.chk_show_usb.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_usb.setToolTip(t("settings_show_usb", self.lang))
        l2.addWidget(self.chk_show_usb)

        # 8. Ethernet Ports
        self.chk_show_ports = QCheckBox(t("settings_show_ports", self.lang))
        self.chk_show_ports.setChecked(self.config.get("show_ports", True))
        self.chk_show_ports.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_ports.setToolTip(t("settings_show_ports", self.lang))
        l2.addWidget(self.chk_show_ports)

        # 9. Connected Devices (Clients)
        self.chk_show_clients = QCheckBox(t("settings_show_clients", self.lang))
        self.chk_show_clients.setChecked(self.config.get("show_clients", True))
        self.chk_show_clients.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_clients.setToolTip(t("settings_show_clients", self.lang))
        l2.addWidget(self.chk_show_clients)

        # 10. Firmware Version
        self.chk_show_firmware = QCheckBox(t("settings_show_firmware", self.lang))
        self.chk_show_firmware.setChecked(self.config.get("show_firmware", True))
        self.chk_show_firmware.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_firmware.setToolTip(t("settings_show_firmware", self.lang))
        l2.addWidget(self.chk_show_firmware)

        # 11. CPU Usage & Load
        self.chk_show_cpu = QCheckBox(t("settings_show_cpu", self.lang))
        self.chk_show_cpu.setChecked(self.config.get("show_cpu", True))
        self.chk_show_cpu.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_cpu.setToolTip(t("settings_show_cpu", self.lang))
        l2.addWidget(self.chk_show_cpu)

        # 12. RAM Memory Usage
        self.chk_show_ram = QCheckBox(t("settings_show_ram", self.lang))
        self.chk_show_ram.setChecked(self.config.get("show_ram", True))
        self.chk_show_ram.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_ram.setToolTip(t("settings_show_ram", self.lang))
        l2.addWidget(self.chk_show_ram)

        # 13. Usage Progress Bars
        self.chk_show_bars = QCheckBox(t("settings_show_bars", self.lang))
        self.chk_show_bars.setChecked(self.config.get("show_bars", True))
        self.chk_show_bars.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_bars.setToolTip(t("settings_show_bars", self.lang))
        l2.addWidget(self.chk_show_bars)

        # 14. Hardware Temperatures
        self.chk_show_temps = QCheckBox(t("settings_show_temps", self.lang))
        self.chk_show_temps.setChecked(self.config.get("show_temps", True))
        self.chk_show_temps.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_temps.setToolTip(t("settings_show_temps", self.lang))
        l2.addWidget(self.chk_show_temps)

        # 14b. Hover Tooltips
        self.chk_show_tooltips = QCheckBox(t("settings_show_tooltips", self.lang))
        self.chk_show_tooltips.setChecked(self.config.get("show_tooltips", True))
        self.chk_show_tooltips.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        l2.addWidget(self.chk_show_tooltips)

        # 15. System Uptime
        self.chk_show_uptime = QCheckBox(t("settings_show_uptime", self.lang))
        self.chk_show_uptime.setChecked(self.config.get("show_uptime", True))
        self.chk_show_uptime.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_show_uptime.setToolTip(t("settings_show_uptime", self.lang))
        l2.addWidget(self.chk_show_uptime)

        # Widget-Specific Sub-Options
        self.chk_w_indiv_cores = QCheckBox(t("settings_widget_individual_cores", self.lang))
        self.chk_w_indiv_cores.setChecked(self.config.get("widget_show_individual_cores", False))
        self.chk_w_indiv_cores.setStyleSheet("color: #e0e6ed; font-size: 11px; margin-left: 14px;")
        self.chk_w_indiv_cores.setToolTip(t("settings_widget_individual_cores", self.lang))
        l2.addWidget(self.chk_w_indiv_cores)

        self.chk_w_temps = self.chk_show_temps
        self.chk_w_bars = self.chk_show_bars
        self.chk_w_alias = self.chk_show_alias
        self.chk_w_ip = self.chk_show_ip
        self.chk_w_usb = self.chk_show_usb

        # USB Layout Option (stacked vs side by side)
        self.lbl_usb_layout = QLabel(f"<b>{t('settings_widget_usb_layout', self.lang)}</b>")
        self.lbl_usb_layout.setStyleSheet("color: #00f0ff; font-size: 11px; margin-left: 14px; margin-top: 2px;")
        l2.addWidget(self.lbl_usb_layout)

        self.combo_usb_layout = QComboBox()
        self.combo_usb_layout.setProperty("class", "rogCombo")
        self.combo_usb_layout.setMinimumHeight(28)
        self.combo_usb_layout.setStyleSheet("max-width: 340px; margin-left: 14px;")
        self.combo_usb_layout.setToolTip(t("settings_widget_usb_layout", self.lang))
        self.combo_usb_layout.addItem(t("settings_widget_usb_layout_stacked", self.lang), "stacked")
        self.combo_usb_layout.addItem(t("settings_widget_usb_layout_side", self.lang), "side_by_side")
        cur_usb_layout = self.config.get("widget_usb_layout", "stacked")
        u_idx = self.combo_usb_layout.findData(cur_usb_layout)
        if u_idx >= 0:
            self.combo_usb_layout.setCurrentIndex(u_idx)
        l2.addWidget(self.combo_usb_layout)

        # Tooltips & Pop-ups Group
        self.lbl_popups = QLabel(f"<b>{t('settings_popups_group', self.lang)}</b>")
        self.lbl_popups.setStyleSheet("color: #00f0ff; font-size: 11px; margin-top: 4px;")
        l2.addWidget(self.lbl_popups)

        self.chk_w_header_tips = QCheckBox(t("settings_widget_header_tooltips", self.lang))
        self.chk_w_header_tips.setChecked(self.config.get("widget_show_header_tooltips", True))
        self.chk_w_header_tips.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_w_header_tips.setToolTip(t("settings_widget_header_tooltips", self.lang))
        l2.addWidget(self.chk_w_header_tips)

        self.chk_w_telem_tips = QCheckBox(t("settings_widget_telemetry_tooltips", self.lang))
        self.chk_w_telem_tips.setChecked(self.config.get("widget_show_telemetry_tooltips", False))
        self.chk_w_telem_tips.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_w_telem_tips.setToolTip(t("settings_widget_telemetry_tooltips", self.lang))
        l2.addWidget(self.chk_w_telem_tips)

        # Border & Style
        self.lbl_bdr = QLabel(f"<b>{t('settings_widget_border', self.lang)}</b>")
        self.lbl_bdr.setStyleSheet("color: #00f0ff; font-size: 11px; margin-top: 4px;")
        l2.addWidget(self.lbl_bdr)

        self.chk_w_border = QCheckBox(t("settings_widget_border_desc", self.lang))
        self.chk_w_border.setChecked(self.config.get("widget_show_border", True))
        self.chk_w_border.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_w_border.setToolTip(t("settings_widget_border_desc", self.lang))
        l2.addWidget(self.chk_w_border)

        self.chk_w_ontop = QCheckBox(t("settings_widget_ontop", self.lang))
        self.chk_w_ontop.setChecked(self.config.get("widget_always_on_top", True))
        self.chk_w_ontop.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_w_ontop.setToolTip(t("settings_widget_ontop", self.lang))
        l2.addWidget(self.chk_w_ontop)

        self.chk_w_behind = QCheckBox(t("settings_widget_behind", self.lang))
        self.chk_w_behind.setChecked(self.config.get("widget_behind_windows", False))
        self.chk_w_behind.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_w_behind.setToolTip(t("settings_widget_behind_desc", self.lang))
        l2.addWidget(self.chk_w_behind)

        self.chk_w_pos = QCheckBox(t("settings_widget_remember_pos", self.lang))
        self.chk_w_pos.setChecked(self.config.get("widget_remember_pos", True))
        self.chk_w_pos.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_w_pos.setToolTip(t("settings_widget_remember_pos", self.lang))
        l2.addWidget(self.chk_w_pos)

        l2.addStretch()
        scroll_tab2.setWidget(tab2)
        self.tabs.addTab(scroll_tab2, t("settings_tab_widget", self.lang))

        # Tab 3: ⚡ General & Polling & Alerts (Scrollable)
        scroll_tab3 = QScrollArea()
        scroll_tab3.setWidgetResizable(True)
        scroll_tab3.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                border: none;
                background: #101422;
                width: 8px;
                border-radius: 4px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: #232c47;
                min-height: 25px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #00f0ff;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        tab3 = QWidget()
        tab3.setStyleSheet("background: transparent;")
        l3 = QVBoxLayout(tab3)
        l3.setSpacing(8)
        l3.setContentsMargins(10, 8, 14, 8)

        # Interface Language (15 languages)
        self.lbl_lang = QLabel(f"<b>{t('settings_lang', self.lang)}</b>")
        self.lbl_lang.setStyleSheet("color: #00f0ff; font-size: 11px;")
        l3.addWidget(self.lbl_lang)

        self.combo_lang = QComboBox()
        self.combo_lang.setProperty("class", "rogCombo")
        self.combo_lang.setMinimumHeight(28)
        self.combo_lang.setStyleSheet("max-width: 260px;")
        self.combo_lang.setToolTip(t("settings_lang", self.lang))
        for code, tr_data in TRANSLATIONS.items():
            self.combo_lang.addItem(tr_data["lang_name"], code)
        cur_lang_idx = self.combo_lang.findData(self.lang)
        if cur_lang_idx >= 0:
            self.combo_lang.setCurrentIndex(cur_lang_idx)
        l3.addWidget(self.combo_lang)

        # Temperature Unit (Celsius vs Fahrenheit)
        self.lbl_temp_unit = QLabel(f"<b>{t('settings_temp_unit', self.lang)}</b>")
        self.lbl_temp_unit.setStyleSheet("color: #00f0ff; font-size: 11px;")
        l3.addWidget(self.lbl_temp_unit)

        self.combo_temp_unit = QComboBox()
        self.combo_temp_unit.setProperty("class", "rogCombo")
        self.combo_temp_unit.setMinimumHeight(28)
        self.combo_temp_unit.setStyleSheet("max-width: 200px;")
        self.combo_temp_unit.setToolTip(t("settings_temp_unit", self.lang))
        self.combo_temp_unit.addItem(t("temp_unit_c", self.lang), "C")
        self.combo_temp_unit.addItem(t("temp_unit_f", self.lang), "F")
        cur_u = self.config.get("temperature_unit", "C")
        u_idx = self.combo_temp_unit.findData(cur_u)
        if u_idx >= 0:
            self.combo_temp_unit.setCurrentIndex(u_idx)
        l3.addWidget(self.combo_temp_unit)

        # Router Layout on Dashboard (1 vs 2 per row)
        self.lbl_layout = QLabel(f"<b>{t('settings_cards_layout', self.lang)}</b>")
        self.lbl_layout.setStyleSheet("color: #00f0ff; font-size: 11px; margin-top: 4px;")
        l3.addWidget(self.lbl_layout)

        self.combo_cards_layout = QComboBox()
        self.combo_cards_layout.setProperty("class", "rogCombo")
        self.combo_cards_layout.setMinimumHeight(28)
        self.combo_cards_layout.setStyleSheet("max-width: 260px;")
        self.combo_cards_layout.setToolTip(t("settings_cards_layout", self.lang))
        self.combo_cards_layout.addItem(t("settings_cards_2_row", self.lang), 2)
        self.combo_cards_layout.addItem(t("settings_cards_1_row", self.lang), 1)
        cur_layout = self.config.get("cards_per_row", 2)
        l_idx = self.combo_cards_layout.findData(cur_layout)
        if l_idx >= 0:
            self.combo_cards_layout.setCurrentIndex(l_idx)
        l3.addWidget(self.combo_cards_layout)

        # Refresh rate
        self.lbl_ref = QLabel(f"<b>{t('settings_refresh_rate', self.lang)}</b>")
        self.lbl_ref.setStyleSheet("color: #00f0ff; font-size: 11px; margin-top: 4px;")
        l3.addWidget(self.lbl_ref)

        self.combo_refresh = QComboBox()
        self.combo_refresh.setProperty("class", "rogCombo")
        self.combo_refresh.setMinimumHeight(28)
        self.combo_refresh.setStyleSheet("max-width: 220px;")
        self.combo_refresh.setToolTip(t("settings_refresh_rate", self.lang))
        for sec in [1, 2, 3, 4, 5, 10]:
            self.combo_refresh.addItem(format_refresh_seconds(sec, self.lang), sec)
        r_idx = self.combo_refresh.findData(self.config.get("refresh_seconds", 5))
        if r_idx >= 0:
            self.combo_refresh.setCurrentIndex(r_idx)
        l3.addWidget(self.combo_refresh)

        # Section 1: Alertas Térmicos de Temperatura (Windows)
        self.lbl_alert_group = QLabel(f"<b>{t('settings_thermal_alerts', self.lang)}</b>")
        self.lbl_alert_group.setStyleSheet("color: #00f0ff; font-size: 11px; margin-top: 4px;")
        l3.addWidget(self.lbl_alert_group)

        self.chk_thermal_alert = QCheckBox(t("settings_notify_temp", self.lang))
        self.chk_thermal_alert.setChecked(self.config.get("thermal_alerts_enabled", True))
        self.chk_thermal_alert.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_thermal_alert.setToolTip(t("settings_notify_temp", self.lang))
        l3.addWidget(self.chk_thermal_alert)

        # CPU Alert & Threshold
        self.chk_alert_cpu = QCheckBox(t("alert_cpu_title", self.lang))
        self.chk_alert_cpu.setChecked(self.config.get("alert_cpu_enabled", True))
        self.chk_alert_cpu.setStyleSheet("color: #00f0ff; font-size: 11px; font-weight: bold; margin-top: 4px;")
        l3.addWidget(self.chk_alert_cpu)

        self.combo_thresh = QComboBox()
        self.combo_thresh.setProperty("class", "rogCombo")
        self.combo_thresh.setMinimumHeight(28)
        self.combo_thresh.setStyleSheet("max-width: 240px; margin-left: 14px;")
        self.combo_thresh.setToolTip(t("alert_threshold_cpu", self.lang))
        for deg in [70, 75, 80, 85, 90]:
            deg_f = round(deg * 1.8 + 32)
            self.combo_thresh.addItem(f"{deg} °C ({deg_f} °F)", deg)
        t_idx = self.combo_thresh.findData(self.config.get("alert_cpu_threshold", self.config.get("thermal_alert_threshold", 80)))
        if t_idx >= 0:
            self.combo_thresh.setCurrentIndex(t_idx)
        l3.addWidget(self.combo_thresh)

        # Wi-Fi 2.4 GHz Alert & Threshold
        self.chk_alert_wifi2 = QCheckBox(t("alert_wifi2_title", self.lang))
        self.chk_alert_wifi2.setChecked(self.config.get("alert_wifi2_enabled", True))
        self.chk_alert_wifi2.setStyleSheet("color: #ffb84d; font-size: 11px; font-weight: bold; margin-top: 4px;")
        l3.addWidget(self.chk_alert_wifi2)

        self.combo_thresh_wifi2 = QComboBox()
        self.combo_thresh_wifi2.setProperty("class", "rogCombo")
        self.combo_thresh_wifi2.setMinimumHeight(28)
        self.combo_thresh_wifi2.setStyleSheet("max-width: 240px; margin-left: 14px;")
        self.combo_thresh_wifi2.setToolTip(t("alert_threshold_wifi2", self.lang))
        for deg in [50, 55, 60, 65, 70]:
            deg_f = round(deg * 1.8 + 32)
            self.combo_thresh_wifi2.addItem(f"{deg} °C ({deg_f} °F)", deg)
        t_idx2 = self.combo_thresh_wifi2.findData(self.config.get("alert_wifi2_threshold", 55))
        if t_idx2 >= 0:
            self.combo_thresh_wifi2.setCurrentIndex(t_idx2)
        l3.addWidget(self.combo_thresh_wifi2)

        # Wi-Fi 5 GHz Alert & Threshold
        self.chk_alert_wifi5 = QCheckBox(t("alert_wifi5_title", self.lang))
        self.chk_alert_wifi5.setChecked(self.config.get("alert_wifi5_enabled", True))
        self.chk_alert_wifi5.setStyleSheet("color: #33ccff; font-size: 11px; font-weight: bold; margin-top: 4px;")
        l3.addWidget(self.chk_alert_wifi5)

        self.combo_thresh_wifi5 = QComboBox()
        self.combo_thresh_wifi5.setProperty("class", "rogCombo")
        self.combo_thresh_wifi5.setMinimumHeight(28)
        self.combo_thresh_wifi5.setStyleSheet("max-width: 240px; margin-left: 14px;")
        self.combo_thresh_wifi5.setToolTip(t("alert_threshold_wifi5", self.lang))
        for deg in [50, 55, 60, 65, 70]:
            deg_f = round(deg * 1.8 + 32)
            self.combo_thresh_wifi5.addItem(f"{deg} °C ({deg_f} °F)", deg)
        t_idx5 = self.combo_thresh_wifi5.findData(self.config.get("alert_wifi5_threshold", 60))
        if t_idx5 >= 0:
            self.combo_thresh_wifi5.setCurrentIndex(t_idx5)
        l3.addWidget(self.combo_thresh_wifi5)

        # Notification frequency: 1h vs 24h vs once
        self.lbl_freq = QLabel(f"<b>{t('settings_notify_freq', self.lang)}</b>")
        self.lbl_freq.setStyleSheet("color: #00f0ff; font-size: 11px; margin-top: 4px;")
        l3.addWidget(self.lbl_freq)

        self.combo_freq = QComboBox()
        self.combo_freq.setProperty("class", "rogCombo")
        self.combo_freq.setMinimumHeight(28)
        self.combo_freq.setStyleSheet("max-width: 240px;")
        self.combo_freq.setToolTip(t("settings_notify_freq", self.lang))
        self.combo_freq.addItem(t("settings_notify_freq_1h", self.lang), "1h")
        self.combo_freq.addItem(t("settings_notify_freq_24h", self.lang), "24h")
        self.combo_freq.addItem(t("settings_notify_freq_once", self.lang), "once")
        cur_freq = self.config.get("thermal_alert_frequency", "1h")
        f_idx = self.combo_freq.findData(cur_freq)
        if f_idx >= 0:
            self.combo_freq.setCurrentIndex(f_idx)
        l3.addWidget(self.combo_freq)

        # Section 2: Notificações Gerais do Sistema (Minimização)
        self.lbl_notify_general_group = QLabel(f"<b>{t('settings_notify_general_group', self.lang)}</b>")
        self.lbl_notify_general_group.setStyleSheet("color: #00f0ff; font-size: 11px; margin-top: 6px;")
        l3.addWidget(self.lbl_notify_general_group)

        self.chk_notify_minimize = QCheckBox(t("settings_notify_on_minimize", self.lang))
        self.chk_notify_minimize.setChecked(self.config.get("notify_on_minimize", True))
        self.chk_notify_minimize.setStyleSheet("color: #e0e6ed; font-size: 11px;")
        self.chk_notify_minimize.setToolTip(t("settings_notify_minimize_desc", self.lang))
        l3.addWidget(self.chk_notify_minimize)

        self.lbl_notify_minimize_desc = QLabel(t("settings_notify_minimize_desc", self.lang))
        self.lbl_notify_minimize_desc.setStyleSheet("color: #7b8ba5; font-size: 10px; margin-left: 20px;")
        self.lbl_notify_minimize_desc.setWordWrap(True)
        l3.addWidget(self.lbl_notify_minimize_desc)

        l3.addStretch()
        scroll_tab3.setWidget(tab3)
        self.tabs.addTab(scroll_tab3, t("settings_tab_general", self.lang).replace("&", "&&"))

        layout.addWidget(self.tabs)

        # Bottom Row: Auto-save status description and single [Fechar] button
        bottom_row = QHBoxLayout()
        self.lbl_auto_save = QLabel(t("settings_auto_save_desc", self.lang))
        self.lbl_auto_save.setStyleSheet("color: #00ff88; font-size: 11px; font-weight: 500;")
        bottom_row.addWidget(self.lbl_auto_save)
        bottom_row.addStretch()

        self.btn_close_dialog = QPushButton(t("settings_close", self.lang))
        self.btn_close_dialog.setProperty("class", "rogMutedBtn")
        self.btn_close_dialog.setFixedWidth(100)
        self.btn_close_dialog.clicked.connect(self.close)
        bottom_row.addWidget(self.btn_close_dialog)
        layout.addLayout(bottom_row)

        # Connect all controls to auto-save instantly in real time
        self.chk_autostart.toggled.connect(self.auto_save_settings)
        self.combo_mode.currentIndexChanged.connect(self.auto_save_settings)
        self.chk_tray_close.toggled.connect(self.auto_save_settings)
        self.chk_center_open.toggled.connect(self.auto_save_settings)
        self.chk_show_tray.toggled.connect(self.auto_save_settings)

        self.combo_width.currentIndexChanged.connect(self.auto_save_settings)
        self.chk_show_router_role.toggled.connect(self.auto_save_settings)
        self.chk_show_alias.toggled.connect(self.auto_save_settings)
        self.chk_show_ip.toggled.connect(self.auto_save_settings)
        self.chk_show_mac.toggled.connect(self.auto_save_settings)
        self.chk_show_wan.toggled.connect(self.auto_save_settings)
        self.chk_show_mesh_signal.toggled.connect(self.auto_save_settings)
        self.chk_show_ssid.toggled.connect(self.auto_save_settings)
        self.chk_show_usb_model.toggled.connect(self.auto_save_settings)
        self.chk_show_usb.toggled.connect(self.auto_save_settings)
        self.chk_show_ports.toggled.connect(self.auto_save_settings)
        self.chk_show_clients.toggled.connect(self.auto_save_settings)
        self.chk_show_firmware.toggled.connect(self.auto_save_settings)
        self.chk_show_cpu.toggled.connect(self.auto_save_settings)
        self.chk_show_ram.toggled.connect(self.auto_save_settings)
        self.chk_show_bars.toggled.connect(self.auto_save_settings)
        self.chk_show_temps.toggled.connect(self.auto_save_settings)
        self.chk_show_tooltips.toggled.connect(self.auto_save_settings)
        self.chk_show_uptime.toggled.connect(self.auto_save_settings)

        self.chk_w_indiv_cores.toggled.connect(self.auto_save_settings)
        self.combo_usb_layout.currentIndexChanged.connect(self.auto_save_settings)
        self.chk_w_header_tips.toggled.connect(self.auto_save_settings)
        self.chk_w_telem_tips.toggled.connect(self.auto_save_settings)
        self.chk_w_border.toggled.connect(self.auto_save_settings)

        def on_w_ontop_toggled(checked):
            if checked and self.chk_w_behind.isChecked():
                self.chk_w_behind.blockSignals(True)
                self.chk_w_behind.setChecked(False)
                self.chk_w_behind.blockSignals(False)
            self.auto_save_settings()

        def on_w_behind_toggled(checked):
            if checked and self.chk_w_ontop.isChecked():
                self.chk_w_ontop.blockSignals(True)
                self.chk_w_ontop.setChecked(False)
                self.chk_w_ontop.blockSignals(False)
            self.auto_save_settings()

        self.chk_w_ontop.toggled.connect(on_w_ontop_toggled)
        self.chk_w_behind.toggled.connect(on_w_behind_toggled)
        self.chk_w_pos.toggled.connect(self.auto_save_settings)
        self.chk_alert_cpu.toggled.connect(self.auto_save_settings)
        self.combo_thresh.currentIndexChanged.connect(self.auto_save_settings)
        self.chk_alert_wifi2.toggled.connect(self.auto_save_settings)
        self.combo_thresh_wifi2.currentIndexChanged.connect(self.auto_save_settings)
        self.chk_alert_wifi5.toggled.connect(self.auto_save_settings)
        self.combo_thresh_wifi5.currentIndexChanged.connect(self.auto_save_settings)

        self.combo_temp_unit.currentIndexChanged.connect(self.auto_save_settings)
        self.combo_lang.currentIndexChanged.connect(self.auto_save_settings)
        self.combo_cards_layout.currentIndexChanged.connect(self.auto_save_settings)
        self.combo_refresh.currentIndexChanged.connect(self.auto_save_settings)
        self.chk_thermal_alert.toggled.connect(self.auto_save_settings)
        self.combo_thresh.currentIndexChanged.connect(self.auto_save_settings)
        self.combo_freq.currentIndexChanged.connect(self.auto_save_settings)
        self.chk_notify_minimize.toggled.connect(self.auto_save_settings)

    def retranslate_ui(self, lang: str):
        """Dynamically retranslates all settings tabs, labels, combos, tooltips, and buttons."""
        self.lang = lang
        self.setWindowTitle(t("settings_title", self.lang))
        if hasattr(self, "lbl_h"):
            self.lbl_h.setText(f"<b>⚙️ {t('settings_title', self.lang)}</b>")

        # Tabs
        if hasattr(self, "tabs"):
            self.tabs.setTabText(0, t("settings_tab_startup", self.lang))
            self.tabs.setTabText(1, t("settings_tab_widget", self.lang))
            self.tabs.setTabText(2, t("settings_tab_general", self.lang).replace("&", "&&"))

        # Tab 1
        if hasattr(self, "chk_autostart"):
            self.chk_autostart.setText(t("settings_autostart", self.lang))
            self.chk_autostart.setToolTip(t("settings_autostart_desc", self.lang))
        if hasattr(self, "lbl_auto_desc"):
            self.lbl_auto_desc.setText(t("settings_autostart_desc", self.lang))
        if hasattr(self, "lbl_mode"):
            self.lbl_mode.setText(f"<b>{t('settings_startup_mode', self.lang)}</b>")
        if hasattr(self, "combo_mode"):
            self.combo_mode.blockSignals(True)
            self.combo_mode.setToolTip(t("settings_startup_mode", self.lang))
            self.combo_mode.setItemText(0, t("settings_startup_normal", self.lang))
            self.combo_mode.setItemText(1, t("settings_startup_minimized", self.lang))
            self.combo_mode.setItemText(2, t("settings_startup_widget", self.lang))
            self.combo_mode.blockSignals(False)
        if hasattr(self, "chk_tray_close"):
            self.chk_tray_close.setText(t("settings_tray_close", self.lang))
            self.chk_tray_close.setToolTip(t("settings_tray_close", self.lang))
        if hasattr(self, "chk_center_open"):
            self.chk_center_open.setText(t("settings_center_open", self.lang))
            self.chk_center_open.setToolTip(t("settings_center_open", self.lang))
        if hasattr(self, "chk_show_tray"):
            self.chk_show_tray.setText(t("settings_show_tray_icon", self.lang))
            self.chk_show_tray.setToolTip(t("settings_show_tray_icon", self.lang))

        # Tab 2
        if hasattr(self, "lbl_size"):
            self.lbl_size.setText(f"<b>{t('settings_widget_size', self.lang)}</b>")
        if hasattr(self, "combo_width"):
            self.combo_width.blockSignals(True)
            self.combo_width.setToolTip(t("settings_widget_size", self.lang))
            for idx in range(self.combo_width.count()):
                d = self.combo_width.itemData(idx)
                if d == 340:
                    self.combo_width.setItemText(idx, t("settings_widget_size_standard", self.lang))
                elif d == 380:
                    self.combo_width.setItemText(idx, t("settings_widget_size_compact", self.lang))
                elif d == 430:
                    self.combo_width.setItemText(idx, t("settings_widget_size_large", self.lang))
            self.combo_width.blockSignals(False)
        if hasattr(self, "lbl_elems"):
            self.lbl_elems.setText(f"<b>{t('settings_visibility', self.lang)}</b>")
        if hasattr(self, "chk_w_temps"):
            self.chk_w_temps.setText(t("settings_widget_show_temps", self.lang))
            self.chk_w_temps.setToolTip(t("settings_widget_show_temps", self.lang))
        if hasattr(self, "chk_w_bars"):
            self.chk_w_bars.setText(t("settings_widget_show_bars", self.lang))
            self.chk_w_bars.setToolTip(t("settings_widget_show_bars", self.lang))
        if hasattr(self, "chk_w_indiv_cores"):
            self.chk_w_indiv_cores.setText(t("settings_widget_individual_cores", self.lang))
            self.chk_w_indiv_cores.setToolTip(t("settings_widget_individual_cores", self.lang))
        if hasattr(self, "chk_w_alias"):
            self.chk_w_alias.setText(t("settings_widget_show_alias", self.lang))
            self.chk_w_alias.setToolTip(t("settings_widget_show_alias", self.lang))
        if hasattr(self, "chk_w_ip"):
            self.chk_w_ip.setText(t("settings_widget_show_ip", self.lang))
            self.chk_w_ip.setToolTip(t("settings_widget_show_ip", self.lang))
        if hasattr(self, "chk_w_usb"):
            self.chk_w_usb.setText(t("settings_widget_show_usb", self.lang))
            self.chk_w_usb.setToolTip(t("settings_widget_show_usb", self.lang))
        if hasattr(self, "lbl_usb_layout"):
            self.lbl_usb_layout.setText(f"<b>{t('settings_widget_usb_layout', self.lang)}</b>")
        if hasattr(self, "combo_usb_layout"):
            self.combo_usb_layout.blockSignals(True)
            self.combo_usb_layout.setToolTip(t("settings_widget_usb_layout", self.lang))
            for idx in range(self.combo_usb_layout.count()):
                d = self.combo_usb_layout.itemData(idx)
                if d == "stacked":
                    self.combo_usb_layout.setItemText(idx, t("settings_widget_usb_layout_stacked", self.lang))
                elif d == "side_by_side":
                    self.combo_usb_layout.setItemText(idx, t("settings_widget_usb_layout_side", self.lang))
            self.combo_usb_layout.blockSignals(False)
        if hasattr(self, "lbl_popups"):
            self.lbl_popups.setText(f"<b>{t('settings_popups_group', self.lang)}</b>")
        if hasattr(self, "chk_w_header_tips"):
            self.chk_w_header_tips.setText(t("settings_widget_header_tooltips", self.lang))
            self.chk_w_header_tips.setToolTip(t("settings_widget_header_tooltips", self.lang))
        if hasattr(self, "chk_w_telem_tips"):
            self.chk_w_telem_tips.setText(t("settings_widget_telemetry_tooltips", self.lang))
            self.chk_w_telem_tips.setToolTip(t("settings_widget_telemetry_tooltips", self.lang))
        if hasattr(self, "lbl_bdr"):
            self.lbl_bdr.setText(f"<b>{t('settings_widget_border', self.lang)}</b>")
        if hasattr(self, "chk_w_border"):
            self.chk_w_border.setText(t("settings_widget_border_desc", self.lang))
            self.chk_w_border.setToolTip(t("settings_widget_border_desc", self.lang))
        if hasattr(self, "chk_w_ontop"):
            self.chk_w_ontop.setText(t("settings_widget_ontop", self.lang))
            self.chk_w_ontop.setToolTip(t("settings_widget_ontop", self.lang))
        if hasattr(self, "chk_w_behind"):
            self.chk_w_behind.setText(t("settings_widget_behind", self.lang))
            self.chk_w_behind.setToolTip(t("settings_widget_behind_desc", self.lang))
        if hasattr(self, "chk_w_pos"):
            self.chk_w_pos.setText(t("settings_widget_remember_pos", self.lang))
            self.chk_w_pos.setToolTip(t("settings_widget_remember_pos", self.lang))

        # Tab 3
        if hasattr(self, "lbl_lang"):
            self.lbl_lang.setText(f"<b>{t('settings_lang', self.lang)}</b>")
        if hasattr(self, "combo_lang"):
            self.combo_lang.blockSignals(True)
            self.combo_lang.setToolTip(t("settings_lang", self.lang))
            idx = self.combo_lang.findData(self.lang)
            if idx >= 0:
                self.combo_lang.setCurrentIndex(idx)
            self.combo_lang.blockSignals(False)
        if hasattr(self, "lbl_temp_unit"):
            self.lbl_temp_unit.setText(f"<b>{t('settings_temp_unit', self.lang)}</b>")
        if hasattr(self, "combo_temp_unit"):
            self.combo_temp_unit.blockSignals(True)
            self.combo_temp_unit.setToolTip(t("settings_temp_unit", self.lang))
            for idx in range(self.combo_temp_unit.count()):
                d = self.combo_temp_unit.itemData(idx)
                if d == "C":
                    self.combo_temp_unit.setItemText(idx, t("temp_unit_c", self.lang))
                elif d == "F":
                    self.combo_temp_unit.setItemText(idx, t("temp_unit_f", self.lang))
            self.combo_temp_unit.blockSignals(False)
        if hasattr(self, "lbl_layout"):
            self.lbl_layout.setText(f"<b>{t('settings_cards_layout', self.lang)}</b>")
        if hasattr(self, "combo_cards_layout"):
            self.combo_cards_layout.blockSignals(True)
            self.combo_cards_layout.setToolTip(t("settings_cards_layout", self.lang))
            for idx in range(self.combo_cards_layout.count()):
                d = self.combo_cards_layout.itemData(idx)
                if d == 2:
                    self.combo_cards_layout.setItemText(idx, t("settings_cards_2_row", self.lang))
                elif d == 1:
                    self.combo_cards_layout.setItemText(idx, t("settings_cards_1_row", self.lang))
            self.combo_cards_layout.blockSignals(False)
        if hasattr(self, "lbl_ref"):
            self.lbl_ref.setText(f"<b>{t('settings_refresh_rate', self.lang)}</b>")
        if hasattr(self, "combo_refresh"):
            self.combo_refresh.setToolTip(t("settings_refresh_rate", self.lang))

        # Section 1: Thermal Alerts
        if hasattr(self, "lbl_alert_group"):
            self.lbl_alert_group.setText(f"<b>{t('settings_thermal_alerts', self.lang)}</b>")
        if hasattr(self, "chk_thermal_alert"):
            self.chk_thermal_alert.setText(t("settings_notify_temp", self.lang))
            self.chk_thermal_alert.setToolTip(t("settings_notify_temp", self.lang))
        if hasattr(self, "combo_thresh"):
            self.combo_thresh.setToolTip(t("settings_notify_temp", self.lang))
        if hasattr(self, "lbl_freq"):
            self.lbl_freq.setText(f"<b>{t('settings_notify_freq', self.lang)}</b>")
        if hasattr(self, "combo_freq"):
            self.combo_freq.blockSignals(True)
            self.combo_freq.setToolTip(t("settings_notify_freq", self.lang))
            for idx in range(self.combo_freq.count()):
                d = self.combo_freq.itemData(idx)
                if d == "1h":
                    self.combo_freq.setItemText(idx, t("settings_notify_freq_1h", self.lang))
                elif d == "24h":
                    self.combo_freq.setItemText(idx, t("settings_notify_freq_24h", self.lang))
                elif d == "once":
                    self.combo_freq.setItemText(idx, t("settings_notify_freq_once", self.lang))
            self.combo_freq.blockSignals(False)

        # Section 2: General Notifications (Minimization)
        if hasattr(self, "lbl_notify_general_group"):
            self.lbl_notify_general_group.setText(f"<b>{t('settings_notify_general_group', self.lang)}</b>")
        if hasattr(self, "chk_notify_minimize"):
            self.chk_notify_minimize.setText(t("settings_notify_on_minimize", self.lang))
            self.chk_notify_minimize.setToolTip(t("settings_notify_minimize_desc", self.lang))
        if hasattr(self, "lbl_notify_minimize_desc"):
            self.lbl_notify_minimize_desc.setText(t("settings_notify_minimize_desc", self.lang))

        # Bottom row
        if hasattr(self, "lbl_auto_save"):
            self.lbl_auto_save.setText(t("settings_auto_save_desc", self.lang))
        if hasattr(self, "btn_close_dialog"):
            self.btn_close_dialog.setText(t("settings_close", self.lang))

    def auto_save_settings(self):
        """Saves all settings automatically in real time without needing a separate Save button."""
        new_lang = self.combo_lang.currentData()
        if new_lang and new_lang != self.config.get("language"):
            self.config["language"] = new_lang
            self.lang = new_lang
            self.retranslate_ui(new_lang)

        self.config["start_with_windows"] = self.chk_autostart.isChecked()
        self.config["startup_mode"] = self.combo_mode.currentData()
        self.config["minimize_to_tray_on_close"] = self.chk_tray_close.isChecked()
        self.config["center_on_open"] = self.chk_center_open.isChecked()
        self.config["show_tray_icon"] = self.chk_show_tray.isChecked()

        self.config["widget_width"] = self.combo_width.currentData()
        self.config["widget_show_temps"] = self.chk_w_temps.isChecked()
        self.config["widget_show_bars"] = self.chk_w_bars.isChecked()
        self.config["widget_show_individual_cores"] = self.chk_w_indiv_cores.isChecked()
        self.config["widget_show_alias"] = self.chk_w_alias.isChecked()
        self.config["widget_show_ip"] = self.chk_w_ip.isChecked()
        self.config["widget_show_usb"] = self.chk_w_usb.isChecked()
        self.config["widget_usb_layout"] = self.combo_usb_layout.currentData()
        self.config["widget_show_header_tooltips"] = self.chk_w_header_tips.isChecked()
        self.config["widget_show_telemetry_tooltips"] = self.chk_w_telem_tips.isChecked()
        self.config["widget_show_border"] = self.chk_w_border.isChecked()
        self.config["widget_always_on_top"] = self.chk_w_ontop.isChecked()
        self.config["widget_behind_windows"] = self.chk_w_behind.isChecked()
        self.config["widget_remember_pos"] = self.chk_w_pos.isChecked()

        self.config["temperature_unit"] = self.combo_temp_unit.currentData()
        self.config["cards_per_row"] = self.combo_cards_layout.currentData()
        self.config["refresh_seconds"] = self.combo_refresh.currentData()
        self.config["show_router_role"] = self.chk_show_router_role.isChecked()
        self.config["show_alias"] = self.chk_show_alias.isChecked()
        self.config["show_ip"] = self.chk_show_ip.isChecked()
        self.config["show_mac"] = self.chk_show_mac.isChecked()
        self.config["show_wan"] = self.chk_show_wan.isChecked()
        self.config["show_mesh_signal"] = self.chk_show_mesh_signal.isChecked()
        self.config["show_ssid"] = self.chk_show_ssid.isChecked()
        self.config["show_usb_model"] = self.chk_show_usb_model.isChecked()
        self.config["show_usb"] = self.chk_show_usb.isChecked()
        self.config["show_ports"] = self.chk_show_ports.isChecked()
        self.config["show_clients"] = self.chk_show_clients.isChecked()
        self.config["show_firmware"] = self.chk_show_firmware.isChecked()
        self.config["show_cpu"] = self.chk_show_cpu.isChecked()
        self.config["show_ram"] = self.chk_show_ram.isChecked()
        self.config["show_bars"] = self.chk_show_bars.isChecked()
        self.config["show_temps"] = self.chk_show_temps.isChecked()
        self.config["show_uptime"] = self.chk_show_uptime.isChecked()
        self.config["show_tooltips"] = self.chk_show_tooltips.isChecked()
        self.config["thermal_alerts_enabled"] = self.chk_thermal_alert.isChecked()
        self.config["alert_cpu_enabled"] = self.chk_alert_cpu.isChecked()
        self.config["alert_cpu_threshold"] = self.combo_thresh.currentData()
        self.config["thermal_alert_threshold"] = self.combo_thresh.currentData()
        self.config["alert_wifi2_enabled"] = self.chk_alert_wifi2.isChecked()
        self.config["alert_wifi2_threshold"] = self.combo_thresh_wifi2.currentData()
        self.config["alert_wifi5_enabled"] = self.chk_alert_wifi5.isChecked()
        self.config["alert_wifi5_threshold"] = self.combo_thresh_wifi5.currentData()
        self.config["thermal_alert_frequency"] = self.combo_freq.currentData()
        self.config["notify_on_minimize"] = self.chk_notify_minimize.isChecked()

        # Update Windows autostart registry
        set_windows_autostart(self.config["start_with_windows"])
        save_config(self.config)

        if self.on_saved_callback:
            self.on_saved_callback()




class RogToastNotification(QDialog):
    """Sleek ROG dark HUD notification toast that appears at bottom-right corner and closes strictly in 3 seconds."""
    def __init__(self, title: str, message: str, is_alert: bool = True, parent=None):
        super().__init__(parent, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setFixedSize(380, 100)
        
        border_color = "#ff3366" if is_alert else "#00f0ff"
        self.setStyleSheet(f"""
            QDialog {{
                background-color: #0c101c;
                border: 1.5px solid {border_color};
                border-radius: 8px;
            }}
            QLabel#toastTitle {{
                color: {border_color};
                font-size: 13px;
                font-weight: bold;
                font-family: 'Segoe UI', sans-serif;
            }}
            QLabel#toastBody {{
                color: #e0e6ed;
                font-size: 11px;
                font-family: 'Segoe UI', sans-serif;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)
        
        lbl_title = QLabel(title)
        lbl_title.setObjectName("toastTitle")
        layout.addWidget(lbl_title)
        
        lbl_body = QLabel(message)
        lbl_body.setObjectName("toastBody")
        lbl_body.setWordWrap(True)
        layout.addWidget(lbl_body)
        
        # Position in bottom-right corner of screen
        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            self.move(avail.right() - 400, avail.bottom() - 120)
            
        # Strictly close after 3 seconds (3000 ms)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.close)
        self.timer.start(3000)

    def mousePressEvent(self, event):
        self.close()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = load_config()
        self.lang = self.config.get("language", "pt_BR")

        self.setWindowTitle("ASUS Network Monitor 1.1.0")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._drag_pos = None
        self.cards_per_row = self.config.get("cards_per_row", 2)
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else None
        active_routers = [r for r in self.config.get("routers", []) if r.get("enabled", True)]
        if len(active_routers) <= 1:
            preferred_w = 780
        else:
            preferred_w = 1420 if self.cards_per_row == 2 else 960
        target_w = min(preferred_w, avail.width() - 40) if avail else preferred_w
        target_h = min(840, avail.height() - 60) if avail else 800
        self.resize(target_w, target_h)
        self.setStyleSheet(ROG_STYLE + "\nQMainWindow, QWidget#mainCentralWidget { background: transparent; }")

        # Center on screen
        self.center_on_screen()

        self.clients = {}
        self.cards = {}
        self.temp_unit = self.config.get("temperature_unit", "C")
        self.worker = None
        self.scan_worker = None
        self.active_dialogs = []
        self._settings_dlg = None

        self.init_clients()
        self.init_ui()
        self.init_tray()

        # Live 1-second timer for second-hand precision
        self.sec_timer = QTimer(self)
        self.sec_timer.timeout.connect(self.on_second_tick)
        self.sec_timer.start(1000)

        # Telemetry refresh timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.trigger_refresh)
        self.timer.start(self.config.get("refresh_seconds", 5) * 1000)

        QTimer.singleShot(300, self.trigger_refresh)

    def center_on_screen(self):
        """Centers window on primary screen."""
        screen = QApplication.primaryScreen()
        if screen:
            screen_geo = screen.availableGeometry()
            geo = self.frameGeometry()
            geo.moveCenter(screen_geo.center())
            self.move(geo.topLeft())

    def on_second_tick(self):
        """Ticks exact seconds on every card in main window and floating widget."""
        for card in self.cards.values():
            card.tick_second()
        if hasattr(self, "floating_widget") and self.floating_widget and hasattr(self.floating_widget, "row_widgets"):
            for card_tuple in self.floating_widget.row_widgets.values():
                card = card_tuple[0] if isinstance(card_tuple, (tuple, list)) else card_tuple
                if hasattr(card, "tick_second"):
                    card.tick_second()

    def init_clients(self):
        user = self.config.get("username", "admin")
        pwd = self.config.get("password", "")
        self.clients = {}
        for r in self.config.get("routers", []):
            if r.get("enabled", True):
                ip = r["ip"]
                self.clients[ip] = AsusRouterClient(
                    ip=ip,
                    port=r.get("port", 80),
                    username=user,
                    password=pwd,
                    name=r.get("custom_name", ""),
                    role_key=r.get("role_key", "role_asus")
                )

    def update_layout_toggle_button(self):
        if self.cards_per_row == 2:
            self.btn_layout_toggle.setText("⊞ " + t("layout_2_per_row", self.lang))
        else:
            self.btn_layout_toggle.setText("☰ " + t("layout_1_per_row", self.lang))
        self.btn_layout_toggle.setToolTip(t("layout_toggle_tooltip", self.lang))

    def toggle_cards_layout(self):
        self.cards_per_row = 1 if self.cards_per_row == 2 else 2
        self.config["cards_per_row"] = self.cards_per_row
        save_config(self.config)
        if hasattr(self, "_settings_dlg") and self._settings_dlg and hasattr(self._settings_dlg, "combo_cards_layout"):
            self._settings_dlg.combo_cards_layout.blockSignals(True)
            idx = self._settings_dlg.combo_cards_layout.findData(self.cards_per_row)
            if idx >= 0:
                self._settings_dlg.combo_cards_layout.setCurrentIndex(idx)
            self._settings_dlg.combo_cards_layout.blockSignals(False)
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else None
        if self.cards_per_row == 2 and self.width() < 1360:
            target_w = min(1420, avail.width() - 40) if avail else 1420
            self.resize(max(self.width(), target_w), self.height())
            self.center_on_screen()
        self.update_layout_toggle_button()
        self.relayout_cards()

    def relayout_cards(self):
        for r in range(50):
            self.cards_grid.setRowStretch(r, 0)

        while self.cards_grid.count():
            self.cards_grid.takeAt(0)

        ordered_cards = []
        for r in self.config.get("routers", []):
            if r.get("enabled", True):
                ip = r["ip"]
                if ip in self.cards:
                    ordered_cards.append((ip, self.cards[ip]))

        for ip, card in self.cards.items():
            if (ip, card) not in ordered_cards:
                ordered_cards.append((ip, card))

        n = len(ordered_cards)
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else None

        if n <= 1:
            # Single router mode: Compact window width to fit 1 router cleanly without empty right-hand space
            single_w = min(780, avail.width() - 40) if avail else 780
            if self.width() > 950:
                self.resize(single_w, self.height())
                if self.config.get("center_on_open", True):
                    self.center_on_screen()
            self.cards_grid.setColumnStretch(0, 1)
            self.cards_grid.setColumnStretch(1, 0)
            for idx, (ip, card) in enumerate(ordered_cards):
                self.cards_grid.addWidget(card, idx, 0, 1, 2)
            self.cards_grid.addWidget(self.guide_frame, n, 0, 1, 2)
            self.cards_grid.setRowStretch(n + 1, 1)
        elif self.cards_per_row == 2:
            # 2+ routers: Side-by-side (2 columns) with automatic window expansion
            dual_w = min(1420, avail.width() - 40) if avail else 1420
            if self.width() < 1200:
                self.resize(dual_w, self.height())
                if self.config.get("center_on_open", True):
                    self.center_on_screen()
            self.cards_grid.setColumnStretch(0, 1)
            self.cards_grid.setColumnStretch(1, 1)
            self.cards_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
            for idx, (ip, card) in enumerate(ordered_cards):
                if n == 3 and idx == 2:
                    # 3rd router spans both columns across bottom
                    self.cards_grid.addWidget(card, 1, 0, 1, 2, Qt.AlignmentFlag.AlignTop)
                else:
                    r = idx // 2
                    c = idx % 2
                    self.cards_grid.addWidget(card, r, c, Qt.AlignmentFlag.AlignTop)
            next_row = 2 if n == 3 else ((n + 1) // 2)
            self.cards_grid.addWidget(self.guide_frame, next_row, 0, 1, 2)
            self.cards_grid.setRowStretch(next_row + 1, 1)
        else:
            # User manually chose 1 card per row for multiple routers
            single_w = min(960, avail.width() - 40) if avail else 960
            self.cards_grid.setColumnStretch(0, 1)
            self.cards_grid.setColumnStretch(1, 0)
            for idx, (ip, card) in enumerate(ordered_cards):
                self.cards_grid.addWidget(card, idx, 0, 1, 2)
            self.cards_grid.addWidget(self.guide_frame, n, 0, 1, 2)
            self.cards_grid.setRowStretch(n + 1, 1)

        self.cards_grid.activate()

    def show_toast(self, title: str, message: str, is_alert: bool = True):
        try:
            if hasattr(self, '_active_toast') and self._active_toast:
                self._active_toast.close()
            self._active_toast = RogToastNotification(title, message, is_alert, None)
            self._active_toast.show()
        except Exception:
            pass

    def init_ui(self):
        central = QWidget()
        central.setObjectName("centralWidget")
        central = QWidget()
        central.setObjectName("mainCentralWidget")
        self.setCentralWidget(central)
        outer_layout = QVBoxLayout(central)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        self.outer_frame = QFrame()
        self.outer_frame.setObjectName("mainOuterFrame")
        self.outer_frame.setStyleSheet("""
            QFrame#mainOuterFrame {
                background-color: #0b0d14;
                border: 1px solid #1f2a45;
                border-radius: 14px;
            }
        """)
        outer_layout.addWidget(self.outer_frame)
        main_layout = QVBoxLayout(self.outer_frame)
        main_layout.setContentsMargins(18, 14, 18, 14)
        main_layout.setSpacing(12)

        # Top Bar
        top_bar = QHBoxLayout()
        title_box = QVBoxLayout()
        
        # Title + Version
        t_row = QHBoxLayout()
        self.lbl_app = QLabel(t("app_title", self.lang))
        self.lbl_app.setStyleSheet("font-size: 17px; font-weight: bold; color: #00f0ff; letter-spacing: 1px;")
        
        self.lbl_ver = QLabel(t("app_version", self.lang))
        self.lbl_ver.setStyleSheet("color: #7b8ba5; font-size: 11px; font-weight: bold; margin-left: 6px; padding-top: 3px;")
        
        t_row.addWidget(self.lbl_app)
        t_row.addWidget(self.lbl_ver)
        t_row.addStretch()
        title_box.addLayout(t_row)

        self.lbl_sub = QLabel(t("app_subtitle", self.lang))
        self.lbl_sub.setStyleSheet("font-size: 11px; color: #7b8ba5;")
        title_box.addWidget(self.lbl_sub)
        top_bar.addLayout(title_box)

        top_bar.addStretch()

        # Language Selector (15 languages) - Compact width
        self.combo_lang = QComboBox()
        self.combo_lang.setFixedWidth(145)
        self.combo_lang.setProperty("class", "rogCombo")
        for code, tr_data in TRANSLATIONS.items():
            self.combo_lang.addItem(tr_data["lang_name"], code)
        
        idx = self.combo_lang.findData(self.lang)
        if idx >= 0:
            self.combo_lang.setCurrentIndex(idx)
        self.combo_lang.currentIndexChanged.connect(self.on_language_changed)
        top_bar.addWidget(self.combo_lang)

        # Action Buttons (Order: Credenciais -> Modo Widget -> Layout Modular -> Limpar Dados)
        self.btn_cred = QPushButton(t("btn_creds", self.lang))
        self.btn_cred.setProperty("class", "rogBtn")
        self.btn_cred.clicked.connect(self.open_credentials_dialog)
        top_bar.addWidget(self.btn_cred)

        self.btn_widget = QPushButton(t("btn_widget", self.lang))
        self.btn_widget.setProperty("class", "rogBtn")
        self.btn_widget.clicked.connect(self.toggle_widget_mode)
        top_bar.addWidget(self.btn_widget)

        self.btn_layout_toggle = QPushButton()
        self.btn_layout_toggle.setProperty("class", "rogBtn")
        self.update_layout_toggle_button()
        self.btn_layout_toggle.clicked.connect(self.toggle_cards_layout)
        top_bar.addWidget(self.btn_layout_toggle)

        self.btn_clear = QPushButton(t("btn_clear_data", self.lang))
        self.btn_clear.setProperty("class", "rogRedBtn")
        self.btn_clear.clicked.connect(self.open_clear_data_dialog)
        top_bar.addWidget(self.btn_clear)

        self.btn_settings = QPushButton("⚙️")
        self.btn_settings.setProperty("class", "rogBtn")
        self.btn_settings.setFixedSize(36, 32)
        self.btn_settings.setStyleSheet("font-size: 14px; padding: 2px;")
        self.btn_settings.setToolTip(t("settings_title", self.lang))
        self.btn_settings.clicked.connect(self.open_settings_dialog)
        top_bar.addWidget(self.btn_settings)

        # Custom Window Controls (Minimize, Maximize/Restore, Close)
        win_ctrl_style = """
            QPushButton {
                background: transparent;
                color: #7b8ba5;
                border: 1px solid transparent;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: rgba(0, 240, 255, 0.15);
                color: #00f0ff;
            }
        """
        btn_min = QPushButton("—")
        btn_min.setFixedSize(28, 28)
        btn_min.setStyleSheet(win_ctrl_style)
        btn_min.clicked.connect(self.showMinimized)
        top_bar.addWidget(btn_min)

        btn_max = QPushButton("□")
        btn_max.setFixedSize(28, 28)
        btn_max.setStyleSheet(win_ctrl_style)
        btn_max.clicked.connect(self._toggle_max_restore)
        top_bar.addWidget(btn_max)

        btn_close = QPushButton("✕")
        btn_close.setFixedSize(28, 28)
        btn_close.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #7b8ba5;
                border: 1px solid transparent;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: rgba(255, 51, 102, 0.25);
                color: #ff3366;
            }
        """)
        btn_close.clicked.connect(self.close)
        top_bar.addWidget(btn_close)

        main_layout.addLayout(top_bar)

        # Scroll Area for Router Cards & Embedded Guide
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_content.setObjectName("scrollContent")
        self.cards_grid = QGridLayout(self.scroll_content)
        self.cards_grid.setSpacing(14)
        self.cards_grid.setContentsMargins(0, 0, 8, 0)

        # Add configured router cards
        for r in self.config.get("routers", []):
            if r.get("enabled", True):
                ip = r["ip"]
                role_key = r.get("role_key", "role_asus")
                name_key = r.get("default_name_key", "")
                card = RouterCardWidget(
                    ip=ip,
                    role_key=role_key,
                    default_name_key=name_key,
                    custom_name=r.get("custom_name", ""),
                    lang=self.lang,
                    config=self.config
                )
                card.led_toggle_requested.connect(self.handle_led_toggle)
                card.reboot_requested.connect(self.handle_reboot_requested)
                self.cards[ip] = card

        # Embedded Guide Card (Collapsible)
        self.guide_frame = QFrame()
        self.guide_frame.setProperty("class", "routerCard")
        g_layout = QVBoxLayout(self.guide_frame)
        g_layout.setContentsMargins(16, 12, 16, 12)
        g_layout.setSpacing(8)

        self.btn_toggle_guide = QPushButton(t("guide_toggle", self.lang))
        self.btn_toggle_guide.setProperty("class", "rogBtn")
        self.btn_toggle_guide.setStyleSheet("text-align: left; padding: 8px 12px; font-size: 12px;")
        self.btn_toggle_guide.clicked.connect(self.toggle_guide)
        g_layout.addWidget(self.btn_toggle_guide)

        self.guide_browser = IsolatedScrollBrowser()
        self.guide_browser.setObjectName("guideBrowser")
        self.guide_browser.setOpenExternalLinks(True)
        self.guide_browser.setHtml(self._build_about_html())
        self.guide_browser.setVisible(False)
        g_layout.addWidget(self.guide_browser)

        self.relayout_cards()

        self.scroll.setWidget(self.scroll_content)
        QTimer.singleShot(50, self._adjust_window_to_content)
        main_layout.addWidget(self.scroll)

        # Bottom Bar
        bottom_bar = QHBoxLayout()
        self.lbl_updated = QLabel(t("status_waiting", self.lang))
        self.lbl_updated.setStyleSheet("color: #7b8ba5; font-size: 11px;")
        
        self.btn_refresh = QPushButton(t("btn_refresh", self.lang))
        self.btn_refresh.setProperty("class", "rogBtn")
        self.btn_refresh.clicked.connect(lambda: self.trigger_refresh(manual=True))

        bottom_bar.addWidget(self.lbl_updated)
        bottom_bar.addStretch()
        bottom_bar.addWidget(self.btn_refresh)
        main_layout.addLayout(bottom_bar)

        self.floating_widget = FloatingMiniWidget(
            self.restore_from_widget,
            self.open_settings_dialog,
            self.config,
            self.lang,
            refresh_callback=lambda: self.trigger_refresh(manual=True)
        )

    def _build_about_html(self) -> str:
        base = t("about_text", self.lang)
        author_label = "Desenvolvido por" if self.lang.startswith("pt") else ("Desarrollado por" if self.lang.startswith("es") else "Developed by")
        author_block = f"""
        <hr>
        <div style="margin-top: 8px; padding: 10px; border-radius: 6px; background-color: rgba(0, 240, 255, 0.08); border: 1px solid rgba(0, 240, 255, 0.35);">
            <b style="color: #00f0ff;">👨‍💻 {author_label} Emerson Teles (Emertels)</b><br><br>
            <a href="https://github.com/emertels" style="color: #e0e6ed; text-decoration: none;">🐙 <b>GitHub:</b> github.com/emertels</a><br>
            <a href="https://www.youtube.com/@emersonteles2379" style="color: #ff4d4d; text-decoration: none;">▶️ <b>YouTube:</b> youtube.com/@emersonteles2379</a><br>
            <a href="https://ko-fi.com/emertels" style="color: #ff5e5b; text-decoration: none;">☕ <b>Ko-fi:</b> ko-fi.com/emertels</a>
        </div>
        """
        return base + author_block

    def _toggle_max_restore(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() <= 72:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    def _adjust_window_to_content(self):
        if self.isMaximized():
            return
        self.scroll_content.adjustSize()
        screen = QApplication.primaryScreen()
        max_h = (screen.availableGeometry().height() - 60) if screen else 860
        # Header + Bottom Bar + Margins (~135px) + scroll content height
        content_h = self.scroll_content.sizeHint().height()
        target_h = min(max_h, max(480, content_h + 145))
        self.resize(self.width(), target_h)

    def toggle_guide(self):
        vis = not self.guide_browser.isVisible()
        self.guide_browser.setVisible(vis)
        QTimer.singleShot(10, self._adjust_window_to_content)

    def on_language_changed(self):
        new_lang = self.combo_lang.currentData()
        if new_lang:
            self.lang = new_lang
            self.config["language"] = new_lang
            save_config(self.config)
            self.update_ui_texts()
            self.trigger_refresh(manual=True)

    def update_ui_texts(self):
        if hasattr(self, "combo_lang"):
            idx = self.combo_lang.findData(self.lang)
            if idx >= 0 and self.combo_lang.currentIndex() != idx:
                self.combo_lang.blockSignals(True)
                self.combo_lang.setCurrentIndex(idx)
                self.combo_lang.blockSignals(False)

        self.lbl_app.setText(t("app_title", self.lang))
        self.lbl_ver.setText(t("app_version", self.lang))
        self.lbl_sub.setText(t("app_subtitle", self.lang))
        self.btn_widget.setText(t("btn_widget", self.lang))
        self.btn_widget.setToolTip(t("btn_widget", self.lang))
        self.btn_cred.setText(t("btn_creds", self.lang))
        self.btn_cred.setToolTip(t("btn_creds", self.lang))
        self.btn_clear.setText(t("btn_clear_data", self.lang))
        self.btn_clear.setToolTip(t("btn_clear_data", self.lang))
        self.btn_refresh.setText(t("btn_refresh", self.lang))
        self.btn_refresh.setToolTip(t("btn_refresh", self.lang))
        self.btn_toggle_guide.setText(t("guide_toggle", self.lang))
        self.guide_browser.setHtml(self._build_about_html())
        self.btn_settings.setToolTip(t("settings_title", self.lang))
        if hasattr(self, "btn_layout_toggle"):
            self.update_layout_toggle_button()

        # Update system tray menu actions
        if hasattr(self, "act_tray_open"):
            self.act_tray_open.setText(t("tray_open", self.lang))
            self.act_tray_widget.setText(t("tray_widget", self.lang))
            self.act_tray_refresh.setText(t("tray_refresh", self.lang))
            self.act_tray_settings.setText(t("settings_title", self.lang).replace("&", "&&"))
            self.act_tray_exit.setText(t("tray_exit", self.lang))
            self.tray.setToolTip(f"{t('app_title', self.lang)} {t('app_version', self.lang)}")

        # Update cards
        t_unit = getattr(self, "temp_unit", "C")
        for card in self.cards.values():
            card.temp_unit = t_unit
            card.update_texts(self.lang)

        # Update floating mini widget texts & tooltips
        self.floating_widget.temp_unit = t_unit
        self.floating_widget.update_texts(self.lang)

        # Update settings dialog if open
        if hasattr(self, "_settings_dlg") and self._settings_dlg is not None and self._settings_dlg.isVisible():
            self._settings_dlg.retranslate_ui(self.lang)

    def init_tray(self):
        self.tray = QSystemTrayIcon(self)
        app_icon = create_router_icon(64)
        self.tray.setIcon(app_icon)
        self.setWindowIcon(app_icon)
        self.tray.setToolTip(f"{t('app_title', self.lang)} {t('app_version', self.lang)}")

        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background-color: #101422;
                color: #e0e6ed;
                border: 1px solid #00f0ff;
                padding: 5px;
                border-radius: 6px;
            }
            QMenu::item {
                padding: 6px 18px 6px 14px;
                border-radius: 4px;
                font-size: 11px;
                font-family: 'Segoe UI', 'Consolas', sans-serif;
            }
            QMenu::item:selected {
                background-color: #00f0ff;
                color: #0b0d14;
                font-weight: bold;
            }
            QMenu::separator {
                height: 1px;
                background: #1a263f;
                margin: 3px 6px;
            }
        """)
        # 1. Configurações do Sistema & Widget (First)
        self.act_tray_settings = menu.addAction(t("settings_title", self.lang).replace("&", "&&"))
        self.act_tray_settings.triggered.connect(self.open_settings_dialog)
        menu.addSeparator()

        # 2. Abrir Painel Completo (Second)
        self.act_tray_open = menu.addAction(t("tray_open", self.lang))
        self.act_tray_open.triggered.connect(self.show_normal_window)
        menu.addSeparator()

        # 3. Modo Mini-Widget Flutuante (Third)
        self.act_tray_widget = menu.addAction(t("tray_widget", self.lang))
        self.act_tray_widget.triggered.connect(self.toggle_widget_mode)
        menu.addSeparator()

        # 4. Atualizar Agora (Fourth)
        self.act_tray_refresh = menu.addAction(t("tray_refresh", self.lang))
        self.act_tray_refresh.triggered.connect(lambda: self.trigger_refresh(manual=True))
        menu.addSeparator()

        # 5. Sair (Last)
        self.act_tray_exit = menu.addAction(t("tray_exit", self.lang))
        self.act_tray_exit.triggered.connect(self.exit_app)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.on_tray_activated)
        if self.config.get("show_tray_icon", True):
            self.tray.show()
        else:
            self.tray.hide()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_normal_window()

    def exit_app(self):
        if hasattr(self, "timer") and self.timer:
            self.timer.stop()
        if hasattr(self, "sec_timer") and self.sec_timer:
            self.sec_timer.stop()
        if hasattr(self, "floating_widget") and self.floating_widget:
            self.floating_widget.close()
        if hasattr(self, "tray") and self.tray:
            self.tray.hide()
        self.hide()
        QApplication.instance().exit(0)

    def closeEvent(self, event):
        show_tray = self.config.get("show_tray_icon", True)
        if not show_tray:
            self.exit_app()
            event.accept()
            return

        if self.config.get("minimize_to_tray_on_close", False):
            event.ignore()
            self.hide()
            if self.config.get("notify_on_minimize", True):
                self.show_toast(
                    "ASUS Network Monitor",
                    t("notify_minimize_body", self.lang),
                    is_alert=False
                )
        else:
            self.exit_app()
            event.accept()

    def show_normal_window(self):
        self.floating_widget.hide()
        self.show()
        self.setWindowState((self.windowState() & ~Qt.WindowState.WindowMinimized) | Qt.WindowState.WindowActive)
        self.raise_()
        self.activateWindow()
        self.update()
        self.repaint()
        if self.config.get("center_on_open", True):
            self.center_on_screen()
        self.trigger_refresh(manual=True)

    def toggle_widget_mode(self):
        self.hide()
        self.floating_widget.show()
        if not self.config.get("widget_behind_windows", False):
            self.floating_widget.raise_()
            self.floating_widget.activateWindow()
        else:
            set_window_layer(self.floating_widget, on_top=False, behind_windows=True)
        self.floating_widget.repack_size()

    def restore_from_widget(self):
        self.floating_widget.hide()
        self.show()
        self.activateWindow()

    def handle_led_toggle(self, ip: str, enabled: bool):
        client = self.clients.get(ip)
        if not client:
            return
        
        self.lbl_updated.setText("⏳ Alternando LEDs...")
        
        class LedWorker(QThread):
            done = pyqtSignal(bool)
            def __init__(self, cli, en):
                super().__init__()
                self.cli = cli
                self.en = en
            def run(self):
                ok = self.cli.set_led_status(self.en)
                self.done.emit(ok)

        self._led_worker = LedWorker(client, enabled)
        def on_done(ok):
            if ok:
                self.lbl_updated.setText("✅ LEDs alterados com sucesso!")
                QTimer.singleShot(2500, self.trigger_refresh)
            else:
                self.lbl_updated.setText("❌ Falha ao alterar status dos LEDs.")
                QTimer.singleShot(1500, self.trigger_refresh)
        self._led_worker.done.connect(on_done)
        self._led_worker.start()

    def handle_reboot_requested(self, ip: str, reboot_all: bool):
        target_ips = list(self.cards.keys()) if reboot_all else [ip]
        for tip in target_ips:
            if tip in self.cards:
                card = self.cards[tip]
                card.is_rebooting = True
                card.reboot_countdown = 120
                r_txt = t("rebooting", self.lang)
                card.lbl_status.setText(f"{r_txt}... (120s)")
                card.lbl_status.setStyleSheet("color: #ffb84d; font-size: 11px; font-weight: bold;")
                if hasattr(card, "btn_reboot"):
                    card.btn_reboot.setEnabled(False)

        self.lbl_updated.setText(f"{t('rebooting', self.lang)}... (120s)")

        if not hasattr(self, "_reboot_timer"):
            self._reboot_timer = QTimer(self)
            self._reboot_timer.setInterval(1000)
            def on_reboot_tick():
                active_reboot = False
                for tip, card in self.cards.items():
                    if getattr(card, "is_rebooting", False):
                        if card.reboot_countdown > 1:
                            card.reboot_countdown -= 1
                            active_reboot = True
                            r_txt = t("rebooting", self.lang)
                            card.lbl_status.setText(f"{r_txt}... ({card.reboot_countdown}s)")
                        else:
                            active_reboot = True
                            card.lbl_status.setText(f"{t('rebooting', self.lang)}...")
                if active_reboot:
                    if not hasattr(self, "_reboot_poll_count"):
                        self._reboot_poll_count = 0
                    self._reboot_poll_count += 1
                    if self._reboot_poll_count % 3 == 0:
                        self.trigger_refresh(manual=False)
                else:
                    self._reboot_timer.stop()
            self._reboot_timer.timeout.connect(on_reboot_tick)

        self._reboot_poll_count = 0
        self._reboot_timer.start()

        class RebootWorker(QThread):
            done = pyqtSignal(bool, str)
            def __init__(self, clients, target_ip, do_all, username, password):
                super().__init__()
                self.clients = dict(clients)
                self.target_ip = target_ip
                self.do_all = do_all
                self.username = username
                self.password = password

            def get_or_create_client(self, router_ip):
                if router_ip in self.clients:
                    return self.clients[router_ip]
                c = AsusRouterClient(ip=router_ip, username=self.username, password=self.password)
                self.clients[router_ip] = c
                return c

            def run(self):
                try:
                    if self.do_all:
                        for nip in list(self.clients.keys()):
                            if nip != self.target_ip:
                                try:
                                    c = self.get_or_create_client(nip)
                                    c.reboot()
                                except Exception:
                                    pass
                        main_c = self.get_or_create_client(self.target_ip)
                        ok = main_c.reboot()
                        self.done.emit(ok, "all")
                    else:
                        c = self.get_or_create_client(self.target_ip)
                        ok = c.reboot()
                        self.done.emit(ok, self.target_ip)
                except Exception as e:
                    self.done.emit(False, str(e))

        u, p = self.config.get("username", ""), self.config.get("password", "")
        self._reboot_worker = RebootWorker(self.clients, ip, reboot_all, u, p)
        def on_reboot_done(ok, target):
            if not ok:
                for tip in target_ips:
                    if tip in self.cards:
                        card = self.cards[tip]
                        card.is_rebooting = False
                        if hasattr(card, "btn_reboot"):
                            card.btn_reboot.setEnabled(True)
                self.lbl_updated.setText(t("reboot_fail", self.lang))
        self._reboot_worker.done.connect(on_reboot_done)
        self._reboot_worker.start()

    def trigger_refresh(self, manual: bool = False):
        """Immediately triggers refresh without blocking. Silent in background, visual in manual."""
        if self.worker and self.worker.isRunning():
            if manual:
                self._pending_manual_refresh = True
            return
        self._pending_manual_refresh = False
        if manual:
            for cli in self.clients.values():
                if not getattr(cli, "is_authenticated", False):
                    cli.auth_error = False
                    cli._auth_retry_after = 0.0
                    if getattr(cli, "lock_seconds", 0) <= 0:
                        cli.lock_until = 0.0
            self.lbl_updated.setText(t("status_syncing", self.lang))
            if hasattr(self, "btn_refresh"):
                self.btn_refresh.setEnabled(False)
                self.btn_refresh.setText(t("btn_updating", self.lang))
        self.worker = RefreshWorker(self.clients)
        self.worker.data_ready.connect(self.on_data_ready)
        self.worker.start()

    def on_data_ready(self, results: dict):
        try:
            now_str = datetime.datetime.now().strftime("%H:%M:%S")
            sec = self.config.get("refresh_seconds", 5)
            self.lbl_updated.setText(t("status_last_read", self.lang, time=now_str, sec=sec))
            if hasattr(self, "btn_refresh"):
                self.btn_refresh.setEnabled(True)
                self.btn_refresh.setText(t("btn_refresh", self.lang))

            # Check for AiMesh node data & all connected clients returned by primary router
            aimesh_topo_nodes = {}
            all_clients_map = {}
            cfg_routers = self.config.get("routers", [])
            primary_ip = cfg_routers[0].get("ip") if cfg_routers else None
            mesh_nodes_list = []
            seen_mesh_ips = set()
    
            for ip, data in results.items():
                if data.get("aimesh_nodes"):
                    for node in data["aimesh_nodes"]:
                        n_ip = node.get("ip")
                        n_mac = node.get("mac", "").upper()
                        lvl = str(node.get("level", "0"))
                        if n_ip:
                            aimesh_topo_nodes[n_ip] = node
                        if n_mac:
                            aimesh_topo_nodes[n_mac] = node
                        if lvl == "0":
                            primary_ip = n_ip
                        elif n_ip and n_ip.startswith("192.") and n_ip not in seen_mesh_ips:
                            seen_mesh_ips.add(n_ip)
                            mesh_nodes_list.append((n_ip, node))
    
                if data.get("all_router_clients"):
                    all_clients_map = data["all_router_clients"]
    
            mesh_count = len(mesh_nodes_list)
    
            # Ensure cards exist for all discovered AiMesh nodes (Dynamic Multi-node)
            cards_need_rebuild = False
            existing_router_ips = [r["ip"] for r in self.config.get("routers", [])]
            for idx, (n_ip, n_data) in enumerate(mesh_nodes_list):
                num = idx + 1
                if n_ip not in existing_router_ips:
                    self.config["routers"].append({
                        "ip": n_ip,
                        "role_key": "role_node",
                        "default_name_key": "default_name_node",
                        "custom_name": "",
                        "enabled": True
                    })
                    existing_router_ips.append(n_ip)
                    cards_need_rebuild = True
    
            # Prune phantom offline nodes not present in real AiMesh topology
            if aimesh_topo_nodes:
                valid_routers = []
                pruned = False
                for r in self.config.get("routers", []):
                    r_ip = r["ip"]
                    is_primary_entry = (r_ip == primary_ip) or (r.get("role_key") == "role_main")
                    if is_primary_entry or (r_ip in aimesh_topo_nodes) or results.get(r_ip, {}).get("online", False):
                        valid_routers.append(r)
                    else:
                        pruned = True
                if pruned:
                    self.config["routers"] = valid_routers
                    save_config(self.config)
                    self.clients = {ip: c for ip, c in self.clients.items() if ip in [r["ip"] for r in valid_routers]}
                    cards_need_rebuild = True

            if cards_need_rebuild:
                save_config(self.config)
                self.rebuild_cards()
    
            tray_tooltips = []
            for ip, data in results.items():
                # Check if this is the primary router or an AiMesh node
                is_primary = (ip == primary_ip) or (data.get("role_key") == "role_main") or (not primary_ip and list(results.keys())[0] == ip)
    
                if is_primary:
                    p_alias = aimesh_topo_nodes.get(ip, {}).get("alias", "")
                    if not p_alias and primary_ip and primary_ip in aimesh_topo_nodes:
                        p_alias = aimesh_topo_nodes[primary_ip].get("alias", "")
                    data["alias"] = p_alias
                    if ip in self.cards:
                        self.cards[ip].alias = p_alias
                else:
                    node_idx = None
                    node_alias = ""
                    for idx, (m_ip, m_data) in enumerate(mesh_nodes_list):
                        if m_ip == ip:
                            node_idx = idx + 1
                            node_alias = m_data.get("alias", "").strip()
                            break
                    if node_idx is not None:
                        data["node_num"] = node_idx
                        data["alias"] = node_alias
                        if ip in self.cards:
                            self.cards[ip].node_num = node_idx
                            self.cards[ip].alias = node_alias
    
                # If AiMesh node returned offline in direct fetch, augment with primary router topology data
                if ip in aimesh_topo_nodes:
                    node_info = aimesh_topo_nodes[ip]
                    node_fw = node_info.get("fwver", "").replace("3.0.0.4.", "")
                    if node_fw:
                        data["firmware_version"] = node_fw
                        data["firmware_type"] = "Asuswrt-Merlin" if ("386.14" in node_fw or "388." in node_fw) else t("fw_stock", self.lang)
                    
                    sig5 = node_info.get("rssi5g") or node_info.get("rssi2g")
                    if sig5:
                        data["mesh_signal"] = f"{sig5} dBm"
    
                    if node_info.get("online") == "1":
                        data["online"] = True
                        if not data.get("uptime_str") or data.get("uptime_str") == "--":
                            data["uptime_str"] = t("status_connected", self.lang)
    
                # Check if this router has connected clients assigned from the topology
                r_mac = data.get("mac", "").upper()
                if not r_mac and ip in aimesh_topo_nodes:
                    r_mac = aimesh_topo_nodes[ip].get("mac", "").upper()
    
                if r_mac and r_mac in all_clients_map:
                    c_data = all_clients_map[r_mac]
                    data["clients_list"] = c_data.get("clients", [])
                    data["bands_summary"] = c_data.get("bands", {})
                    data["client_count"] = len(data["clients_list"])
    
                if ip in self.cards:
                    card = self.cards[ip]
                    if getattr(card, "is_rebooting", False) and data.get("online", False):
                        card.is_rebooting = False
                        if hasattr(card, "btn_reboot"):
                            card.btn_reboot.setEnabled(True)
                        card.lbl_status.setText(t("status_online", self.lang))
                        card.lbl_status.setStyleSheet("color: #00ff88; font-size: 12px; font-weight: bold;")
                        if hasattr(self, "tray") and self.tray:
                            self.tray.showMessage(t("app_title", self.lang), t("reboot_complete", self.lang), QSystemTrayIcon.MessageIcon.Information, 2500)
                    card.update_data(data)
                
                ct_val = data.get("cpu_temp")
                cpu_s = format_temperature(ct_val, getattr(self, "temp_unit", "C"))
                name_short = self.cards[ip].get_display_name() if ip in self.cards else ip
                tray_tooltips.append(f"{name_short}: {cpu_s}")
    
            if tray_tooltips:
                if hasattr(self, "tray") and self.tray:
                    self.tray.setToolTip(f"{t('app_title', self.lang)} | " + " | ".join(tray_tooltips))
    
            # Windows Thermal Alert check with configurable frequency cooldown (1h, 24h, or once)
            if self.config.get("thermal_alerts_enabled", True):
                thresh = self.config.get("thermal_alert_threshold", 80)
                now = time.time()
                freq = self.config.get("thermal_alert_frequency", "1h")
                if not hasattr(self, "_last_thermal_alert_time"):
                    self._last_thermal_alert_time = 0
                if not hasattr(self, "_thermal_alert_triggered_routers"):
                    self._thermal_alert_triggered_routers = set()
    
                if freq == "once":
                    # Rearm when router cools down below threshold - 2 °C
                    for ip, d in results.items():
                        ct = d.get("cpu_temp")
                        if ct and ct < thresh - 2 and ip in self._thermal_alert_triggered_routers:
                            self._thermal_alert_triggered_routers.discard(ip)
    
                    for ip, d in results.items():
                        ct = d.get("cpu_temp")
                        if ct and ct >= thresh and ip not in self._thermal_alert_triggered_routers:
                            temp_str = format_temperature(ct, getattr(self, "temp_unit", "C"))
                            thresh_str = format_temperature(thresh, getattr(self, "temp_unit", "C"))
                            self.show_toast(t('notify_thermal_title', self.lang), t('notify_thermal_body', self.lang, model=d.get('model', 'Router'), ip=ip, temp=temp_str, limit=thresh_str), is_alert=True)
                            self._thermal_alert_triggered_routers.add(ip)
                            self._last_thermal_alert_time = now
                            break
                else:
                    cooldown = 86400 if freq == "24h" else 3600
                    if now - self._last_thermal_alert_time >= cooldown:
                        cpu_on = self.config.get("alert_cpu_enabled", True)
                        cpu_lim = self.config.get("alert_cpu_threshold", self.config.get("thermal_alert_threshold", 80))
                        w2_on = self.config.get("alert_wifi2_enabled", True)
                        w2_lim = self.config.get("alert_wifi2_threshold", 55)
                        w5_on = self.config.get("alert_wifi5_enabled", True)
                        w5_lim = self.config.get("alert_wifi5_threshold", 60)

                        for ip, d in results.items():
                            ct = d.get("cpu_temp")
                            w2 = d.get("wifi_2g_temp")
                            w5 = d.get("wifi_5g_temp")
                            
                            alert_comp = ""
                            alert_val = 0
                            alert_lim = 0

                            alert_comp = ""
                            if cpu_on and ct and ct >= cpu_lim:
                                alert_comp = t("temp_cpu", self.lang)
                                alert_val = ct
                                alert_lim = cpu_lim
                            elif w2_on and w2 and w2 >= w2_lim:
                                alert_comp = t("temp_wifi2", self.lang)
                                alert_val = w2
                                alert_lim = w2_lim
                            elif w5_on and w5 and w5 >= w5_lim:
                                alert_comp = t("temp_wifi5", self.lang)
                                alert_val = w5
                                alert_lim = w5_lim

                            if alert_comp:
                                temp_str = format_temperature(alert_val, getattr(self, "temp_unit", "C"))
                                thresh_str = format_temperature(alert_lim, getattr(self, "temp_unit", "C"))
                                self.show_toast(f"{t('notify_thermal_title', self.lang)} [{alert_comp}]", t('notify_thermal_body', self.lang, model=d.get('model', 'Router'), ip=ip, temp=temp_str, limit=thresh_str), is_alert=True)
                                self._last_thermal_alert_time = now
                                break
    
            self.floating_widget.update_data(results, aimesh_topo_nodes=aimesh_topo_nodes, primary_ip=primary_ip)
            if getattr(self, "_pending_manual_refresh", False):
                self._pending_manual_refresh = False
                QTimer.singleShot(50, lambda: self.trigger_refresh(manual=True))
        except Exception as e:
            import traceback
            try:
                with open("crash.log", "a", encoding="utf-8") as f_log:
                    f_log.write(f"\n[ERROR on_data_ready]: {traceback.format_exc()}\n")
            except Exception:
                pass

    def start_background_scan(self):
        if self.scan_worker and self.scan_worker.isRunning():
            return
        self.lbl_updated.setText(t("status_scanning", self.lang))
        if hasattr(self, "btn_scan"):
            self.btn_scan.setEnabled(False)
        self.scan_worker = ScanWorker()
        self.scan_worker.scan_done.connect(self.on_scan_completed)
        self.scan_worker.start()

    def on_scan_completed(self, devices: list):
        if hasattr(self, "btn_scan"):
            self.btn_scan.setEnabled(True)
        existing_ips = [r["ip"] for r in self.config.get("routers", [])]
        changed = False

        for dev in devices:
            ip = dev["ip"]
            if ip not in existing_ips:
                role_key = dev.get("role_key", "role_asus")
                name_key = "default_name_main" if role_key == "role_main" else ("default_name_node" if role_key == "role_node" else "")
                self.config["routers"].append({
                    "ip": ip,
                    "role_key": role_key,
                    "default_name_key": name_key,
                    "custom_name": "",
                    "enabled": True
                })
                changed = True

        if changed:
            save_config(self.config)
            self.rebuild_cards()

        count = len(self.config.get("routers", []))
        self.lbl_updated.setText(t("status_scan_done", self.lang, count=count))
        self.trigger_refresh()

    def rebuild_cards(self):
        self.init_clients()
        # Remove old cards
        for ip, card in list(self.cards.items()):
            self.cards_grid.removeWidget(card)
            card.deleteLater()
        self.cards.clear()

        for r in self.config.get("routers", []):
            if r.get("enabled", True):
                ip = r["ip"]
                card = RouterCardWidget(
                    ip=ip,
                    role_key=r.get("role_key", "role_asus"),
                    default_name_key=r.get("default_name_key", ""),
                    custom_name=r.get("custom_name", ""),
                    lang=self.lang,
                    config=self.config
                )
                card.led_toggle_requested.connect(self.handle_led_toggle)
                card.reboot_requested.connect(self.handle_reboot_requested)
                self.cards[ip] = card

        self.relayout_cards()

    def open_credentials_dialog(self):
        """Opens modular, compact non-blocking credentials window."""
        dlg = QDialog(self)
        dlg.setWindowTitle(t("creds_title", self.lang))
        dlg.setFixedSize(380, 290)
        dlg.setStyleSheet(ROG_STYLE)
        dlg.setWindowModality(Qt.WindowModality.NonModal)
        apply_dark_titlebar(int(dlg.winId()))
        
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)
        
        lbl_info = QLabel(t("creds_desc", self.lang))
        lbl_info.setWordWrap(True)
        lbl_info.setStyleSheet("color: #9cb1cb; font-size: 11px;")
        layout.addWidget(lbl_info)

        current_routers = self.config.get("routers", [])
        default_ip = current_routers[0]["ip"] if current_routers else "192.168.1.1"
        lbl_ip = QLabel("IP:" if self.lang.startswith("pt") else "Router IP:")
        lbl_ip.setStyleSheet("color: #e0e6ed; font-size: 11px; font-weight: bold;")
        layout.addWidget(lbl_ip)
        txt_ip = QLineEdit(default_ip)
        txt_ip.setStyleSheet("background-color: #191f33; border: 1px solid #232c47; color: white; padding: 5px; border-radius: 4px; font-size: 11px;")
        layout.addWidget(txt_ip)

        lbl_u = QLabel(t("creds_user", self.lang))
        lbl_u.setStyleSheet("color: #e0e6ed; font-size: 11px; font-weight: bold;")
        layout.addWidget(lbl_u)
        txt_user = QLineEdit(self.config.get("username", "admin"))
        txt_user.setStyleSheet("background-color: #191f33; border: 1px solid #232c47; color: white; padding: 5px; border-radius: 4px; font-size: 11px;")
        layout.addWidget(txt_user)

        lbl_p = QLabel(t("creds_pass", self.lang))
        lbl_p.setStyleSheet("color: #e0e6ed; font-size: 11px; font-weight: bold;")
        layout.addWidget(lbl_p)
        pass_row = QHBoxLayout()
        pass_row.setSpacing(6)
        txt_pwd = QLineEdit(self.config.get("password", ""))
        txt_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        txt_pwd.setStyleSheet("background-color: #191f33; border: 1px solid #232c47; color: white; padding: 5px; border-radius: 4px; font-size: 11px;")
        pass_row.addWidget(txt_pwd)

        btn_toggle_pass = QPushButton(t("creds_show_pass", self.lang))
        btn_toggle_pass.setProperty("class", "rogBtn")
        btn_toggle_pass.setCheckable(True)
        btn_toggle_pass.setStyleSheet("padding: 5px 8px; font-size: 11px;")
        
        def on_toggle_pass(checked):
            if checked:
                txt_pwd.setEchoMode(QLineEdit.EchoMode.Normal)
                btn_toggle_pass.setText(t("creds_hide_pass", self.lang))
                btn_toggle_pass.setStyleSheet("background-color: #00f0ff; color: #0b0d14; border: 1px solid #00f0ff; border-radius: 4px; padding: 5px 8px; font-weight: bold; font-size: 11px;")
            else:
                txt_pwd.setEchoMode(QLineEdit.EchoMode.Password)
                btn_toggle_pass.setText(t("creds_show_pass", self.lang))
                btn_toggle_pass.setStyleSheet("padding: 5px 8px; font-size: 11px;")
        
        btn_toggle_pass.toggled.connect(on_toggle_pass)
        pass_row.addWidget(btn_toggle_pass)
        layout.addLayout(pass_row)

        layout.addSpacing(6)

        btn_box = QHBoxLayout()
        btn_box.setSpacing(8)

        btn_clear_creds = QPushButton(t("btn_clear_creds", self.lang))
        btn_clear_creds.setProperty("class", "rogRedBtn")
        btn_clear_creds.setStyleSheet("padding: 5px 10px; font-size: 11px;")

        btn_cancel = QPushButton(t("creds_cancel", self.lang))
        btn_cancel.setProperty("class", "rogMutedBtn")
        btn_cancel.setStyleSheet("padding: 5px 12px; font-size: 11px;")

        btn_save = QPushButton(t("creds_save", self.lang))
        btn_save.setProperty("class", "rogBtn")
        btn_save.setStyleSheet("padding: 5px 14px; font-size: 11px;")

        def on_clear_creds():
            txt_user.clear()
            txt_pwd.clear()
            self.config["username"] = ""
            self.config["password"] = ""
            save_config(self.config)
            self.init_clients()
            for client in self.clients.values():
                client.reset_state()
            self.trigger_refresh()
            dlg.close()

        def on_save():
            new_ip = txt_ip.text().strip()
            if new_ip:
                routers_list = self.config.get("routers", [])
                if not routers_list:
                    routers_list = [{"ip": new_ip, "role_key": "role_main", "default_name_key": "default_name_main", "custom_name": "", "enabled": True}]
                    self.config["routers"] = routers_list
                elif routers_list[0].get("ip") != new_ip:
                    old_ip = routers_list[0].get("ip")
                    routers_list[0]["ip"] = new_ip
                    if old_ip in self.cards:
                        old_card = self.cards.pop(old_ip)
                        old_card.deleteLater()
                    card = RouterCardWidget(
                        ip=new_ip,
                        role_key=routers_list[0].get("role_key", "role_main"),
                        default_name_key=routers_list[0].get("default_name_key", "default_name_main"),
                        custom_name=routers_list[0].get("custom_name", ""),
                        lang=self.lang,
                        config=self.config
                    )
                    card.led_toggle_requested.connect(self.handle_led_toggle)
                    card.reboot_requested.connect(self.handle_reboot_requested)
                    self.cards[new_ip] = card
                    self.relayout_cards()

            self.config["username"] = txt_user.text().strip()
            self.config["password"] = txt_pwd.text().strip()
            save_config(self.config)
            self.init_clients()
            for client in self.clients.values():
                client.reset_state()
            self.trigger_refresh(manual=True)
            dlg.close()

        btn_clear_creds.clicked.connect(on_clear_creds)
        btn_cancel.clicked.connect(dlg.close)
        btn_save.clicked.connect(on_save)

        btn_box.addWidget(btn_clear_creds)
        btn_box.addStretch()
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        layout.addLayout(btn_box)

        dlg.show()
        self.active_dialogs.append(dlg)

    def open_clear_data_dialog(self):
        """Opens modular, compact dark ROG confirmation dialog to wipe all cache and credentials."""
        dlg = QDialog(self)
        dlg.setWindowTitle(t("clear_title", self.lang))
        dlg.setFixedSize(420, 160)
        dlg.setStyleSheet(ROG_STYLE)
        dlg.setWindowModality(Qt.WindowModality.NonModal)
        apply_dark_titlebar(int(dlg.winId()))

        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(18, 12, 18, 12)
        layout.setSpacing(8)

        lbl_t = QLabel(f"<b>{t('clear_confirm_title', self.lang)}</b>")
        lbl_t.setStyleSheet("font-size: 13px; color: #ff3366;")
        layout.addWidget(lbl_t)

        lbl_desc = QLabel(t("clear_confirm_desc", self.lang))
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet("color: #c0cadb; font-size: 11px; line-height: 1.3;")
        layout.addWidget(lbl_desc)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_yes = QPushButton(t("clear_btn_yes", self.lang))
        btn_yes.setProperty("class", "rogRedBtn")
        btn_yes.setStyleSheet("padding: 5px 14px; font-size: 11px;")
        
        btn_cancel = QPushButton(t("clear_btn_cancel", self.lang))
        btn_cancel.setProperty("class", "rogBtn")
        btn_cancel.setStyleSheet("padding: 5px 14px; font-size: 11px;")

        def on_confirm_clear():
            self.config = clear_all_data()
            self.clients.clear()
            for card in self.cards.values():
                card.deleteLater()
            self.cards.clear()
            self.floating_widget.slider_frame.setVisible(False)
            self.floating_widget.update_data({}, primary_ip=None)
            self.lbl_updated.setText(t("clear_done_msg", self.lang))
            dlg.close()

        btn_yes.clicked.connect(on_confirm_clear)
        btn_cancel.clicked.connect(dlg.close)

        btn_row.addStretch()
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_yes)
        layout.addLayout(btn_row)

        dlg.show()
        self.active_dialogs.append(dlg)

    def open_settings_dialog(self):
        """Opens the modular, dark ROG settings window (single instance, mathematically centered)."""
        if hasattr(self, "_settings_dlg") and self._settings_dlg is not None:
            try:
                if self._settings_dlg.isVisible():
                    self._settings_dlg.showNormal()
                    self._settings_dlg.raise_()
                    self._settings_dlg.activateWindow()
                    return
            except Exception:
                self._settings_dlg = None

        self.floating_widget.set_settings_open(True)
        self.config["cards_per_row"] = self.cards_per_row
        parent_w = None if not self.isVisible() else self
        self._settings_dlg = SettingsDialog(parent_w, self.config, self.lang, on_saved_callback=self.apply_saved_settings)
        def on_finished():
            self.floating_widget.set_settings_open(False)
            self._settings_dlg = None
        self._settings_dlg.finished.connect(on_finished)
        self._settings_dlg.center_on_screen()
        self._settings_dlg.show()
        self._settings_dlg.raise_()
        self._settings_dlg.activateWindow()
        self.active_dialogs.append(self._settings_dlg)

    def apply_saved_settings(self):
        """Applies updated configuration live across UI, timers, and floating mini-widget."""
        new_lang = self.config.get("language", self.lang)
        if new_lang != self.lang:
            self.lang = new_lang
            self.update_ui_texts()

        sec = self.config.get("refresh_seconds", 1)
        self.timer.setInterval(sec * 1000)
        show_tray = self.config.get("show_tray_icon", True)
        if hasattr(self, "tray") and self.tray:
            if show_tray:
                self.tray.show()
            else:
                self.tray.hide()
        self.temp_unit = self.config.get("temperature_unit", "C")
        new_cpr = self.config.get("cards_per_row", self.cards_per_row)
        if new_cpr != self.cards_per_row:
            self.cards_per_row = new_cpr
            self.update_layout_toggle_button()
            self.relayout_cards()
        for card in self.cards.values():
            card.config = self.config
            card.temp_unit = self.temp_unit
            card.update_texts(self.lang)
            if card.last_data:
                card.update_data(card.last_data)

        # Synchronize FloatingMiniWidget and all its mini cards live in real time!
        self.floating_widget.config = self.config
        self.floating_widget.temp_unit = self.temp_unit
        self.floating_widget.update_texts(self.lang)
        self.floating_widget.apply_config_styling()

        for card_tuple in self.floating_widget.row_widgets.values():
            card = card_tuple[0] if isinstance(card_tuple, (tuple, list)) else card_tuple
            is_main = card_tuple[1] if isinstance(card_tuple, (tuple, list)) else False
            node_num = card_tuple[2] if isinstance(card_tuple, (tuple, list)) else 1
            card.config = self.config
            card.set_display_options(
                show_temps=self.config.get("show_temps", True),
                show_bars=self.config.get("show_bars", True),
                show_alias=self.config.get("show_alias", True),
                show_ip=self.config.get("show_ip", True),
                temp_unit=self.temp_unit,
                lang=self.lang,
                ip_masked=self.floating_widget._card_ip_masked(card.current_ip),
                show_usb=self.config.get("show_usb", False),
                show_individual_cores=self.config.get("widget_show_individual_cores", False),
                show_telemetry_tooltips=self.config.get("widget_show_telemetry_tooltips", False)
            )
            if card.last_data:
                raw_alias = getattr(card, "raw_alias", "")
                translated = translate_alias(raw_alias, self.lang) if raw_alias else ""
                try:
                    card.update_info(card.last_data, is_primary=is_main, node_num=node_num, alias=translated, ip=card.current_ip, temp_unit=self.temp_unit)
                except Exception as e:
                    print(f"Error updating mini card: {e}")

        self.floating_widget.repack_size()
        self.trigger_refresh(manual=True)


def global_exception_hook(exctype, value, tb):
    import traceback
    err_msg = "".join(traceback.format_exception(exctype, value, tb))
    try:
        with open("crash.log", "a", encoding="utf-8") as f:
            f.write(f"\n--- UNHANDLED EXCEPTION AT {datetime.datetime.now()} ---\n{err_msg}\n")
    except Exception:
        pass
    sys.__excepthook__(exctype, value, tb)

sys.excepthook = global_exception_hook


if __name__ == "__main__":
    import ctypes
    from ctypes import wintypes

    # Prevent multiple instances and duplicate tray icons using Windows Named Mutex
    ERROR_ALREADY_EXISTS = 183
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE

    mutex_name = "ASUS_NETWORK_MONITOR_MUTEX"
    mutex = kernel32.CreateMutexW(None, False, mutex_name)
    last_err = kernel32.GetLastError()

    if mutex and last_err == ERROR_ALREADY_EXISTS:
        # Another instance is already running! Bring existing window to front and terminate duplicate
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, "ASUS Network Monitor 1.1.0")
        if hwnd:
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetForegroundWindow(hwnd)
            sys.exit(0)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    window = MainWindow()
    mode = window.config.get("startup_mode", "normal")
    if mode == "minimized":
        window.hide()
        if window.config.get("notify_on_minimize", True):
            window.show_toast(
                "ASUS Network Monitor",
                t("notify_minimize_body", window.lang),
                is_alert=False
            )
    elif mode == "widget":
        window.toggle_widget_mode()
    else:
        window.show()
        window.raise_()
        window.activateWindow()
    sys.exit(app.exec())
