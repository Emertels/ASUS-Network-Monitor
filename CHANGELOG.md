# Changelog

Todas as mudanças notáveis deste projeto são documentadas neste arquivo, separadas entre **PC (Windows)** e **Android (APK)**.

---

## 💻 PC (Windows — `.exe` Portátil)

### [1.1.0] — 2026-12-25
#### Adicionado
- **Temperaturas Wi-Fi (2.4 GHz / 5 GHz) no firmware Asuswrt Oficial:** Leitura automática via SSH (`wl phy_tempsense`) usando `paramiko` quando o endpoint web `/ajax_coretmp.asp` não expõe os sensores dos rádios Wi-Fi. Basta ativar o SSH em **Administração → Sistema → Habilitar SSH → Somente LAN (LAN only)**. *(No **Asuswrt-Merlin**, não é necessário SSH.)*
- **Backup de configuração em `%APPDATA%`:** O `config.json` agora é salvo de forma atômica tanto ao lado do `.exe` quanto em `%APPDATA%\ASUS Network Monitor\config.json`, carregando sempre a versão mais recente e preservando arquivos corrompidos como `.corrupt`.
- **Mini-manual de SSH no README:** Instruções passo a passo adicionadas em [README.md](README.md) e [README.en.md](README.en.md).

#### Corrigido
- **Credenciais voltando para `admin` / IP padrão:** Corrigida a perda silenciosa de configuração ao abrir o `.exe` de outra pasta ou em caso de falha de leitura.
- **Detecção real do gateway padrão (`asus_scanner.py`):** Lê o gateway real da tabela de rotas do Windows (`route print -4 0.0.0.0`), priorizando a interface ativa da internet.
- **Cadeado de ocultar IP no Mini-Widget (`ui_main.py`):** Cada card agora respeita seu próprio estado de máscara em vez de ser sobrescrito pelo estado global a cada atualização.

### [1.0.0]
- Lançamento inicial para **Windows (`.exe` portátil)** com janela arredondada, ícone do roteador ROG, suporte a AiMesh, temperaturas, dispositivos por banda (2.4G/5G/6G/LAN), portas Ethernet/USB, LEDs, reinicialização remota, Mini-Widget e 15 idiomas.

---

## 📱 Android (APK)

### [1.1.0] — 2026-12-25
#### Corrigido
- **Detecção real de firmware (`AsusRouterClient.kt`, `RouterModels.kt`, `DashboardRouterCardView.kt`):** Removidos os valores fixos `"386.14_2"` e `"Asuswrt-Merlin"`; agora o APK lê o `fwver` real da topologia AiMesh e diferencia corretamente **Asuswrt Oficial** (ex.: `386_52102`) de **Asuswrt-Merlin** (ex.: `386.14_2` / `388.x` / `3006.x`).

### [1.0.0]
- Lançamento inicial para **Android (`.apk`)** em Kotlin + Jetpack Compose com paridade de recursos e suporte a 15 idiomas.
