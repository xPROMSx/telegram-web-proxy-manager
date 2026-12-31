<div align="center">

[🇷🇺 Русский](README.md) · 🇬🇧 **English** · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · [🇪🇸 Español](README_ES.md) · [🇹🇷 Türkçe](README_TR.md)

# Telegram Web Proxy Manager — your own Telegram proxy on a VPS

**All you need is an Ubuntu VPS and an unused domain or subdomain.**<br>
TWPM configures HTTPS, creates a cover website, and gives you a link to connect in Telegram.

[![Install](https://img.shields.io/badge/Install-DC6250?style=for-the-badge)](#-quick-start)
[![Update](https://img.shields.io/badge/Update-268E9C?style=for-the-badge)](#-updates-and-maintenance)
[![Help](https://img.shields.io/badge/Help-384F75?style=for-the-badge)](#-documentation)

![Telegram Web Proxy Manager on Ubuntu with HTTPS, a cover website, and a Telegram connection link](docs/assets/readme/hero-en.webp)

[![Downloads](https://img.shields.io/github/downloads/xPROMSx/telegram-web-proxy-manager/total?label=Downloads)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases)
[![Release](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[Features](#-whats-new-in-twpm-20) · [Setup](#-quick-start) · [Website examples](#-cover-website-examples) · [Updates](#-updates-and-maintenance) · [FAQ](#-frequently-asked-questions) · [Telegram](https://t.me/promsdev)

</div>

**TWPM** sets up a self-hosted Telegram WEB proxy powered by [Telemt](https://github.com/telemt/telemt). The menu is available in English and Russian. All features are free, and the project is [open source](LICENSE).

In Telegram, you connect using your private link. Anyone who visits the proxy domain in a browser sees a [multi-page website](#-cover-website-examples) with articles and illustrations.

<div align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/vpm-en-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/vpm-en-light.png" />
    <img src="docs/assets/readme/vpm-en-dark.png" width="900" alt="Try the VPS PREMIUM MANAGER demo in your browser">
  </picture>
</a>
</div>

## ✨ What's new in TWPM 2.0

**You can now set up a Telegram proxy on a fresh Ubuntu VPS.** TWPM checks the server and chooses how to configure Nginx. You don't need 3X-UI, Xray, or Docker.

| Feature | What you get |
|---|---|
| 🚀 Standalone setup | If Nginx isn't installed, TWPM asks before installing it from the Ubuntu repositories. |
| 🌐 Cover website | A mobile-friendly website with a custom design based on one of [three themes](#-cover-website-examples). |
| 🔒 HTTPS | A Let's Encrypt certificate with automatic renewal. Incoming connections work over IPv4 and optionally IPv6. |
| 📱 One connection link | Use the same link to add the proxy to Telegram on your phone and computer. |
| 🔄 Telemt updates | TWPM checks compatibility and can roll back a failed update. Your website, settings, and link stay intact. |
| 🧩 Compatibility | Share port 443 with existing Nginx sites, [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx), or [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite). |

<a id="quick-start"></a>

## 🚀 Quick start

### 1. Prepare your VPS and subdomain

Use **Ubuntu 24.04 LTS** or **Ubuntu 26.04 LTS** with systemd on x86_64 or ARM64. You'll need a public IPv4 address and SSH access with root privileges.

The TWPM 2.1.0 candidate also supports **Debian 13 amd64** with systemd and installs **Telemt 3.5.18** on fresh deployments. Use the same command on Debian once 2.1.0 is released.

If your website already uses `example.com`, you can use an unused subdomain such as `tg.example.com` for your proxy. There's no need to buy a second domain.

1. In your DNS settings, create a single **A** record for the proxy. In this example, use `tg` as the name and your VPS's public IPv4 address as the value.
2. Allow inbound connections on **TCP ports 80 and 443**. Let's Encrypt uses port 80 to issue and renew certificates. HTTPS and the proxy use port 443.
3. Wait for the subdomain to resolve to your VPS. Enter your own hostname in the installer in place of `tg.example.com`.

<details>
<summary><strong>My domain has an AAAA record. What should I check?</strong></summary>

IPv6 is optional. Each AAAA record must point to an IPv6 address assigned to this VPS. Allow inbound traffic on TCP ports 80 and 443 over IPv6 as well. TWPM checks the addresses during setup. A public IPv4 address and an A record are always required.

</details>

If you plan to use [AUTO or LITE](#-frequently-asked-questions), install it first. Their built-in menu options still launch TWPM 1.3.6. Use the command below for TWPM 2.0.

> [!IMPORTANT]
> **Already running TWPM 1.x?** Moving to 2.0 requires a fresh installation. Make a private backup and read the [migration instructions](docs/OPERATIONS.md#switching-from-1x-to-20) before uninstalling the proxy. Telemt data, the secret, and the link won't carry over. Add the proxy to Telegram again using the new link.

### 2. Install the Telegram proxy on Ubuntu

Connect to your VPS over SSH and run this command in Bash as root. The installer downloads the [latest stable TWPM release](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest), verifies the files, and opens the menu.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

Select **1. English**, then **1. Install Telegram proxy**.

1. **Packages.** If TWPM offers to install missing Ubuntu packages, review the list and confirm.
2. **Domain.** Enter your hostname without `https://` or a path. Our example uses `tg.example.com`.
3. **IPv4.** Check the suggested address against your A record. Press **Enter** if it matches, or type your VPS's public IPv4 address.
4. **SOCKS5.** Press **Enter** to connect directly from the VPS to Telegram. If you need an upstream proxy, choose **Y** and enter the host and port of an existing SOCKS5 proxy.
5. **Certificate.** When registering with Let's Encrypt for the first time, enter your email address and accept the subscriber agreement to proceed.

### 3. Connect in Telegram

Once setup finishes, the terminal displays a link starting with `tg://webproxy?...`. Open it in Telegram and confirm the connection. Check that the proxy is connected, then send a test message to Saved Messages.

> [!CAUTION]
> **Anyone with the link can use your proxy.** Keep it private. Redact it from screenshots and bug reports.

## 🌐 Cover website examples

When you install the proxy, TWPM picks a theme, a site name, and a color palette. These three sites were generated by TWPM 2.0.0. Select a screenshot to view it at full size.

<p align="center">
  <a href="docs/assets/readme/site-botanical.png"><img src="docs/assets/readme/site-botanical.png" width="248" alt="Fern &amp; Window, a houseplant journal"></a>
  <a href="docs/assets/readme/site-night-sky.png"><img src="docs/assets/readme/site-night-sky.png" width="248" alt="Night Atlas, a guide to the night sky"></a>
  <a href="docs/assets/readme/site-kitchen.png"><img src="docs/assets/readme/site-kitchen.png" width="248" alt="Salt &amp; Season, a home cooking website"></a>
</p>

<div align="center">

[Houseplant journal](docs/assets/readme/site-botanical.png) · [Night sky guide](docs/assets/readme/site-night-sky.png) · [Home cooking](docs/assets/readme/site-kitchen.png)

</div>

<details>
<summary><strong>What's included in the website, and where are the files stored?</strong></summary>

![Three mobile-friendly cover website themes with locally hosted illustrations](docs/assets/readme/cover-site-en.webp)

The site includes a home page, four topic pages, and a navigation menu. All 11 files, including the stylesheet and illustrations, are stored on your VPS. No external resources are required. Updating Telemt preserves the design.

</details>

## 🔄 Updates and maintenance

To reopen the menu, run this command as root on your VPS.

```bash
telegram-web-proxy-manager
```

| Menu option | What it does |
|---|---|
| **1. Install Telegram proxy** | Sets up a proxy or checks an existing installation. |
| **2. Update Telemt** | Checks for a compatible Telemt release and updates the engine without reinstalling the proxy. |
| **3. Check status** | Checks the proxy without changing its settings. |
| **4. Check and restart services** | Validates the configuration, restarts Telemt, and reloads Nginx. |
| **5. Show connection link** | Displays the current link so you can add the proxy on another device. |
| **6. Uninstall Telegram proxy** | Removes the proxy and its data after confirmation. Nginx and TWPM remain installed. |

![Telemt updates from official releases with compatibility checks and rollback](docs/assets/readme/telemt-updates-en.webp)

**Updating the proxy.** TWPM 2.0.0 installs **Telemt 3.5.16**. Option **2** checks whether the latest official stable release of Telemt works with your configuration. Your site, certificate, and connection link stay the same. If the update fails, TWPM can roll back to the previous working version while preserving your data.

**Updating the manager.** To update TWPM within the 2.x series, run the [installation command](#2-install-the-telegram-proxy-on-ubuntu) again. This leaves the installed version of Telemt unchanged.

## ❓ Frequently asked questions

<details>
<summary><strong>Can I install a Telegram proxy on a VPS that's already running Nginx?</strong></summary>

Yes, if the configuration is compatible. Choose an unused subdomain. Avoid names already used by a website, the 3X-UI panel, REALITY, or Vision.

Direct HTTPS requires neither the Nginx Stream module nor port 7444. If another service owns a required port or the proxy would replace the default site, TWPM stops and explains why.

With Nginx 1.24, direct HTTPS also enables HTTP/2 for other sites on the same IP address and port 443. [Read about Nginx compatibility](docs/OPERATIONS.md#direct-https).

</details>

<details>
<summary><strong>How do I use TWPM with 3X-UI AUTO NGINX or XRAY AUTO LITE?</strong></summary>

Install AUTO or LITE first, then [run TWPM directly](#2-install-the-telegram-proxy-on-ubuntu). Give the proxy its own subdomain.

TWPM uses the existing domain-based routing (SNI). If you publish an AAAA record, the SNI router must also accept IPv6 connections. Each project manages its own services and data. Back up Telemt data separately from your 3X-UI backup.

</details>

<details>
<summary><strong>How do I add the proxy on another phone or computer?</strong></summary>

In the [TWPM menu](#-updates-and-maintenance), choose **5. Show connection link**. Open the link in Telegram on the other device. You don't need to reinstall the proxy.

</details>

<details>
<summary><strong>What happens to the certificate if I uninstall the proxy?</strong></summary>

By default, TWPM keeps the certificate and automatic renewal in place. When you reinstall on the same domain, TWPM checks the certificate and renewal settings. If they're compatible, it reuses the certificate. Deleting the certificate requires separate confirmation.

</details>

<details>
<summary><strong>The website loads, but Telegram won't connect. What should I check?</strong></summary>

Check that Telegram has the current link from option **5**, then run **3. Check status**. A working website confirms HTTPS is available, but your network may still block the Telegram connection.

</details>

## 💎 VPS PREMIUM MANAGER

With [VPS PREMIUM MANAGER](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/), choose 3X-UI with a web panel or XRAY without one. Add Telegram Proxy and AdGuard Home to either setup or install them separately. Subscribers get early access to major updates and support in a private community.

## 📖 Documentation

- [Installation, Nginx requirements, and recovery](docs/OPERATIONS.md)
- [Telemt sources and update verification](docs/UPSTREAM.md)
- [Test coverage and limitations](docs/CI-COVERAGE.md)
- [GPL-3.0 license](LICENSE)

## 💬 Feedback

[xPROMSx news on Telegram](https://t.me/promsdev) · [Message the channel](https://t.me/promsdev?direct) · [Report a bug on GitHub](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

<a id="support-development"></a>

## ❤️ Support development

If TWPM is useful to you, [star the repository](https://github.com/xPROMSx/telegram-web-proxy-manager) or [support development](docs/SUPPORT.en.md). All TWPM features are available without a subscription.

<div align="center">

[Quick start](#-quick-start) · [Releases](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [Documentation](#-documentation)

</div>
