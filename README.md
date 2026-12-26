# ⚡ ASUS Network Monitor — Monitor de Rede & Diagnóstico Térmico para Roteadores ASUS

<p align="center">
  <b>🇧🇷 Português</b> | <a href="README.en.md">🇺🇸 English</a>
</p>

[![Release](https://img.shields.io/badge/Release-v1.1.0-blue.svg)](https://github.com/Emertels/ASUS-Network-Monitor/releases)
[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![GUI Framework](https://img.shields.io/badge/GUI-PyQt6-green.svg)](https://riverbankcomputing.com/software/pyqt/)
[![Android](https://img.shields.io/badge/Android-Kotlin%20%2F%20Compose-3DDC84.svg)](https://developer.android.com/jetpack/compose)
[![i18n](https://img.shields.io/badge/i18n-15%20Idiomas-success.svg)](#-suporte-a-15-idiomas-nativos)
[![Portable Build](https://img.shields.io/badge/Build-Portable%20EXE%20%26%20APK-blueviolet.svg)](https://github.com/Emertels/ASUS-Network-Monitor/releases)
[![License](https://img.shields.io/badge/License-MIT-brightgreen.svg)](LICENSE)
[![OS](https://img.shields.io/badge/OS-Windows%2010%20%2F%2011%20%7C%20Android-0078D6.svg)](https://www.microsoft.com/windows)

Um monitor de rede e diagnóstico térmico em tempo real moderno, leve e portátil para **Windows (PC)** e **Android (APK)**, projetado para roteadores **ASUS** (RT-AC, RT-AX, ROG Rapture, TUF Gaming, ZenWiFi) com firmware original **Asuswrt** ou **Asuswrt-Merlin**, incluindo suporte completo e dinâmico a nós **AiMesh**.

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

## 📋 Índice

1. [Sobre o Projeto](#-sobre-o-projeto)
2. [Principais Funcionalidades](#-principais-funcionalidades)
3. [Compatibilidade de Roteadores & Firmware](#-compatibilidade-de-roteadores--firmware)
4. [Mini-Widget Flutuante ROG Thermal](#-mini-widget-flutuante-rog-thermal)
5. [Suporte a 15 Idiomas Nativos](#-suporte-a-15-idiomas-nativos)
6. [Instalação e Uso](#-instalação-e-uso)
7. [Estrutura do Projeto](#-estrutura-do-projeto)
8. [Aviso Legal](#-aviso-legal)
10. [Sobre o Autor](#-sobre-o-autor)

---

## 🌟 Sobre o Projeto

O **ASUS Network Monitor** foi desenvolvido para usuários e entusiastas de hardware que desejam monitorar a integridade, carga e temperaturas do seu roteador ASUS e nós Mesh diretamente da Área de Trabalho do Windows ou na palma da mão via Android, sem precisar acessar a interface web pesada do navegador a todo momento.

Com visual inspirado na linha gamer **ROG (Republic of Gamers)**, o aplicativo oferece telemetria em tempo real, detecção automática de topologia de rede, status detalhado de portas físicas, inspeção precisa de clientes conectados por banda e atalhos rápidos para controle de hardware.

---

## ✨ Principais Funcionalidades

- **🌡️ Telemetria Térmica em Tempo Real:**
  - Monitoramento contínuo das temperaturas da **CPU (SoC)** e dos módulos de rádio **Wi-Fi 2.4 GHz**, **5 GHz** e **6 GHz**.
  - Exibição em **°C** ou **°F** com limites e alertas visuais de superaquecimento personalizáveis.
- **🕸️ Suporte Completo à Topologia AiMesh:**
  - Descoberta e exibição automática do roteador principal e de todos os nós satélites Mesh vinculados.
  - Acompanhe a força do sinal do enlace Mesh (dBm), tempo de atividade (uptime), consumo de memória RAM e utilização por núcleo de CPU para cada nó individual.
- **📱 Detecção e Discriminação Precisa de Clientes:**
  - Tabela completa de dispositivos conectados com nome amigável (hostname), endereço IP, endereço MAC e nível de sinal Wi-Fi.
  - Diferenciação visual instantânea com tags por tipo de conexão: **2.4 GHz** (amarelo), **5 GHz** (ciano), **6 GHz** (roxo) e **Cabo LAN** (verde).
  - Contagem global unificada e sem duplicidades entre roteador principal e nós Mesh.
- **🔌 Monitoramento de Portas Ethernet & USB:**
  - Diagnóstico em tempo real das portas físicas **WAN** e **LAN**, identificando link ativo e taxa negociada (100 Mbps, 1 Gbps, 2.5 Gbps).
  - Detecção de dispositivos de armazenamento e modems conectados nas portas **USB 2.0 / 3.0**.
- **🪟 Mini-Widget Flutuante (ROG Thermal HUD):**
  - Widget ultraleve e compacto para a área de trabalho com dados térmicos e de uso de CPU/RAM.
  - Suporte a fixação **Sempre no Topo** (*Always on Top*) ou fixado **Atrás das Janelas** (*Desktop HUD* no plano de fundo).
  - Opção para recolher controles de cabeçalho, transparência ajustável e borda neon personalizável.
- **💡 Controle Direto de Hardware:**
  - Atalho rápido para acender ou apagar todos os **LEDs de status** do roteador e nós AiMesh.
  - Reinicialização remota segura (*Reboot*) com diálogo de confirmação.
- **🌍 Tradução Completa em 15 Idiomas Nativos:**
  - Interface, menus de contexto, alertas e diálogos de configuração traduzidos nativamente.
- **📲 Aplicativo Mobile Android (APK):**
  - Desenvolvido em **Kotlin + Jetpack Compose**, mantendo a mesma interface escura moderna, responsividade e paridade completa de recursos com o PC.

---

## 📡 Compatibilidade de Roteadores & Firmware

| Linha / Modelo | Suporte Térmico (CPU/Wi-Fi) | Suporte AiMesh | Controle de LEDs | Reinicialização Remota |
| :--- | :---: | :---: | :---: | :---: |
| **Linha ASUS RT-AC (RT-AC68U, RT-AC86U, RT-AC88U, etc.)** | ✅ Sim | ✅ Sim | ✅ Sim | ✅ Sim |
| **Linha ASUS RT-AX / Wi-Fi 6 (RT-AX58U, RT-AX86U, RT-AX88U, etc.)** | ✅ Sim | ✅ Sim | ✅ Sim | ✅ Sim |
| **Linha ROG Rapture (GT-AC5300, GT-AX11000, GT-AXE16000, etc.)** | ✅ Sim | ✅ Sim | ✅ Sim | ✅ Sim |
| **Linha TUF Gaming (TUF-AX3000, TUF-AX5400, etc.)** | ✅ Sim | ✅ Sim | ✅ Sim | ✅ Sim |
| **Linha ZenWiFi (XT8, XD4, ET8, etc.)** | ✅ Sim | ✅ Sim | ✅ Sim | ✅ Sim |
| **Firmware Asuswrt Oficial** | ✅ Sim (Wi-Fi requer SSH*) | ✅ Sim | ✅ Sim | ✅ Sim |
| **Firmware Asuswrt-Merlin** | ✅ Sim (Leitura Avançada) | ✅ Sim | ✅ Sim | ✅ Sim |

> **\*Nota sobre temperaturas Wi-Fi no firmware oficial (Asuswrt Stock):** O firmware original da ASUS não expõe as temperaturas dos rádios Wi-Fi (2.4 GHz / 5 GHz) pela interface web — apenas a temperatura da CPU. No **Asuswrt-Merlin**, não é necessário ativar o SSH.
>
> **Mini-manual para ativar as temperaturas Wi-Fi no firmware oficial (versão PC `.exe`):**
> 1. Acesse o painel do seu roteador ASUS pelo navegador.
> 2. Vá em **Administração** → **Sistema**.
> 3. Em **Habilitar SSH**, selecione **Somente LAN (LAN only)**.
> 4. Salve/Aplique as configurações. O aplicativo usará o mesmo usuário e senha do painel para ler as temperaturas via `wl phy_tempsense`.

---

## 🪟 Mini-Widget Flutuante (ROG Thermal)

O Mini-Widget foi criado para monitoramento contínuo durante jogos, tarefas de alta demanda ou uso diário do sistema:

- **Modo Ocultar Controles:** Um clique no botão de seta recolhe o cabeçalho superior e mantém apenas as barras térmicas e de uso visíveis.
- **Fixação no Plano de Fundo:** Opção integrada para manter o widget fixo sobre o papel de parede, sem interferir na sobreposição de janelas de programas e jogos.
- **Controle de Opacidade:** Deslizador suave de transparência de 20% a 100% para combinar perfeitamente com seu tema da área de trabalho.
- **Borda Neon ROG:** Destaque ciano/neon sutil para identificar facilmente a barra em fundos escuros.

---

## 🌐 Suporte a 15 Idiomas Nativos

Toda a interface do aplicativo para Windows e do aplicativo Android está traduzida nativamente:

| Idioma | Código | Plataforma Windows | Plataforma Android |
| :--- | :---: | :---: | :---: |
| 🇧🇷 **Português (Brasil)** | `pt-BR` | ✅ Nativo | ✅ Nativo |
| 🇵🇹 **Português (Portugal)** | `pt-PT` | ✅ Nativo | ✅ Nativo |
| 🇺🇸 **English** | `en` | ✅ Nativo | ✅ Nativo |
| 🇪🇸 **Español** | `es` | ✅ Nativo | ✅ Nativo |
| 🇫🇷 **Français** | `fr` | ✅ Nativo | ✅ Nativo |
| 🇩🇪 **Deutsch** | `de` | ✅ Nativo | ✅ Nativo |
| 🇮🇹 **Italiano** | `it` | ✅ Nativo | ✅ Nativo |
| 🇷🇺 **Русский** | `ru` | ✅ Nativo | ✅ Nativo |
| 🇹🇷 **Türkçe** | `tr` | ✅ Nativo | ✅ Nativo |
| 🇨🇳 **简体中文** | `zh-CN` | ✅ Nativo | ✅ Nativo |
| 🇯🇵 **日本語** | `ja` | ✅ Nativo | ✅ Nativo |
| 🇰🇷 **한국어** | `ko` | ✅ Nativo | ✅ Nativo |
| 🇮🇳 **हिन्दी** | `hi` | ✅ Nativo | ✅ Nativo |
| 🇮🇩 **Bahasa Indonesia** | `id` | ✅ Nativo | ✅ Nativo |
| 🇸🇦 **العربية** | `ar` | ✅ Nativo | ✅ Nativo |

---

## 🚀 Instalação e Uso

### 📦 Versões Portáteis Pré-compiladas
Acesse a página oficial de [**Releases**](https://github.com/Emertels/ASUS-Network-Monitor/releases) para baixar os binários prontos para uso:
- **Windows (PC):** Baixe o executável `ASUS_Network_Monitor_v1.1.0_Portable.exe` (autocontido, sem necessidade de instalação nem de Python no sistema).
- **Android (Smartphone/Tablet):** Baixe o pacote `ASUS_Network_Monitor_v1.1.0.apk` e instale no dispositivo móvel.

### 🐍 Executando a Partir do Código-Fonte (Python)
Para desenvolvedores que desejam executar ou contribuir com o código:

1. Clone o repositório:
   ```bash
   git clone https://github.com/Emertels/ASUS-Network-Monitor.git
   cd ASUS-Network-Monitor
   ```
2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
3. Inicie o aplicativo:
   ```bash
   python ui_main.py
   ```

---

## 📁 Estrutura do Projeto

```text
ASUS-Network-Monitor/
├── assets/                 # Capturas de tela, logotipos e recursos visuais
├── asus_client.py          # Cliente HTTP/API de comunicação Asuswrt / Merlin
├── asus_scanner.py         # Módulo de descoberta de rede e sub-rede do roteador
├── ui_main.py              # Interface gráfica principal PyQt6 e Mini-Widget ROG Thermal
├── config.py               # Módulo de persistência e validação de configurações
├── i18n.py                 # Dicionário de localização e traduções nos 15 idiomas
├── config.example.json     # Modelo limpo de parâmetros de configuração
├── requirements.txt        # Lista de dependências Python (PyQt6, requests, etc.)
├── LICENSE                 # Termos da Licença de Código Aberto MIT
├── README.md               # Apresentação do projeto e documentação em Português
└── README.en.md            # Documentação e especificações técnicas em Inglês
```

---

## ⚠️ Aviso Legal

Este aplicativo é um projeto independente de código aberto criado para a comunidade e **não possui qualquer vínculo, parceria, afiliação, patrocínio ou endosso da ASUSTeK Computer Inc. (ASUS)**. ASUS, ROG (Republic of Gamers), TUF Gaming, Asuswrt e AiMesh são marcas comerciais registradas de seus respectivos proprietários.

---


## 👨‍💻 Sobre o Autor

Desenvolvido e mantido por **Emerson Teles** (conhecido na comunidade como **Emertels**).

Entusiasta de tecnologia, informática, jogos, manutenção de sistemas e tradução/localização de softwares para Português do Brasil (PT-BR). Desenvolvedor focado em utilitários práticos, ferramentas de produtividade, automação inteligente em PowerShell e soluções completas de localização técnica que aproximam ferramentas modernas do público brasileiro.

### 🛠️ Projetos & Contribuições

- [AI-Chat-Vault](https://github.com/Emertels/AI-Chat-Vault) — Backup portátil e recuperação de conversas locais de 20+ ferramentas e assistentes de IA.
- [Antigravity — Tradução PT-BR](https://github.com/Emertels/Antigravity-Traducao-PTBR) — Localização completa do Antigravity para Português do Brasil.
- [ASUS Network Monitor](https://github.com/Emertels/ASUS-Network-Monitor) — Monitor de rede e diagnóstico térmico em tempo real para roteadores ASUS no Windows e Android.
- [Codex Router — Tradução PT-BR](https://github.com/Emertels/CodexRouter-Traducao-PTBR) — Pacote de tradução e localização do Codex Router Control Center em PT-BR.
- [Cursor AI — Tradução PT-BR](https://github.com/Emertels/Cursor-Traducao-PTBR) — Localização completa e profunda do Cursor AI para Português do Brasil.
- [Devin AI — Tradução PT-BR](https://github.com/Emertels/Devin-Traducao-PTBR) — Tradução e localização completa do Devin Desktop para Português do Brasil.
- [GPU Tweak III — Tradução PT-BR](https://github.com/Emertels/GPU-Tweak-III-Traducao-PTBR) — Tradução em português brasileiro e instalador automatizado para ASUS GPU Tweak III.
- [ICSee Desktop Viewer](https://github.com/Emertels/ICSee-Desktop-Viewer) — Aplicativo desktop moderno e portátil para visualização e controle de câmeras ICSee e ONVIF no Windows.
- [Microsoft Photos Fix](https://github.com/Emertels/Microsoft-Photos-Fix) — Solução definitiva em PowerShell e C# para rota de inicialização rápida e visualização no app Fotos do Windows.
- [Nocturne Dock](https://github.com/Emertels/NocturneDock) — Dock moderno, portátil e minimalista para Windows com múltiplos docks independentes.
- [PSBBN-Translator](https://github.com/Emertels/PSBBN-Translator) — Suíte corporativa de tradução e localização para o PSBBN Definitive Project (PlayStation 2) em 40 idiomas.
- [Silent Hill 4: The Room — Tradução PT-BR](https://github.com/Emertels/Silent-Hill-4-The-Room-Traducao-PTBR) — Tradução completa e definitiva em português brasileiro para PC.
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
