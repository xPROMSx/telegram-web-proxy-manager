<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README.en.md) · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · [🇪🇸 Español](README_ES.md) · 🇹🇷 **Türkçe**

![Telegram Web Proxy Manager: VPS üzerinde Telemt, HTTPS, Nginx, SOCKS5 ve kamuflaj sitesiyle kendi Telegram WEB proxy'niz](docs/assets/readme/hero-en.webp)

# Telegram Web Proxy Manager — Ubuntu VPS üzerinde kendi Telegram WEB proxy'niz

**TELEMT · NGINX · HTTPS · KAMUFLAJ SİTESİ · SOCKS5 · GÜVENLİ GÜNCELLEMELER**

Tek VPS, ayrı bir alan adı ve Telegram'a eklemeye hazır bağlantı.

[![Kur](https://img.shields.io/badge/Kur-DC6250?style=for-the-badge)](#-hızlı-başlangıç)
[![Güncelle](https://img.shields.io/badge/G%C3%BCncelle-268E9C?style=for-the-badge)](#-güncellemeler-ve-bakım)
[![Belgeler](https://img.shields.io/badge/Belgeler-384F75?style=for-the-badge)](#-belgeler)

[![Kontroller](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml/badge.svg)](https://github.com/xPROMSx/telegram-web-proxy-manager/actions/workflows/checks.yml)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)
[![Sürüm](https://img.shields.io/github/v/release/xPROMSx/telegram-web-proxy-manager)](https://github.com/xPROMSx/telegram-web-proxy-manager/releases/latest)
[![GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-49617B)](LICENSE)

[📦 Sürümler](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [⚙️ 3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx) · [XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite) · [❤️ Destekle](#-geliştirmeyi-destekleyin) · [🐛 Sorun bildir](https://github.com/xPROMSx/telegram-web-proxy-manager/issues) · [💬 Topluluk](https://t.me/promsdev)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/">
  <picture>
    <source media="(max-width: 680px)" srcset="docs/assets/readme/premium-en-mobile.svg">
    <img src="docs/assets/readme/premium-en.svg" width="900" alt="VPS PREMIUM MANAGER hakkında daha fazla bilgi">
  </picture>
</a>

</div>

**Telegram Web Proxy Manager (TWPM)**, Ubuntu çalıştıran bir VPS üzerinde kendi Telegram WEB proxy'nizi kurup yönetmenizi sağlayan ücretsiz ve açık kaynaklı bir araçtır. [Telemt](https://github.com/telemt/telemt) kurar, mevcut Nginx'in desteklenen alan adı yönlendirmesini kullanır, doğrulanmış bir Let's Encrypt sertifikası alır veya yeniden kullanır ve çok sayfalı, tam kapsamlı bir kamuflaj sitesi oluşturur. Başarılı kurulumun ardından Telegram'a eklemeye hazır bir proxy bağlantısı alırsınız.

Telemt, HTTPS ve siteyi elle yapılandırmak yerine proxy'yi tek bir terminal menüsünden yönetirsiniz. Yeni sürüm doğrulaması ve geri alma olanağıyla Telemt güncellemeleri, Telegram sunucularına doğrudan veya isteğe bağlı SOCKS5 üzerinden erişim, durum kontrolü ve yönetilen kurulumu kaldırma işlemleri kullanılabilir.

TWPM'yi [**3X-UI AUTO NGINX**](https://github.com/xPROMSx/3x-ui-auto-nginx), [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) ile birlikte veya başka bir desteklenen Nginx yapılandırmasıyla bağımsız olarak kullanabilirsiniz. Projeler aynı VPS'i paylaşırken kendi hizmetlerini, ayarlarını ve verilerini bağımsız biçimde yönetir.

> [!IMPORTANT]
> **v2.0.0 sürüm adayıdır.** Menü, onayınızla Ubuntu Nginx paketini kurmayı önerir. TWPM siteleri koruyarak 443 üzerinde doğrudan HTTPS veya mevcut SNI yönlendiricisinin iki etkin include dosyasını kullanır. Yayımlanan v1.3.6 için hazır SNI gerekir.
>
> Nginx 1.24 üzerinde doğrudan HTTPS, TWPM kaldırılana kadar aynı adresi paylaşan siteler için de HTTP/2’yi etkinleştirir. [Ayrıntılar](docs/OPERATIONS.md#direct-https).

## ✨ Özellikler

- **Kullanıma hazır Telegram WEB proxy.** TWPM, Telemt ve HTTPS'i yapılandırır, kurulumun ardından Telegram bağlantısını gösterir.
- **Tam kapsamlı kamuflaj sitesi.** Üç özgün tema, kişiselleştirilmiş adlar, renkler, metinler ve görseller; birden çok sayfa, gezinme ve mobil uyumlu tasarım.
- **Kendi alan adınız ve mevcut Nginx.** Let's Encrypt sertifikası, SNI yönlendirmesi ve TCP/443 üzerinde diğer hizmetlerle birlikte çalışma.
- **Yeniden kurmadan güncelleme.** Universal Update, resmî Telemt sürümünü ve uyumluluğunu doğrular; verileri, ayarları, gizli anahtarları, sertifikaları ve siteyi korumak için geri alma mekanizması bulunur.
- **Doğrudan bağlantı veya SOCKS5.** VPS'in Telegram sunucularına nasıl bağlanacağını seçin; aracı proxy isteğe bağlıdır.
- **Kolay yönetim.** Kurulum, güncelleme, durum kontrolü, doğrulamadan sonra hizmetleri yeniden başlatma, bağlantı gösterme ve kaldırma için Rusça ve İngilizce terminal menüsü.

<a id="quick-start"></a>

## 🚀 Hızlı başlangıç

Ubuntu 24.04 veya 26.04, root erişimi ve genel IPv4 için tek A kaydı bulunan boş bir alan adı gerekir. 2.0.0 sürümünde isteğe bağlı AAAA kayıtlarının tümü bu VPS üzerinde kullanılabilen genel IPv6 adreslerine yönelmelidir. 1.3.6 sürümü AAAA kaydı olmayan bir alan adı gerektirir. Sertifika için TCP/80 ve proxy için TCP/443 açık olmalıdır.

> [!IMPORTANT]
> Telegram proxy alan adı **başka bir yerde kullanılmıyor** olmalıdır. 3X-UI panelinin, REALITY'nin, Vision'ın veya mevcut başka bir Nginx sitesinin alan adını kullanmayın.

1.x sürümünden geçerken proxy’yi menüden kaldırın, yöneticinin iki dosyasını ve iki başlatıcıyı doğrulayıp kaldırın ve yeniden kurun. DATA, gizli anahtar ve bağlantı taşınmaz. [1.x → 2.0](docs/OPERATIONS.md#switching-from-1x-to-20)

AUTO (4) ve LITE (3) **v1.3.6** kurar. 2.0 için TWPM’yi doğrudan çalıştırın. Komut son kararlı sürümü kurar. 2.0 yayımlandığında **Install Telegram proxy** seçeneğini kullanın.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/main/install.sh)
```

Başlangıçta **1 — English** veya **2 — Русский** seçin. Yöneticinin arayüzü şu anda yalnızca İngilizce ve Rusçadır. Ardından ana menü açılır (aşağıda İngilizce arayüzdeki gerçek seçenek adları yer alır):

- **1 — Install Telegram proxy:** yeni kurulum veya mevcut kurulumu yeniden yüklemeden kontrol etme.
- **2 — Update Telemt:** proxy motorunun güncellemelerini kontrol edip güvenle yükleme.
- **3 — Check status:** ayarları değiştirmeden çalışırlığı kontrol etme.
- **4 — Check and restart services:** yapılandırmayı doğrulama, Telemt'yi yeniden başlatma ve Nginx'i yeniden yükleme.
- **5 — Show connection link:** Telegram proxy bağlantısını tekrar gösterme.
- **6 — Uninstall Telegram proxy:** onaydan sonra yönetilen kurulumu kaldırma.
- **0 — Exit:** çıkış.

İlk kurulum için **1 — Install Telegram proxy** seçeneğini seçin. Yönetici sırasıyla şunları sorar:

1. **WEB proxy domain (WEB proxy alan adı).** Önceden hazırladığınız, henüz kullanılmayan ayrı alan adını veya alt alan adını girin.
2. **Public IPv4 (genel IPv4).** Yönetici VPS'in IP adresini otomatik olarak bulmaya çalışır. Görüntülenen adresi sunucunun IPv4 adresi ve alan adının DNS A kaydıyla karşılaştırın. Doğruysa yalnızca **Enter** tuşuna basın. Tespit başarısızsa veya adres yanlışsa doğru adresi elle yazın.
3. **Use SOCKS5 upstream? [y/N] (SOCKS5 kullanılsın mı?)** SOCKS5, VPS'in Telegram sunucularına erişmek için kullanabileceği isteğe bağlı bir aracı proxy'dir. **VPS'iniz Telegram'a doğrudan bağlanabiliyorsa SOCKS5 gerekmez: Enter'a basın veya N seçin.** Doğrudan erişim yoksa, *kurulumdan önce* çalışan bir SOCKS5 proxy yapılandırın; ardından **Y** seçip sunucu adresini ve portunu girin. **SOCKS5'in ne olduğunu bilmiyor musunuz? N seçin.**

Kurulumun sonunda yönetici HTTPS ve kamuflaj sitesini hazırlar, Telegram'a proxy eklemek için `tg://webproxy?...` biçiminde hazır bir bağlantı gösterir.

Daha sonra yönetmek için:

```bash
telegram-web-proxy-manager
```

> [!CAUTION]
> Telegram bağlantısı proxy'nizin özel erişim anahtarını içerir. Bağlantıyı yayımlamayın veya başkalarıyla paylaşmayın.

## 🌐 Kamuflaj siteleri ve Nginx

![Tam kapsamlı kamuflaj sitesi: üç özgün tema, 11 yerel dosya ve mobil uyumlu tasarım](docs/assets/readme/cover-site-en.webp)

**Basit bir yer tutucu yerine eksiksiz bir web sitesi.** Her yeni kurulumda TWPM üç özgün tasarımdan birini otomatik oluşturur:

- **Botanical Journal** — bitkiler hakkında bir dergi.
- **Night Sky Guide** — gece gökyüzü rehberi.
- **Home Kitchen** — ev yemekleri sitesi.

Her tasarımda farklı sayfalar, stiller ve görseller içeren **11 yerel dosya** bulunur. Site mobil cihazlara uygundur, dış kaynaklara ihtiyaç duymaz ve kendine özgü bir görünüme kavuşur. Tasarım güncellemelerde ve bakımda korunur; eski kurulumlardaki siteler değiştirilmez.

**Site ve proxy mevcut Nginx üzerinden çalışır.** Docker veya ek bir web sunucusu gerekmez.

## 🤝 3X-UI AUTO NGINX ile entegrasyon

**İki bağımsız proje, uyumlu bir altyapı.** [3X-UI AUTO NGINX](https://github.com/xPROMSx/3x-ui-auto-nginx), 3X-UI/Xray'i ve paylaşılan Nginx yapılandırmasını kurup yönetir. **Telegram Web Proxy Manager** desteklenen Nginx yönlendirmesini ve kendi alan adını kullanarak ayrı bir Telegram WEB proxy ekler.

- İki projeyi birlikte kullanacaksanız önce AUTO veya LITE kurun. TWPM güvenlik duvarı kurallarını ve APT kaynaklarını korur.
- **TCP/443 paylaşımı:** SNI yönlendirmesi, mevcut 3X-UI yollarını değiştirmeden hizmetlerin aynı VPS üzerinde çalışmasını sağlar.
- **Bağımsız bakım:** TWPM kendi Telemt hizmetini, sitesini ve sertifikalarını yönetir; 3X-UI ayarlarının veya verilerinin kontrolünü devralmaz.
- **Backup v3 uyumluluğu:** güncel 3X-UI AUTO NGINX, TWPM'nin standart yapılandırmalarını tanır. Ancak 3X-UI yedeği **Telemt'nin kendi verilerinin ayrı yedeğinin yerini tutmaz**.

**SNI** · **Diğer Nginx yapılandırmaları da desteklenir**, ancak TWPM'nin tanıdığı stream/SNI düzenleriyle eşleşmelidir; bunlara ayrı `include` dosyaları kullanan bazı düzenler de dahildir. Yönetici rastgele Nginx yapılandırmalarını dönüştürmez; bilinmeyen veya çakışan düzenleri güvenli biçimde reddeder. [Teknik gereksinimler](docs/OPERATIONS.md#nginx-requirements).

TWPM, uyumlu Nginx yapılandırması ve desteklenen bir Ubuntu sürümüyle [**XRAY AUTO LITE**](https://github.com/xPROMSx/Xray-Auto-Lite) ile de çalışır.

> [!IMPORTANT]
> TWPM **Ubuntu 24.04 ve 26.04** sürümlerini destekler. 3X-UI AUTO NGINX'in Debian desteği, Telegram Web Proxy Manager'ın da Debian'ı desteklediği anlamına gelmez.

## 🔄 Güncellemeler ve bakım

![Telemt güncellemeleri: resmî sürümlerin doğrulanması ve önceki sürüme dönme olanağı](docs/assets/readme/telemt-updates-en.webp)

İlk kurulumda yönetici doğrulanmış bir Telemt sürümü yükler. **Universal Update**, en yeni uyumlu resmî kararlı sürümü bağımsız olarak bulur ve geçişten önce doğrular. Güncelleme başarısız olursa önceki çalışan sürüme dönüş ve mevcut durumun korunması için mekanizma bulunur.

**TWPM'nin kendisini** güncellemek ve **Telemt'yi** güncellemek iki ayrı işlemdir. Olağan bakım siteyi yeniden oluşturmaz, gizli anahtarları sıfırlamaz veya eski kurulumları onay alınmadan yeni bir düzene taşımaz.

Menüden kurulumun durumunu kontrol edebilir, gerektiğinde yapılandırmaları doğrulandıktan sonra hizmetleri yeniden başlatabilirsiniz. Bu işlev bilinmeyen veya değiştirilmiş yapılandırmaları otomatik olarak yeniden oluşturmaz. Kaldırma yalnızca yöneticinin sahipliği doğrulanmış öğeleri etkiler; sertifikaların silinmesi için ayrıca onay gerekir.

## ⚙️ Gereksinimler ve testler

- **İşletim sistemi:** Ubuntu 24.04 / 26.04, x86_64 veya ARM64; root ve systemd.
- **Ağ:** ayrı alan adı veya alt alan adı, doğru DNS A kaydı ve gerekli TCP portlarına erişim.
- **Nginx** · [v1.3.6 · SNI / v2.0.0 · HTTPS, SNI](docs/OPERATIONS.md#nginx-requirements)
- **Telemt:** TWPM tarafından kurulur; yeni kurulumun doğrulanmış temel sürümü **3.5.16**'dır ve Universal Update ayrı çalışır.

Proje desteklenen Ubuntu sürümlerinde, gerçek Nginx ve Telemt kontrolleri dahil otomatik ve entegrasyon testlerinden geçer. Standart dışı Nginx yapılandırmaları ayrıca uyumluluk kontrolü gerektirir. [Test kapsamı ve sınırları](docs/CI-COVERAGE.md).

Başarılı bir HTTPS veya WEB kontrolü yalnızca sınanan senaryoyu doğrular; engellemelere veya derin paket incelemesine (DPI) karşı dayanıklılığı garanti etmez.

## 📖 Belgeler

- [İşletim, Nginx uyumluluğu ve kurtarma](docs/OPERATIONS.md)
- [Test kapsamı ve sınırlamalar](docs/CI-COVERAGE.md)
- [Telemt kaynakları ve güncelleme güvenliği](docs/UPSTREAM.md)
- [GPL-3.0 Lisansı](LICENSE)

## 💬 Topluluk ve geri bildirim

xPROMSx projelerinin haberlerini [@promsdev Telegram kanalından](https://t.me/promsdev) takip edin. Sorularınızı ve önerilerinizi [kanala mesaj göndererek](https://t.me/promsdev?direct) iletebilir, hataları [GitHub Issues](https://github.com/xPROMSx/telegram-web-proxy-manager/issues) üzerinden bildirebilirsiniz.

## 💎 VPS PREMIUM MANAGER

VPS’inizi tek bir menüden yönetin. VPS PREMIUM MANAGER, 3X-UI AUTO NGINX, XRAY AUTO LITE ve Telegram Web Proxy Manager projelerini bir araya getirir.

- Premium üyelerine özel özellikler
- Büyük güncellemelere erken erişim
- Özel topluluk ve teknik destek
- Gelecek özelliklerin seçiminde söz hakkı

Projelerin bağımsız sürümlerini abonelik olmadan ücretsiz kullanmaya devam edebilirsiniz.

[**VPS PREMIUM MANAGER hakkında daha fazla bilgi**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/)

<a id="support-development"></a>

## ❤️ Geliştirmeyi destekleyin

Telegram Web Proxy Manager ücretsizdir ve herkesin kullanımına açıktır. Projeyi faydalı buluyorsanız [geliştirilmesini gönüllü olarak destekleyebilirsiniz](docs/SUPPORT_TR.md). Bağış yapmak herhangi bir özelliğe erişimi etkilemez.

<div align="center">

**Kendi Telegram proxy'niz. Güvenli HTTPS. Tam kapsamlı kamuflaj sitesi.**

⭐ Projeyi yararlı bulduysanız [Star verin](https://github.com/xPROMSx/telegram-web-proxy-manager). Böylece başkalarının da projeyi keşfetmesine yardımcı olursunuz.

[Kurulum](#-hızlı-başlangıç) · [Sürümler](https://github.com/xPROMSx/telegram-web-proxy-manager/releases) · [Sorunlar](https://github.com/xPROMSx/telegram-web-proxy-manager/issues)

</div>
