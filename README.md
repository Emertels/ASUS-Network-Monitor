# ⚡ ASUS Network Monitor

<p align="center">
  <b>🇧🇷 Português</b> | <a href="README.en.md">🇺🇸 English</a>
</p>

[![Release](https://img.shields.io/badge/Release-v1.0.0-blue.svg)](https://github.com/Emertels/ASUS-Network-Monitor/releases)
[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![GUI Framework](https://img.shields.io/badge/GUI-PyQt6-green.svg)](https://riverbankcomputing.com/software/pyqt/)
[![Android](https://img.shields.io/badge/Android-Kotlin%20%2F%20Compose-3DDC84.svg)](https://developer.android.com/jetpack/compose)
[![i18n](https://img.shields.io/badge/i18n-15%20Idiomas-success.svg)](#-suporte-a-15-idiomas-nativos)
[![Portable Build](https://img.shields.io/badge/Build-Portable%20EXE%20%26%20APK-blueviolet.svg)](https://github.com/Emertels/ASUS-Network-Monitor/releases)
[![License](https://img.shields.io/badge/License-MIT-brightgreen.svg)](LICENSE)
[![OS](https://img.shields.io/badge/OS-Windows%2010%20%2F%2011%20%7C%20Android-0078D6.svg)](https://www.microsoft.com/windows)

Um monitor de rede e diagnóstico térmico em tempo real moderno, leve e portátil para **Windows (PC)** e **Android (APK)**, projetado para roteadores **ASUS** (RT-AC, RT-AX, ROG, TUF Gaming) com firmware original **Asuswrt** ou **Asuswrt-Merlin**, incluindo suporte completo a nós **AiMesh**.

<p align="center">
  <img src="assets/preview_dashboard.png" alt="Painel Principal do ASUS Network Monitor" width="95%">
</p>

<p align="center">
  <img src="assets/preview_widget_settings.png" alt="Configurações do Sistema & Mini-Widget Flutuante" width="85%">
</p>

<p align="center">
  <img src="assets/preview_apk.png" alt="Versão Android (APK) — Monitoramento Mobile em Tempo Real" width="42%">
</p>

---

## ✨ Principais Funcionalidades

- **🌡️ Telemetria Térmica em Tempo Real:** Acompanhe temperaturas da **CPU (SoC)** e dos rádios **Wi-Fi 2.4 GHz**, **5 GHz** e **6 GHz** em °C ou °F com alertas térmicos configuráveis.
- **🕸️ Suporte Completo a AiMesh:** Detecção automática do roteador principal e de todos os nós AiMesh conectados, exibindo força do sinal Mesh, uptime, carga média da CPU por núcleo e consumo de memória RAM.
- **📱 Dispositivos Conectados com Precisão:** Lista expansível de todos os clientes conectados com nome, IP, MAC, força de sinal (dBm) e diferenciação visual por banda (**2.4G** em amarelo, **5G** em ciano, **6G** em roxo e **Cabo LAN** em verde), além de contagem unificada exata.
- **🔌 Portas Ethernet & USB:** Verificação instantânea da velocidade negociada nas portas **WAN / LAN** (1 Gbps, 100 Mbps, etc.) e dispositivos **USB 2.0 / 3.0** conectados.
- **🪟 Mini-Widget Flutuante (PC):** Modo compacto sempre visível ou fixado **atrás das janelas** (no plano de fundo da área de trabalho), com controle de opacidade e borda neon opcional.
- **💡 Controle Direto de Hardware:** Ligue ou desligue os **LEDs** do roteador/nós ou realize **reinicialização remota** com confirmação segura.
- **🌍 Suporte a 15 Idiomas Nativos:** Português (BR/PT), Inglês, Espanhol, Francês, Alemão, Italiano, Russo, Turco, Chinês Simplificado, Japonês, Coreano, Hindi, Indonésio e Árabe.
- **📲 Versão Android (APK):** Aplicativo nativo em Kotlin + Jetpack Compose com a mesma identidade visual gamer/ROG e paridade total de recursos.

---

## 🚀 Instalação e Uso

### 📦 Versão Portátil (Recomendada)
1. Acesse a aba [**Releases**](https://github.com/Emertels/ASUS-Network-Monitor/releases) e baixe:
   - **Windows:** `ASUS_Network_Monitor_v1.0.0_Portable.exe` (basta executar, não requer instalação).
   - **Android:** `ASUS_Network_Monitor_v1.0.0.apk` (instale no seu smartphone Android).

### 🐍 Executando via Código-Fonte (Python)
```bash
git clone https://github.com/Emertels/ASUS-Network-Monitor.git
cd ASUS-Network-Monitor
pip install -r requirements.txt
python ui_main.py
```

---

## 📁 Estrutura do Projeto

```text
ASUS-Network-Monitor/
├── assets/                 # Capturas de tela e recursos visuais
├── asus_client.py          # Cliente HTTP/API para roteadores Asuswrt / Merlin
├── ui_main.py              # Interface principal PyQt6 e Mini-Widget flutuante
├── i18n.py                 # Dicionário de localização em 15 idiomas
├── config.example.json     # Modelo limpo de configuração
├── requirements.txt        # Dependências Python
├── LICENSE                 # Licença MIT
├── README.md               # Documentação em Português
└── README.en.md            # Documentação em Inglês
```

---

## ⚠️ Aviso Legal

Este aplicativo é um projeto independente de código aberto para a comunidade e **não possui qualquer vínculo, parceria, patrocínio ou endosso da ASUSTeK Computer Inc. (ASUS)**. ASUS, ROG, Asuswrt e AiMesh são marcas registradas de seus respectivos proprietários.

---

## 👨‍💻 Sobre o Autor

Desenvolvido e mantido por **Emerson Teles** (conhecido na comunidade como **Emertels**).

Entusiasta de tecnologia, informática, jogos, manutenção de sistemas e tradução/localização de softwares para Português do Brasil (PT-BR). Desenvolvedor focado em utilitários práticos, ferramentas de produtividade, automação inteligente em PowerShell e soluções completas de localização técnica que aproximam ferramentas modernas do público brasileiro.

### 🛠️ Projetos & Contribuições

- [AI-Chat-Vault](https://github.com/Emertels/AI-Chat-Vault) — Backup portátil e recuperação de conversas locais de 20+ ferramentas e assistentes de IA.
- [Antigravity — Tradução PT-BR](https://github.com/Emertels/Antigravity-Traducao-PTBR) — Localização completa do Google Antigravity Desktop para Português do Brasil.
- [Codex Router — Tradução PT-BR](https://github.com/Emertels/CodexRouter-Traducao-PTBR) — Pacote de tradução e localização do Codex Router Control Center em PT-BR.
- [Cursor AI — Tradução PT-BR](https://github.com/Emertels/Cursor-Traducao-PTBR) — Localização completa e profunda do Cursor AI para Português do Brasil.
- [Devin AI — Tradução PT-BR](https://github.com/Emertels/Devin-Traducao-PTBR) — Tradução e localização completa do Devin Desktop para Português do Brasil.
- [GPU Tweak III — Tradução PT-BR](https://github.com/Emertels/GPU-Tweak-III-Traducao-PTBR) — Tradução em português brasileiro e instalador automatizado para ASUS GPU Tweak III.
- [ICSee Desktop Viewer](https://github.com/Emertels/ICSee-Desktop-Viewer) — Aplicativo desktop moderno e portátil para visualização e controle de câmeras ICSee e ONVIF no Windows.
- [Microsoft Photos Fix](https://github.com/Emertels/Microsoft-Photos-Fix) — Solução definitiva em PowerShell e C# para rota de inicialização rápida e visualização no app Fotos do Windows.
- [PSBBN-Translator](https://github.com/Emertels/PSBBN-Translator) — Suíte corporativa de tradução e localização para o PSBBN Definitive Project (PlayStation 2) em 40 idiomas.
- [Silent Hill: Homecoming — Tradução PT-BR](https://github.com/Emertels/Silent-Hill-Homecoming-Traducao-PTBR) — Tradução e revisão completa do jogo para PC em português brasileiro.
- [Suite-Emuladores](https://github.com/Emertels/Suite-Emuladores) — Suíte inteligente em PowerShell para download e atualização autônoma de 56 emuladores e frontends no Windows.
- [Xbox 360 Controller Calibration Tool](https://github.com/Emertels/Xbox-360-Controller-Calibration-Tool) — Ferramenta profissional para calibração avançada de controles Xbox 360 no Windows.
- [ZCode — Tradução PT-BR](https://github.com/Emertels/ZCode-Traducao-PTBR) — Tradução e localização completa do ZCode Desktop para Português do Brasil.

### 🌐 Conecte-se comigo & Comunidades Oficiais

<div align="left">

[![GitHub](https://img.shields.io/badge/GitHub-Emertels-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/emertels)
[![Website](https://img.shields.io/badge/Website-Emerson_Teles-0070F3?style=for-the-badge&logo=googlechrome&logoColor=white)](https://emertels.github.io)
[![Discord](https://img.shields.io/badge/Discord-Emertels%20Server-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://emertels.github.io/discord)
[![X / Twitter](https://img.shields.io/badge/X_Twitter-@emertels-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/emertels)
[![YouTube](https://img.shields.io/badge/YouTube-Emerson_Teles-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/@emersonteles2379)
[![Telegram](https://img.shields.io/badge/Telegram-Aplicativos%20Mods-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/apksmodsandroid)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Apoiar%20Projeto-FF5E5B?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/emertels)

</div>
