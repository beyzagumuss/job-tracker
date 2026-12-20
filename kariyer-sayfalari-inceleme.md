# Kariyer sayfaları incelemesi (16.10.2026)

Yöntem: her sayfaya düz HTTP isteği (curl) atıldı, gerekenler tarayıcıda açıldı, hazır ilan platformlarının (Lever, Greenhouse, Workable, SmartRecruiters) açık API'leri denendi. "Doğrulandı" = ilan listesi gerçekten görüldü.

Zorluk: **Kolay** = API veya düz HTML · **Orta** = JavaScript ile yükleniyor, tarayıcı (Playwright) gerekir · **Dolaylı** = kendi sitesinde okunabilir liste yok, Youthall / Kariyer.net üzerinden takip

## Toplayıcı platformlar

| Platform | Durum | Zorluk | Not |
|---|---|---|---|
| Youthall | Doğrulandı | Kolay | Düz HTML, girişsiz, robots.txt ilan sayfalarına izin veriyor. Şirket sayfaları "Henüz yayında ilan yok" ya da ilanları gösteriyor. Tek ayrıştırıcı, şirket adına göre süzülür. |
| Kariyer.net | Doğrulandı | Dolaylı | İlanlar tarayıcıda girişsiz görünüyor ama PerimeterX bot koruması var, düz istek 403. Öneri: şirketleri takip et, e-posta bildirimi al. Savunma şirketleri (ASELSAN, HTR, Roketsan) burada yoğun. |
| Coderspace | Doğrulandı | Kolay | coderspace.io/etkinlikler düz HTML, ~50 etkinlik/program (bootcamp, hackathon, hiring challenge, yetenek programı) ve son başvuru tarihi. robots.txt `/events/api/`'yi yasaklıyor, bu yüzden API değil HTML okunmalı. Örnek: Vodafone Long Term Internship, Softtech Road to Tech, Roketsan AI hackathonu. |
| VizyonerGenç → Savunma Kariyer | Doğrulandı | Kolay | vizyonergenc.com artık **savunmakariyer.com**'a yönlendiriyor. Açık JSON API: `POST /api/career-core/public/jobs` body `{"page":1,"size":50}` (sayfa 1'den başlıyor). Girişsiz, tarayıcısız çalışıyor; robots.txt her şeye izin veriyor. Alanlar: şirket, jobType (INTERNSHIP / FULL_TIME / SCHOLARSHIP / ACTIVITY), endDate. Şu an 18 aktif ilan (TEI 6, SKYMARK 3, BİAS 3 staj, TUSAŞ 1...). ASELSAN, ROKETSAN, HAVELSAN kayıtlı ama şu an açık ilanları yok → Kariyer.net'i tamamlar, yerini tutmaz. |
| Yetenek Kapısı | Erişilemedi | ? | yetenekkapisi.org bir IP'ye çözülüyor ama sunucu cevap vermiyor (curl ve tarayıcı). kariyerkapisi.cbiko.gov.tr hiç çözülmüyor. Kendi tarayıcında açılıyor mu bakılmalı. |

## Şirketler: doğrulananlar

