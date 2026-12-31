<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README.en.md) · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · [🇪🇸 Español](README_ES.md) · 🇹🇷 **Türkçe**

# Telegram Web Proxy Manager — VPS üzerinde kendi Telegram proxy'nizi kurun

**Başlamak için Ubuntu yüklü bir VPS ve kullanılmayan bir alan adı veya alt alan adı yeterli.**<br>
TWPM, HTTPS'i yapılandırır, bir kamuflaj sitesi oluşturur ve Telegram'da kullanabileceğiniz bağlantıyı verir.

[![Kur](https://img.shields.io/badge/Kur-DC6250?style=for-the-badge)](#-hızlı-başlangıç)
[![Güncelle](https://img.shields.io/badge/G%C3%BCncelle-268E9C?style=for-the-badge)](#-güncellemeler-ve-bakım)
[![Belgeler](https://img.shields.io/badge/Belgeler-384F75?style=for-the-badge)](#-belgeler)

![Ubuntu yüklü VPS üzerinde Telegram Web Proxy Manager. Telegram'da proxy'ye bağlanır, tarayıcıda kamuflaj sitesini görürsünüz](docs/assets/readme/hero-en.webp)

[![Downloads](https://img.shields.io/github/downloads/xPROMSx/telegram-web-proxy-manager/total?label=Downloads)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases)
[![Sürüm](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[Özellikler](#-twpm-20-özellikleri) · [Kurulum](#-hızlı-başlangıç) · [Örnek siteler](#-örnek-kamuflaj-siteleri) · [Güncellemeler](#-güncellemeler-ve-bakım) · [Sık sorulan sorular](#-sık-sorulan-sorular) · [Telegram](https://t.me/promsdev)

</div>

**TWPM**, [Telemt](https://github.com/telemt/telemt) tabanlı bir Telegram WEB proxy'si kurar. Menüyü İngilizce veya Rusça kullanabilirsiniz. Tüm özellikler ücretsizdir ve [kaynak kodu açıktır](LICENSE).

Telegram'da size özel bağlantıyı açarak proxy'ye bağlanırsınız. Proxy için kullandığınız alan adını tarayıcıya yazdığınızda ise metinler ve çizimler içeren [çok sayfalı bir site](#-örnek-kamuflaj-siteleri) açılır.

<div align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/vpm-en-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/vpm-en-light.png" />
    <img src="docs/assets/readme/vpm-en-dark.png" width="900" alt="VPS PREMIUM MANAGER demosunu tarayıcıda açın">
  </picture>
</a>
</div>

## ✨ TWPM 2.0 özellikleri

**Artık Ubuntu'yu yeni kurduğunuz bir VPS üzerinde de Telegram proxy'nizi kurabilirsiniz.** TWPM, sunucudaki mevcut ayarlara göre Nginx'i nasıl yapılandıracağını belirler. Önceden 3X-UI, Xray veya Docker kurmanız gerekmez.

| Özellik | Size ne sağlar? |
|---|---|
| 🚀 Bağımsız kurulum | Sunucuda Nginx yoksa TWPM, onayınızı alarak Nginx'i Ubuntu paket depolarından kurar. |
| 🌐 Kamuflaj sitesi | TWPM [üç temadan](#-örnek-kamuflaj-siteleri) birini seçerek size özel, mobil uyumlu bir site oluşturur. |
| 🔒 HTTPS | Let's Encrypt sertifikası otomatik yenilenir. Hem IPv4 hem de IPv6 üzerinden gelen bağlantılar desteklenir. |
| 📱 Bağlantı | Aynı bağlantıyla proxy'yi hem telefonunuzdaki hem de bilgisayarınızdaki Telegram'a ekleyebilirsiniz. |
| 🔄 Telemt güncellemesi | TWPM uyumluluğu denetler. Sorun çıkarsa önceki sürüme dönülebilir. Siteniz, ayarlarınız ve bağlantınız korunur. |
| 🧩 Uyumluluk | Proxy, 443 numaralı portu diğer Nginx siteleriyle, [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) veya [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite) ile paylaşabilir. |

<a id="quick-start"></a>

## 🚀 Hızlı başlangıç

### 1. VPS ve alt alan adını hazırlayın

x86_64 veya ARM64 mimarisinde systemd kullanan **Ubuntu 24.04 LTS** ya da **Ubuntu 26.04 LTS** gerekir. VPS'in herkese açık bir IPv4 adresi olmalı ve sunucuya SSH üzerinden root yetkileriyle erişebilmelisiniz.

TWPM 2.1.0 sürüm adayı systemd kullanan **Debian 13 amd64** sistemlerini de destekler ve yeni kurulumlarda **Telemt 3.5.18** yükler. 2.1.0 yayımlandığında Debian üzerinde aynı komutu kullanın.

Diyelim ki `example.com` adresinde bir siteniz var. Proxy için `tg.example.com` gibi boşta olan bir alt alan adını kullanabilirsiniz. İkinci bir alan adı satın almanız gerekmez.

1. Alan adınızın DNS ayarlarında alt alan adı için tek bir **A kaydı** oluşturun. Örneğimizde ad alanına `tg`, değer alanına VPS'in herkese açık IPv4 adresini girin.
2. Sertifika almak ve yenilemek için **TCP 80**, HTTPS ve proxy için **TCP 443** portlarına gelen bağlantılara izin verin.
3. Alt alan adınızın VPS'in IP adresine çözümlenmesini bekleyin. Kurulum sırasında `tg.example.com` yerine kendi alt alan adınızı yazın.

<details>
<summary><strong>Alan adımın AAAA kaydı var. Neyi kontrol etmeliyim?</strong></summary>

IPv6 kullanmak isteğe bağlıdır. AAAA kayıtlarınız varsa her biri bu VPS'e atanmış bir IPv6 adresini göstermelidir. IPv6 için de TCP 80 ve 443 portlarını açın. TWPM, kurulum sırasında adresleri kontrol eder. Her durumda herkese açık bir IPv4 adresi ve bir A kaydı gerekir.

</details>

[AUTO veya LITE](#-sık-sorulan-sorular) kullanacaksanız önce seçtiğiniz projeyi kurun. Bu projelerin menülerindeki Telegram proxy seçenekleri şimdilik TWPM 1.3.6 sürümünü başlatır. TWPM 2.0 için aşağıdaki komutu kullanın.

> [!IMPORTANT]
> **TWPM 1.x mi kullanıyorsunuz?** 2.0 sürümüne geçmek için temiz kurulum gerekir. Proxy'yi kaldırmadan önce yedek alın ve [1.x sürümünden geçiş kılavuzunu](docs/OPERATIONS.md#switching-from-1x-to-20) okuyun. Telemt verileri, gizli anahtar ve eski bağlantı aktarılmaz. Kurulumdan sonra proxy'yi Telegram'a yeniden ekleyin.

### 2. Ubuntu üzerinde Telegram proxy kurulumu

VPS'e SSH ile bağlanın ve aşağıdaki komutu Bash'te root olarak çalıştırın. Kurulum betiği [TWPM'nin en güncel kararlı sürümünü](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest) indirir, dosyaları doğrular ve menüyü açar.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

Önce **1. English** (İngilizce), ardından **1. Install Telegram proxy** (Telegram proxy'sini kur) seçeneğini seçin.

1. **Paketler.** TWPM eksik Ubuntu paketlerini kurmayı önerirse listeyi kontrol edip kurulumu onaylayın.
2. **Alan adı.** Alt alan adınızı `https://` veya sayfa yolu eklemeden girin. Örneğimizde bu adres `tg.example.com`.
3. **IPv4.** Önerilen adresi A kaydınızla karşılaştırın. Doğruysa **Enter** tuşuna basın. Gerekirse VPS'in IPv4 adresini elle girin.
4. **SOCKS5.** VPS'ten Telegram'a doğrudan bağlanmak için **Enter** tuşuna basın. Aracı bir sunucu kullanmanız gerekiyorsa **Y** yazıp önceden yapılandırdığınız SOCKS5 sunucusunun adresini ve portunu girin.
5. **Sertifika.** Let's Encrypt hesabınızı ilk kez oluştururken e-posta adresinizi girin ve hizmet koşullarını kabul ettiğinizi onaylayın.

### 3. Telegram üzerinden proxy'ye bağlanın

Kurulum tamamlandığında terminalde `tg://webproxy?...` biçiminde bir bağlantı görünür. Bağlantıyı Telegram'da açın ve bağlanmayı onaylayın. Proxy'nin bağlı göründüğünden emin olun ve “Kayıtlı Mesajlar” bölümüne bir deneme mesajı gönderin.

> [!CAUTION]
> **Bağlantıyı bilen herkes proxy'nizi kullanabilir.** Bağlantıyı gizli tutun. Ekran görüntülerinde ve hata bildirimlerinde görünmediğinden emin olun.

## 🌐 Örnek kamuflaj siteleri

TWPM kurulum sırasında üç temadan birini seçer, sitenin adını ve renklerini belirler. Aşağıdaki siteler 2.0.0 sürümüyle oluşturuldu. Görüntüleri tam boyutta açmak için üzerlerine tıklayın.

<p align="center">
  <a href="docs/assets/readme/site-botanical.png"><img src="docs/assets/readme/site-botanical.png" width="248" alt="Fern &amp; Window, bitki bakımı dergisi"></a>
  <a href="docs/assets/readme/site-night-sky.png"><img src="docs/assets/readme/site-night-sky.png" width="248" alt="Night Atlas, gece gökyüzü rehberi"></a>
  <a href="docs/assets/readme/site-kitchen.png"><img src="docs/assets/readme/site-kitchen.png" width="248" alt="Salt &amp; Season, ev yemekleri sitesi"></a>
</p>

<div align="center">

[Bitki bakımı dergisi](docs/assets/readme/site-botanical.png) · [Gece gökyüzü](docs/assets/readme/site-night-sky.png) · [Ev yemekleri](docs/assets/readme/site-kitchen.png)

</div>

<details>
<summary><strong>Sitede neler var? Dosyalar nerede tutuluyor?</strong></summary>

![TWPM kamuflaj sitesi için üç tema, yerel çizimler ve mobil uyumlu tasarım](docs/assets/readme/cover-site-en.webp)

Sitede bir ana sayfa, dört konu sayfası ve bir gezinme menüsü bulunur. Stil dosyası ve çizimler dahil 11 dosyanın tamamı VPS'inizde saklanır. Dış kaynaklara ihtiyaç yoktur. Telemt güncellendiğinde sitenin tasarımı korunur.

</details>

## 🔄 Güncellemeler ve bakım

Menüyü yeniden açmak için VPS üzerinde şu komutu root olarak çalıştırın.

```bash
telegram-web-proxy-manager
```

| İngilizce menü seçeneği | İşlevi |
|---|---|
| **1. Install Telegram proxy** | Proxy'yi kurar. Zaten kuruluysa mevcut kurulumu denetler. |
| **2. Update Telemt** | Yeni sürümü kontrol eder ve proxy'yi yeniden kurmadan Telemt'yi günceller. |
| **3. Check status** | Ayarları değiştirmeden proxy'nin çalışıp çalışmadığını kontrol eder. |
| **4. Check and restart services** | Yapılandırmayı doğrular, Telemt'yi yeniden başlatır ve Nginx ayarlarını yeniden yükler. |
| **5. Show connection link** | Proxy'yi başka bir cihaza eklemek için kullanabileceğiniz mevcut bağlantıyı gösterir. |
| **6. Uninstall Telegram proxy** | Onayınızdan sonra proxy'yi ve verilerini siler. Nginx ve TWPM sunucuda kalır. |

![Telemt için resmi sürümler, uyumluluk kontrolü ve önceki sürüme dönüş](docs/assets/readme/telemt-updates-en.webp)

**Proxy güncellemesi.** TWPM 2.0.0 ilk kurulumda **Telemt 3.5.16** sürümünü yükler. Menüde **2** seçeneğini kullandığınızda TWPM, Telemt'nin en güncel resmi kararlı sürümünün ayarlarınızla uyumlu olup olmadığını kontrol eder. Site, sertifika ve bağlantı korunur. Güncelleme başarısız olursa veriler korunarak çalışan önceki sürüme dönülebilir.

**Yönetici güncellemesi.** TWPM'yi 2.x serisi içinde güncellemek için [kurulum komutunu](#2-ubuntu-üzerinde-telegram-proxy-kurulumu) tekrar çalıştırın. Bu işlem Telemt sürümünü değiştirmez.

## ❓ Sık sorulan sorular

<details>
<summary><strong>Nginx çalışan bir VPS üzerinde Telegram proxy'si kurabilir miyim?</strong></summary>

Evet, mevcut yapılandırma uyumluysa kurabilirsiniz. Kullanılmayan bir alt alan adı seçin. Mevcut bir sitenin, 3X-UI panelinin, REALITY veya Vision hizmetinin kullandığı alan adını proxy'ye vermeyin.

Doğrudan HTTPS için Stream modülü veya 7444 numaralı port gerekmez. Gereken portu başka bir hizmet kullanıyorsa ya da proxy mevcut varsayılan sitenin yerini alacaksa TWPM kurulumu durdurur ve nedenini açıklar.

Nginx 1.24'te doğrudan HTTPS, aynı IP adresinde 443 numaralı portu paylaşan diğer sitelerde de HTTP/2'yi etkinleştirir. [Nginx uyumluluğu hakkında ayrıntılar](docs/OPERATIONS.md#direct-https).

</details>

<details>
<summary><strong>TWPM'yi 3X-UI AUTO NGINX veya XRAY AUTO LITE ile birlikte nasıl kurabilirim?</strong></summary>

Önce AUTO veya LITE kurulumunu tamamlayın, ardından [TWPM'yi doğrudan başlatın](#2-ubuntu-üzerinde-telegram-proxy-kurulumu). Proxy için ayrı bir alt alan adı seçin.

TWPM, alan adına göre yönlendirme yapan mevcut SNI yapılandırmasını kullanır. AAAA kaydı varsa bu yapılandırma IPv6 üzerinden gelen bağlantıları da kabul etmelidir. Her proje kendi hizmetlerini ve verilerini yönetir. 3X-UI yedeğiniz olsa bile Telemt verilerini ayrıca yedekleyin.

</details>

<details>
<summary><strong>Proxy'yi başka bir telefona veya bilgisayara nasıl eklerim?</strong></summary>

[TWPM menüsünde](#-güncellemeler-ve-bakım) **5. Show connection link** (Bağlantıyı göster) seçeneğini kullanın. Bağlantıyı diğer cihazınızda Telegram ile açın. Proxy'yi yeniden kurmanız gerekmez.

</details>

<details>
<summary><strong>Proxy'yi kaldırınca sertifikaya ne olur?</strong></summary>

TWPM varsayılan olarak sertifikayı ve otomatik yenileme ayarlarını korur. Aynı alan adına yeniden kurulum yaptığınızda sertifikayı ve yenileme ayarlarını denetler. Uygunlarsa yeni sertifika almanız gerekmez. Sertifikayı silmek için ayrıca onay vermeniz gerekir.

</details>

<details>
<summary><strong>Site açılıyor ama Telegram bağlanamıyor. Neyi kontrol etmeliyim?</strong></summary>

Telegram'a eklediğiniz bağlantının **5** numaralı seçenekte gösterilen güncel bağlantı olduğundan emin olun. Ardından **3** numaralı seçenekle durumu kontrol edin. Sitenin açılması HTTPS'in çalıştığını gösterir, ancak bulunduğunuz ağdan Telegram'a erişebileceğinizi garanti etmez.

</details>

## 💎 VPS PREMIUM MANAGER

[VPS PREMIUM MANAGER](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/) ile web panelli 3X-UI veya panelsiz XRAY kullanabilirsiniz. Telegram Proxy ve AdGuard Home uygulamalarını her iki kuruluma da ekleyebilir veya ayrı ayrı kurabilirsiniz. Aboneler büyük güncellemelere erken erişebilir ve kapalı topluluktan destek alabilir.

## 📖 Belgeler

- [Kurulum, Nginx gereksinimleri ve kurtarma](docs/OPERATIONS.md)
- [Telemt kaynakları ve güncellemelerin doğrulanması](docs/UPSTREAM.md)
- [Test kapsamı ve bilinen sınırlamalar](docs/CI-COVERAGE.md)
- [GPL-3.0 lisansı](LICENSE)

## 💬 İletişim ve geri bildirim

[Telegram'da xPROMSx haberleri](https://t.me/promsdev) · [Kanala yazın](https://t.me/promsdev?direct) · [GitHub'da hata bildirin](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

<a id="support-development"></a>

## ❤️ Geliştirmeyi destekleyin

TWPM işinize yaradıysa [GitHub'da yıldız verebilir](https://github.com/xPROMSx/telegram-web-proxy-manager) veya [projenin geliştirilmesine destek olabilirsiniz](docs/SUPPORT_TR.md). Tüm özellikler abonelik gerektirmeden kullanılabilir.

<div align="center">

[Hızlı başlangıç](#-hızlı-başlangıç) · [Sürümler](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [Belgeler](#-belgeler)

</div>
