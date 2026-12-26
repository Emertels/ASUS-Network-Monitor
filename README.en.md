# ⚡ ASUS Network Monitor — Network & Thermal Telemetry for ASUS Routers

<p align="center">
  <a href="README.md">🇧🇷 Português</a> | <b>🇺🇸 English</b>
</p>

[![Release](https://img.shields.io/badge/Release-v1.1.0-blue.svg)](https://github.com/Emertels/ASUS-Network-Monitor/releases)
[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![GUI Framework](https://img.shields.io/badge/GUI-PyQt6-green.svg)](https://riverbankcomputing.com/software/pyqt/)
[![Android](https://img.shields.io/badge/Android-Kotlin%20%2F%20Compose-3DDC84.svg)](https://developer.android.com/jetpack/compose)
[![i18n](https://img.shields.io/badge/i18n-15%20Languages-success.svg)](#-15-native-languages)
[![Portable Build](https://img.shields.io/badge/Build-Portable%20EXE%20%26%20APK-blueviolet.svg)](https://github.com/Emertels/ASUS-Network-Monitor/releases)
[![License](https://img.shields.io/badge/License-MIT-brightgreen.svg)](LICENSE)
[![OS](https://img.shields.io/badge/OS-Windows%2010%20%2F%2011%20%7C%20Android-0078D6.svg)](https://www.microsoft.com/windows)

A modern, lightweight, and portable real-time network and thermal diagnostics monitor for **Windows (PC)** and **Android (APK)**, built for **ASUS** routers (RT-AC, RT-AX, ROG Rapture, TUF Gaming, ZenWiFi) running stock **Asuswrt** or **Asuswrt-Merlin**, with full dynamic **AiMesh** node support.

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

## 📋 Table of Contents

1. [About the Project](#-about-the-project)
2. [Key Features](#-key-features)
3. [Router & Firmware Compatibility](#-router--firmware-compatibility)
4. [Floating ROG Thermal Mini-Widget](#-floating-rog-thermal-mini-widget)
5. [15 Native Languages](#-15-native-languages)
6. [Installation & Usage](#-installation--usage)
7. [Project Structure](#-project-structure)
8. [Legal Disclaimer](#-legal-disclaimer)
9. [License](#-license)
10. [About the Author](#-about-the-author)

---

## 🌟 About the Project

**ASUS Network Monitor** was designed for PC enthusiasts, gamers, and network administrators who want to keep tabs on their ASUS router and AiMesh nodes directly from the Windows Desktop or an Android phone, without having to repeatedly log in to the heavy web browser interface.

Sporting an aesthetic inspired by the **ROG (Republic of Gamers)** design language, the app provides real-time telemetry, automated network topology discovery, physical port inspection, accurate per-band client breakdown, and fast hardware controls.

---

## ✨ Key Features

- **🌡️ Real-Time Thermal Telemetry:**
  - Continuous tracking of **CPU (SoC)** and **Wi-Fi 2.4 GHz**, **5 GHz**, and **6 GHz** radio temperatures.
  - Displays in **°C** or **°F** with customizable high-temperature threshold alerts.
- **🕸️ Full AiMesh Topology Support:**
  - Automatic discovery and live telemetry of the primary router and all connected AiMesh satellite nodes.
  - View Mesh link signal strength (dBm), system uptime, RAM consumption, and per-core CPU load for each node individually.
- **📱 Accurate Connected Clients Breakdown:**
  - Detailed client table with hostname, IP address, MAC address, and Wi-Fi signal level.
  - Color-coded connection tags: **2.4 GHz** (amber), **5 GHz** (cyan), **6 GHz** (purple), and **LAN Cable** (green).
  - Unified deduplicated client counter across root router and mesh nodes.
- **🔌 Ethernet Port & USB Monitoring:**
  - Real-time link diagnostics for physical **WAN** and **LAN** ports (negotiated link speed: 100 Mbps, 1 Gbps, 2.5 Gbps).
  - Storage drive and modem detection on **USB 2.0 / 3.0** ports.
- **🪟 Floating Mini-Widget (ROG Thermal HUD):**
  - Ultra-compact desktop HUD widget displaying temperatures and CPU/RAM load.
  - Choose between **Always on Top** or pinned **Behind Windows** directly onto desktop wallpaper.
  - Collapsible controls header, smooth opacity slider, and optional neon accent border.
- **💡 Direct Hardware Controls:**
  - Instant 1-click toggle to turn all router/node **status LEDs** on or off.
  - Safe remote **reboot** with confirmation dialog.
- **🌍 15 Native Languages:**
  - Complete native translation across all screens, dialogs, context menus, and tooltips.
- **📲 Native Android Companion App (APK):**
  - Built with **Kotlin + Jetpack Compose**, delivering the same dark theme, smoothness, and complete feature parity.

---

## 📡 Router & Firmware Compatibility

| Line / Model | Thermal Telemetry (CPU/Wi-Fi) | AiMesh Support | LED Control | Remote Reboot |
| :--- | :---: | :---: | :---: | :---: |
| **ASUS RT-AC Series (RT-AC68U, RT-AC86U, RT-AC88U, etc.)** | ✅ Supported | ✅ Supported | ✅ Supported | ✅ Supported |
| **ASUS RT-AX / Wi-Fi 6 Series (RT-AX58U, RT-AX86U, RT-AX88U, etc.)** | ✅ Supported | ✅ Supported | ✅ Supported | ✅ Supported |
| **ROG Rapture Series (GT-AC5300, GT-AX11000, GT-AXE16000, etc.)** | ✅ Supported | ✅ Supported | ✅ Supported | ✅ Supported |
| **TUF Gaming Series (TUF-AX3000, TUF-AX5400, etc.)** | ✅ Supported | ✅ Supported | ✅ Supported | ✅ Supported |
| **ZenWiFi Series (XT8, XD4, ET8, etc.)** | ✅ Supported | ✅ Supported | ✅ Supported | ✅ Supported |
| **Stock Asuswrt Firmware** | ✅ Supported (Wi-Fi needs SSH*) | ✅ Supported | ✅ Supported | ✅ Supported |
| **Asuswrt-Merlin Firmware** | ✅ Supported (Advanced) | ✅ Supported | ✅ Supported | ✅ Supported |

> **\*Note on Wi-Fi temperatures on stock Asuswrt firmware:** Stock ASUS firmware does not expose Wi-Fi radio temperatures (2.4 GHz / 5 GHz) over the web interface — only CPU temperature. **Asuswrt-Merlin** does not require SSH.
>
> **Quick guide to enable Wi-Fi temperatures on stock firmware (PC `.exe` version):**
> 1. Open your ASUS router web panel in a browser.
> 2. Go to **Administration** → **System**.
> 3. Under **Enable SSH**, select **LAN only**.
> 4. Save/Apply the settings. The app uses the same router username and password to read radio temperatures via `wl phy_tempsense`.

---

## 🪟 Floating ROG Thermal Mini-Widget

The Mini-Widget is tailored for unobtrusive monitoring during gaming, streaming, or daily system use:

- **Collapse Controls Mode:** A single click on the arrow toggle collapses the top header and keeps only thermal and load bars visible.
- **Desktop HUD Mode:** Pin the widget behind standard application windows so it sits nicely over your wallpaper without stealing focus.
- **Opacity Slider:** 20% to 100% smooth transparency control to fit your desktop aesthetic.
- **Neon Accent:** Subtle cyan/neon glow border for quick readability on dark backgrounds.

---

## 🌐 15 Native Languages

Both the Windows and Android applications are natively localized in **15 languages**:

| Language | Code | Windows Platform | Android Platform |
| :--- | :---: | :---: | :---: |
| 🇧🇷 **Português (Brasil)** | `pt-BR` | ✅ Native | ✅ Native |
| 🇵🇹 **Português (Portugal)** | `pt-PT` | ✅ Native | ✅ Native |
| 🇺🇸 **English** | `en` | ✅ Native | ✅ Native |
| 🇪🇸 **Español** | `es` | ✅ Native | ✅ Native |
| 🇫🇷 **Français** | `fr` | ✅ Native | ✅ Native |
| 🇩🇪 **Deutsch** | `de` | ✅ Native | ✅ Native |
| 🇮🇹 **Italiano** | `it` | ✅ Native | ✅ Native |
| 🇷🇺 **Русский** | `ru` | ✅ Native | ✅ Native |
| 🇹🇷 **Türkçe** | `tr` | ✅ Native | ✅ Native |
| 🇨🇳 **简体中文** | `zh-CN` | ✅ Native | ✅ Native |
| 🇯🇵 **日本語** | `ja` | ✅ Native | ✅ Native |
| 🇰🇷 **한국어** | `ko` | ✅ Native | ✅ Native |
| 🇮🇳 **हिन्दी** | `hi` | ✅ Native | ✅ Native |
| 🇮🇩 **Bahasa Indonesia** | `id` | ✅ Native | ✅ Native |
| 🇸🇦 **العربية** | `ar` | ✅ Native | ✅ Native |

---

## 🚀 Installation & Usage

### 📦 Standalone Portable Packages
Visit the official [**Releases page**](https://github.com/Emertels/ASUS-Network-Monitor/releases) to download compiled binaries:
- **Windows (PC):** Download `ASUS_Network_Monitor_v1.1.0_Portable.exe` (self-contained, no installation or Python required).
- **Android (Smartphone/Tablet):** Download `ASUS_Network_Monitor_v1.1.0.apk` and install on your device.

### 🐍 Running from Source (Python)
For developers wishing to run from source or contribute:

1. Clone the repository:
   ```bash
   git clone https://github.com/Emertels/ASUS-Network-Monitor.git
   cd ASUS-Network-Monitor
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python ui_main.py
   ```

---

## 📁 Project Structure

```text
ASUS-Network-Monitor/
├── assets/                 # Screenshots, logos, and UI graphics
├── asus_client.py          # Asuswrt / Merlin API HTTP communication client
├── asus_scanner.py         # Subnet and router auto-discovery worker
├── ui_main.py              # Main PyQt6 interface and ROG Thermal Mini-Widget
├── config.py               # Settings manager and validation module
├── i18n.py                 # Localization dictionary covering all 15 languages
├── config.example.json     # Clean configuration template
├── requirements.txt        # Python dependency manifest (PyQt6, requests, etc.)
├── LICENSE                 # MIT Open-Source License
├── README.md               # Portuguese project documentation
└── README.en.md            # English project documentation and technical details
```

---

## ⚠️ Legal Disclaimer

This application is an independent open-source community project and **is NOT affiliated with, sponsored by, or endorsed by ASUSTeK Computer Inc. (ASUS)**. ASUS, ROG (Republic of Gamers), TUF Gaming, Asuswrt, and AiMesh are registered trademarks of their respective owners.

---

## 📄 License

Distributed under the **MIT** license. See the [LICENSE](LICENSE) file for more details.

---

## 👨‍💻 About the Author

Developed and maintained by **Emerson Teles** (known in the community as **Emertels**).

Technology enthusiast, computer hardware & systems enthusiast, gamer, and software localization/translator for Brazilian Portuguese (PT-BR). Developer focused on practical utilities, productivity software, intelligent PowerShell automations, and complete technical localization solutions bringing modern tools to the community.

### 🛠️ Projects & Contributions

- [AI-Chat-Vault](https://github.com/Emertels/AI-Chat-Vault) — Portable backup and local conversation recovery for 20+ AI platforms and assistants.
- [Antigravity — Tradução PT-BR](https://github.com/Emertels/Antigravity-Traducao-PTBR) — Complete Brazilian Portuguese localization for Google Antigravity Desktop.
- [ASUS Network Monitor](https://github.com/Emertels/ASUS-Network-Monitor) — Real-time network and thermal telemetry for ASUS routers on Windows and Android.
- [Codex Router — Tradução PT-BR](https://github.com/Emertels/CodexRouter-Traducao-PTBR) — Translation and localization package for Codex Router Control Center in PT-BR.
- [Cursor AI — Tradução PT-BR](https://github.com/Emertels/Cursor-Traducao-PTBR) — Deep localization of Cursor AI for Brazilian Portuguese.
- [Devin AI — Tradução PT-BR](https://github.com/Emertels/Devin-Traducao-PTBR) — Complete Brazilian Portuguese localization for Devin Desktop.
- [GPU Tweak III — Tradução PT-BR](https://github.com/Emertels/GPU-Tweak-III-Traducao-PTBR) — Brazilian Portuguese translation and automated installer for ASUS GPU Tweak III.
- [ICSee Desktop Viewer](https://github.com/Emertels/ICSee-Desktop-Viewer) — Modern and portable desktop app to view and control ICSee and ONVIF cameras on Windows.
- [Microsoft Photos Fix](https://github.com/Emertels/Microsoft-Photos-Fix) — Complete PowerShell and C# fix for instant launch and photo viewing in Windows Photos app.
- [Nocturne Dock](https://github.com/Emertels/NocturneDock) — Portable, minimalist dark-themed dock for Windows with multi-dock support.
- [PSBBN-Translator](https://github.com/Emertels/PSBBN-Translator) — Enterprise localization suite for the PSBBN Definitive Project (PlayStation 2) across 40 languages.
- [Silent Hill 4: The Room — Tradução PT-BR](https://github.com/Emertels/Silent-Hill-4-The-Room-Traducao-PTBR) — Complete Brazilian Portuguese translation and patch for PC.
- [Silent Hill: Homecoming — Tradução PT-BR](https://github.com/Emertels/Silent-Hill-Homecoming-Traducao-PTBR) — Complete translation and review for PC in Brazilian Portuguese.
- [Suite-Emuladores](https://github.com/Emertels/Suite-Emuladores) — Intelligent PowerShell suite for automated updates and downloads of 56 emulators and frontends.
- [Xbox 360 Controller Calibration Tool](https://github.com/Emertels/Xbox-360-Controller-Calibration-Tool) — Professional calibration utility for Xbox 360 controllers on Windows.
- [ZCode — Tradução PT-BR](https://github.com/Emertels/ZCode-Traducao-PTBR) — Complete Brazilian Portuguese localization for ZCode Desktop.

### 🌐 Connect with me & Official Communities

<div align="left">

[![GitHub](https://img.shields.io/badge/GitHub-Emertels-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/emertels)
[![Website](https://img.shields.io/badge/Website-Emerson_Teles-0070F3?style=for-the-badge&logo=googlechrome&logoColor=white)](https://emertels.github.io)
[![Discord](https://img.shields.io/badge/Discord-Emertels%20Server-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://emertels.github.io/discord)
[![X / Twitter](https://img.shields.io/badge/X_Twitter-@emertels-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/emertels)
[![YouTube](https://img.shields.io/badge/YouTube-Emerson_Teles-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/@emersonteles2379)
[![Telegram](https://img.shields.io/badge/Telegram-Aplicativos%20Mods-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/apksmodsandroid)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20Project-FF5E5B?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/emertels)

</div>