| Şirket | Kaynak | Zorluk | Bulgu |
|---|---|---|---|
| Trendyol | Lever API (`trendyol`) | Kolay | 42 ilan, staj olanlar "Internship" etiketli |
| Insider One | Lever API (`insiderone`) | Kolay | 114 ilan, 8'i Türkiye'de, 2 staj |
| Commencis | Lever API (`commencis`) | Kolay | 1 ilan |
| Udemy | Greenhouse API (`udemy`) | Kolay | 8 ilan, hepsi yurt dışı |
| Orion Innovation | Greenhouse API (`orioninnovation`) | Kolay | 59 ilan, Türkiye yok; TR ilanları başka yerde olabilir |
| İş Bankası | ik.isbank.com.tr/is-ilanlari-listesi | Kolay | Düz HTML. **Düzeltme (18.10):** MasterClass / Future Hub / Mühendis gibi başlıklar menüdeki tanıtım sayfaları, açık ilan değil. Şu an "aktif ilan bulunmamaktadır" yazıyor. Sertifika zinciri eksik, macOS güven deposu (truststore) ile okunuyor. |
| Akbank | kariyer.akbank.com/shared/advert-list | Orta | Girişsiz, 28 ilan, son başvuru tarihi var. Programlar ayrı sitede: akbankgenclikakademisi.com |
| Garanti BBVA | kariyer.garantibbva.com.tr/ilk-adiminda-garanti-bbva | Orta | Girişsiz; Tech Talent, Data MT, BT Müfettiş Yrd. (Talent Week) |
| Softtech | SuccessFactors (`softtechya`) | Orta | JavaScript ağırlıklı sayfa |
| Microsoft | apply.careers.microsoft.com (Eightfold) | Orta | Arka planda API olabilir, denenmedi |
| P&G | pgcareers.com (Phenom) | Orta | |
| PepsiCo | pepsicojobs.com (iCIMS) | Orta | |
| ASELSAN | Kendi portalı giriş istiyor | Dolaylı | Kariyer.net'te ilanları görüldü |
| HAVELSAN, HAVELSAN Radar (HTR) | Kendi portalı bulunamadı | Dolaylı | HTR ilanları Kariyer.net'te görüldü |
| Turkcell | kariyer.turkcell.com.tr giriş istiyor | Dolaylı | Youthall sayfası var (şu an ilan yok) |
| Hepsiburada | Kariyer sayfasında liste yok | Dolaylı | Kariyer.net |
| QNB | Kendi sayfası Kariyer.net'e yönlendiriyor | Dolaylı | Youthall'da UP Club programı açık |
| Yapı Kredi | İK sayfası Kariyer.net'e bağlantı veriyor | Dolaylı | |
| Intertech | Youthall | Dolaylı | InternTech / FirstTech / StartTech programları burada çıkıyor, şu an ilan yok |
| Token | Youthall | Dolaylı | T-RUN staj programı; şu an ilan yok |

## Şirketler: adres bulundu, liste henüz denenmedi

| Şirket | Adres |
|---|---|
| Getir | careers-page.com/getir-2. **18.10:** Manatal platformu; API 6 ilan dönüyor ama kariyer sayfası 404, linkler açılmıyor → eklenmedi |
| Multinet | jobs.flowq.com/company/multinet (15.12: FlowQ pano adı multinetup → multinet oldu). **18.10:** FlowQ API ile eklendi (sources/flowq.py) |
| TEB | tebkariyer.com |
| Profen | profen.com/kariyer/ekibimize-katilin |
| Doğuş Teknoloji | d-teknoloji.com.tr/tr/kariyer |
| Pegasus | flypgs.com/pegasus-hava-yollari-kariyer-ise-alim-ilanlari |
| Roketsan | roketsan.com.tr/tr/insan-kaynaklari (+ Kariyer.net) |
| Atos | atos.net/en/join-us/interns-apprentices |
| Randstad | randstad.com.tr/is-ilanlari |
| OBSS | obss.tech/en/career-development |
| Odeabank | odeabank.com.tr/hakkimizda/insan-kaynaklari |
| Ziraat | ziraatbank.com.tr/tr/bankamiz/insan-kaynaklari/ziraatli-olmak |
| Tüpraş | Liste bulunamadı; "Nextremers" genç yetenek programı haberi var |

## Şirketler: engellendi / kontrol edilmedi

| Şirket | Durum |
|---|---|
| Sahibinden | Kariyer sayfası giriş ekranına yönlendirdi |
| KoçSistem | Cloudflare; /kariyer "sayfa bulunamadı" |
| TurkNet, Şişecam, EPAM | Cloudflare, düz istek 403; tarayıcıyla bakılmadı |
| Siemens, Mindsite | Düz istekle erişilemedi |
| DenizBank, AirTies, Argela, Piworks, PIA, adesso, Coca-Cola | Ana sayfada kariyer bağlantısı bulunamadı (JS olabilir); tarayıcıyla bakılmadı |

## Sonuç: işin gerçek boyutu

1. **Youthall ayrıştırıcısı + Kariyer.net e-posta takibi** Türk şirketlerinin büyük kısmını tek başına kapsıyor (bankalar, savunma, Turkcell, Hepsiburada, Intertech, Token...).
2. **Ucuz ayrıştırıcılar:** Savunma Kariyer API'si, Coderspace HTML, Lever (3 şirket), İş Bankası HTML. Savunma Kariyer ve Coderspace özellikle staj / program / etkinlik için değerli.
3. **Tarayıcı gereken 6 site:** Akbank, Garanti, Softtech, Microsoft, P&G, PepsiCo.
4. **Kalan yaklaşık 20 şirket** henüz netleşmedi; çoğu muhtemelen Youthall / Kariyer.net'te zaten çıkıyor, bu ilk sürümden sonra ilan sayısına bakılarak karar verilebilir.

## İkinci tur ölçüm (19.12.2026)

