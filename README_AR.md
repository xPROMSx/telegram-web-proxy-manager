<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README.en.md) · 🇪🇬 **العربية** · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · [🇪🇸 Español](README_ES.md) · [🇹🇷 Türkçe](README_TR.md)

![Telegram Web Proxy Manager: بروكسي Telegram WEB على VPS باستخدام Telemt وHTTPS وNginx وSOCKS5 وموقع تمويه](docs/assets/readme/hero-en.webp)

# Telegram Web Proxy Manager — بروكسي Telegram WEB خاص بك على خادم Ubuntu VPS

**TELEMT · NGINX · HTTPS · موقع تمويه · SOCKS5 · تحديثات آمنة**

خادم VPS واحد، ونطاق مستقل، ورابط جاهز للاتصال عبر Telegram.

[![تثبيت](https://img.shields.io/badge/%D8%AA%D8%AB%D8%A8%D9%8A%D8%AA-DC6250?style=for-the-badge)](#-البدء-السريع)
[![تحديث](https://img.shields.io/badge/%D8%AA%D8%AD%D8%AF%D9%8A%D8%AB-268E9C?style=for-the-badge)](#-التحديثات-والصيانة)
[![الوثائق](https://img.shields.io/badge/%D8%A7%D9%84%D9%88%D8%AB%D8%A7%D8%A6%D9%82-384F75?style=for-the-badge)](#-الوثائق)

[![الفحوصات](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml/badge.svg)](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![الإصدار](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[📦 الإصدارات](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [⚙️ 3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) · [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite) · [❤️ دعم المشروع](#-دعم-التطوير) · [🐛 الإبلاغ عن مشكلة](https://github.com/xPROMSx/telegram-web-proxy-manager/issues) · [💬 التواصل](https://t.me/promsdev)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/premium-en-mobile.svg">
    <img src="docs/assets/readme/premium-en.svg" width="900" alt="تعرّف على VPS PREMIUM MANAGER">
  </picture>
</a>

</div>

**Telegram Web Proxy Manager (TWPM)** أداة مجانية ومفتوحة المصدر لتثبيت بروكسي Telegram WEB خاص بك على خادم VPS يعمل بنظام Ubuntu وصيانته. تثبّت الأداة [Telemt](https://github.com/telemt/telemt)، وتتكامل مع Nginx الموجود بالفعل بإعداد توجيه مدعوم حسب النطاق، وتحصل على شهادة Let's Encrypt أو تعيد استخدام شهادة تم التحقق منها، وتنشئ موقع تمويه متكاملًا متعدد الصفحات. بعد نجاح التثبيت تحصل على رابط جاهز لإضافة البروكسي إلى Telegram.

بدلًا من إعداد Telemt وHTTPS والموقع يدويًا، يمكنك إدارة البروكسي من قائمة واحدة في الطرفية. تتوفر تحديثات Telemt مع التحقق من الإصدار الجديد وإمكانية الرجوع إلى الإصدار السابق، والاتصال بخوادم Telegram مباشرة أو عبر SOCKS5 اختياري، وفحص الحالة وإزالة التثبيت المُدار.

يمكن استخدام TWPM مع [**3X-UI AUTO NGINX**](https://github.com/xPROMSx/3x-ui-auto-nginx) أو [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite)، أو بشكل مستقل مع إعداد Nginx آخر مدعوم. يمكن للمشاريع مشاركة خادم VPS واحد مع الاحتفاظ بإدارة مستقلة لخدماتها وإعداداتها وبياناتها.

> [!IMPORTANT]
> **يجب أن يكون Nginx مثبتًا مسبقًا ومُعدًّا وفق تكوين stream/SNI مدعوم.** لا يثبّت TWPM برامج Nginx أو 3X-UI أو Xray. يلزم نطاق مستقل غير مستخدم.

## ✨ المزايا

- **بروكسي Telegram WEB جاهز للاستخدام.** تضبط الأداة Telemt وHTTPS، وتعرض رابط الاتصال في Telegram بعد التثبيت.
- **موقع تمويه متكامل.** ثلاثة مواضيع أصلية، وأسماء وألوان ونصوص ورسوم مخصّصة، وصفحات متعددة وتنقّل وتصميم مناسب للهواتف.
- **نطاقك الخاص وNginx الموجود.** شهادة Let's Encrypt، وتوجيه SNI، والعمل إلى جانب خدمات أخرى على TCP/443.
- **تحديثات دون إعادة التثبيت.** تتحقق Universal Update من الإصدار الرسمي لـ Telemt وتوافقه، مع آلية للرجوع إلى الإصدار السابق والحفاظ على البيانات والإعدادات والمفاتيح السرية والشهادات والموقع.
- **اتصال مباشر أو SOCKS5.** يمكنك اختيار مسار اتصال VPS بخوادم Telegram؛ استخدام بروكسي وسيط اختياري حسب الحاجة.
- **إدارة بسيطة.** قائمة طرفية بالروسية والإنجليزية للتثبيت والتحديث والفحص وإعادة تشغيل الخدمات بعد التحقق منها وعرض الرابط والإزالة.

<a id="quick-start"></a>

## 🚀 البدء السريع

تحتاج إلى **VPS يعمل بنظام Ubuntu 24.04 أو 26.04**، وصلاحيات **root**، وخادم Nginx يعمل بإعداد SNI مدعوم، و**نطاق أو نطاق فرعي مستقل**. يجب أن يشير سجل DNS من النوع A إلى عنوان IPv4 العام لخادم VPS. ويلزم إتاحة TCP/80 لإصدار شهادة HTTPS وTCP/443 لاتصالات البروكسي.

> [!IMPORTANT]
> يجب أن يكون نطاق بروكسي Telegram **غير مستخدم**. لا تستخدم نطاق لوحة 3X-UI أو REALITY أو Vision أو موقع آخر موجود على Nginx.

**إذا كان 3X-UI AUTO NGINX مثبتًا بالفعل**، فافتح قائمته الرئيسية واختر **4 — Telegram Web Proxy Manager**. يمكنك تثبيت TWPM أو تشغيل النسخة المثبتة من هناك.

**إذا كان XRAY AUTO LITE مثبتًا بالفعل**، اختر **3 — Telegram Web Proxy Manager** من قائمته على إصدار Ubuntu مدعوم.

**للتثبيت المستقل** على VPS يحتوي على Nginx مدعوم، نفّذ بصلاحيات root:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

عند التشغيل اختر **1 — English** أو **2 — Русский**. واجهة المدير متاحة بهاتين اللغتين، ثم تظهر القائمة الرئيسية التالية (الأسماء أدناه كما تظهر في الواجهة الإنجليزية):

- **1 — Install Telegram proxy:** تثبيت جديد أو فحص تثبيت قائم دون إعادة تثبيته.
- **2 — Update Telemt:** البحث عن تحديث لمحرك البروكسي وتثبيته بأمان.
- **3 — Check status:** فحص حالة التشغيل دون تغيير الإعدادات.
- **4 — Check and restart services:** التحقق من الإعدادات وإعادة تشغيل Telemt وإعادة تحميل إعداد Nginx.
- **5 — Show connection link:** عرض رابط إضافة البروكسي إلى Telegram مرة أخرى.
- **6 — Uninstall Telegram proxy:** إزالة التثبيت الذي يديره البرنامج بعد التأكيد.
- **0 — Exit:** الخروج.

للتثبيت لأول مرة، اختر **1 — Install Telegram proxy**. سيطلب المدير بالتتابع:

1. **WEB proxy domain (نطاق البروكسي).** أدخل نطاقًا أو نطاقًا فرعيًا مستقلًا أعددته مسبقًا ولم يُستخدم بعد.
2. **Public IPv4 (عنوان IPv4 العام).** سيحاول المدير اكتشاف عنوان IP لخادم VPS تلقائيًا. قارنه بعنوان IPv4 الصحيح للخادم وسجل DNS A للنطاق. إذا كان صحيحًا، اضغط **Enter** فقط. وإذا فشل الاكتشاف أو ظهر عنوان خاطئ، فأدخل العنوان الصحيح يدويًا.
3. **Use SOCKS5 upstream? [y/N] (استخدام SOCKS5؟)** SOCKS5 بروكسي وسيط اختياري يتيح لخادم VPS الوصول إلى خوادم Telegram. **إذا كان خادمك يصل إلى Telegram مباشرة، فلا تحتاج إلى SOCKS5: اضغط Enter أو اختر N.** إذا تعذّر الاتصال المباشر، فأعدّ بروكسي SOCKS5 صالحًا للعمل *قبل التثبيت*، ثم اختر **Y** وأدخل عنوانه والمنفذ. **لا تعرف ما هو SOCKS5؟ اختر N.**

بعد التثبيت، يجهّز المدير HTTPS وموقع التمويه ويعرض رابط `tg://webproxy?...` جاهزًا لإضافة البروكسي إلى Telegram.

للإدارة لاحقًا، شغّل:

```bash
telegram-web-proxy-manager
```

> [!CAUTION]
> يحتوي رابط الاتصال بـ Telegram على مفتاح وصول خاص إلى البروكسي. لا تنشره أو تشاركه مع أشخاص آخرين.

## 🌐 مواقع التمويه وNginx

![موقع تمويه متكامل: ثلاثة مواضيع أصلية و11 ملفًا محليًا وتصميم مناسب للهواتف](docs/assets/readme/cover-site-en.webp)

**موقع متكامل بدلًا من صفحة افتراضية بسيطة.** ينشئ TWPM تلقائيًا أحد التصاميم الأصلية الثلاثة عند التثبيت الجديد:

- **Botanical Journal** — مجلة عن النباتات.
- **Night Sky Guide** — دليل للسماء الليلية.
- **Home Kitchen** — موقع عن الطبخ المنزلي.

يحتوي كل تصميم على **11 ملفًا محليًا** تشمل عدة صفحات وتنسيقات ورسومات. يتوافق الموقع مع الهواتف، ولا يحتاج إلى موارد خارجية، ويحصل على مظهر مخصّص لكل تثبيت. يبقى التصميم كما هو أثناء التحديثات والصيانة؛ ولا تُستبدل مواقع التثبيتات القديمة.

**يعمل الموقع والبروكسي عبر Nginx المثبت مسبقًا.** لا حاجة إلى Docker أو خادم ويب إضافي.

## 🤝 التكامل مع 3X-UI AUTO NGINX

**مشروعان مستقلان وبنية متوافقة.** يتولى [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) تثبيت 3X-UI/Xray وإدارتهما وإعداد Nginx المشترك. ويضيف **Telegram Web Proxy Manager** بروكسي Telegram WEB مستقلًا باستخدام توجيه Nginx المدعوم ونطاق خاص به.

- **ترتيب التثبيت الموصى به:** ثبّت 3X-UI AUTO NGINX أولًا، ثم TWPM. المشروع الأول يثبّت Nginx، أما TWPM فلا يثبّته.
- **مشاركة TCP/443:** يتيح توجيه SNI تشغيل الخدمات على VPS واحد دون استبدال مسارات 3X-UI الموجودة.
- **صيانة مستقلة:** يدير TWPM خدمة Telemt والموقع والشهادات الخاصة به، دون الاستحواذ على إعدادات 3X-UI أو بياناته.
- **التوافق مع Backup v3:** يتعرف الإصدار الحالي من 3X-UI AUTO NGINX على إعدادات TWPM القياسية. لكن نسخة 3X-UI الاحتياطية **لا تغني عن نسخ بيانات Telemt نفسها احتياطيًا**.

**تُدعم إعدادات Nginx الأخرى** إذا كانت مطابقة لأنماط stream/SNI المعروفة لدى TWPM، بما فيها بعض الإعدادات ذات ملفات `include` المنفصلة. لا يعيد المدير تهيئة إعدادات Nginx التعسفية؛ بل يرفض بأمان الإعدادات غير المدعومة أو المتعارضة. [المتطلبات التقنية](docs/OPERATIONS.md#nginx-requirements).

يدعم TWPM أيضًا [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) عند استخدام إعداد Nginx متوافق وعلى نظام Ubuntu مدعوم.

> [!IMPORTANT]
> يدعم TWPM نظامي **Ubuntu 24.04 و26.04**. دعم Debian في 3X-UI AUTO NGINX لا يعني أن Telegram Web Proxy Manager يدعم Debian.

## 🔄 التحديثات والصيانة

![تحديثات Telemt: التحقق من الإصدارات الرسمية وإمكانية الرجوع إلى الإصدار السابق](docs/assets/readme/telemt-updates-en.webp)

عند التثبيت لأول مرة، يثبّت المدير إصدارًا موثوقًا منه من Telemt. تبحث **Universal Update** بصورة مستقلة عن أحدث إصدار رسمي مستقر ومتوافق وتتحقق منه قبل تفعيله. وعند فشل التحديث، تتوفر آلية للعودة إلى الإصدار السابق العامل مع الحفاظ على الحالة والبيانات.

تحديث **TWPM نفسه** وتحديث **Telemt** عمليتان منفصلتان. لا تعيد الصيانة المعتادة إنشاء الموقع أو ضبط المفاتيح السرية أو نقل التثبيتات القديمة إلى إعداد جديد دون موافقة.

يمكنك فحص حالة التثبيت من القائمة أو إعادة تشغيل الخدمات عند الحاجة بعد التحقق من إعداداتها. لا تعيد هذه الوظيفة إنشاء الإعدادات غير المعروفة أو المعدّلة تلقائيًا. لا تؤثر الإزالة إلا على العناصر التي ثبت أنها تابعة للمدير، ويتطلب حذف الشهادات تأكيدًا منفصلًا.

## ⚙️ المتطلبات والاختبارات

- **النظام:** Ubuntu 24.04 / 26.04، ومعمارية x86_64 أو ARM64، وصلاحيات root وخدمة systemd.
- **الشبكة:** نطاق أو نطاق فرعي مستقل، وسجل DNS A صحيح، وإتاحة منافذ TCP المطلوبة.
- **Nginx:** إعداد stream/SNI مدعوم وموجود مسبقًا. لا يثبّت المدير Nginx أو 3X-UI أو Xray ولا يدير سياسة جدار الحماية العامة للنظام؛ يستخدم Telemt آلياته الخاصة بـ conntrack وجدار الحماية.
- **Telemt:** يثبّته TWPM؛ ويستخدم التثبيت الجديد الإصدار الأساسي الموثوق **3.5.16**، بينما تعمل Universal Update بصورة مستقلة.

يخضع المشروع لاختبارات تلقائية وتكاملية على إصدارات Ubuntu المدعومة، بما فيها اختبارات فعلية لـ Nginx وTelemt. تتطلب إعدادات Nginx غير القياسية فحص توافق مستقلًا. [نطاق الاختبارات وحدودها](docs/CI-COVERAGE.md).

نجاح فحص HTTPS أو WEB يؤكد السيناريو الذي تم اختباره فقط، ولا يضمن مقاومة الحجب أو الفحص العميق للحزم (DPI).

## 📖 الوثائق

- [التشغيل والتوافق مع Nginx والاستعادة](docs/OPERATIONS.md)
- [نطاق الاختبارات وحدودها](docs/CI-COVERAGE.md)
- [مصادر Telemt وأمان التحديثات](docs/UPSTREAM.md)
- [رخصة GPL-3.0](LICENSE)

## 💬 المجتمع والتواصل

تابع أخبار مشاريع xPROMSx عبر [قناة Telegram ‏@promsdev](https://t.me/promsdev). أرسل الأسئلة والاقتراحات عبر [رسائل القناة](https://t.me/promsdev?direct)، وبلّغ عن الأخطاء عبر [GitHub Issues](https://github.com/xPROMSx/telegram-web-proxy-manager/issues).

## 💎 VPS PREMIUM MANAGER

أدر خادم VPS من قائمة واحدة تجمع بين 3X-UI AUTO NGINX وXRAY AUTO LITE وTelegram Web Proxy Manager.

- ميزات حصرية لمشتركي Premium
- وصول مبكر إلى التحديثات الرئيسية
- مجتمع خاص ودعم فني
- المشاركة في اختيار الميزات القادمة

تظل الإصدارات المستقلة متاحة مجانًا دون اشتراك.

[**تعرّف على VPS PREMIUM MANAGER**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/)

<a id="support-development"></a>

## ❤️ دعم التطوير

Telegram Web Proxy Manager مجاني ومتاح للجميع. إذا كان المشروع مفيدًا لك، يمكنك [دعم تطويره طوعًا](docs/SUPPORT_AR.md). التبرعات لا تؤثر على إمكانية استخدام أي ميزة.

<div align="center">

**بروكسي Telegram خاص بك. HTTPS آمن. موقع تمويه متكامل.**

⭐ إذا وجدت المشروع مفيدًا، [أضف Star](https://github.com/xPROMSx/telegram-web-proxy-manager) لمساعدة الآخرين على اكتشافه.

[التثبيت](#-البدء-السريع) · [الإصدارات](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [المشكلات](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

</div>
