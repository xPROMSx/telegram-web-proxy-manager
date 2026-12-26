<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README.en.md) · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · 🇨🇳 **简体中文** · [🇪🇸 Español](README_ES.md) · [🇹🇷 Türkçe](README_TR.md)

![Telegram Web Proxy Manager：在 VPS 上部署自己的 Telegram WEB 代理，使用 Telemt、HTTPS、Nginx、SOCKS5 和伪装网站](docs/assets/readme/hero-en.webp)

# Telegram Web Proxy Manager — 在 Ubuntu VPS 上部署自己的 Telegram WEB 代理

**TELEMT · NGINX · HTTPS · 伪装网站 · SOCKS5 · 安全更新**

一台 VPS、一个独立域名，以及可直接添加到 Telegram 的连接链接。

[![安装](https://img.shields.io/badge/%E5%AE%89%E8%A3%85-DC6250?style=for-the-badge)](#-快速开始)
[![更新](https://img.shields.io/badge/%E6%9B%B4%E6%96%B0-268E9C?style=for-the-badge)](#-更新与维护)
[![文档](https://img.shields.io/badge/%E6%96%87%E6%A1%A3-384F75?style=for-the-badge)](#-文档)

[![检查](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml/badge.svg)](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![版本发布](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[📦 版本发布](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [⚙️ 3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) · [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite) · [❤️ 支持项目](#-支持项目开发) · [🐛 反馈问题](https://github.com/xPROMSx/telegram-web-proxy-manager/issues) · [💬 交流反馈](https://t.me/promsdev)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/premium-en-mobile.svg">
    <img src="docs/assets/readme/premium-en.svg" width="900" alt="了解 VPS PREMIUM MANAGER">
  </picture>
</a>

</div>

**Telegram Web Proxy Manager (TWPM)** 是一款免费的开源工具，用于在 Ubuntu VPS 上安装和维护自己的 Telegram WEB 代理。它会安装 [Telemt](https://github.com/telemt/telemt)，利用现有 Nginx 中受支持的域名路由配置，申请或重复使用经过验证的 Let's Encrypt 证书，并创建完整的多页面伪装网站。安装成功后，你将获得可直接添加到 Telegram 的代理连接链接。

无需手动配置 Telemt、HTTPS 和网站，只需通过一个终端菜单即可管理代理。你可以更新 Telemt（验证新版本，并支持回退）、直接连接 Telegram 服务器或使用可选的 SOCKS5 上游代理、检查状态以及卸载受管理的安装。

TWPM 可与 [**3X-UI AUTO NGINX**](https://github.com/xPROMSx/3x-ui-auto-nginx)、[**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) 搭配使用，也可独立运行在其他受支持的 Nginx 配置上。各项目可以共享一台 VPS，同时独立管理各自的服务、设置和数据。

> [!IMPORTANT]
> **v2.0.0 是候选版本。** 安装菜单会征求你的同意，按需安装 Ubuntu 的 Nginx 软件包。普通 Nginx 直接在 443 端口提供 HTTPS。已有 SNI 路由时，TWPM 使用两个已启用的 include，保留原有站点。已发布的 v1.3.6 需要预先配置 SNI。
>
> 在 Nginx 1.24 上，直接 HTTPS 还会为同一地址上的其他站点启用 HTTP/2，直至卸载 TWPM。[详情](docs/OPERATIONS.md#direct-https)。

## ✨ 主要功能

- **即装即用的 Telegram WEB 代理。** TWPM 配置 Telemt 和 HTTPS，并在安装完成后显示 Telegram 连接链接。
- **完整的伪装网站。** 三种原创主题，个性化名称、配色、文字和插图，多页面、导航以及适配手机的设计。
- **自己的域名与现有 Nginx。** Let's Encrypt 证书、SNI 路由，可与其他服务共享 TCP/443。
- **无需重装即可更新。** Universal Update 验证 Telemt 官方版本及兼容性，并提供旨在保留数据、设置、密钥、证书和网站的回退机制。
- **直连或 SOCKS5。** 选择 VPS 访问 Telegram 服务器的方式，仅在需要时使用上游代理。
- **简单管理。** 提供俄语和英语终端菜单，可安装、更新、检查、验证配置后重启服务、查看连接链接及卸载。

<a id="quick-start"></a>

## 🚀 快速开始

需要 Ubuntu 24.04 或 26.04、root 权限以及未使用的域名。仅保留一条指向公网 IPv4 的 A 记录。2.0.0 版支持可选的 AAAA 记录，每条记录都必须指向此 VPS 上可用的全球单播 IPv6 地址。1.3.6 版要求域名没有 AAAA 记录。证书验证需要 TCP/80，代理需要 TCP/443。

> [!IMPORTANT]
> Telegram 代理域名必须**尚未被使用**。不要复用 3X-UI 面板、REALITY、Vision 或现有 Nginx 网站的域名。

从 1.x 切换时，先通过菜单卸载代理，核对并删除管理器的两个文件和两个启动命令，再全新安装。DATA、密钥和链接不会迁移。 [1.x → 2.0](docs/OPERATIONS.md#switching-from-1x-to-20)

AUTO (4) 和 LITE (3) 固定使用 **v1.3.6**。使用 2.0 时请直接运行 TWPM。以下命令会安装最新稳定版。2.0 发布后，选择 **Install Telegram proxy**。

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

启动后选择 **1 — English** 或 **2 — Русский**。管理器目前仅提供英语和俄语界面。随后会显示主菜单（以下保留英语界面的实际选项名称）：

- **1 — Install Telegram proxy：** 全新安装，或检查已有安装而不重新安装。
- **2 — Update Telemt：** 检查并安全更新代理核心。
- **3 — Check status：** 在不修改设置的情况下检查运行状态。
- **4 — Check and restart services：** 验证配置、重启 Telemt 并重新加载 Nginx 配置。
- **5 — Show connection link：** 再次显示添加到 Telegram 的代理链接。
- **6 — Uninstall Telegram proxy：** 经确认后移除管理器负责的安装。
- **0 — Exit：** 退出。

第一次安装时，选择 **1 — Install Telegram proxy**。管理器会依次询问：

1. **WEB proxy domain（WEB 代理域名）。** 输入提前准备好的独立且未被占用的域名或子域名。
2. **Public IPv4（公网 IPv4）。** 管理器会尝试自动检测 VPS 的 IP 地址。请将结果与服务器实际 IPv4 及该域名的 DNS A 记录核对。正确时直接按 **Enter**；检测失败或地址错误时请手动输入正确地址。
3. **Use SOCKS5 upstream? [y/N]（使用 SOCKS5 上游代理？）** SOCKS5 是可选的中间代理，可让 VPS 通过它连接 Telegram 服务器。**如果 VPS 能直接访问 Telegram，就不需要 SOCKS5：直接按 Enter 或选择 N。** 如果无法直连，请在安装前自行配置一个可用的 SOCKS5 代理，再选择 **Y** 并填写主机地址和端口。**不清楚 SOCKS5 是什么？选择 N 即可。**

安装完成后，管理器会配置 HTTPS 和伪装网站，并显示 `tg://webproxy?...` 格式的链接，用于将代理添加到 Telegram。

以后管理代理时运行：

```bash
telegram-web-proxy-manager
```

> [!CAUTION]
> Telegram 连接链接包含你的私有代理访问密钥，请勿公开或分享给他人。

## 🌐 伪装网站与 Nginx

![完整的伪装网站：三种原创主题、11 个本地文件和适配移动设备的设计](docs/assets/readme/cover-site-en.webp)

**不再是简单的占位页面，而是完整的网站。** 每次全新安装都会自动创建以下三种原创设计之一：

- **Botanical Journal** — 植物主题杂志。
- **Night Sky Guide** — 夜空观测指南。
- **Home Kitchen** — 家庭烹饪网站。

每套设计包含 **11 个本地文件**，提供多个页面、样式和插图。网站适配移动设备，无需加载外部资源，并具有独特的个性化外观。更新和维护时会保留已选设计；旧版安装的网站也不会被替换。

**网站与代理共同使用已安装的 Nginx。** 无需 Docker 或额外的 Web 服务器。

## 🤝 与 3X-UI AUTO NGINX 集成

**两个独立项目，共享兼容的基础设施。** [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) 安装和管理 3X-UI/Xray 及共享的 Nginx 配置。**Telegram Web Proxy Manager** 通过受支持的 Nginx 路由和自己的域名添加独立的 Telegram WEB 代理。

- 如需同时使用两个项目，请先安装 AUTO 或 LITE。TWPM 保留防火墙策略和 APT 软件源。
- **共享 TCP/443：** SNI 路由让多个服务可共用一台 VPS，而不替换现有 3X-UI 路由。
- **独立维护：** TWPM 只管理自己的 Telemt、网站和证书，不接管 3X-UI 的设置或数据。
- **兼容 Backup v3：** 当前的 3X-UI AUTO NGINX 可识别 TWPM 的标准配置。但 3X-UI 备份**不能代替单独备份 Telemt 自身的数据**。

**SNI** · **其他 Nginx 配置也可使用**，前提是符合 TWPM 已知的 stream/SNI 布局，包括部分使用独立 `include` 文件的布局。管理器不会自动改造任意 Nginx 配置；遇到未知或冲突的布局时会安全拒绝。参见[技术要求](docs/OPERATIONS.md#nginx-requirements)。

TWPM 也支持在受支持的 Ubuntu 系统和兼容的 Nginx 配置下与 [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) 一同运行。

> [!IMPORTANT]
> TWPM 仅支持 **Ubuntu 24.04 和 26.04**。3X-UI AUTO NGINX 支持 Debian，并不代表 Telegram Web Proxy Manager 也支持 Debian。

## 🔄 更新与维护

![Telemt 更新：验证官方版本，并可回退到先前版本](docs/assets/readme/telemt-updates-en.webp)

首次安装时，管理器会部署经过验证的 Telemt 版本。**Universal Update** 独立查找最新的官方稳定兼容版本，并在切换前进行验证。更新失败时提供恢复上一个正常版本和保留数据状态的机制。

更新 **TWPM 管理器本身**与更新 **Telemt 核心**是不同操作。日常维护不会重新生成网站、重置密钥，也不会未经同意将旧安装迁移到新布局。

可通过菜单检查安装状态，并在需要时验证配置后重启服务。该功能不会自动重建未知或已修改的配置。卸载只清理已确认属于管理器的对象；删除证书需要单独确认。

## ⚙️ 系统要求与测试

- **系统：** Ubuntu 24.04 / 26.04，x86_64 或 ARM64，root 权限及 systemd。
- **网络：** 独立域名或子域名、正确的 DNS A 记录以及所需 TCP 端口可访问。
- **Nginx** · [v1.3.6 · SNI / v2.0.0 · HTTPS, SNI](docs/OPERATIONS.md#nginx-requirements)
- **Telemt：** 由 TWPM 安装；全新安装使用经过验证的基准版本 **3.5.16**，Universal Update 独立运行。

项目在受支持的 Ubuntu 版本上进行自动化和集成测试，包括真实的 Nginx 与 Telemt 测试。非标准 Nginx 配置需要单独验证兼容性。[测试范围与限制](docs/CI-COVERAGE.md)。

HTTPS 或 WEB 检查成功仅能确认已测试的场景，不保证能够抵御封锁或深度包检测（DPI）。

## 📖 文档

- [运行维护、Nginx 兼容性与恢复](docs/OPERATIONS.md)
- [测试覆盖范围与限制](docs/CI-COVERAGE.md)
- [Telemt 来源与更新安全](docs/UPSTREAM.md)
- [GPL-3.0 许可证](LICENSE)

## 💬 交流与反馈

关注 [Telegram 频道 @promsdev](https://t.me/promsdev)，了解 xPROMSx 项目动态。可以通过[频道私信](https://t.me/promsdev?direct)提出问题和建议，并在 [GitHub Issues](https://github.com/xPROMSx/telegram-web-proxy-manager/issues) 中报告错误。

## 💎 VPS PREMIUM MANAGER

通过一个菜单管理 VPS。VPS PREMIUM MANAGER 集成了 3X-UI AUTO NGINX、XRAY AUTO LITE 和 Telegram Web Proxy Manager。

- Premium 专属功能
- 抢先体验重大更新
- 私享社区和技术支持
- 参与决定优先开发哪些功能

各项目的独立版本仍可免费使用，无需订阅。

[**了解 VPS PREMIUM MANAGER**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/)

<a id="support-development"></a>

## ❤️ 支持项目开发

Telegram Web Proxy Manager 免费开放使用。如果项目对你有帮助，欢迎[自愿支持其持续开发](docs/SUPPORT_ZH_CN.md)。捐助不会影响任何功能的使用权限。

<div align="center">

**自己的 Telegram 代理。安全 HTTPS。完整的伪装网站。**

⭐ 如果你觉得项目有用，欢迎[点亮 Star](https://github.com/xPROMSx/telegram-web-proxy-manager)，帮助更多人发现它。

[安装](#-快速开始) · [版本发布](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [问题反馈](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

</div>
