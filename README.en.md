# ⚡ ASUS Network Monitor

<p align="center">
  <a href="README.md">🇧🇷 Português</a> | <b>🇺🇸 English</b>
</p>

[![Release](https://img.shields.io/badge/Release-v1.0.0-blue.svg)](https://github.com/Emertels/ASUS-Network-Monitor/releases)
[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![GUI Framework](https://img.shields.io/badge/GUI-PyQt6-green.svg)](https://riverbankcomputing.com/software/pyqt/)
[![Android](https://img.shields.io/badge/Android-Kotlin%20%2F%20Compose-3DDC84.svg)](https://developer.android.com/jetpack/compose)
[![i18n](https://img.shields.io/badge/i18n-15%20Languages-success.svg)](#-15-native-languages)
[![Portable Build](https://img.shields.io/badge/Build-Portable%20EXE%20%26%20APK-blueviolet.svg)](https://github.com/Emertels/ASUS-Network-Monitor/releases)
[![License](https://img.shields.io/badge/License-MIT-brightgreen.svg)](LICENSE)
[![OS](https://img.shields.io/badge/OS-Windows%2010%20%2F%2011%20%7C%20Android-0078D6.svg)](https://www.microsoft.com/windows)

A modern, lightweight, and portable real-time network and thermal diagnostics monitor for **Windows (PC)** and **Android (APK)**, built for **ASUS** routers (RT-AC, RT-AX, ROG, TUF Gaming) running stock **Asuswrt** or **Asuswrt-Merlin**, with full **AiMesh** node support.

<p align="center">
  <img src="assets/preview_dashboard.png" alt="ASUS Network Monitor Main Dashboard" width="95%">
</p>

<p align="center">
  <img src="assets/preview_widget_settings.png" alt="System Settings & Floating Mini-Widget" width="85%">
</p>

<p align="center">
  <img src="assets/preview_apk.png" alt="Android Companion App (APK) — Real-Time Mobile Monitoring" width="42%">
</p>

---

## ✨ Key Features

- **🌡️ Real-Time Thermal Telemetry:** Monitor **CPU (SoC)** and **Wi-Fi 2.4 GHz / 5 GHz / 6 GHz** radio temperatures in °C or °F with configurable thermal alerts.
- **🕸️ Full AiMesh Support:** Automatic detection of the primary router and all connected AiMesh nodes, displaying Mesh link signal strength, uptime, per-core CPU load, and RAM usage.
- **📱 Accurate Connected Devices Breakdown:** Expandable list of all connected clients with hostname, IP, MAC, RSSI (dBm), and color-coded band badges (**2.4G** amber, **5G** cyan, **6G** purple, **LAN Cable** green).
- **🔌 Ethernet Ports & USB:** Instant link speed detection for **WAN / LAN** ports and connected **USB 2.0 / 3.0** storage devices.
- **🪟 Floating Mini-Widget (PC):** Compact HUD mode that can stay always-on-top or pinned **behind windows** on your desktop, with opacity slider and optional neon border.
- **💡 Direct Hardware Controls:** Toggle router/node **LEDs** on or off and perform safe remote **reboots**.
- **🌍 15 Native Languages:** English, Portuguese (BR/PT), Spanish, French, German, Italian, Russian, Turkish, Simplified Chinese, Japanese, Korean, Hindi, Indonesian, and Arabic.
- **📲 Android Companion App (APK):** Native Kotlin + Jetpack Compose app with full feature parity.

---

## 🚀 Installation & Usage

### 📦 Portable Release (Recommended)
1. Go to [**Releases**](https://github.com/Emertels/ASUS-Network-Monitor/releases) and download:
   - **Windows:** `ASUS_Network_Monitor_v1.0.0_Portable.exe` (no installation required).
   - **Android:** `ASUS_Network_Monitor_v1.0.0.apk`.

### 🐍 Running from Source (Python)
```bash
git clone https://github.com/Emertels/ASUS-Network-Monitor.git
cd ASUS-Network-Monitor
pip install -r requirements.txt
python ui_main.py
```

---

## ⚠️ Legal Disclaimer

This application is an independent open-source community project and **is NOT affiliated with, sponsored by, or endorsed by ASUSTeK Computer Inc. (ASUS)**. ASUS, ROG, Asuswrt, and AiMesh are registered trademarks of their respective owners.

---

## 👨‍💻 About the Author

Developed and maintained by **Emerson Teles** (**Emertels**).

Technology, gaming, systems maintenance, and software localization enthusiast. Focused on practical utilities, productivity tools, intelligent PowerShell automation, and complete technical localization solutions.

### 🌐 Connect & Official Communities

<div align="left">

[![GitHub](https://img.shields.io/badge/GitHub-Emertels-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/emertels)
[![Website](https://img.shields.io/badge/Website-Emerson_Teles-0070F3?style=for-the-badge&logo=googlechrome&logoColor=white)](https://emertels.github.io)
[![Discord](https://img.shields.io/badge/Discord-Emertels%20Server-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://emertels.github.io/discord)
[![X / Twitter](https://img.shields.io/badge/X_Twitter-@emertels-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/emertels)
[![YouTube](https://img.shields.io/badge/YouTube-Emerson_Teles-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/@emersonteles2379)
[![Telegram](https://img.shields.io/badge/Telegram-Aplicativos%20Mods-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/apksmodsandroid)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20Project-FF5E5B?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/emertels)

</div>
