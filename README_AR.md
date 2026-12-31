<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README.en.md) · 🇪🇬 **العربية** · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · [🇪🇸 Español](README_ES.md) · [🇹🇷 Türkçe](README_TR.md)

# Telegram Web Proxy Manager — بروكسي تيليجرام خاص بك على خادم VPS

**للبدء، تحتاج إلى خادم VPS يعمل بنظام Ubuntu واسم نطاق أو نطاق فرعي غير مستخدم.**<br>
يتولى TWPM إعداد HTTPS وإنشاء موقع تمويه، ثم يمنحك رابطًا جاهزًا للاتصال عبر تيليجرام.

[![تثبيت](https://img.shields.io/badge/%D8%AA%D8%AB%D8%A8%D9%8A%D8%AA-DC6250?style=for-the-badge)](#-البدء-السريع)
[![تحديث](https://img.shields.io/badge/%D8%AA%D8%AD%D8%AF%D9%8A%D8%AB-268E9C?style=for-the-badge)](#-التحديثات-والصيانة)
[![الوثائق](https://img.shields.io/badge/%D8%A7%D9%84%D9%88%D8%AB%D8%A7%D8%A6%D9%82-384F75?style=for-the-badge)](#-الوثائق)

![بروكسي تيليجرام على خادم Ubuntu مع موقع تمويه يظهر عند فتح النطاق في المتصفح](docs/assets/readme/hero-en.webp)

[![Downloads](https://img.shields.io/github/downloads/xPROMSx/telegram-web-proxy-manager/total?label=Downloads)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases)
[![الإصدار](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[المزايا](#-مزايا-twpm-20) · [التثبيت](#-البدء-السريع) · [أمثلة المواقع](#-أمثلة-على-مواقع-التمويه) · [التحديثات](#-التحديثات-والصيانة) · [الأسئلة الشائعة](#-الأسئلة-الشائعة) · [تيليجرام](https://t.me/promsdev)

</div>

<div dir="rtl">

يتيح لك **TWPM** تثبيت بروكسي Telegram WEB على خادمك باستخدام [Telemt](https://github.com/telemt/telemt). تتوفر القائمة بالإنجليزية والروسية. جميع المزايا مجانية والمشروع [مفتوح المصدر](LICENSE).

في تيليجرام، تتصل بالبروكسي عبر رابطك الخاص. أما من يفتح النطاق في متصفح الويب فيرى [موقعًا متعدد الصفحات](#-أمثلة-على-مواقع-التمويه) يضم نصوصًا ورسومًا توضيحية.

<div align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/vpm-en-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/vpm-en-light.png" />
    <img src="docs/assets/readme/vpm-en-dark.png" width="900" alt="افتح العرض التفاعلي لـ VPS PREMIUM MANAGER في المتصفح">
  </picture>
</a>
</div>

## ✨ مزايا TWPM 2.0

**يمكنك الآن تثبيت بروكسي تيليجرام على خادم VPS جديد لا يعمل عليه سوى Ubuntu.** يختار TWPM تلقائيًا طريقة إعداد Nginx المناسبة لخادمك. لا تحتاج إلى تثبيت 3X-UI أو Xray أو Docker.

| الميزة | ما الذي تحصل عليه؟ |
|---|---|
| 🚀 تثبيت مستقل | إذا لم يكن Nginx مثبتًا، يعرض عليك TWPM تثبيته من مستودعات Ubuntu. |
| 🌐 موقع تمويه | واحد من [ثلاثة تصاميم](#-أمثلة-على-مواقع-التمويه) بمظهر خاص يتكيف مع شاشة الهاتف. |
| 🔒 HTTPS | شهادة من Let's Encrypt تتجدد تلقائيًا، مع دعم الاتصالات الواردة عبر IPv4 وIPv6. |
| 📱 الاتصال | رابط واحد لإضافة البروكسي إلى تيليجرام على الهاتف والحاسوب. |
| 🔄 تحديث Telemt | التحقق من التوافق وإمكانية الرجوع إلى الإصدار السابق عند فشل التحديث، مع الحفاظ على الموقع والإعدادات ورابط الاتصال. |
| 🧩 التوافق | يمكن للبروكسي مشاركة المنفذ 443 مع مواقع أخرى على Nginx أو مع [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) أو [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite). |

<a id="quick-start"></a>

## 🚀 البدء السريع

### 1. إعداد الخادم والنطاق الفرعي

استخدم **Ubuntu 24.04 LTS** أو **Ubuntu 26.04 LTS** مع systemd على معمارية `x86_64` أو `ARM64`. تحتاج إلى عنوان IPv4 عام وإمكانية الدخول إلى الخادم عبر SSH بصلاحيات root.

يدعم الإصدار المرشح TWPM 2.1.0 أيضًا **Debian 13 amd64** مع systemd ويثبّت **Telemt 3.5.18** عند التثبيت لأول مرة. استخدم الأمر نفسه على Debian بعد نشر الإصدار 2.1.0.

لنفترض أن موقعك يعمل على `example.com`. يمكنك تخصيص نطاق فرعي غير مستخدم مثل `tg.example.com` للبروكسي من دون شراء نطاق آخر.

1. في إعدادات DNS لنطاقك، أنشئ سجلًا واحدًا من النوع **A**. في مثالنا، اكتب `tg` في خانة الاسم وأدخل عنوان IPv4 العام لخادمك في خانة القيمة.
2. اسمح باتصالات TCP الواردة على المنفذ **80** لإصدار الشهادة وتجديدها، وعلى المنفذ **443** لاتصالات HTTPS والبروكسي.
3. انتظر حتى يشير النطاق الفرعي إلى خادمك. عند التثبيت، أدخل اسم نطاقك الفرعي الفعلي بدلًا من `tg.example.com`.

<details>
<summary><strong>لدي سجل AAAA. ما الذي يجب التحقق منه؟</strong></summary>

دعم IPv6 اختياري. إذا كان لديك سجل AAAA واحد أو أكثر، فيجب أن يشير كل سجل إلى عنوان IPv6 مُعيّن لهذا الخادم. اسمح باتصالات IPv6 الواردة على منفذي TCP رقم 80 و443 أيضًا. يتحقق TWPM من العناوين أثناء التثبيت. يظل عنوان IPv4 العام وسجل A مطلوبين في جميع الحالات.

</details>

إذا كنت تنوي استخدام [AUTO أو LITE](#-الأسئلة-الشائعة)، فثبّت المشروع الذي اخترته أولًا. لا تزال قوائم هذين المشروعين تشغّل TWPM 1.3.6. لتثبيت TWPM 2.0 استخدم الأمر أدناه.

> [!IMPORTANT]
> **هل تستخدم TWPM 1.x بالفعل؟** يتطلب الانتقال إلى الإصدار 2.0 تثبيتًا جديدًا. قبل إزالة البروكسي، أنشئ نسخة احتياطية واقرأ [دليل الانتقال من الإصدار 1.x](docs/OPERATIONS.md#switching-from-1x-to-20). لن تنتقل بيانات Telemt ولا مفتاح الوصول السري ولا رابط الاتصال. أضف البروكسي إلى تيليجرام من جديد بعد التثبيت.

### 2. تثبيت بروكسي تيليجرام على Ubuntu

اتصل بالخادم عبر SSH ونفّذ الأمر التالي في Bash بصلاحيات root. سيُنزّل برنامج التثبيت [أحدث إصدار مستقر من TWPM](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest) ويتحقق من الملفات ثم يفتح القائمة.

<div dir="ltr">

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

</div>

اختر <span dir="ltr">**1. English**</span> ثم <span dir="ltr">**1. Install Telegram proxy**</span>.

1. **الحزم.** إذا اقترح TWPM تثبيت حزم Ubuntu الناقصة، فراجع القائمة ثم أكّد التثبيت.
2. **النطاق.** أدخل اسم النطاق الفرعي من دون `https://` أو مسار. في مثالنا نكتب `tg.example.com`.
3. **عنوان IPv4.** قارن العنوان المقترح بالعنوان في سجل A. إذا تطابقا فاضغط **Enter**. يمكنك إدخال عنوان الخادم يدويًا عند الحاجة.
4. **خيار SOCKS5.** اضغط **Enter** ليتصل الخادم بتيليجرام مباشرة. إذا كنت تحتاج إلى بروكسي وسيط، فاختر **Y** وأدخل عنوان بروكسي SOCKS5 الذي أعددته مسبقًا ورقم منفذه.
5. **الشهادة.** عند التسجيل لأول مرة في Let's Encrypt، أدخل بريدك الإلكتروني وأكّد موافقتك على شروط الخدمة.

### 3. الاتصال بالبروكسي في تيليجرام

بعد نجاح التثبيت، يظهر في الطرفية رابط بالصيغة <span dir="ltr">`tg://webproxy?...`</span>. افتحه في تيليجرام وأكّد الاتصال. تحقّق من أن حالة البروكسي تشير إلى نجاح الاتصال، ثم أرسل رسالة تجريبية إلى «الرسائل المحفوظة».

> [!CAUTION]
> **كل من يملك الرابط يستطيع استخدام البروكسي الخاص بك.** حافظ على سرية الرابط وأخفِه في لقطات الشاشة وتقارير الأخطاء.

## 🌐 أمثلة على مواقع التمويه

يختار TWPM عند التثبيت تصميمًا من بين ثلاثة تصاميم، ويحدد اسم الموقع وألوانه. تعرض الصور التالية مواقع أنشأها الإصدار 2.0.0. اضغط على أي صورة لعرضها بالحجم الكامل.

<p align="center">
  <a href="docs/assets/readme/site-botanical.png"><img src="docs/assets/readme/site-botanical.png" width="248" alt="Fern &amp; Window، مجلة عن العناية بالنباتات"></a>
  <a href="docs/assets/readme/site-night-sky.png"><img src="docs/assets/readme/site-night-sky.png" width="248" alt="Night Atlas، دليل لمراقبة السماء ليلًا"></a>
  <a href="docs/assets/readme/site-kitchen.png"><img src="docs/assets/readme/site-kitchen.png" width="248" alt="Salt &amp; Season، موقع للطبخ المنزلي"></a>
</p>

<div align="center">

[مجلة النباتات](docs/assets/readme/site-botanical.png) · [السماء ليلًا](docs/assets/readme/site-night-sky.png) · [الطبخ المنزلي](docs/assets/readme/site-kitchen.png)

</div>

<details>
<summary><strong>ماذا يتضمن الموقع وأين تُحفظ ملفاته؟</strong></summary>

![موقع تمويه من TWPM بثلاثة تصاميم ورسوم محلية وتنسيق مناسب لشاشات الهواتف](docs/assets/readme/cover-site-en.webp)

يضم الموقع صفحة رئيسية وأربع صفحات متخصصة وقائمة للتنقل بينها. تُحفظ الملفات الأحد عشر كلها على خادمك، بما فيها ملفات التنسيق والرسوم التوضيحية. لا يحتاج الموقع إلى موارد خارجية، ويحتفظ بتصميمه عند تحديث Telemt.

</details>

## 🔄 التحديثات والصيانة

لفتح القائمة مرة أخرى، نفّذ هذا الأمر على الخادم بصلاحيات root.

<div dir="ltr">

```bash
telegram-web-proxy-manager
```

</div>

| خيار القائمة | ما الذي يفعله TWPM؟ |
|---|---|
| <span dir="ltr">**1. Install Telegram proxy**</span> | يثبّت البروكسي أو يتحقق من التثبيت الحالي. |
| <span dir="ltr">**2. Update Telemt**</span> | يتحقق من الإصدار الجديد ويحدّث محرك البروكسي من دون إعادة التثبيت. |
| <span dir="ltr">**3. Check status**</span> | يفحص عمل البروكسي من دون تغيير الإعدادات. |
| <span dir="ltr">**4. Check and restart services**</span> | يتحقق من الإعدادات ويعيد تشغيل Telemt ويطبّق إعدادات Nginx. |
| <span dir="ltr">**5. Show connection link**</span> | يعرض رابط الاتصال الحالي لإضافة البروكسي إلى جهاز آخر. |
| <span dir="ltr">**6. Uninstall Telegram proxy**</span> | يزيل البروكسي وبياناته بعد تأكيدك. يبقى Nginx وTWPM على الخادم. |

![تحديث Telemt من الإصدارات الرسمية مع فحص التوافق وإمكانية الرجوع إلى الإصدار السابق](docs/assets/readme/telemt-updates-en.webp)

**تحديث البروكسي.** يثبّت TWPM 2.0.0 الإصدار **Telemt 3.5.16**. عند اختيار البند **2**، يتحقق TWPM من توافق أحدث إصدار رسمي مستقر من Telemt مع إعداداتك. يحافظ التحديث على الموقع والشهادة ورابط الاتصال. إذا فشل التحديث، يمكن الرجوع إلى آخر إصدار كان يعمل مع الاحتفاظ بالبيانات.

**تحديث المدير.** لتحديث TWPM نفسه ضمن سلسلة الإصدارات 2.x، أعد تنفيذ [أمر التثبيت](#2-تثبيت-بروكسي-تيليجرام-على-ubuntu). لن يتغير إصدار Telemt.

## ❓ الأسئلة الشائعة

<details>
<summary><strong>هل يمكن تثبيت بروكسي تيليجرام على خادم يعمل عليه Nginx بالفعل؟</strong></summary>

نعم، إذا كانت الإعدادات متوافقة. خصص للبروكسي نطاقًا فرعيًا غير مستخدم. لا تستخدم اسم نطاق موقع قائم أو لوحة 3X-UI أو نطاقًا مخصصًا لـ REALITY أو Vision.

لا يحتاج HTTPS المباشر إلى وحدة Stream أو المنفذ 7444. إذا كانت خدمة أخرى تشغل المنفذ المطلوب، أو إذا كان من الممكن أن يحل البروكسي محل الموقع الافتراضي، فسيوقف TWPM التثبيت ويوضح السبب.

في Nginx 1.24، يؤدي استخدام HTTPS المباشر إلى تفعيل HTTP/2 أيضًا للمواقع الأخرى التي تشترك في عنوان IP نفسه والمنفذ 443. [المزيد عن التوافق مع Nginx](docs/OPERATIONS.md#direct-https).

</details>

<details>
<summary><strong>كيف أستخدم TWPM مع 3X-UI AUTO NGINX أو XRAY AUTO LITE؟</strong></summary>

ثبّت AUTO أو LITE أولًا، ثم [شغّل TWPM مباشرة](#2-تثبيت-بروكسي-تيليجرام-على-ubuntu). خصص للبروكسي نطاقًا فرعيًا مستقلًا.

يستخدم TWPM آلية التوجيه الحالية حسب اسم النطاق (SNI). عند وجود سجل AAAA، يجب أن تقبل هذه الآلية الاتصالات عبر IPv6 أيضًا. يدير كل مشروع خدماته وبياناته بشكل مستقل. لا تغني النسخة الاحتياطية من 3X-UI عن نسخ بيانات Telemt احتياطيًا.

</details>

<details>
<summary><strong>كيف أضيف البروكسي إلى هاتف أو حاسوب آخر؟</strong></summary>

من [قائمة TWPM](#-التحديثات-والصيانة) اختر <span dir="ltr">**5. Show connection link**</span>. افتح الرابط في تيليجرام على الجهاز الآخر. لا حاجة إلى إعادة تثبيت البروكسي.

</details>

<details>
<summary><strong>ماذا يحدث للشهادة بعد إزالة البروكسي؟</strong></summary>

يحتفظ TWPM افتراضيًا بالشهادة وإعدادات تجديدها التلقائي. عند إعادة التثبيت على النطاق نفسه، يفحص TWPM الشهادة وإعدادات التجديد. إذا كانت مناسبة فلن تحتاج إلى إصدار شهادة جديدة. يتطلب حذف الشهادة تأكيدًا منفصلًا.

</details>

<details>
<summary><strong>يفتح الموقع لكن تيليجرام لا يتصل بالبروكسي. ماذا أفعل؟</strong></summary>

تأكد من أن الرابط المضاف في تيليجرام يطابق الرابط الحالي الذي يعرضه البند **5**. افحص حالة البروكسي عبر البند **3**. فتح الموقع يؤكد أن HTTPS يعمل، لكنه لا يضمن إمكانية الاتصال بتيليجرام من شبكتك.

</details>

## 💎 VPS PREMIUM MANAGER

يتيح لك [VPS PREMIUM MANAGER](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/) اختيار 3X-UI مع لوحة تحكم عبر الويب أو XRAY من دونها. يمكنك إضافة Telegram Proxy وAdGuard Home إلى أيٍّ منهما أو تثبيتهما بشكل مستقل. يحصل المشتركون على التحديثات الرئيسية مبكرًا، ويمكنهم طلب الدعم من مجتمع خاص بالمشتركين.

## 📖 الوثائق

- [التثبيت ومتطلبات Nginx والاستعادة](docs/OPERATIONS.md)
- [مصادر Telemt والتحقق من التحديثات](docs/UPSTREAM.md)
- [نطاق الاختبارات والقيود المعروفة](docs/CI-COVERAGE.md)
- [ترخيص GPL-3.0](LICENSE)

## 💬 التواصل

[أخبار xPROMSx على تيليجرام](https://t.me/promsdev) · [مراسلة القناة](https://t.me/promsdev?direct) · [الإبلاغ عن خطأ على GitHub](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

<a id="support-development"></a>

## ❤️ دعم التطوير

إذا أفادك TWPM، يمكنك [إضافة نجمة إلى المشروع على GitHub](https://github.com/xPROMSx/telegram-web-proxy-manager) أو [دعم تطويره](docs/SUPPORT_AR.md). جميع مزايا TWPM متاحة من دون اشتراك.

<div align="center">

[البدء السريع](#-البدء-السريع) · [الإصدارات](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [الوثائق](#-الوثائق)

</div>

</div>
