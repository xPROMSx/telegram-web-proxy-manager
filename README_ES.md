<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README.en.md) · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · 🇪🇸 **Español** · [🇹🇷 Türkçe](README_TR.md)

# Telegram Web Proxy Manager — tu propio proxy de Telegram en un VPS

**Solo necesitas un VPS con Ubuntu y un dominio o subdominio libre.**<br>
TWPM configura HTTPS, crea un sitio web de cobertura y te da un enlace para conectarte desde Telegram.

[![Instalar](https://img.shields.io/badge/Instalar-DC6250?style=for-the-badge)](#-inicio-rápido)
[![Actualizar](https://img.shields.io/badge/Actualizar-268E9C?style=for-the-badge)](#-actualizaciones-y-mantenimiento)
[![Ayuda](https://img.shields.io/badge/Ayuda-384F75?style=for-the-badge)](#-documentación)

![Telegram Web Proxy Manager en Ubuntu con HTTPS, un sitio web de cobertura y un enlace de conexión para Telegram](docs/assets/readme/hero-en.webp)

[![Downloads](https://img.shields.io/github/downloads/xPROMSx/telegram-web-proxy-manager/total?label=Downloads)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases)
[![Versión](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[Funciones](#-novedades-de-twpm-20) · [Instalación](#-inicio-rápido) · [Ejemplos de sitios](#-ejemplos-de-sitios-web) · [Actualizaciones](#-actualizaciones-y-mantenimiento) · [Preguntas frecuentes](#-preguntas-frecuentes) · [Telegram](https://t.me/promsdev)

</div>

**TWPM** instala y gestiona tu propio proxy WEB de Telegram con [Telemt](https://github.com/telemt/telemt). El menú está disponible en inglés y ruso. Todas las funciones son gratuitas y el proyecto es de [código abierto](LICENSE).

En Telegram te conectas mediante un enlace privado. Quien visite el dominio del proxy desde un navegador verá [un sitio web de varias páginas](#-ejemplos-de-sitios-web) con artículos e ilustraciones.

<div align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/vpm-en-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/vpm-en-light.png" />
    <img src="docs/assets/readme/vpm-en-dark.png" width="900" alt="Abrir la demo de VPS PREMIUM MANAGER en el navegador">
  </picture>
</a>
</div>

## ✨ Novedades de TWPM 2.0

**Ahora puedes instalar un proxy de Telegram en un VPS con Ubuntu recién instalado.** TWPM detecta cómo configurar Nginx en tu servidor. No necesitas 3X-UI, Xray ni Docker.

| Función | Qué te ofrece |
|---|---|
| 🚀 Instalación autónoma | Si no tienes Nginx, TWPM te pide permiso para instalarlo desde los repositorios de Ubuntu. |
| 🌐 Sitio web de cobertura | Un sitio adaptado a móviles con un diseño personalizado a partir de uno de los [tres temas](#-ejemplos-de-sitios-web). |
| 🔒 HTTPS | Un certificado de Let's Encrypt con renovación automática. Puedes recibir conexiones por IPv4 y también por IPv6 si lo tienes configurado. |
| 📱 Conexión | Usa el mismo enlace para añadir el proxy a Telegram en el móvil y en el ordenador. |
| 🔄 Actualización de Telemt | TWPM comprueba la compatibilidad y puede volver a la versión anterior si algo falla. Conserva el sitio, la configuración y el enlace. |
| 🧩 Compatibilidad | El proxy puede compartir el puerto 443 con otros sitios de Nginx, [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) o [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite). |

<a id="quick-start"></a>

## 🚀 Inicio rápido

### 1. Prepara el VPS y el subdominio

Usa **Ubuntu 24.04 LTS** o **Ubuntu 26.04 LTS** con systemd en x86_64 o ARM64. Necesitas una dirección IPv4 pública y acceso por SSH con permisos de root.

La versión candidata TWPM 2.1.0 también admite **Debian 13 amd64** con systemd e instala **Telemt 3.5.18** en instalaciones nuevas. Usa el mismo comando en Debian cuando se publique la versión 2.1.0.

Si ya tienes un sitio en `example.com`, puedes reservar un subdominio libre como `tg.example.com` para el proxy. No hace falta comprar otro dominio.

1. En la configuración DNS de tu dominio, crea un único registro **A** para el proxy. En este ejemplo, el nombre es `tg` y el valor es la IPv4 pública del VPS.
2. Permite las conexiones entrantes por los **puertos TCP 80 y 443**. Let's Encrypt usa el puerto 80 para emitir y renovar el certificado. HTTPS y el proxy usan el 443.
3. Espera a que el subdominio apunte al VPS. En el instalador, sustituye `tg.example.com` por tu propio subdominio.

<details>
<summary><strong>Mi dominio tiene un registro AAAA. ¿Qué debo comprobar?</strong></summary>

IPv6 es opcional. Cada registro AAAA debe apuntar a una dirección IPv6 asignada a este VPS. Abre también los puertos TCP 80 y 443 para IPv6. TWPM comprobará las direcciones durante la instalación. La IPv4 pública y el registro A siguen siendo obligatorios.

</details>

Si vas a usar [AUTO o LITE](#-preguntas-frecuentes), instala primero el proyecto que hayas elegido. Las opciones de sus menús todavía ejecutan TWPM 1.3.6. Para instalar TWPM 2.0, usa el comando que aparece a continuación.

> [!IMPORTANT]
> **¿Ya usas TWPM 1.x?** Para pasar a 2.0 necesitas una instalación nueva. Antes de desinstalar el proxy, haz una copia de seguridad y consulta [cómo pasar de 1.x a 2.0](docs/OPERATIONS.md#switching-from-1x-to-20). Los datos de Telemt, la clave secreta y el enlace no se transfieren. Al terminar, vuelve a añadir el proxy a Telegram con el enlace nuevo.

### 2. Instala el proxy de Telegram en Ubuntu

Conéctate al VPS por SSH y ejecuta este comando en Bash como root. El instalador descarga la [última versión estable de TWPM](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest), verifica los archivos y abre el menú.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

Elige **1. English** (inglés) y luego **1. Install Telegram proxy** (instalar el proxy de Telegram).

1. **Paquetes.** Si TWPM propone instalar los paquetes de Ubuntu que faltan, revisa la lista y confirma la instalación.
2. **Dominio.** Escribe tu subdominio sin `https://` ni rutas. En este ejemplo usamos `tg.example.com`.
3. **IPv4.** Compara la dirección sugerida con el registro A. Si coincide, pulsa **Enter**. Si hace falta, introduce la IPv4 pública del VPS a mano.
4. **SOCKS5.** Pulsa **Enter** para que el VPS se conecte directamente a Telegram. Si necesitas un proxy intermedio, elige **Y** e introduce la dirección y el puerto de un proxy SOCKS5 que ya tengas configurado.
5. **Certificado.** Si es la primera vez que registras una cuenta en Let's Encrypt, indica tu correo electrónico y acepta las condiciones del servicio para continuar.

### 3. Conecta Telegram al proxy

Al finalizar la instalación, la terminal mostrará un enlace del tipo `tg://webproxy?...`. Ábrelo en Telegram y confirma la conexión. Comprueba que el proxy esté conectado y envía un mensaje de prueba a «Mensajes guardados».

> [!CAUTION]
> **Cualquiera que tenga el enlace puede usar tu proxy.** Guárdalo en privado. Ocúltalo en las capturas de pantalla y en los informes de errores.

## 🌐 Ejemplos de sitios web

Durante la instalación, TWPM elige uno de los tres temas, un nombre y una paleta de colores. Estos sitios se generaron con TWPM 2.0.0. Haz clic en una imagen para verla a tamaño completo.

<p align="center">
  <a href="docs/assets/readme/site-botanical.png"><img src="docs/assets/readme/site-botanical.png" width="248" alt="Fern &amp; Window, revista sobre plantas de interior"></a>
  <a href="docs/assets/readme/site-night-sky.png"><img src="docs/assets/readme/site-night-sky.png" width="248" alt="Night Atlas, guía del cielo nocturno"></a>
  <a href="docs/assets/readme/site-kitchen.png"><img src="docs/assets/readme/site-kitchen.png" width="248" alt="Salt &amp; Season, sitio de cocina casera"></a>
</p>

<div align="center">

[Plantas de interior](docs/assets/readme/site-botanical.png) · [Cielo nocturno](docs/assets/readme/site-night-sky.png) · [Cocina casera](docs/assets/readme/site-kitchen.png)

</div>

<details>
<summary><strong>¿Qué incluye el sitio y dónde se guardan los archivos?</strong></summary>

![Tres temas adaptados a móviles con ilustraciones alojadas en tu VPS](docs/assets/readme/cover-site-en.webp)

El sitio incluye una página de inicio, cuatro páginas temáticas y un menú de navegación. Los 11 archivos, incluidas las hojas de estilo y las ilustraciones, se alojan en tu VPS. El sitio no necesita recursos externos y conserva su diseño cuando actualizas Telemt.

</details>

## 🔄 Actualizaciones y mantenimiento

Para volver a abrir el menú, ejecuta este comando como root en tu VPS.

```bash
telegram-web-proxy-manager
```

| Opción del menú | Qué hace |
|---|---|
| **1. Install Telegram proxy** | Instala el proxy o comprueba la instalación existente. |
| **2. Update Telemt** | Comprueba la nueva versión y actualiza el motor sin reinstalar el proxy. |
| **3. Check status** | Comprueba el estado del proxy sin cambiar los ajustes. |
| **4. Check and restart services** | Valida la configuración, reinicia Telemt y recarga la configuración de Nginx. |
| **5. Show connection link** | Muestra el enlace actual para añadir el proxy en otro dispositivo. |
| **6. Uninstall Telegram proxy** | Tras tu confirmación, elimina el proxy y sus datos. Nginx y TWPM siguen instalados. |

![Actualizaciones oficiales de Telemt con comprobación de compatibilidad y opción de volver a la versión anterior](docs/assets/readme/telemt-updates-en.webp)

**Actualizar el proxy.** TWPM 2.0.0 instala **Telemt 3.5.16**. La opción **2** comprueba si la última versión estable oficial de Telemt es compatible con tu configuración. Se conservan el sitio, el certificado y el enlace. Si la actualización falla, TWPM puede volver a la versión anterior sin perder tus datos.

**Actualizar el gestor.** Para actualizar TWPM dentro de la serie 2.x, vuelve a ejecutar el [comando de instalación](#2-instala-el-proxy-de-telegram-en-ubuntu). La versión instalada de Telemt no cambiará.

## ❓ Preguntas frecuentes

<details>
<summary><strong>¿Puedo instalar un proxy de Telegram en un VPS que ya usa Nginx?</strong></summary>

Sí, si la configuración es compatible. Usa un subdominio libre. No reutilices el nombre de un sitio web existente, del panel de 3X-UI, de REALITY ni de Vision.

Para HTTPS directo no necesitas el módulo Stream de Nginx ni el puerto 7444. Si otro servicio ocupa un puerto necesario o la instalación cambiaría el sitio predeterminado, TWPM se detiene y explica el motivo.

Con Nginx 1.24, HTTPS directo también activa HTTP/2 para los otros sitios que compartan la dirección IP y el puerto 443. [Más información sobre la compatibilidad con Nginx](docs/OPERATIONS.md#direct-https).

</details>

<details>
<summary><strong>¿Cómo se usa TWPM con 3X-UI AUTO NGINX o XRAY AUTO LITE?</strong></summary>

Instala primero AUTO o LITE y después [ejecuta TWPM directamente](#2-instala-el-proxy-de-telegram-en-ubuntu). Reserva un subdominio para el proxy.

TWPM aprovecha el enrutamiento por nombre de dominio (SNI) que ya tienes. Si publicas un registro AAAA, el enrutador SNI también debe aceptar conexiones por IPv6. Cada proyecto gestiona sus propios servicios y datos. La copia de seguridad de 3X-UI no sustituye a la de Telemt.

</details>

<details>
<summary><strong>¿Cómo añado el proxy en otro móvil u ordenador?</strong></summary>

En el [menú de TWPM](#-actualizaciones-y-mantenimiento), elige **5. Show connection link** para mostrar el enlace. Ábrelo en Telegram en el otro dispositivo. No necesitas reinstalar el proxy.

</details>

<details>
<summary><strong>¿Qué pasa con el certificado si desinstalo el proxy?</strong></summary>

Por defecto, TWPM conserva el certificado y la renovación automática. Al reinstalar el proxy en el mismo dominio, comprueba el certificado y los ajustes de renovación. Si son compatibles, reutiliza el certificado. Para eliminarlo se requiere una confirmación aparte.

</details>

<details>
<summary><strong>El sitio se abre, pero Telegram no se conecta. ¿Qué debo comprobar?</strong></summary>

Comprueba que Telegram tenga el enlace actual de la opción **5**. Después, ejecuta **3. Check status** para comprobar el estado del proxy. Que el sitio funcione confirma que HTTPS está disponible, pero no garantiza que tu red permita la conexión a Telegram.

</details>

## 💎 VPS PREMIUM MANAGER

Con [VPS PREMIUM MANAGER](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/) puedes elegir entre 3X-UI con panel web y XRAY sin panel. Puedes añadir Telegram Proxy y AdGuard Home a cualquiera de las dos opciones o instalarlos por separado. La suscripción incluye acceso anticipado a las principales actualizaciones y asistencia en una comunidad privada.

## 📖 Documentación

- [Instalación, requisitos de Nginx y recuperación](docs/OPERATIONS.md)
- [Fuentes de Telemt y verificación de actualizaciones](docs/UPSTREAM.md)
- [Cobertura de las pruebas y limitaciones](docs/CI-COVERAGE.md)
- [Licencia GPL-3.0](LICENSE)

## 💬 Contacto

[Noticias de xPROMSx en Telegram](https://t.me/promsdev) · [Escribir al canal](https://t.me/promsdev?direct) · [Informar de un error en GitHub](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

<a id="support-development"></a>

## ❤️ Apoya el desarrollo

Si TWPM te resulta útil, puedes [darle una estrella en GitHub](https://github.com/xPROMSx/telegram-web-proxy-manager) o [apoyar el desarrollo](docs/SUPPORT_ES.md). Todas las funciones están disponibles sin suscripción.

<div align="center">

[Inicio rápido](#-inicio-rápido) · [Versiones](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [Documentación](#-documentación)

</div>