| Şirket | Adres | Sonuç |
|---|---|---|
| Roketsan | kariyer.roketsan.com.tr/jobs | **Kolay.** Düz HTML, 16 ilan (çoğu teknisyen/mühendis), robots.txt serbest |
| Atos | jobs.atos.net/search/?locationsearch=Turkey | **Kolay.** SuccessFactors düz HTML, Türkiye'de 4 ilan |
| TEB | tebkariyer.com → group.bnpparibas/en/careers/all-job-offers/turkey | Tarayıcıda 17 ilan; düz istek Akamai 403 (bot koruması). Sayfada e-posta alarmı var |
| Pegasus | flypgs.com/pegasus-hava-yollari-kariyer-ise-alim-ilanlari | Düz HTML, şu an "takip etmeye devam edin" (açık ilan yok). Sayfa değişimi izlenebilir |
| Ziraat | ziraatbank.com.tr/tr/bankamiz/insan-kaynaklari/duyurular | Tek duyuru metni (mülakat sonuçları). Sayfa değişimi izlenebilir |
| Siemens | jobs.siemens.com (Avature) | Düz HTML iş listesi var; Türkiye filtresi bulunmalı. Youthall'dan da geliyor |
| Sahibinden | s-kariyer.com (SuccessFactors) | Liste JavaScript ile yükleniyor → tarayıcı |
| TurkNet | kariyer.turk.net | Liste JavaScript ile yükleniyor → tarayıcı |
| Şişecam | careers.sisecam.com (SuccessFactors) | Düz istek 403; Youthall'dan geliyor |
| EPAM | careers.epam.com | robots.txt /api ve ülke filtresini yasaklıyor → eklenmez |
| Profen, Doğuş Teknoloji, OBSS, Tüpraş, Odeabank | — | Kendi listeleri yok; LinkedIn / Kariyer.net'e yönlendiriyorlar |
| DenizBank, Argela, PIA, adesso, KoçSistem, Coca-Cola | — | İlanları Kariyer.net'te (KoçSistem, adesso, Coca-Cola ayrıca Youthall/Coderspace) |
| AirTies | airties.com/careers | Sayfa 404; ilanları Kariyer.net'te |
| Piworks | — | Youthall (startBIG) |
| Mindsite | — | Kendi sitesine erişilemedi |

## Tarayıcı turu (20.12.2026)

Playwright ve Chromium ile denendi. Sonuç: eklenebilen iki sitenin ikisi de tarayıcısız çalışıyor.

| Şirket | Sonuç |
|---|---|
| Akbank | Eklendi (`sources/akbank.py`). Sayfanın kullandığı ilan listesi ve ayrıntı servisi doğrudan okunuyor, 27 ilan, son başvuru tarihli. Programlar ayrı sitede (akbankgenclikakademisi.com), bakılmadı. |
| Sahibinden | Eklendi (`sources/sahibinden.py`). s-kariyer.com düz HTML, 12 ilan. |
| Garanti BBVA | Eklenmedi: robots.txt arama motorları dışındaki tüm erişimi yasaklıyor. |
| Softtech | Eklenmedi: robots.txt `Disallow: /`. |
| Microsoft | Eklenmedi: robots.txt `Disallow: /`; Türkiye'de açık ilan da yok. |
| PepsiCo | Eklenmedi: sayfa tarayıcıda da yüklenmedi (zaman aşımı). |
| TurkNet | Şu an açık ilan yok ("Aktif iş ilanı bulunamadı"); ilan yapısı görülemediği için okuyucu yazılmadı. Sayfa tarayıcısız açılıyor. |
| Siemens | Eski portal kapanmış, yeni portal bulunmalı. Youthall'dan geliyor. |

## Program ve etkinlik turu (20.12.2026)

| Kaynak | Durum |
|---|---|
| Youthall Etkinlikler (`/tr/etkinlikler/tumu`) | Eklendi (`youthall_etkinlik`): zirveler, kariyer günleri, akademiler, yarışmalar |
| Youthall Yetenek Programları | Ayrı kaynak gerekmedi: program sayfası rehber; başvuru açılınca ilan sayfasına yönlendiriyor, o ilan da İş İlanları listesine düşüyor |
| Turkcell (kariyerim.turkcell.com.tr) | Program sayfaları eklendi (`turkcell`: Genç Yetenek, Talent Camp, GNÇYTNK Staj). Açık pozisyon tablosu `/_layouts/` altından geliyor, robots.txt yasaklıyor, okunmuyor |
