<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README.en.md) · [🇪🇬 العربية](README_AR.md) · 🇮🇷 **فارسی** · [🇨🇳 简体中文](README_ZH_CN.md) · [🇪🇸 Español](README_ES.md) · [🇹🇷 Türkçe](README_TR.md)

![Telegram Web Proxy Manager: پروکسی اختصاصی Telegram WEB روی VPS با Telemt و HTTPS و Nginx و SOCKS5 و سایت پوششی](docs/assets/readme/hero-en.webp)

# Telegram Web Proxy Manager — پروکسی اختصاصی Telegram WEB روی VPS با Ubuntu

**TELEMT · NGINX · HTTPS · سایت پوششی · SOCKS5 · به‌روزرسانی امن**

یک VPS، یک دامنهٔ مستقل و لینک آماده برای اتصال در تلگرام.

[![نصب](https://img.shields.io/badge/%D9%86%D8%B5%D8%A8-DC6250?style=for-the-badge)](#-شروع-سریع)
[![به‌روزرسانی](https://img.shields.io/badge/%D8%A8%D9%87%E2%80%8C%D8%B1%D9%88%D8%B2%D8%B1%D8%B3%D8%A7%D9%86%DB%8C-268E9C?style=for-the-badge)](#-بهروزرسانی-و-نگهداری)
[![مستندات](https://img.shields.io/badge/%D9%85%D8%B3%D8%AA%D9%86%D8%AF%D8%A7%D8%AA-384F75?style=for-the-badge)](#-مستندات)

[![بررسی‌ها](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml/badge.svg)](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![انتشار](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[📦 انتشارها](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [⚙️ 3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) · [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite) · [❤️ حمایت](#-حمایت-از-توسعه) · [🐛 گزارش مشکل](https://github.com/xPROMSx/telegram-web-proxy-manager/issues) · [💬 ارتباط](https://t.me/promsdev)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/premium-en-mobile.svg">
    <img src="docs/assets/readme/premium-en.svg" width="900" alt="درباره VPS PREMIUM MANAGER بیشتر بدانید">
  </picture>
</a>

</div>

**Telegram Web Proxy Manager (TWPM)** ابزاری رایگان و متن‌باز برای نصب و نگهداری پروکسی اختصاصی Telegram WEB روی VPS با Ubuntu است. این ابزار [Telemt](https://github.com/telemt/telemt) را نصب می‌کند، از Nginx موجود با مسیریابی دامنه‌ای پشتیبانی‌شده استفاده می‌کند، گواهی معتبر Let's Encrypt را دریافت می‌کند یا دوباره به کار می‌گیرد و یک سایت پوششی کامل و چندصفحه‌ای می‌سازد. پس از نصب موفق، لینک آمادهٔ اتصال در تلگرام را دریافت می‌کنید.

به‌جای پیکربندی دستی Telemt، HTTPS و سایت، پروکسی را از یک منوی ترمینال مدیریت می‌کنید. به‌روزرسانی Telemt همراه با اعتبارسنجی نسخهٔ جدید و امکان بازگشت، اتصال مستقیم به سرورهای تلگرام یا از طریق SOCKS5 اختیاری، بررسی وضعیت و حذف نصب مدیریت‌شده در دسترس هستند.

می‌توانید TWPM را در کنار [**3X-UI AUTO NGINX**](https://github.com/xPROMSx/3x-ui-auto-nginx) یا [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) و یا به‌طور مستقل با پیکربندی دیگری از Nginx که پشتیبانی می‌شود، به کار ببرید. پروژه‌ها می‌توانند یک VPS را به اشتراک بگذارند و سرویس‌ها، تنظیمات و داده‌های خود را مستقل مدیریت کنند.

> [!IMPORTANT]
> **Nginx باید از قبل نصب و با ساختار stream/SNI پشتیبانی‌شده پیکربندی شده باشد.** TWPM برنامه‌های Nginx، 3X-UI یا Xray را نصب نمی‌کند. یک دامنهٔ مستقل و بدون استفاده لازم است.

## ✨ قابلیت‌ها

- **پروکسی Telegram WEB آمادهٔ استفاده.** TWPM برنامهٔ Telemt و HTTPS را پیکربندی می‌کند و پس از نصب لینک اتصال تلگرام را نمایش می‌دهد.
- **سایت پوششی کامل.** سه موضوع اختصاصی، نام‌ها، رنگ‌ها، متن‌ها و تصاویر شخصی‌سازی‌شده، چندین صفحه، ناوبری و طراحی سازگار با موبایل.
- **دامنهٔ اختصاصی و Nginx موجود.** گواهی Let's Encrypt، مسیریابی SNI و اجرای هم‌زمان با سرویس‌های دیگر روی TCP/443.
- **به‌روزرسانی بدون نصب مجدد.** Universal Update نسخه‌های رسمی Telemt و سازگاری آن‌ها را بررسی می‌کند و سازوکار بازگشت برای حفظ داده‌ها، تنظیمات، اطلاعات محرمانه، گواهی‌ها و سایت پیش‌بینی شده است.
- **اتصال مستقیم یا SOCKS5.** مسیر اتصال VPS به سرورهای تلگرام را انتخاب کنید؛ پروکسی واسطه فقط در صورت نیاز استفاده می‌شود.
- **مدیریت ساده.** منوی ترمینال روسی و انگلیسی برای نصب، به‌روزرسانی، بررسی، راه‌اندازی مجدد سرویس‌ها پس از اعتبارسنجی، نمایش لینک و حذف.

<a id="quick-start"></a>

## 🚀 شروع سریع

به یک **VPS با Ubuntu 24.04 یا 26.04**، دسترسی **root**، سرویس فعال Nginx با پیکربندی SNI پشتیبانی‌شده و **دامنه یا زیردامنهٔ مستقل** نیاز دارید. رکورد DNS از نوع A باید به IPv4 عمومی VPS اشاره کند. دسترسی به TCP/80 برای دریافت گواهی HTTPS و TCP/443 برای اتصال به پروکسی ضروری است.

> [!IMPORTANT]
> دامنهٔ پروکسی تلگرام باید **آزاد و بدون استفاده** باشد. از دامنهٔ پنل 3X-UI، REALITY، Vision یا سایر سایت‌های موجود در Nginx استفاده نکنید.

**اگر 3X-UI AUTO NGINX از قبل نصب است**، منوی اصلی آن را باز کنید و گزینهٔ **4 — Telegram Web Proxy Manager** را بزنید. از این بخش می‌توانید TWPM را نصب یا نسخهٔ نصب‌شده را اجرا کنید.

**اگر XRAY AUTO LITE از قبل نصب است**، در نسخهٔ پشتیبانی‌شدهٔ Ubuntu گزینهٔ **3 — Telegram Web Proxy Manager** را از منوی آن انتخاب کنید.

**برای نصب مستقل** روی VPS دارای Nginx پشتیبانی‌شده، با دسترسی root اجرا کنید:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

پس از اجرا **1 — English** یا **2 — Русский** را انتخاب کنید. رابط کاربری فقط به این دو زبان است. سپس منوی اصلی نمایش داده می‌شود (نام گزینه‌ها مطابق رابط انگلیسی آمده است):

- **1 — Install Telegram proxy:** نصب جدید یا بررسی نصب موجود بدون نصب مجدد.
- **2 — Update Telemt:** بررسی و نصب امن نسخهٔ جدید موتور پروکسی.
- **3 — Check status:** بررسی عملکرد بدون تغییر تنظیمات.
- **4 — Check and restart services:** بررسی پیکربندی، راه‌اندازی مجدد Telemt و بارگذاری دوبارهٔ تنظیمات Nginx.
- **5 — Show connection link:** نمایش دوبارهٔ لینک اتصال پروکسی به تلگرام.
- **6 — Uninstall Telegram proxy:** حذف نصب مدیریت‌شده پس از تأیید.
- **0 — Exit:** خروج.

برای اولین نصب، گزینهٔ **1 — Install Telegram proxy** را انتخاب کنید. برنامه به‌ترتیب این موارد را می‌پرسد:

1. **WEB proxy domain (دامنهٔ پروکسی).** دامنه یا زیردامنهٔ مستقل و آزادی را که از قبل آماده کرده‌اید وارد کنید.
2. **Public IPv4 (آدرس IPv4 عمومی).** مدیر تلاش می‌کند IP عمومی VPS را خودکار شناسایی کند. آن را با IPv4 سرور و رکورد DNS A دامنه مقایسه کنید. اگر درست است، فقط **Enter** بزنید. اگر شناسایی ناموفق بود یا IP اشتباه بود، آدرس صحیح را دستی وارد کنید.
3. **Use SOCKS5 upstream? [y/N] (استفاده از SOCKS5؟)** SOCKS5 یک پروکسی واسطهٔ اختیاری است که VPS می‌تواند از طریق آن به سرورهای تلگرام متصل شود. **اگر VPS مستقیماً به تلگرام دسترسی دارد، به SOCKS5 نیازی نیست؛ Enter بزنید یا N را انتخاب کنید.** اگر اتصال مستقیم ممکن نیست، *پیش از نصب* یک پروکسی SOCKS5 فعال آماده کنید؛ سپس **Y** را بزنید و آدرس میزبان و درگاه آن را وارد کنید. **نمی‌دانید SOCKS5 چیست؟ گزینهٔ N را انتخاب کنید.**

پس از نصب، مدیر HTTPS و سایت پوششی را آماده می‌کند و لینک `tg://webproxy?...` را برای افزودن پروکسی به تلگرام نمایش می‌دهد.

برای مدیریت بعدی اجرا کنید:

```bash
telegram-web-proxy-manager
```

> [!CAUTION]
> لینک اتصال تلگرام دارای کلید خصوصی دسترسی به پروکسی شماست؛ آن را منتشر نکنید یا در اختیار دیگران نگذارید.

## 🌐 سایت‌های پوششی و Nginx

![سایت پوششی کامل: سه موضوع اختصاصی، ۱۱ فایل محلی و طراحی سازگار با موبایل](docs/assets/readme/cover-site-en.webp)

**وب‌سایتی کامل به‌جای یک صفحهٔ پیش‌فرض ساده.** در نصب جدید، TWPM به‌طور خودکار یکی از سه طرح اصلی را می‌سازد:

- **Botanical Journal** — مجله‌ای دربارهٔ گیاهان.
- **Night Sky Guide** — راهنمای آسمان شب.
- **Home Kitchen** — سایتی دربارهٔ آشپزی خانگی.

هر طرح **۱۱ فایل محلی** شامل چند صفحه، سبک‌های ظاهری و تصاویر دارد. سایت با موبایل سازگار است، به منابع خارجی نیاز ندارد و ظاهری شخصی‌سازی‌شده دریافت می‌کند. طرح انتخاب‌شده در به‌روزرسانی و نگهداری حفظ می‌شود و سایت‌های نصب‌های قدیمی بدون تغییر باقی می‌مانند.

**سایت و پروکسی از همان Nginx نصب‌شده استفاده می‌کنند.** نیازی به Docker یا وب‌سرور اضافی نیست.

## 🤝 یکپارچگی با 3X-UI AUTO NGINX

**دو پروژهٔ مستقل، یک زیرساخت سازگار.** [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx)، 3X-UI/Xray و پیکربندی مشترک Nginx را نصب و مدیریت می‌کند. **Telegram Web Proxy Manager** پروکسی مستقل Telegram WEB را با استفاده از مسیریابی پشتیبانی‌شدهٔ Nginx و دامنهٔ مخصوص خود اضافه می‌کند.

- **ترتیب پیشنهادی نصب:** ابتدا 3X-UI AUTO NGINX، سپس TWPM. پروژهٔ اول Nginx را نصب می‌کند؛ TWPM آن را نصب نمی‌کند.
- **استفادهٔ مشترک از TCP/443:** مسیریابی SNI به سرویس‌ها اجازه می‌دهد بدون جایگزین‌کردن مسیرهای 3X-UI روی یک VPS اجرا شوند.
- **نگهداری مستقل:** TWPM سرویس Telemt، سایت و گواهی‌های خود را مدیریت می‌کند و مالکیت تنظیمات یا داده‌های 3X-UI را در اختیار نمی‌گیرد.
- **سازگاری با Backup v3:** نسخهٔ فعلی 3X-UI AUTO NGINX پیکربندی‌های استاندارد TWPM را شناسایی می‌کند، اما بکاپ 3X-UI **جای بکاپ مستقل داده‌های Telemt را نمی‌گیرد**.

**سایر پیکربندی‌های Nginx نیز پشتیبانی می‌شوند**، مشروط بر اینکه با ساختارهای شناخته‌شدهٔ stream/SNI در TWPM سازگار باشند؛ از جمله بعضی ساختارها با فایل‌های `include` مستقل. برنامه پیکربندی‌های دلخواه و ناشناخته را بازسازی نمی‌کند و در صورت ناسازگاری یا تداخل، با حفظ ایمنی از نصب خودداری می‌کند. [نیازمندی‌های فنی](docs/OPERATIONS.md#nginx-requirements).

TWPM همچنین از [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) با پیکربندی سازگار Nginx و نسخهٔ پشتیبانی‌شدهٔ Ubuntu پشتیبانی می‌کند.

> [!IMPORTANT]
> TWPM فقط از **Ubuntu 24.04 و 26.04** پشتیبانی می‌کند. پشتیبانی از Debian در 3X-UI AUTO NGINX به معنی پشتیبانی Telegram Web Proxy Manager از Debian نیست.

## 🔄 به‌روزرسانی و نگهداری

![به‌روزرسانی Telemt: بررسی نسخه‌های رسمی و امکان بازگشت به نسخهٔ قبلی](docs/assets/readme/telemt-updates-en.webp)

در نصب اولیه، مدیر نسخهٔ تأییدشده‌ای از Telemt را راه‌اندازی می‌کند. **Universal Update** به‌طور مستقل جدیدترین نسخهٔ رسمی پایدار و سازگار را پیدا کرده و پیش از جایگزینی بررسی می‌کند. در صورت شکست به‌روزرسانی، امکان بازگشت به نسخهٔ سالم قبلی با حفظ وضعیت فراهم است.

به‌روزرسانی **خود TWPM** و **Telemt** دو عملیات جداگانه‌اند. نگهداری معمول سایت را از نو نمی‌سازد، اطلاعات محرمانه را بازنشانی نمی‌کند و بدون موافقت، نصب‌های قدیمی را به ساختار جدید منتقل نمی‌کند.

از منو می‌توانید وضعیت نصب را بررسی کنید و در صورت نیاز پس از اعتبارسنجی پیکربندی، سرویس‌ها را دوباره راه‌اندازی کنید. این قابلیت پیکربندی‌های ناشناخته یا تغییر‌یافته را به‌طور خودکار بازسازی نمی‌کند. حذف فقط شامل مواردی است که مالکیت آن‌ها به مدیر تعلق دارد؛ حذف گواهی‌ها نیازمند تأیید جداگانه است.

## ⚙️ پیش‌نیازها و آزمون‌ها

- **سیستم‌عامل:** Ubuntu 24.04 / 26.04، معماری x86_64 یا ARM64، دسترسی root و systemd.
- **شبکه:** دامنه یا زیردامنهٔ مستقل، رکورد DNS A صحیح و دسترسی به درگاه‌های TCP لازم.
- **Nginx:** پیکربندی موجود و پشتیبانی‌شدهٔ stream/SNI. مدیر Nginx، 3X-UI یا Xray را نصب نمی‌کند و سیاست عمومی فایروال سیستم را مدیریت نمی‌کند؛ Telemt سازوکارهای conntrack و فایروال مخصوص خود را دارد.
- **Telemt:** توسط TWPM نصب می‌شود. نسخهٔ پایهٔ تأییدشده برای نصب جدید **3.5.16** است و Universal Update جداگانه عمل می‌کند.

پروژه روی نسخه‌های پشتیبانی‌شدهٔ Ubuntu آزمون‌های خودکار و یکپارچه‌سازی، از جمله آزمایش‌های واقعی Nginx و Telemt، دارد. پیکربندی‌های غیرمعمول Nginx به بررسی سازگاری جداگانه نیاز دارند. [پوشش و محدودیت آزمون‌ها](docs/CI-COVERAGE.md).

موفقیت بررسی HTTPS یا WEB فقط سناریوی آزموده‌شده را تأیید می‌کند و مقاومت در برابر مسدودسازی یا بازرسی عمیق بسته‌ها (DPI) را تضمین نمی‌کند.

## 📖 مستندات

- [بهره‌برداری، سازگاری Nginx و بازیابی](docs/OPERATIONS.md)
- [پوشش آزمون‌ها و محدودیت‌ها](docs/CI-COVERAGE.md)
- [منابع Telemt و امنیت به‌روزرسانی](docs/UPSTREAM.md)
- [مجوز GPL-3.0](LICENSE)

## 💬 ارتباط و بازخورد

اخبار پروژه‌های xPROMSx را در [کانال تلگرام @promsdev](https://t.me/promsdev) دنبال کنید. سؤال‌ها و پیشنهادها را از طریق [پیام به کانال](https://t.me/promsdev?direct) بفرستید و مشکلات را در [GitHub Issues](https://github.com/xPROMSx/telegram-web-proxy-manager/issues) ثبت کنید.

## 💎 VPS PREMIUM MANAGER

با VPS PREMIUM MANAGER می‌توانید 3X-UI AUTO NGINX، XRAY AUTO LITE و Telegram Web Proxy Manager را از یک منو مدیریت کنید.

- امکانات اختصاصی Premium
- دسترسی زودهنگام به به‌روزرسانی‌های بزرگ
- انجمن خصوصی و پشتیبانی فنی
- مشارکت در انتخاب قابلیت‌های بعدی

نسخه‌های مستقل همچنان رایگان و بدون اشتراک در دسترس هستند.

[**درباره VPS PREMIUM MANAGER بیشتر بدانید**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/)

<a id="support-development"></a>

## ❤️ حمایت از توسعه

Telegram Web Proxy Manager رایگان و برای استفادهٔ همه آزاد است. اگر این پروژه برایتان مفید بوده، می‌توانید [داوطلبانه از توسعهٔ آن حمایت کنید](docs/SUPPORT_FA.md). کمک مالی هیچ تأثیری بر دسترسی به قابلیت‌ها ندارد.

<div align="center">

**پروکسی اختصاصی تلگرام. HTTPS امن. سایت پوششی کامل.**

⭐ اگر پروژه مفید بود، با [دادن Star](https://github.com/xPROMSx/telegram-web-proxy-manager) کمک کنید دیگران آن را پیدا کنند.

[نصب](#-شروع-سریع) · [انتشارها](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [مشکلات](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

</div>
