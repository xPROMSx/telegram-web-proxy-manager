<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README.en.md) · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · 🇨🇳 **简体中文** · [🇪🇸 Español](README_ES.md) · [🇹🇷 Türkçe](README_TR.md)

# Telegram Web Proxy Manager — 在 VPS 上自建 Telegram 代理

**准备一台运行 Ubuntu 的 VPS 和一个尚未使用的域名或子域名即可开始。**<br>
TWPM 会配置 HTTPS，生成伪装网站，并提供可直接在 Telegram 中打开的代理链接。

[![安装](https://img.shields.io/badge/%E5%AE%89%E8%A3%85-DC6250?style=for-the-badge)](#-快速开始)
[![更新](https://img.shields.io/badge/%E6%9B%B4%E6%96%B0-268E9C?style=for-the-badge)](#-更新与维护)
[![文档](https://img.shields.io/badge/%E6%96%87%E6%A1%A3-384F75?style=for-the-badge)](#-文档)

![在 Ubuntu VPS 上运行 Telegram Web Proxy Manager。通过 Telegram 连接代理，用浏览器访问同一域名则会看到一个网站](docs/assets/readme/hero-en.webp)

[![Downloads](https://img.shields.io/github/downloads/xPROMSx/telegram-web-proxy-manager/total?label=Downloads)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases)
[![版本发布](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[主要功能](#-twpm-20-主要功能) · [安装](#-快速开始) · [网站示例](#-伪装网站示例) · [更新](#-更新与维护) · [常见问题](#-常见问题) · [Telegram](https://t.me/promsdev)

</div>

**TWPM** 可为你安装基于 [Telemt](https://github.com/telemt/telemt) 的 Telegram WEB 代理。菜单支持英语和俄语。所有功能均可免费使用，[源代码开放](LICENSE)。

在 Telegram 中，打开专属链接即可连接代理。用浏览器访问代理域名时，看到的则是一个图文并茂的[多页面网站](#-伪装网站示例)。

<div align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/vpm-en-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/vpm-en-light.png" />
    <img src="docs/assets/readme/vpm-en-dark.png" width="900" alt="在浏览器中体验 VPS PREMIUM MANAGER 演示">
  </picture>
</a>
</div>

## ✨ TWPM 2.0 主要功能

**现在，你可以在刚装好 Ubuntu 的 VPS 上直接搭建 Telegram 代理。** TWPM 会根据服务器的现有配置自动选择 Nginx 的配置方式。无需预先安装 3X-UI、Xray 或 Docker。

| 功能 | 说明 |
|---|---|
| 🚀 独立安装 | 如果服务器上没有 Nginx，TWPM 会征得你的同意，从 Ubuntu 软件源安装 Nginx。 |
| 🌐 伪装网站 | 从[三种主题](#-伪装网站示例)中选取一种，生成风格独特、适配手机的网站。 |
| 🔒 HTTPS | 自动续期的 Let's Encrypt 证书。支持通过 IPv4 和 IPv6 连接代理。 |
| 📱 多设备连接 | 在手机和电脑上使用同一条链接，即可将代理添加到 Telegram。 |
| 🔄 更新 Telemt | 更新前检查兼容性，失败时可回滚。网站、设置和连接链接都会保留。 |
| 🧩 兼容现有服务 | 代理可以与其他 Nginx 网站、[3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) 或 [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite) 共用 443 端口。 |

<a id="quick-start"></a>

## 🚀 快速开始

### 1. 准备 VPS 和子域名

支持采用 systemd 的 **Ubuntu 24.04 LTS** 和 **Ubuntu 26.04 LTS**，适用于 x86_64 或 ARM64 架构。VPS 需要有公网 IPv4 地址。你还需要能通过 SSH 登录 VPS 并获得 root 权限。

TWPM 2.1.0 候选版还支持使用 systemd 的 **Debian 13 amd64**，全新安装时使用 **Telemt 3.5.18**。待 2.1.0 正式发布后，在 Debian 上使用相同的安装命令即可。

假设你已有网站 `example.com`，可以用尚未使用的子域名 `tg.example.com` 部署代理，无需再购买一个域名。

1. 在域名的 DNS 管理页面为该子域名添加一条 **A 记录**。以 `tg.example.com` 为例，主机记录填 `tg`，记录值填 VPS 的公网 IPv4 地址。确保该子域名只有一条 A 记录。
2. 允许外部访问 **TCP 80** 端口（签发和续期证书）和 **TCP 443** 端口（HTTPS 和代理连接）。
3. 等待 DNS 记录生效，确认子域名已解析到 VPS。安装时请将 `tg.example.com` 换成你自己的子域名。

<details>
<summary><strong>如果域名已有 AAAA 记录，需要检查什么？</strong></summary>

IPv6 是可选的。如果使用 AAAA 记录，每条记录都必须指向这台 VPS 上实际配置的 IPv6 地址。还要为 IPv6 放行 TCP 80 和 443 端口。TWPM 会在安装时检查这些地址。无论是否使用 IPv6，都需要公网 IPv4 地址和 A 记录。

</details>

如果还要使用 [AUTO 或 LITE](#-常见问题)，请先安装所选项目。这两个项目的内置菜单目前仍会启动 TWPM 1.3.6。要安装 TWPM 2.0，请使用下方命令。

> [!IMPORTANT]
> **已经在使用 TWPM 1.x？** 切换到 2.0 需要重新安装。卸载代理前，请先备份并阅读[从 1.x 切换到 2.0 的说明](docs/OPERATIONS.md#switching-from-1x-to-20)。旧版 Telemt 的数据、密钥和连接链接不会迁移。安装完成后，请在 Telegram 中重新添加代理。

### 2. 在 Ubuntu 上安装 Telegram 代理

通过 SSH 登录 VPS，以 root 身份在 Bash 中执行以下命令。安装程序会下载 [TWPM 最新稳定版](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)，校验文件并打开菜单。

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

先选择 **1. English**（英语），再选择 **1. Install Telegram proxy**（安装 Telegram 代理）。

1. **软件包。** 如果系统提示需要安装缺少的 Ubuntu 软件包，请查看列表并确认安装。
2. **域名。** 输入你的子域名，例如 `tg.example.com`，不要包含 `https://` 或路径。
3. **IPv4。** 核对自动检测到的地址是否与 A 记录一致。地址正确就按 **Enter**，必要时手动输入 VPS 的公网 IPv4 地址。
4. **SOCKS5。** 如果 VPS 能直连 Telegram，按 **Enter** 即可。如果需要通过上游代理连接，请输入 **Y**，然后填写已配置好的 SOCKS5 代理地址和端口。
5. **证书。** 首次注册 Let's Encrypt 账户时，请提供电子邮箱地址并确认同意服务条款。

### 3. 在 Telegram 中连接代理

安装成功后，终端会显示一条以 `tg://webproxy?...` 开头的链接。在 Telegram 中打开链接并确认连接。确认代理状态显示为已连接后，向“收藏夹”（Saved Messages）发送一条测试消息。

> [!CAUTION]
> **拿到链接的人可以使用你的代理。** 请妥善保管链接，发送截图或提交问题报告前请先将其遮盖。

## 🌐 伪装网站示例

安装时，TWPM 会从三种主题中选取一种，并为网站选择名称和配色。以下是 2.0.0 版生成的网站，点击截图即可查看原图。

<p align="center">
  <a href="docs/assets/readme/site-botanical.png"><img src="docs/assets/readme/site-botanical.png" width="248" alt="Fern &amp; Window，介绍植物养护的在线杂志"></a>
  <a href="docs/assets/readme/site-night-sky.png"><img src="docs/assets/readme/site-night-sky.png" width="248" alt="Night Atlas，夜空观测指南"></a>
  <a href="docs/assets/readme/site-kitchen.png"><img src="docs/assets/readme/site-kitchen.png" width="248" alt="Salt &amp; Season，家庭烹饪网站"></a>
</p>

<div align="center">

[植物养护杂志](docs/assets/readme/site-botanical.png) · [夜空观测指南](docs/assets/readme/site-night-sky.png) · [家庭烹饪](docs/assets/readme/site-kitchen.png)

</div>

<details>
<summary><strong>网站包含哪些内容？文件存在哪里？</strong></summary>

![TWPM 伪装网站支持三种主题，配有本地插图，并适配手机屏幕](docs/assets/readme/cover-site-en.webp)

网站包含首页、四个主题页面和导航菜单。全部 11 个文件都保存在你的 VPS 上，包括样式表和插图。网站无需加载外部资源，更新 Telemt 后也会保留原有设计。

</details>

## 🔄 更新与维护

要再次打开管理菜单，请在 VPS 上以 root 身份执行以下命令。

```bash
telegram-web-proxy-manager
```

| 英文菜单选项 | 功能说明 |
|---|---|
| **1. Install Telegram proxy** | 安装 Telegram 代理。如果已安装，则检查现有配置。 |
| **2. Update Telemt** | 检查并更新代理核心，无需重新安装代理。 |
| **3. Check status** | 检查代理运行状态，不更改设置。 |
| **4. Check and restart services** | 检查配置，重启 Telemt 并重新加载 Nginx 配置。 |
| **5. Show connection link** | 显示当前连接链接，方便在其他设备上添加代理。 |
| **6. Uninstall Telegram proxy** | 经你确认后，卸载代理并删除其数据。VPS 上的 Nginx 和管理器会保留。 |

![通过官方发布版本更新 Telemt，支持兼容性检查和回滚](docs/assets/readme/telemt-updates-en.webp)

**更新代理核心。** TWPM 2.0.0 首次安装时使用 **Telemt 3.5.16**。选择菜单中的 **2**，管理器会检查最新官方稳定版是否兼容当前配置。网站、证书和代理链接都会保留。如果更新失败，可以回滚到之前正常运行的版本，并保留数据。

**更新管理器。** 要在 2.x 系列内更新 TWPM，请重新执行[安装命令](#2-在-ubuntu-上安装-telegram-代理)。此操作不会改变 Telemt 的版本。

## ❓ 常见问题

<details>
<summary><strong>VPS 上已经运行了 Nginx，还能安装 Telegram 代理吗？</strong></summary>

可以，前提是现有配置兼容。请为代理选择一个尚未使用的子域名。不要使用现有网站、3X-UI 面板、REALITY 或 Vision 正在使用的域名。

由 Nginx 直接处理 HTTPS 时，无需 Stream 模块或 7444 端口。如果所需端口已被其他服务占用，或者安装后代理网站会取代原来的默认站点，TWPM 会停止安装并说明原因。

在 Nginx 1.24 上，直接启用 HTTPS 也会为共用同一 IP 地址和 443 端口的其他网站启用 HTTP/2。[查看 Nginx 兼容性说明](docs/OPERATIONS.md#direct-https)。

</details>

<details>
<summary><strong>如何在同一台 VPS 上使用 TWPM 和 3X-UI AUTO NGINX 或 XRAY AUTO LITE？</strong></summary>

先安装 AUTO 或 LITE，再[直接运行 TWPM](#2-在-ubuntu-上安装-telegram-代理)。请为代理单独分配一个子域名。

TWPM 会接入现有的基于域名的路由（SNI）。如果域名有 AAAA 记录，现有路由还必须能接收 IPv6 连接。各项目分别管理自己的服务和数据。即使已备份 3X-UI，也需要单独备份 Telemt 数据。

</details>

<details>
<summary><strong>如何在另一部手机或电脑上添加代理？</strong></summary>

打开 [TWPM 菜单](#-更新与维护)，选择 **5. Show connection link**（显示连接链接）。在另一台设备上用 Telegram 打开这条链接即可，无需重新安装代理。

</details>

<details>
<summary><strong>卸载代理后，证书会怎样？</strong></summary>

默认情况下，TWPM 会保留证书和自动续期设置。使用同一域名重新安装时，TWPM 会检查证书和续期设置。如果两者都符合要求，就无需重新签发证书。删除证书需要你单独确认。

</details>

<details>
<summary><strong>网站可以打开，但 Telegram 连不上代理，应该检查什么？</strong></summary>

先核对 Telegram 中使用的代理链接是否与菜单第 **5** 项显示的当前链接一致，再选择第 **3** 项检查运行状态。网站能正常打开只表示 HTTPS 可用，不代表你所在的网络一定可以连接 Telegram。

</details>

## 💎 VPS PREMIUM MANAGER

使用 [VPS PREMIUM MANAGER](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/) 时，可以选择带网页管理面板的 3X-UI 或不带面板的 XRAY。两种方案都能添加 Telegram Proxy 和 AdGuard Home，也可以单独安装这两个应用。订阅用户可提前体验重大更新，并在专属社区中获得支持。

## 📖 文档

- [安装、Nginx 配置要求与故障恢复](docs/OPERATIONS.md)
- [Telemt 来源与更新校验](docs/UPSTREAM.md)
- [测试范围与已知限制](docs/CI-COVERAGE.md)
- [GPL-3.0 许可证](LICENSE)

## 💬 交流与反馈

[在 Telegram 关注 xPROMSx 动态](https://t.me/promsdev) · [给频道发消息](https://t.me/promsdev?direct) · [在 GitHub 上报告问题](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

<a id="support-development"></a>

## ❤️ 支持项目开发

如果 TWPM 对你有帮助，欢迎[在 GitHub 上给项目点个 Star](https://github.com/xPROMSx/telegram-web-proxy-manager) 或[支持项目开发](docs/SUPPORT_ZH_CN.md)。所有功能均可免费使用，无需订阅。

<div align="center">

[快速开始](#-快速开始) · [版本发布](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [文档](#-文档)

</div>
