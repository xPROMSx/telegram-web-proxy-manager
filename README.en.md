<div align="center">

[🇷🇺 Русский](README.md) · 🇬🇧 **English** · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · [🇪🇸 Español](README_ES.md) · [🇹🇷 Türkçe](README_TR.md)

![Telegram Web Proxy Manager (TWPM): self-hosted Telegram WEB proxy, Telemt, HTTPS, Nginx, SOCKS5 and a cover website](docs/assets/readme/hero-en.webp)

# Telegram Web Proxy Manager — Self-hosted Telegram WEB proxy on an Ubuntu VPS

**TELEMT · NGINX · HTTPS · COVER WEBSITE · SOCKS5 · SAFE UPDATES**

One VPS, a dedicated domain, and a ready-to-use Telegram connection link.

[![Install](https://img.shields.io/badge/Install-DC6250?style=for-the-badge)](#-quick-start)
[![Update](https://img.shields.io/badge/Update-268E9C?style=for-the-badge)](#-updates-and-maintenance)
[![Documentation](https://img.shields.io/badge/Documentation-384F75?style=for-the-badge)](#-documentation)

[![Checks](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml/badge.svg)](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![Release](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[📦 Releases](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [⚙️ 3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) · [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite) · [❤️ Support](#-support-development) · [🐛 Report an issue](https://github.com/xPROMSx/telegram-web-proxy-manager/issues) · [💬 Community](https://t.me/promsdev)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/premium-en-mobile.svg">
    <img src="docs/assets/readme/premium-en.svg" width="900" alt="Explore VPS PREMIUM MANAGER">
  </picture>
</a>

</div>

**Telegram Web Proxy Manager (TWPM)** is a free, open-source tool for installing and maintaining your own Telegram WEB proxy on an Ubuntu VPS. It installs [Telemt](https://github.com/telemt/telemt), integrates with your existing supported Nginx routing, obtains or reuses a validated Let's Encrypt certificate, and creates a complete multi-page cover website. Once installation succeeds, you get a ready-to-use Telegram proxy link.

Instead of configuring Telemt, HTTPS and the website manually, you manage the proxy from one terminal menu. Update Telemt with candidate validation and rollback, connect to Telegram directly or through an optional SOCKS5 upstream, check the service, and remove the managed installation when needed.

Use TWPM alongside [**3X-UI AUTO NGINX**](https://github.com/xPROMSx/3x-ui-auto-nginx), [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite), or independently with another supported Nginx setup. The projects can share one VPS while keeping their own services, settings and data independent.

> [!IMPORTANT]
> **v2.0.0 is a candidate.** Interactive Install offers Ubuntu’s `nginx` package with your consent. Ordinary Nginx serves HTTPS on 443. With an existing SNI router TWPM uses two active includes. Existing sites stay in place. Released v1.3.6 requires an existing SNI setup.
>
> On Nginx 1.24 direct HTTPS also enables HTTP/2 for sites sharing that address until TWPM is removed. [Installation details](docs/OPERATIONS.md#direct-https).

## ✨ Features

- **Ready-to-use Telegram WEB proxy.** TWPM configures Telemt and HTTPS and displays the Telegram connection link after setup.
- **Complete cover website.** Three original themes, personalized names, colors, text and illustrations, multiple pages, working navigation and a mobile-friendly layout.
- **Your domain and existing Nginx.** Let's Encrypt, SNI routing and coexistence with other services on TCP/443.
- **Updates without reinstalling.** Universal Update validates official Telemt releases and compatibility, with rollback designed to preserve data, settings, secrets, certificates and the website.
- **Direct or SOCKS5 connectivity.** Choose how the VPS reaches Telegram servers; the upstream proxy is optional.
- **Simple management.** English and Russian terminal menus for installation, updates, status checks, verified service restarts, connection links and removal.

<a id="quick-start"></a>

## 🚀 Quick start

Use Ubuntu 24.04 or 26.04 with root access and an unused domain with one A record pointing to the public IPv4. In 2.0.0, optional AAAA records must all point to usable global IPv6 addresses on this VPS. Version 1.3.6 requires a domain without AAAA. Allow TCP/80 for certificates and TCP/443 for the proxy.

> [!IMPORTANT]
> The Telegram proxy's domain must be **unused**. Do not reuse a 3X-UI panel, REALITY, Vision, or existing Nginx website domain.

Moving from 1.x requires a managed uninstall, verification and removal of the manager pair and both launchers, then a fresh install. DATA, the secret and the link do not transfer. [1.x → 2.0](docs/OPERATIONS.md#switching-from-1x-to-20)

AUTO menu item 4 and LITE item 3 pin **v1.3.6**. For 2.0 start TWPM directly. The command below installs the latest stable release. Once 2.0 is published, choose **Install Telegram proxy**.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

Select **1 — English** or **2 — Русский** when prompted. The main menu will appear:

- **1 — Install Telegram proxy:** a fresh installation or a check of an existing one without reinstalling it.
- **2 — Update Telemt:** check for and safely install an engine update.
- **3 — Check status:** check functionality without changing settings.
- **4 — Check and restart services:** validate the configuration, restart Telemt, and reload Nginx.
- **5 — Show connection link:** display your Telegram proxy link again.
- **6 — Uninstall Telegram proxy:** remove the managed installation after confirmation.
- **0 — Exit.**

For your first installation, choose **1 — Install Telegram proxy**. The manager will ask for:

1. **WEB proxy domain.** Enter your prepared, unused domain or subdomain.
2. **Public IPv4.** The manager will attempt to detect the VPS's IP address automatically. Compare it with the server's IPv4 and the domain's DNS A record. If correct, simply press **Enter**. If detection fails or the address is wrong, enter the correct one manually.
3. **Use SOCKS5 upstream? [y/N]** SOCKS5 is an optional intermediary proxy through which your VPS can reach Telegram servers. **If your VPS can reach Telegram directly, you do not need SOCKS5: press Enter or choose N.** If direct access is unavailable, configure a working SOCKS5 proxy *before* installation, then select **Y** and enter its host and port. **Not sure what SOCKS5 is? Choose N.**

When installation finishes, the manager sets up HTTPS and the cover website and displays a ready-to-use `tg://webproxy?...` link to add the proxy to Telegram.

For later management, run:

```bash
telegram-web-proxy-manager
```

> [!CAUTION]
> The Telegram connection link contains your private proxy access key. Do not publish or share it.

## 🌐 Cover websites and Nginx

![A complete cover website: three original themes, 11 local files and a mobile-friendly layout](docs/assets/readme/cover-site-en.webp)

**A complete website instead of a generic placeholder.** Each fresh installation automatically creates one of three original designs:

- **Botanical Journal** — a journal about plants.
- **Night Sky Guide** — a guide to the night sky.
- **Home Kitchen** — a home cooking website.

Each design has **11 local files** with multiple pages, styling, and illustrations. The site is mobile-friendly, needs no external resources, and gets its own personalized appearance. Its design is preserved during updates and maintenance; existing websites from earlier installations are left untouched.

**The website and proxy run through your existing Nginx.** No Docker or additional web server is needed.

## 🤝 Integration with 3X-UI AUTO NGINX

**Two independent projects, one compatible infrastructure.** [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) installs and manages 3X-UI/Xray and the shared Nginx configuration. **Telegram Web Proxy Manager** adds a separate Telegram WEB proxy using supported Nginx routing and its own domain.

- If using both projects, install AUTO or LITE first. TWPM leaves firewall policy and APT sources unchanged.
- **Shared TCP/443:** SNI routing lets the services share a VPS without replacing the existing 3X-UI routes.
- **Independent maintenance:** TWPM manages its own Telemt, website, and certificates without taking over 3X-UI configuration or data.
- **Backup v3 compatibility:** current 3X-UI AUTO NGINX recognizes standard TWPM configurations. However, the 3X-UI backup **does not replace a backup of Telemt's own data**.

[**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) is also supported as an independent neighboring project when its Nginx configuration is compatible. TWPM requires Ubuntu even if the companion project supports other operating systems.

**SNI** · **Other Nginx configurations are supported** if they match the known TWPM stream/SNI layouts, including certain layouts with separate `include` files. The manager does not rewrite arbitrary Nginx configurations: it refuses unsupported or conflicting layouts safely. [Technical requirements](docs/OPERATIONS.md#nginx-requirements).

> [!IMPORTANT]
> TWPM supports **Ubuntu 24.04 and 26.04**. Debian support in 3X-UI AUTO NGINX does not imply Debian support in Telegram Web Proxy Manager.

## 🔄 Updates and maintenance

![Verified Telemt updates: official releases, candidate validation and rollback](docs/assets/readme/telemt-updates-en.webp)

On first installation, the manager deploys a verified Telemt version. **Universal Update** separately discovers the latest compatible official stable release and verifies it before switching. If an update fails, recovery of the previous working version and preservation of state are provided.

Updating **TWPM itself** and updating **Telemt** are separate operations. Routine maintenance does not recreate the website, reset secrets, or migrate older installations to a new layout without consent.

Use the menu to check the installation or restart services after their configuration has been verified. The function does not reconstruct unknown or modified configurations automatically. Removal affects only verified manager-owned objects; certificate deletion requires separate confirmation.

## ⚙️ Requirements and testing

- **OS:** Ubuntu 24.04 / 26.04, x86_64 or ARM64; root access and systemd.
- **Network:** a dedicated domain or subdomain, correct DNS A record, and accessible required TCP ports.
- **Nginx** · [v1.3.6 · SNI / v2.0.0 · HTTPS, SNI](docs/OPERATIONS.md#nginx-requirements)
- **Telemt:** installed by TWPM; the fresh-install baseline is the verified **3.5.16** release, while Universal Update operates separately.

The project undergoes automated and integration tests on supported Ubuntu versions, including real Nginx and Telemt tests. Nonstandard Nginx configurations require separate compatibility checks. [Test coverage and limitations](docs/CI-COVERAGE.md).

A successful HTTPS or WEB check confirms only the tested scenario and does not guarantee resistance to blocking or deep packet inspection (DPI).

## 📖 Documentation

- [Operations, Nginx compatibility, and recovery](docs/OPERATIONS.md)
- [Test coverage and limitations](docs/CI-COVERAGE.md)
- [Telemt sources and update security](docs/UPSTREAM.md)
- [GPL-3.0 License](LICENSE)

## 💬 Community & feedback

Follow xPROMSx project news in the [@promsdev Telegram channel](https://t.me/promsdev). Send questions and ideas through [channel messages](https://t.me/promsdev?direct), and report issues through [GitHub Issues](https://github.com/xPROMSx/telegram-web-proxy-manager/issues).

## 💎 VPS PREMIUM MANAGER

Manage your VPS from one menu. VPS PREMIUM MANAGER brings together 3X-UI AUTO NGINX, XRAY AUTO LITE, and Telegram Web Proxy Manager.

- Exclusive Premium features
- Early access to major updates
- A private community and technical support
- A say in which features come next

You can still use each standalone project for free without a subscription.

[**Explore VPS PREMIUM MANAGER**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/)

<a id="support-development"></a>

## ❤️ Support development

Telegram Web Proxy Manager is free and open for everyone to use. If it has been helpful, you can [voluntarily support its development](docs/SUPPORT.en.md). Donations never affect access to features.

<div align="center">

**Your own Telegram proxy. Secure HTTPS. A complete cover website.**

⭐ If you find the project useful, [give it a Star](https://github.com/xPROMSx/telegram-web-proxy-manager) to help others discover it.

[Installation](#-quick-start) · [Releases](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [Issues](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

</div>
