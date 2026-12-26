<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README.en.md) · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · 🇪🇸 **Español** · [🇹🇷 Türkçe](README_TR.md)

![Telegram Web Proxy Manager: proxy Telegram WEB propio en un VPS con Telemt, HTTPS, Nginx, SOCKS5 y sitio de camuflaje](docs/assets/readme/hero-en.webp)

# Telegram Web Proxy Manager — Tu propio proxy Telegram WEB en un VPS con Ubuntu

**TELEMT · NGINX · HTTPS · SITIO DE CAMUFLAJE · SOCKS5 · ACTUALIZACIONES SEGURAS**

Un VPS, un dominio exclusivo y un enlace listo para conectar Telegram.

[![Instalar](https://img.shields.io/badge/Instalar-DC6250?style=for-the-badge)](#-inicio-rápido)
[![Actualizar](https://img.shields.io/badge/Actualizar-268E9C?style=for-the-badge)](#-actualizaciones-y-mantenimiento)
[![Documentación](https://img.shields.io/badge/Documentaci%C3%B3n-384F75?style=for-the-badge)](#-documentación)

[![Pruebas](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml/badge.svg)](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![Versión](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[📦 Versiones](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [⚙️ 3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) · [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite) · [❤️ Apoyar](#-apoyar-el-desarrollo) · [🐛 Informar de un problema](https://github.com/xPROMSx/telegram-web-proxy-manager/issues) · [💬 Comunidad](https://t.me/promsdev)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/premium-en-mobile.svg">
    <img src="docs/assets/readme/premium-en.svg" width="900" alt="Descubre VPS PREMIUM MANAGER">
  </picture>
</a>

</div>

**Telegram Web Proxy Manager (TWPM)** es una herramienta gratuita y de código abierto para instalar y mantener tu propio proxy Telegram WEB en un VPS con Ubuntu. Instala [Telemt](https://github.com/telemt/telemt), utiliza el Nginx ya existente con un enrutamiento por dominio compatible, obtiene o reutiliza un certificado Let's Encrypt validado y crea un sitio de camuflaje completo de varias páginas. Tras una instalación correcta, tendrás un enlace listo para añadir el proxy a Telegram.

En lugar de configurar Telemt, HTTPS y el sitio a mano, puedes gestionar el proxy desde un único menú de terminal. Puedes actualizar Telemt con validación de la nueva versión y posibilidad de revertirla, conectarte a los servidores de Telegram directamente o a través de SOCKS5, comprobar el estado y eliminar la instalación gestionada.

Puedes utilizar TWPM junto con [**3X-UI AUTO NGINX**](https://github.com/xPROMSx/3x-ui-auto-nginx), [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) o de forma independiente con otra configuración compatible de Nginx. Los proyectos pueden compartir un VPS y gestionar sus propios servicios, ajustes y datos de manera independiente.

> [!IMPORTANT]
> **v2.0.0 es una versión candidata.** El menú ofrece instalar Nginx de Ubuntu con tu permiso. Admite HTTPS directo en 443 o dos include del enrutador SNI existente. Se conservan los sitios. La versión publicada v1.3.6 requiere SNI ya configurado.
>
> Con Nginx 1.24, HTTPS directo también activa HTTP/2 para los sitios que comparten la dirección hasta que se desinstale TWPM. [Detalles](docs/OPERATIONS.md#direct-https).

## ✨ Características

- **Proxy Telegram WEB listo para usar.** TWPM configura Telemt y HTTPS y muestra el enlace de conexión para Telegram tras la instalación.
- **Sitio de camuflaje completo.** Tres temáticas originales, nombres, colores, textos e ilustraciones personalizados, varias páginas, navegación funcional y diseño adaptado a móviles.
- **Tu dominio y el Nginx existente.** Certificado Let's Encrypt, enrutamiento SNI y coexistencia con otros servicios en TCP/443.
- **Actualizaciones sin reinstalar.** Universal Update comprueba las versiones oficiales de Telemt y su compatibilidad, con un mecanismo de reversión diseñado para conservar datos, ajustes, secretos, certificados y el sitio.
- **Conexión directa o SOCKS5.** Elige cómo accede el VPS a los servidores de Telegram; el proxy intermedio es opcional.
- **Gestión sencilla.** Menú de terminal en ruso e inglés para instalar, actualizar, comprobar, reiniciar servicios tras validarlos, mostrar enlaces y desinstalar.

<a id="quick-start"></a>

## 🚀 Inicio rápido

Usa Ubuntu 24.04 o 26.04, acceso root y un dominio libre con un único registro A a la IPv4 pública. En la versión 2.0.0, todos los registros AAAA opcionales deben apuntar a direcciones IPv6 globales disponibles en este VPS. La versión 1.3.6 requiere un dominio sin AAAA. Permite TCP/80 para el certificado y TCP/443 para el proxy.

> [!IMPORTANT]
> El dominio del proxy de Telegram debe estar **libre**. No reutilices el dominio del panel de 3X-UI, REALITY, Vision ni de otro sitio existente en Nginx.

Para pasar de 1.x, desinstala el proxy desde el menú, verifica y elimina los dos archivos del gestor y ambos lanzadores, y vuelve a instalar. No se transfieren DATA, el secreto ni el enlace. [1.x → 2.0](docs/OPERATIONS.md#switching-from-1x-to-20)

AUTO (4) y LITE (3) instalan **v1.3.6**. Para 2.0 inicia TWPM directamente. El comando instala la última versión estable. Tras publicarse 2.0 elige **Install Telegram proxy**.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

Al iniciar, selecciona **1 — English** o **2 — Русский**. La interfaz del gestor solo está disponible en esos dos idiomas. Después aparecerá el menú principal (se muestran los nombres reales de las opciones en inglés):

- **1 — Install Telegram proxy:** instalación nueva o comprobación de una instalación existente sin reinstalarla.
- **2 — Update Telemt:** buscar e instalar de forma segura una actualización del motor.
- **3 — Check status:** comprobar el funcionamiento sin modificar la configuración.
- **4 — Check and restart services:** validar la configuración, reiniciar Telemt y recargar Nginx.
- **5 — Show connection link:** volver a mostrar el enlace del proxy para Telegram.
- **6 — Uninstall Telegram proxy:** eliminar la instalación administrada, previa confirmación.
- **0 — Exit:** salir.

Para la primera instalación, elige **1 — Install Telegram proxy**. El gestor te pedirá, por este orden:

1. **WEB proxy domain (dominio del proxy WEB).** Introduce tu dominio o subdominio exclusivo, previamente preparado y libre.
2. **Public IPv4 (IPv4 pública).** El gestor intentará detectar automáticamente la dirección IP del VPS. Compárala con la IPv4 del servidor y con el registro DNS A del dominio. Si es correcta, pulsa simplemente **Enter**. Si no se detecta o es incorrecta, introduce la dirección correcta manualmente.
3. **Use SOCKS5 upstream? [y/N] (¿usar SOCKS5?)** SOCKS5 es un proxy intermediario opcional a través del cual el VPS puede acceder a los servidores de Telegram. **Si tu VPS accede directamente a Telegram, no necesitas SOCKS5: pulsa Enter o elige N.** Si no hay acceso directo, configura primero un proxy SOCKS5 funcional *antes de la instalación*; después elige **Y** e introduce su dirección y puerto. **¿No sabes qué es SOCKS5? Elige N.**

Al terminar, el gestor configurará HTTPS y el sitio de camuflaje y mostrará un enlace `tg://webproxy?...` listo para añadir el proxy a Telegram.

Para administrarlo más adelante, ejecuta:

```bash
telegram-web-proxy-manager
```

> [!CAUTION]
> El enlace de Telegram contiene la clave privada de acceso a tu proxy. No lo publiques ni lo compartas con otras personas.

## 🌐 Sitios de camuflaje y Nginx

![Sitio de camuflaje completo: tres temas originales, 11 archivos locales y diseño adaptable](docs/assets/readme/cover-site-en.webp)

**Un sitio completo en lugar de una simple página de relleno.** En cada instalación nueva, TWPM crea automáticamente uno de estos tres diseños originales:

- **Botanical Journal** — revista sobre plantas.
- **Night Sky Guide** — guía del cielo nocturno.
- **Home Kitchen** — sitio de cocina casera.

Cada diseño contiene **11 archivos locales**, con varias páginas, estilos e ilustraciones. El sitio se adapta a dispositivos móviles, no necesita recursos externos y recibe un aspecto personalizado. El diseño se conserva durante las actualizaciones y el mantenimiento; los sitios de instalaciones anteriores no se sustituyen.

**El sitio y el proxy funcionan mediante el Nginx ya instalado.** No hace falta Docker ni otro servidor web.

## 🤝 Integración con 3X-UI AUTO NGINX

**Dos proyectos independientes, una infraestructura compatible.** [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) instala y administra 3X-UI/Xray y la configuración compartida de Nginx. **Telegram Web Proxy Manager** añade un proxy Telegram WEB independiente utilizando el enrutamiento compatible de Nginx y su propio dominio.

- Si usas ambos proyectos, instala primero AUTO o LITE. TWPM conserva las reglas del cortafuegos y las fuentes de APT.
- **Uso compartido de TCP/443:** el enrutamiento SNI permite alojar los servicios en un mismo VPS sin sustituir las rutas existentes de 3X-UI.
- **Mantenimiento independiente:** TWPM administra sus propios Telemt, sitio y certificados sin asumir el control de la configuración ni los datos de 3X-UI.
- **Compatibilidad con Backup v3:** el 3X-UI AUTO NGINX actual reconoce las configuraciones habituales de TWPM. Sin embargo, el Backup de 3X-UI **no sustituye una copia de seguridad de los datos propios de Telemt**.

**SNI** · **También se admiten otras configuraciones de Nginx** que cumplan los patrones stream/SNI conocidos por TWPM, incluidas algunas con archivos `include` independientes. El gestor no reconfigura cualquier instalación de Nginx: rechaza de forma segura los patrones desconocidos o conflictivos. [Requisitos técnicos](docs/OPERATIONS.md#nginx-requirements).

TWPM también admite [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) con una configuración compatible de Nginx y una versión de Ubuntu admitida.

> [!IMPORTANT]
> TWPM admite **Ubuntu 24.04 y 26.04**. Que 3X-UI AUTO NGINX admita Debian no significa que Telegram Web Proxy Manager también lo admita.

## 🔄 Actualizaciones y mantenimiento

![Actualizaciones de Telemt: verificación de versiones oficiales y posibilidad de volver a la versión anterior](docs/assets/readme/telemt-updates-en.webp)

En la primera instalación, el gestor despliega una versión verificada de Telemt. **Universal Update** busca por separado la última versión estable oficial compatible y la valida antes del cambio. Si una actualización falla, existe un mecanismo para recuperar la versión anterior funcional y conservar el estado.

Actualizar **TWPM** y actualizar **Telemt** son operaciones independientes. El mantenimiento habitual no vuelve a crear el sitio, no restablece claves secretas ni migra instalaciones antiguas a otra configuración sin consentimiento.

Puedes comprobar el estado de la instalación desde el menú y, cuando sea necesario, reiniciar los servicios después de validar su configuración. Esta función no reconstruye automáticamente configuraciones desconocidas o modificadas. La eliminación solo afecta a elementos cuya pertenencia al gestor se ha verificado; borrar certificados requiere una confirmación aparte.

## ⚙️ Requisitos y pruebas

- **Sistema:** Ubuntu 24.04 / 26.04, x86_64 o ARM64; acceso root y systemd.
- **Red:** dominio o subdominio exclusivo, registro DNS A correcto y acceso a los puertos TCP necesarios.
- **Nginx** · [v1.3.6 · SNI / v2.0.0 · HTTPS, SNI](docs/OPERATIONS.md#nginx-requirements)
- **Telemt:** lo instala TWPM; la versión base verificada para instalaciones nuevas es la **3.5.16** y Universal Update funciona por separado.

El proyecto pasa pruebas automatizadas y de integración en las versiones de Ubuntu admitidas, incluidas pruebas reales de Nginx y Telemt. Las configuraciones no estándar de Nginx requieren una verificación de compatibilidad independiente. [Cobertura y limitaciones de las pruebas](docs/CI-COVERAGE.md).

Una comprobación correcta de HTTPS o WEB solo confirma el escenario probado y no garantiza resistencia al bloqueo ni a la inspección profunda de paquetes (DPI).

## 📖 Documentación

- [Funcionamiento, compatibilidad con Nginx y recuperación](docs/OPERATIONS.md)
- [Cobertura y limitaciones de las pruebas](docs/CI-COVERAGE.md)
- [Fuentes de Telemt y seguridad de las actualizaciones](docs/UPSTREAM.md)
- [Licencia GPL-3.0](LICENSE)

## 💬 Comunidad y comentarios

Sigue las novedades de los proyectos xPROMSx en el [canal de Telegram @promsdev](https://t.me/promsdev). Envía preguntas e ideas mediante los [mensajes al canal](https://t.me/promsdev?direct) y notifica errores en [GitHub Issues](https://github.com/xPROMSx/telegram-web-proxy-manager/issues).

## 💎 VPS PREMIUM MANAGER

Gestiona tu VPS desde un solo menú. VPS PREMIUM MANAGER reúne 3X-UI AUTO NGINX, XRAY AUTO LITE y Telegram Web Proxy Manager.

- Funciones exclusivas de Premium
- Acceso anticipado a las actualizaciones principales
- Comunidad privada y soporte técnico
- Participación en la elección de las próximas funciones

Puedes seguir usando las versiones independientes gratis y sin suscripción.

[**Descubre VPS PREMIUM MANAGER**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/)

<a id="support-development"></a>

## ❤️ Apoyar el desarrollo

Telegram Web Proxy Manager es gratuito y está disponible para todos. Si te ha resultado útil, puedes [apoyar voluntariamente su desarrollo](docs/SUPPORT_ES.md). Las donaciones no afectan al acceso a ninguna función.

<div align="center">

**Tu propio proxy de Telegram. HTTPS seguro. Un sitio de camuflaje completo.**

⭐ Si el proyecto te parece útil, [dale una Star](https://github.com/xPROMSx/telegram-web-proxy-manager) para ayudar a que otros lo descubran.

[Instalación](#-inicio-rápido) · [Versiones](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [Problemas](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

</div>
