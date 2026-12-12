# Simülasyon Aşaması Denetim Raporu

**Tarih:** 12 Aralık 2026 · **Denetlenen sürüm:** `adf5d53` (main, origin/main ile eşit) · **Ortam:** SUMO 1.28.0, Python 3.13.3, Windows 11

**Yöntem.** Bu rapor bir denetim raporudur. Projedeki hiçbir dosya değiştirilmedi, silinmedi ya da yeniden üretilmedi.
Projede oluşturulan tek dosya bu rapordur. Bütün testler projenin geçici bir kopyasında çalıştırıldı (dosya tarihleri
korunarak). Testlerden sonra `git status` temizdi. Kopyadaki rota, sinyal ve senaryo dosyalarının MD5 özetleri test
öncesiyle aynı kaldı.

**Durum etiketleri:** **TAMAMLANDI** · **KISMEN TAMAMLANDI** · **EKSİK** · **TEST EDİLMEDİ**

**Kaynak belgeler:**
- `hocanin_isterleri/26_27Guz_YazLab_I_Proje_II_Dokuman.pdf` (esas belge, aşağıda "PDF §n")
- `hocanin_isterleri/proje2-1.jpeg` (mimari görseli, "Görsel 1")
- `hocanin_isterleri/proje2-2.jpeg` (senaryolar ve algoritmalar, "Görsel 2")

---

## 1. Hocanın gerçek proje isterleri

Proje yalnızca bir simülasyon değildir. PDF §1'e göre istenen ürün, gerçek zamanlı veri akışıyla trafik durumunu
izleyen, **eşik tabanlı** olarak sinyal planı seçen ve bu kararı SUMO'ya geri besleyen, Docker Compose ile
çalışan bir **prototip sistemdir**. PDF §2 makine öğrenmesini ve pekiştirmeli öğrenmeyi açıkça dışarıda bırakır.

| # | İster | Belgedeki ifade (kaynak) | Projedeki karşılığı | Durum |
|---|---|---|---|---|
| 1 | Gerçek konumdan yol ağı | "gerçek bir konumdan seçilmiş … tercihen OpenStreetMap" (PDF §3) | Adapazarı, Milli Egemenlik Cd.; ham OSM `haritalar/secilen_bolge/adapazari_uc_kavsak.osm.xml` | **TAMAMLANDI** |
| 2 | Birbirini etkileyen en az 3 bağlantılı sinyalize kavşak | "trafik akışı açısından birbirini etkileyen en az üç bağlantılı sinyalize kavşak" (PDF §3) | K1, K2, K3 aynı caddede ardışık; `dogrula.py` kontrol 2–3 GEÇTİ | **TAMAMLANDI** |
| 3 | Normal trafik senaryosu | "en az bir normal trafik durumu" (PDF §3) | S1 | **TAMAMLANDI** |
| 4 | İki yoğunluk/bozulma senaryosu | "ani talep artışı, yan yoldan yüksek katılım, tek şerit kapasite azalması veya belirli bir kavşakta biriken kuyruk" (PDF §3) | S2 (talep artışı + yan yol katılımı), S3 (tek şerit kapatma) | **TAMAMLANDI** (ölçüm uyarısı için bkz. §4 ve §8) |
| 5 | Senaryolar aynı ağda | "Senaryolar aynı ağ üzerinde" (PDF §3) | Üç `.sumocfg` de `adapazari_uc_kavsak_sade.net.xml` kullanıyor | **TAMAMLANDI** |
| 6 | Sabit zamanlı kontrol | PDF §7 (i), Görsel 2 | `simulasyon/trafik_isiklari/sabit_zamanli.add.xml` | **TAMAMLANDI** |
| 7 | Eşik tabanlı adaptif kontrol | PDF §2, §4, §5, §7 (ii) | Kod yok, alternatif plan yok | **EKSİK** |
| 8 | En az 3 tohumla tekrarlanabilir deney, ortalama ile raporlama | "Her senaryo farklı rastgele tohumlarla en az üç kez" (PDF §7) | Tohumlar 42/43/44, yalnızca **sabit zamanlı** kontrolde | **KISMEN TAMAMLANDI** |
| 9 | Trafik performans metrikleri | Bekleme, kuyruk, seyahat süresi, throughput, hız, duruş (PDF §8) | `betikler/sonuclari_ozetle.py` | **KISMEN TAMAMLANDI** (giriş gecikmesi eksik, bkz. §8) |
| 10 | Gerçek zamanlı veri akışı ve servis mimarisi | TraCI → Python üretici → Kafka → Spark → karar servisi → SUMO (PDF §4, §5) | Yok | **EKSİK** |
| 11 | Dashboard ve sistem gecikmesi ölçümü | "en az üç kavşağın anlık durumu, seçili sinyal planı, kuyruk/bekleme … zaman çizelgesi"; "uçtan uca gecikme kayıt altına alınmalı" (PDF §7, §8) | Yok | **EKSİK** |
| 12 | README, GitHub, başka bilgisayarda çalışma, tek Docker Compose komutu | PDF §9, §11 | README ve GitHub var. Docker yok. Başka makinede denenmedi. | **KISMEN TAMAMLANDI** |

**Belgeler arasındaki tutarsızlıklar (hocaya sorulmalı):**
- Görsel 2'de MADQN, QMIX ve MAPPO "kullanılacak kontrol algoritmaları" arasında yer alıyor. PDF §2 ise "makine öğrenmesi veya pekiştirmeli öğrenme kullanmadan" diyor.
- Görsel 2'de değerlendirme metrikleri arasında CO₂ emisyonu var, PDF §8'de yok. Proje CO₂'yi zaten hesaplıyor.
- PDF esas alınırsa zorunlu olan karşılaştırma sabit zamanlı ve eşik tabanlı kontroldür.

## 2. Mevcut harita ve kavşakların durumu

| Soru | Cevap | Kanıt |
|---|---|---|
| Bölge | Sakarya / Adapazarı merkez, Milli Egemenlik Caddesi (Gökçe Sk. – Maliye Cd. – Zübeyde Hanım Cd.) | `yapilandirma/ayarlar.yaml` → `harita.bolge_adi` |
| OSM kaynağı | `haritalar/secilen_bolge/adapazari_uc_kavsak.osm.xml` (Overpass, osm_base 2026-12-11T12:46:36Z). Kırpılmış hali: `adapazari_uc_kavsak_kirpilmis.osm.xml` | `harita_bilgisi.md` "Kaynak ve kapsam" |
| SUMO ağı | Önce tam ağ (`adapazari_uc_kavsak.net.xml`, 170 kenar, `ag_olustur.py`), sonra simülasyon ağı (`adapazari_uc_kavsak_sade.net.xml`, 44 kenar, 37 düğüm, 4.1 km eksen, `ag_sadelestir.py`). Yol tipleri `sehir_ici_yol_tipleri.typ.xml`, binalar `adapazari_uc_kavsak.poly.xml` | `sonuclar/ag_sadelestirme_raporu.md` §1 |
| K1–K3 bağlı mı? | Evet. K1→K2 304 m, K2→K3 339 m, K3→K2 323 m, K2→K1 287 m. Aralarında başka sinyal yok. | `dogrula.py` kontrol 3 (bu denetimde yeniden çalıştırıldı, GEÇTİ) |
| Üçü de sinyalize mi? | Evet. Ağda tam 3 `traffic_light` düğümü var. Her birinin 60 m içinde OSM `highway=traffic_signals` düğümü bulunuyor (K1: 2, K2: 4, K3: 4). | `dogrula.py` kontrol 2; `osm_dogrula.py` §5 |
| Geometri uyumu | Düğüm konumları OSM ile ortanca 0.01 m, en büyük 0.01 m fark | `sonuclar/osm_dogrulama_raporu.md` §2 |
| Yapay ekleme/çıkarma | **Yeni yol, bağlantı ya da sinyal eklenmedi** (88 bağlantının hepsi tam ağdakiyle aynı, `ag_sadelestir.py` GEÇTİ). **Yapılan müdahaleler:** (a) mahalle sokakları çıkarıldı (170 → 44 kenar); (b) K3'ün 4 OSM düğümü tek kavşakta birleştirildi; (c) sinyalli kavşaklarda U dönüşleri kaldırıldı (OSM'de yasak kaydı yok; modelleme varsayımı); (d) Erbakan Blv. için tek şerit varsayıldı (OSM'de şerit etiketi yok); (e) dönüş şeritleri netconvert tahmini (`turn:lanes` yok). | `harita_bilgisi.md`; README "Bilinen sınırlamalar"; `haritalar/secilen_bolge/ara_ciktilar/*.con.xml, *.nod.xml` |
| Şerit dağılımı | 44 kenarın 30'u 2 şeritli, 14'ü 1 şeritli. Düğümler: 18 öncelikli, 4 sağdan gelen öncelikli, 12 çıkmaz uç, 3 trafik ışığı | Ağ dosyasının bu denetimde ayrıştırılması |
| Harita yeterli mi? | Senaryolar ve adaptif karşılaştırma için **yeterli**. Sınırlaması: sade ağda alternatif güzergâh yok. Bu durum, tam yol kapatma senaryosunu (§6) ve S3'teki giriş kuyruğunu (§4) doğrudan etkiliyor. | §4, §6 |

**Kollar ve şeritler** (`haritalar/secilen_bolge/harita_bilgisi.md`):

| Kavşak | Giriş kolu (kenar, şerit) | Çıkış kolu (kenar, şerit) | Sinyal bağlantısı |
|---|---|---|---|
| **K1** MEC × Gökçe Sk. | MEC kuzeydoğu `491330753#0` (2), MEC K2'den `491330757#2` (2), Gökçe Sk. `1475093417#3` (2) | MEC → K2 `491330753#1` (2), MEC kuzeydoğu `491292367#0` (2), adsız kuzey sokak `140817759#1` (1) | 9 |
| **K2** MEC × Maliye × Harmanlık | MEC K1'den `491330753#1` (2), MEC K3'ten `140007532#5` (2), Maliye `672324862#2` (2), Harmanlık `677773132` (1) | MEC → K3 `140007548#0` (2), MEC → K1 `491330757#0` (2), Maliye `140119082#0` (2), Harmanlık `491330758` (1) | 15 |
| **K3** MEC × Zübeyde Hanım × Erbakan | MEC K2'den `140007548#0` (2), MEC güneybatı `89795741#2` (2), Zübeyde doğu `140007524#3` (2), Zübeyde batı `140007545#3` (2), Erbakan `326231525#0` (1) | MEC → K2 `140007532#0` (2), MEC güneybatı `140007548#3` (2), Erbakan `326231520#0` (1) | 14 |

Zübeyde Hanım Cd.'nin iki taşıt yolu OSM'de yalnızca kavşağa doğru tek yöndür. Bu yüzden K3'te Zübeyde çıkışı yoktur.
Bu durum OSM verisine uygundur.

## 3. Trafik ışıkları ve sinyal süreleri

**Planın tanımlandığı yer:** `yapilandirma/ayarlar.yaml` → `sinyal.planlar`. Planda yalnızca yeşil bağlantı kümeleri
ve süreler yazılıdır. `betikler/sinyal_planlari_olustur.py` buna 3 s sarı ve 2 s güvenlik (tümü kırmızı) geçişlerini
ekler, planı ağın çatışma matrisine göre doğrular ve `simulasyon/trafik_isiklari/sabit_zamanli.add.xml` dosyasını
yazar. Bu dosya her `.sumocfg` içinde `additional-files` ile yüklenir.

Ortak özellikler: üç kavşakta da `type="static"`, `programID="sabit_zamanli"`, döngü **100 s**. Ofsetler K1 12 s,
K2 18 s, K3 0 s; amaç kuzeydoğu yönünde yeşil dalga. İzinli (`g`) sol dönüş yoktur, sol dönüşler korumalı fazda geçer.

### K1 (TLS `K1`, 9 faz = 3 ana faz)
| Faz | Süre | Durum | Geçiş hakkı alan yaklaşım |
|---|---|---|---|
| 0 | 23 | `rrrrrrGGG` | Gökçe Sk. (sağ, düz, sol: 6, 7, 8) |
| 1–2 | 3 + 2 | `rrrrrryyy` → `rrrrrrrrr` | sarı → tümü kırmızı |
| 3 | 12 | `GGGrrrrrr` | MEC kuzeydoğu kolu düz + korumalı sol (0, 1, 2) |
| 4–5 | 3 + 2 | `GGyrrrrrr` → `GGrrrrrrr` | sol biter, düz devam eder |
| 6 | 50 | `GGrGGGrrr` | MEC iki yön düz + K2'den gelen sağ (0, 1, 3, 4, 5) |
| 7–8 | 3 + 2 | `yyryyyrrr` → `rrrrrrrrr` | sarı → tümü kırmızı |

### K2 (TLS `K2`, 15 faz = 5 ana faz)
| Faz | Süre | Geçiş hakkı alan yaklaşım (linkIndex) |
|---|---|---|
| 0 | 7 | MEC K1'den gelen: düz + korumalı sol + sağ (0–3), Harmanlık sağ (4) |
| 3 | 27 | MEC iki yön düz + sağlar (0, 1, 2, 8, 9, 10) |
| 6 | 18 | MEC K3'ten gelen: düz + korumalı sol + sağ (8–11), Maliye sağ (12) |
| 9 | 7 | Harmanlık Sk. tüm hareketler (4–7), Maliye sağ (12) |
| 12 | 16 | Maliye Cd. tüm hareketler (12–14), MEC K1'den Maliye'ye sağ (0) |

Her ana fazdan sonra 3 s sarı ve 2 s güvenlik geçişi gelir. Bu iki fazda bir sonraki fazda da yeşil kalan bağlantılar `G` olarak sürer.

### K3 (TLS `K3`, 15 faz = 5 ana faz)
| Faz | Süre | Geçiş hakkı alan yaklaşım (linkIndex) |
|---|---|---|
| 0 | 28 | MEC iki yön düz + K2'den gelen sağ (0, 1, 2, 9, 10) |
| 3 | 10 | MEC güneybatı kolu düz + korumalı sol (9, 10, 11), Erbakan sağ (12) |
| 6 | 12 | Zübeyde Hanım doğu taşıt yolu (3, 4, 5), Erbakan sağ (12) |
| 9 | 9 | Zübeyde Hanım batı taşıt yolu (6, 7, 8), Erbakan sağ (12) |
| 12 | 16 | Erbakan Blv. (12, 13), uyumlu sağlar (0, 3) |

Faz sürelerinin toplamı: K1 23+12+50+3×5 = 100 s; K2 7+27+18+7+16+5×5 = 100 s; K3 28+10+12+9+16+5×5 = 100 s.

### A / B / C ayrımı

| | Durum | Kanıt |
|---|---|---|
| **A) Mevcut sabit zamanlı plan** | **TAMAMLANDI.** Plan çakışmasız, sarı ve güvenlik geçişleri var, bütün fazlar simülasyonda görüldü, kırmızıda giriş 0, çarpışma 0. | `sabit_zamanli.add.xml`; bu denetimde `dogrula.py` 4a/4b/6a/6b GEÇTİ; `sinyal_dogrula.py` S1–S3 "Toplam sorun: 0" |
| **B) Adaptif kontrol için alternatif planlar** | **EKSİK.** YAML'da her kavşak için tek plan var (`program_kimligi: sabit_zamanli`). Ağ dosyasında netconvert'in otomatik yazdığı `programID="0"` planı da bulunuyor (`adapazari_uc_kavsak_sade.net.xml` satır 619, 626, 635). Bu plan **tasarlanmış bir alternatif değildir** ve çakışma doğrulamasından geçirilmemiştir; adaptif kontrolde kullanılmamalıdır. | TraCI sondası: `getAllProgramLogics` → `['0', 'sabit_zamanli']` |
| **C) Çalışan adaptif kontrol** | **EKSİK.** Depoda `setProgram`, `setPhase`, `setPhaseDuration` ya da `setRedYellowGreenState` çağrısı yok. TraCI yalnızca **okuma ve doğrulama** için kullanılıyor (`dogrula.py`, `sinyal_dogrula.py`). | Bütün `betikler/*.py` dosyalarında grep: eşleşme yok |

Programı değiştirme **imkânı** ise mevcuttur. Bu denetimdeki TraCI sondası şunları başarıyla yaptı:
- `setPhaseDuration("K2", 60)` çağrısı kalan süreyi 59 s yaptı (bir adım geçmişti).
- `setProgram("K2", "0")` ve ardından `setProgram("K2", "sabit_zamanli")` çağrıları çalıştı; etkin program değişti.

## 4. S1, S2 ve S3 senaryolarının teknik karşılaştırması

Kaynaklar:
- `yapilandirma/ayarlar.yaml` (`talep`, `senaryolar`)
- `betikler/talep_olustur.py`, `betikler/senaryo_hazirla.py`
- `simulasyon/senaryolar/*/*.sumocfg`, `simulasyon/rotalar/*/*_t4x.rou.xml`
- `simulasyon/senaryolar/S3_kapasite_azalmasi/serit_kapatma.add.xml`

Araç sayıları rota dosyalarından sayıldı.

| Özellik | S1 | S2 | S3 |
|---|---|---|---|
| Senaryonun amacı | Baz durum: normal talep | Zirve etkisi: birkaç girişte ani talep artışı ve Gökçe Sk.'tan yüksek yan yol katılımı | Yerel kapasite azalması: K3 yaklaşımında tek şerit kapalı (yol çalışması) |
| Trafik yoğunluğu | Ana akışlar ~2020 + yan yol 120 + arka plan ~90 ≈ 2200 araç/sa | 600–2700 s arası: MEC_GB ×1.6, MEC_KD ×1.4, Maliye ×1.6, Zübeyde D ×1.4 (2700–3600 s arası ×1.1–1.3). Gökçe yan yolu ×3. Genel ×1.05. | S1 ile aynı |
| Toplam araç (t42 / t43 / t44) | 2175 / 2261 / 2245 | 3151 / 3217 / 3162 | 2175 / 2261 / 2245 (S1 rotalarıyla **bayt düzeyinde aynı**; yalnızca yorum satırı farklı) |
| Araç giriş noktaları | 7 tanımlı giriş: MEC_KD, MEC_GB, ZUBEYDE_D, ZUBEYDE_B, ERBAKAN, MALIYE, GOKCE. Arka plan araçlarıyla birlikte 27 farklı başlangıç kenarı. | Aynı | Aynı |
| Araç türleri | binek, hafif_ticari, agir_vasita (`simulasyon/araclar/arac_tipleri.add.xml`) | Aynı | Aynı |
| Tür oranları | Ana akışta 0.80 / 0.13 / 0.07; arka planda 0.88 / 0.12 / 0. t42 gerçekleşen: 1766 / 262 / 147 | t42 gerçekleşen: 2509 / 410 / 232 | S1 ile aynı |
| Rota yapısı | Giriş → hedef olasılık tablosu (`talep.akislar.hedefler`). Rotalar duarouter ile en kısa süreye göre hesaplanıyor. Yan yol araçları `via` ile Gökçe Sk.'tan geçiyor. Arka plan araçları tam ağdan izdüşürülüyor. Dinamik yeniden rotalama kapalı (0.0). | Aynı yapı | Aynı. Kapatma döneminde yola çıkanların rotası kapatmalı ağ kopyasında hesaplanıyor, ama alternatif yol olmadığı için sonuç S1 ile aynı çıkıyor. |
| Simülasyon süresi | Talep 0–3600 s, bitiş 4500 s, ısınma 300 s, adım 1 s | Aynı | Aynı |
| Yoğunluğun oluşturulma yöntemi | Tohumlu, parçalı sabit hızlı Poisson süreci (thinning yöntemi) | Aynı süreç; giriş bazında zaman pencereli çarpanlar ve yan yol çarpanı | Talep değişmiyor; kapasite azaltılıyor |
| Yol/şerit kapasitesine müdahale | Yok | Yok | `rerouter` + `closingLaneReroute disallow="all"`: `89795741#1_0` ve `89795741#2_0` (MEC kuzeydoğu yönü, K3'e son ~188 m, sağ şerit), 600–3600 s. Açık şeride `variableSpeedSign` ile 30 km/sa sınırı. |
| Trafik ışığı kontrolü | Sabit zamanlı (`sabit_zamanli`) | Sabit zamanlı | Sabit zamanlı |

### Sorulara cevaplar

- **S1 normal trafiği temsil ediyor mu?** Evet, makul bir baz senaryodur. 3 tohum ortalaması: bekleme 59.4 s, hız 24.3 km/sa,
  tamamlanma %100, ışınlanma 0. Ancak "tamamen akıcı" değildir: K3 ortalama kuyruğu 19.2 araçtır ve t43'te tepe kuyruk
  149 m ile detektör sınırına yaklaşır. **K3 S1'de bile doygunluğa yakındır.** Bu durum adaptif kontrol için iyileştirme
  alanı bırakır, ancak raporda böyle belirtilmelidir. (`sonuclar/metrik_ozeti.csv`)
- **S2 yan yoldan yüksek katılım oluşturuyor mu?** Evet. Gökçe Sk. yan yol akışı ×3: t42'de 109 → 303 araç
  (`yanyol_GOKCE_*` kimlikli araçlar). Bu talep doğrudan **belirli bir giriş koluna** verilmiştir, toplam sayıya
  dağıtılmamıştır.
- **S2'de yalnızca toplam mı arttı?** Hayır. Artış giriş bazındadır: t42'de MEC_GB 654 → 986, Maliye 255 → 371,
  MEC_KD 628 → 848, Zübeyde D 181 → 244. Zübeyde B ve Erbakan yalnızca genel ×1.05 çarpanını alır.
  **Not:** PDF'teki "belirli bir yönde" artış tek yön çağrıştırır. S2'de artış dört girişte aynı anda olur ve yan yol
  katılımıyla birleşiktir. Bu yüzden iki etkinin payı ayrı ayrı ölçülemez. Hocanın "kurgulanabilir" ifadesi buna izin
  verir; yine de sunumda açıkça söylenmelidir.
- **S3'te tek şerit kapasitesi azaltılıyor mu?** Evet. Yöntem **şerit kapatma**dır (`closingLaneReroute`). Ağdaki
  şerit sayısı değiştirilmez. Kapatma ve hız sınırı çalışma anında, ek dosyayla uygulanır.
- **Etkilenen kavşak ve kol:** K3'ün MEC güneybatı yaklaşımı. Bu yaklaşım MEC_GB girişinden kuzeydoğuya giden akıştır.
- **⚠ Önemli ölçüm bulgusu:** Kapatılan `89795741#1` kenarı aynı zamanda MEC_GB **araç giriş (insertion) kenarıdır**.
  Kapatma sırasında araçlar ağa giremez ve SUMO'nun giriş kuyruğunda, yani ağın dışında bekler. Bu denetimde ölçülen
  değerler (`tripinfo.xml` → `departDelay`):

  | | S1 | S2 | S3 |
  |---|---|---|---|
  | Ortalama giriş gecikmesi (t42 / t43 / t44) | 0.5 / 0.6 / 0.6 s | 95.5 / 92.0 / 88.1 s | **143.6 / 174.0 / 214.7 s** |
  | Simülasyon bitene kadar ağa hiç giremeyen araç | 0 / 0 / 0 | 0 / 43 / 101 | 0 / 9 / 33 |
  | Bitişte (4500 s) hâlâ ağda olan araç | 0 / 0 / 0 | 34 / 44 / 43 | 18 / 44 / 35 |

  Projenin raporladığı bekleme ve seyahat süresi (`sonuclari_ozetle.py`) **giriş gecikmesini içermez**. Örneğin S3'ün
  raporlanan ortalama beklemesi 78.5 s'dir, ama araç başına ortalama 144–215 s'lik ek gecikme ağ dışında gizli kalır.
  S3'ün etkisinin büyük kısmı ölçülmeyen bölgede oluşur. README'deki "Araç sayısı" satırı (S2: 3129, S3: 2213) da talep
  değil, **ağa girebilen** araç sayısıdır. `dogrula.py` kontrol 8'deki "yolculuk talebi S1 ile aynı (2175 / 2175)"
  ifadesi yalnızca tohum 42 için doğrudur.
- **Bir yolun tamamen kapatılması mümkün mü?** Mevcut sistemde **özellik olarak yok**. `senaryo_hazirla.py` yalnızca
  `seritler` listesini kapatır. Bir istisna var: besleyici bir sokağın bütün bağlantıları kapalı şeride gidiyorsa o sokak
  `closingReroute` ile kendiliğinden kapanır. MEC'de bu olmadı.
- **Hangi SUMO mekanizmaları kullanılabilir?**
  - `rerouter` içinde `closingReroute` (bütün kenar) veya `closingLaneReroute` (tek şerit), zaman aralıklı.
  - TraCI: `traci.lane.setDisallowed(...)` ve `traci.lane.setMaxSpeed(...)`. `lane.setDisallowed` bu denetimde çalışma anında denendi ve çalıştı.
  - `variableSpeedSign` ile hız düşürme.
  - Belirli bir noktada duran araç (`stop`) ile geçici tıkanma.

  **Sade ağda alternatif güzergâh olmadığı için** MEC'in bir kesimini tamamen kapatmak araçları kilitler ve ışınlanmaya
  yol açar. Tam kapatma ancak yan kollarda (ör. Harmanlık Sk.) ve rotalar kapatmaya göre yeniden üretilerek anlamlı olur.
- **Şu an uygulanmış olan:** zaman aralıklı tek şerit kapatma ve hız sınırı (S3). Tam yol kapatma **yalnızca ileride
  eklenebilir**.

### Hocanın örnek senaryolarıyla birebir karşılaştırma

| Hocanın örneği (kaynak) | Karşılayan senaryo | Değerlendirme |
|---|---|---|
| Belirli bir yönde ani talep artışı (PDF §3); "ana yönde ani artış, zirve saat" (Görsel 2, S2) | S2: MEC_GB ×1.6, MEC_KD ×1.4 (600–2700 s) | **TAMAMLANDI.** Artış tek yönle sınırlı değil, çok yönlü. |
| Yan yoldan yüksek katılım (PDF §3; Görsel 2, S3 seçeneği) | S2: Gökçe Sk. ×3 | **TAMAMLANDI.** S2 içinde talep artışıyla birleşik olduğu için etkisi ayrıca ölçülemiyor. |
| Tek şerit kapasite azalması (PDF §3); "şerit kapanması" (Görsel 2, S3) | S3 | **TAMAMLANDI.** Ölçümde giriş gecikmesi eksik (yukarıda). |
| Belirli bir kavşakta biriken kuyruk (PDF §3) | Ayrı bir senaryo yok. S3 dolaylı olarak K3'te kuyruk oluşturuyor (16.1 → 23.6 araç, t42). | Bu örnek PDF'te seçenek olarak geçiyor; zorunlu değil. |

## 5. Araç sayısı ve trafik girdilerini değiştirme imkânları

Değişiklikten sonra `senaryo_calistir.py` rotaları kendiliğinden yeniden üretir. Bunun mekanizması `talep_olustur.rota_guncel`
fonksiyonudur: YAML, ağ veya araç tipi dosyası rotadan yeniyse rota yenilenir. GUI başlatıcıları ise yalnızca tohum 42
rotasını kullanır; GUI'nin güncellenmesi için `python betikler/senaryo_hazirla.py` ayrıca çalıştırılmalıdır.

| # | Değişiklik | Şu an destekleniyor mu? | Nereden? | Python değişikliği gerekir mi? | Uygulanmamışsa nasıl yapılır? |
|---|---|---|---|---|---|
| 1 | Toplam araç sayısı | **Evet** | `talep.akislar[].arac_saat`, `yan_yol_akisi.arac_saat`, `arka_plan.arac_saat`, `senaryolar.Sx.genel_carpan` | Hayır | — |
| 2 | Belirli girişten daha çok araç | **Evet** | `senaryolar.Sx.giris_carpanlari.<GİRİŞ>` | Hayır | — |
| 3 | Geliş sıklığı | **Evet** (Poisson hızı = araç/sa) | `arac_saat` | Dağılım türünü (sabit aralık, düzgün dağılım vb.) değiştirmek için evet | `poisson_gelisler` yerine YAML'dan seçilen bir geliş modeli |
| 4 | Araç türü oranları | **Evet** | `arac_karisimi`, `arka_plan_karisimi` (bütün senaryolar için ortak) | Yeni bir tür için `arac_tipleri.add.xml` düzenlenmeli; senaryoya özel oran için Python değişmeli | Senaryo bloğuna `arac_karisimi` geçersiz kılma alanı eklemek |
| 5 | Belirli kolda ani artış | **Evet** | `giris_carpanlari: [[baş, son, çarpan], …]` | Hayır | — |
| 6 | Şerit veya yolu geçici kapatma | **Şerit: evet. Yol: hayır.** | `senaryolar.Sx.serit_kapatma` (seritler, baslangic, bitis) | Tam yol kapatma ve senaryo başına birden çok kapatma için evet (`serit_kapatma` tek bir sözlük) | `closingReroute` desteği ve kapatma listesi (§4) |
| 7 | Kapasite azaltma | **Kısmen** | Şerit kapatma + `hiz_siniri_kmh` | Kalıcı şerit sayısı azaltma ya da yalnızca hız düşürme için evet | Yalnız VSS içeren bir kapatma tipi; TraCI `lane.setMaxSpeed` |
| 8 | Belirli kavşakta kuyruk | **Dolaylı** | Giriş çarpanları veya kapatmalar ile | Doğrudan bir parametre yok | Kavşak çıkışında `stop` ile geçici tıkanma ya da çıkış kolunda kapasite azaltma |
| 9 | Simülasyon süresi | **Evet** | `simulasyon.talep_suresi`, `bitis`, `isinma_suresi` | Hayır | S2 pencereleri ve S3 başlangıç/bitiş saniyeleri mutlak değerdir; süre değişince elle uyarlanmalıdır |
| 10 | Işık süreleri | **Evet** (çevrimdışı) | `sinyal.planlar.Kx.fazlar[].sure`, `ofset`, `sari_sure`, `tum_kirmizi_sure`, ardından `python betikler/sinyal_planlari_olustur.py` (çakışma doğrulaması dahil) | Çalışma anında değiştirmek için evet (TraCI) | Bkz. §7 |
| 11 | Yeni senaryo | **Kısmen** | YAML `senaryolar` altına yeni blok | **Evet.** Senaryo adları kodda sabit: `senaryo_calistir.py` (`choices=["S1","S2","S3","hepsi"]` ve `["S1","S2","S3"]`), `talep_olustur.py` (`choices`), `dogrula.py` (`s1, s2, s3` ve `renk` sözlüğü) | Senaryo listesini `ay["senaryolar"]` üzerinden okumak |

**Merkezi yapılandırma değerlendirmesi:** **KISMEN TAMAMLANDI.** Harita, kavşaklar, sinyal planları, talep,
senaryolar, süreler ve tohumlar tek bir `yapilandirma/ayarlar.yaml` dosyasında. Bu, PDF §4'teki "parametreler kod
içine gömülmemeli" isterine büyük ölçüde uyar. Koda gömülü kalanlar:
- senaryo adları (yukarıda);
- `arac_tipleri.add.xml` ve `sabit_zamanli.add.xml` yolları;
- `dogrula.py` içindeki başarı eşikleri (×1.5, ×1.2);
- yeniden rotalama periyodu (60 s, `senaryo_hazirla.py`).

**Belge tutarsızlığı:** YAML'daki S2 yorumu "Gökçe Sk. katılımı 100 → 300 araç/saat" diyor. Baz değer 120 olduğu için
doğrusu 120 → 360 araç/sa olmalı.

## 6. Yol/şerit kapatma ve kapasite azaltma özellikleri

| Özellik | Durum | Kanıt |
|---|---|---|
| Zaman aralıklı tek şerit kapatma | **TAMAMLANDI** | `serit_kapatma.add.xml` (`closingLaneReroute`, 600–3600 s). `dogrula.py` kontrol 8 GEÇTİ. |
| Çalışma bölgesinde hız sınırı | **TAMAMLANDI** | `variableSpeedSign` `S3_calisma_bolgesi_hiz`, 8.33 m/s |
| Kapatmayı bilerek rota seçimi | **TAMAMLANDI** (sade ağda etkisiz) | `talep_olustur.kapatmali_ag`. S3 rotaları S1 ile aynı çıkıyor. |
| Tam yol (kenar) kapatma | **EKSİK** | Kodda yalnızca besleyici sokak için otomatik `closingReroute` var |
| Senaryo başına birden çok kapatma | **EKSİK** | `serit_kapatma` tek bir sözlük |
| Çalışma anında (TraCI ile) kapatma | **EKSİK** (mekanizma çalışıyor, projede kullanılmıyor) | Sonda: `lane.setDisallowed` başarılı |
| Kapasite azalmasının tam ölçümü | **KISMEN TAMAMLANDI** | Giriş gecikmesi ölçülmüyor (§4) |

## 7. Sabit zamanlı ve adaptif kontrolün mevcut durumu

| Koşu | Var mı? | Tohumlar | Kanıt |
|---|---|---|---|
| S1 + Sabit zamanlı | **Var** | 42, 43, 44 | `sonuclar/metrik_ozeti.csv`; bu denetimde yeniden üretildi, birebir aynı |
| S1 + Adaptif | **Yok** | — | Adaptif kod yok |
| S2 + Sabit zamanlı | **Var** | 42, 43, 44 | Aynı |
| S2 + Adaptif | **Yok** | — | — |
| S3 + Sabit zamanlı | **Var** | 42, 43, 44 | Aynı |
| S3 + Adaptif | **Yok** | — | — |

Altı koşu grubundan **3'ü** var; adaptif tarafın **0/3**'ü var. PDF §8'deki "sabit ve adaptif arasındaki yüzde
değişim/iyileşme" bu nedenle hesaplanamıyor.

**Adil karşılaştırma için altyapı hazırlığı:**

| Koşul (PDF §7) | Hazır mı? | Açıklama |
|---|---|---|
| Aynı yol ağı | **Evet** | Bütün koşular `adapazari_uc_kavsak_sade.net.xml` kullanıyor |
| Aynı rota dosyaları | **Evet** | 9 rota dosyası depoda. Bu denetimde 3'ü yeniden üretildi ve **bayt bayt aynı** çıktı. |
| Aynı talep | **Evet** | Rota dosyası sabit, dinamik yeniden rotalama kapalı |
| Aynı süre | **Evet** | `bitis: 4500` |
| Aynı başlangıç koşulları | **Evet** (ön şartla) | Aynı `--seed`, boş ağ, aynı ek dosyalar. Adaptif koşu da aynı tohumla ve aynı ek dosyalarla başlatılmalı. Sabit koşuda program dışarıdan değiştirilmediği için başlangıç fazları ve ofsetler aynı kalır. |
| Kontrol yöntemini seçen parametre | **Hayır** | `senaryo_calistir.py` dosyasında `--kontrol` seçeneği yok. Çıktı klasörü `sonuclar/<senaryo>/t<tohum>` olduğu için adaptif koşular sabit koşuların üzerine yazar. |

**Mevcut 3 tohumlu testler neyi doğruluyor?** Bunlar **yalnızca sabit zamanlı kontrolde senaryo tekrarlarıdır**.
Senaryo sonuçlarının tohuma göre ne kadar değiştiğini gösterir (ör. S1 bekleme 59.4 ± 7.7 s). Sabit zamanlı ve adaptif
kontrolü karşılaştıran bir test **değildir**.

## 8. Trafik metrikleri ve veri toplama

Kayıt yöntemi: koşu sonunda dosyaya yazılır (çevrimdışı). Kaynak dosyalar `sonuclar/<senaryo>/t<tohum>/` altında
`tripinfo.xml`, `e2_kuyruk.xml` (60 s periyot), `istatistik.xml` ve `ozet.xml`. Özetleyen betik
`betikler/sonuclari_ozetle.py`, raporlar `metrik_ozeti.csv` ve `senaryo_karsilastirma.md`.

| Metrik | Durum | Nerede üretiliyor / tutuluyor |
|---|---|---|
| Araç sayısı | **KISMEN TAMAMLANDI** | `tripinfo_ozeti.arac_sayisi`. Ağa giremeyen araçlar sayılmıyor (§4). |
| Ortalama bekleme süresi | **KISMEN TAMAMLANDI** | `tripinfo@waitingTime`. Giriş gecikmesi (`departDelay`) ve zaman kaybı (`timeLoss`) dahil değil. |
| Ortalama kuyruk uzunluğu (kavşak bazında) | **TAMAMLANDI** (150 m sınırıyla) | E2 `jamLengthInVehiclesSum` → `Kx_ort_kuyruk`, `Kx_max_kuyruk_m`. S2 ve S3'te tepe değer sürekli 150 m'de kalıyor. |
| Ortalama hız | **TAMAMLANDI** (ağ geneli) / **KISMEN** (kavşak) | Ağ: `routeLength/duration`. Kavşak: E2 `meanSpeed` hesaplanıyor (`e2_ozeti.ort_hiz_kmh`) ama CSV'ye ve raporlara **yazılmıyor**. |
| Seyahat süresi | **TAMAMLANDI** | `tripinfo@duration` (giriş gecikmesi hariç) |
| Throughput | **TAMAMLANDI** (ağ geneli) / **EKSİK** (kavşak) | 300–3600 s arasında varan araç/sa. Kavşak başına geçiş sayısı yok. |
| Durma sayısı | **TAMAMLANDI** | `tripinfo@waitingCount` |
| Yol doluluk oranı | **KISMEN TAMAMLANDI** | E2 `meanOccupancy` hesaplanıyor (`ort_doluluk_%`) ama **raporlanmıyor** |
| Kavşak bazında yoğunluk düzeyi (düşük/orta/yüksek) | **EKSİK** | Eşik tanımı yok |
| CO₂ (Görsel 2) | **TAMAMLANDI** | `tripinfo/emissions@CO2_abs` |
| Işınlanma | **TAMAMLANDI** | `istatistik.xml` |
| Sistem metrikleri (uçtan uca gecikme, kayıt/s, akışın sürekliliği; PDF §8) | **EKSİK** | — |

**TraCI ile gerçek zamanlı alınabilen veriler.** Bu denetimdeki sondada her adımda K1–K3'ün giriş şeritlerinden şu
değerler okundu:
- `lane.getLastStepHaltingNumber`, `getWaitingTime`, `getLastStepMeanSpeed`, `getLastStepOccupancy`, `getLastStepVehicleNumber`
- `trafficlight.getPhase` ve `getProgram`

Örnek ölçüm (S1, t = 900 s): K3'te 34 duran araç, %19.8 doluluk, 18.8 km/sa ortalama hız.

**Projede gerçekten kaydedilen:** Yukarıdakilerin hiçbiri adım adım ya da akış olarak kaydedilmiyor. TraCI yalnızca
doğrulama betiklerinde ışık durumu ve kavşaktan geçen araç kimlikleri için kullanılıyor. Kayıtlı veri yalnızca koşu
sonundaki XML çıktılarından oluşuyor. E2 detektörleri GUI yapılandırmalarına bilerek yüklenmemiş.

## 9. Test sonuçları

Bütün komutlar projenin geçici bir kopyasında çalıştırıldı (SUMO 1.28.0, Python 3.13.3). Orijinal klasör değişmedi.

| # | Komut | Sonuç | Süre | Ayrıntı |
|---|---|---|---|---|
| 1 | `python betikler/senaryo_calistir.py --senaryo hepsi --tum-tohumlar` | **GEÇTİ** (çıkış 0) | 45 s | 9 koşu tamamlandı. Üretilen `metrik_ozeti.csv` ve `senaryo_karsilastirma.md` depodakilerle **birebir aynı**. |
| 2 | `python betikler/dogrula.py` | **10/10 GEÇTİ** | 28 s | Ağ 44 kenar / 37 düğüm / 3 TLS; 3 OSM kaynaklı sinyal; bağlantılar 287–339 m; çakışan yeşil yok; fazlar K1 9/9, K2 15/15, K3 15/15; kırmızı ihlali 0; kırmızıda duran 1025 araç, yeşilde geçen 5075 araç; S1 %100 tamamlanma; S2 ve S3 etkileri görülüyor |
| 3 | `python betikler/sinyal_dogrula.py` | **GEÇTİ** ("Toplam sorun: 0") | 63 s | S1, S2, S3 (tohum 42): çalışma anında çakışan yeşil 0, kırmızıda giriş 0, K1–K3 içinde çarpışma 0, diğer kavşaklarda 0 |
| 4 | `python betikler/osm_dogrula.py` | **GEÇTİ** (çıkış 0) | 1 s | Geometri farkı 0.01 m; 3 kavşak OSM sinyaline dayanıyor; alan dışı sinyaller bilinçli olarak dışarıda |
| 5 | `python betikler/sinyal_planlari_olustur.py` | **GEÇTİ** | <5 s | Plan doğrulandı. Yeniden üretilen `sabit_zamanli.add.xml` **bayt bayt aynı**. |
| 6 | `python betikler/talep_olustur.py` (S1 t42, S2 t43, S3 t44; ara dosyalar silinerek) | **GEÇTİ** | ~60 s | Üç rota dosyası **bayt bayt aynı**. Tekrarlanabilirlik doğrulandı. |
| 7 | `python betikler/ag_sadelestir.py` | **GEÇTİ** ("tüm kontroller geçti") | <10 s | Yeniden üretilen sade ağ yalnızca başlıktaki üretim tarihi satırında farklı |
| 8 | `sumo -c simulasyon/senaryolar/<S>/<S>.sumocfg` (GUI yapılandırmaları, arayüzsüz) | **GEÇTİ** (3/3) | 3–6 s | Üç yapılandırma da hatasız yükleniyor ve çalışıyor. S2'de 1 ışınlanma (bilinen), S3'te giriş gecikmesi ortalaması 143.6 s. |
| 9 | TraCI sondası (denetim betiği, geçici klasörde) | **GEÇTİ** | 9 s / 900 adım | Programlar `['0', 'sabit_zamanli']`; anlık okuma ~96 adım/s (adım başına ~60 ayrı şerit çağrısıyla); `setPhaseDuration`, `setProgram` ve `lane.setDisallowed` çalışıyor |
| 10 | Giriş gecikmesi analizi (denetim betiği) | **BULGU** | — | §4'teki tablo |
| — | `sumo-gui` başlatıcıları (`S1/S2/S3_GUI_ac.bat`) | **TEST EDİLMEDİ** | — | Görsel arayüz bu denetimde açılmadı; yalnızca yapılandırmaları arayüzsüz çalıştırıldı (test 8) |
| — | `python betikler/kurulum.py` (OSM'den baştan kurulum) | **TEST EDİLMEDİ** | — | Tam ağı ve GUI dosyalarını yeniden yazdığı için çalıştırılmadı; alt adımları 5–7'de ayrı ayrı denendi |
| — | Başka bir bilgisayarda temiz klonlama | **TEST EDİLMEDİ** | — | Aynı makinede, farklı bir klasördeki kopyada çalıştı (göreli yollar doğrulandı) |

## 10. Kafka, Spark, ClickHouse, Grafana ve Docker hazırlığı

| Teknoloji (PDF §6) | Projede var mı? | Durum |
|---|---|---|
| SUMO | Var (1.28) | **TAMAMLANDI** |
| OpenStreetMap | Var | **TAMAMLANDI** |
| Python + TraCI | Okuma ve doğrulama var; kontrol ve üretici yok | **KISMEN TAMAMLANDI** |
| Apache Kafka | Yok (dosya, kod ya da yapılandırma yok) | **EKSİK** |
| Spark Structured Streaming | Yok | **EKSİK** |
| ClickHouse | Yok | **EKSİK** |
| Grafana | Yok | **EKSİK** |
| Docker Compose | Yok (`Dockerfile` ve `docker-compose*.yml` bulunamadı) | **EKSİK** |
| Git | Var (GitHub: `origin/main`) ama **yalnızca 1 commit** | **KISMEN TAMAMLANDI.** PDF §11: düzenli ve ekip üyesi sayısına orantılı commit yapılmazsa proje 0 puan alır. |

**Mevcut durum ve sonraki geliştirme:**

| Soru | Mevcut durum | Sonraki geliştirme |
|---|---|---|
| SUMO'dan Python ile gerçek zamanlı veri alınabilir mi? | **Evet**, sonda ile kanıtlandı | Şerit başına ayrı çağrı yerine TraCI abonelikleri (`lane.subscribe`, `junction.subscribeContext`) kullanılmalı. Adım başına kavşak başına tek bir JSON kaydı üretilmeli. |
| Kafka'ya göndermeye uygun bir yapı var mı? | **Hayır.** Üretici, mesaj şeması ve topic adları yok. | YAML'a `kafka.topicler` eklenmeli (ör. `trafik.kavsak.durum`, `trafik.kavsak.gosterge`, `trafik.sinyal.karar`). Mesajda `kavsak_id`, `sim_zamani`, `uretim_ts`, kuyruk, bekleme, hız, doluluk, `faz`, `program` alanları olmalı. |
| Spark göstergeleri nasıl üretilecek? | Yok | Olay zamanı (`sim_zamani`) üzerinde kısa tumbling/sliding pencereler ve watermark. Kavşak başına ortalama kuyruk, bekleme, hız ve doluluk hesaplanıp ayrı bir topic'e ve ClickHouse'a yazılır. **Karar Spark içinde verilmez** (PDF §4). |
| Adaptif karar servisi nerede olmalı? | Yok | Spark'tan ayrı bir Python servisi. Gösterge topic'ini okur; düşük/orta/yüksek eşikleri, ardışık pencere sayısını, hysteresis'i ve minimum kontrol aralığını YAML'dan alır; kararı karar topic'ine yazar. |
| Karar SUMO'ya nasıl uygulanacak? | Mekanizma çalışıyor, uygulama yok | TraCI bağlantısının sahibi tek bir "SUMO köprüsü" süreci olmalı: hem Kafka'ya üretir hem karar topic'ini dinleyip `trafficlight.setProgram(k, plan)` uygular. İki ayrı TraCI istemcisi gerekirse `--num-clients 2` ve `setOrder` kullanılır. Plan değişimi döngünün güvenlik (tümü kırmızı) fazında yapılmalıdır. Önce YAML'da **doğrulanmış alternatif planlar** (ör. A: baz, B: MEC ağırlıklı, C: yan kol ağırlıklı; aynı 100 s döngü ve aynı ofset) tanımlanmalı ve `sinyal_planlari_olustur.py` bunları da üretip doğrulamalıdır. |
| 3 kavşak dashboard'da gösterilebilir mi? | Veri kaynağı hazır değil | ClickHouse tablolarıyla Grafana panelleri: K1–K3 anlık durum, seçili plan, kuyruk/bekleme serileri, karar zaman çizelgesi (PDF §7) |
| Uçtan uca gecikme nasıl ölçülecek? | Yok | Her kayıtta `uretim_ts` (köprü, duvar saati), Kafka kayıt zaman damgası, Spark pencere çıkış zamanı, karar zamanı ve `uygulama_ts` (`setProgram` sonrası) bulunmalı. Gecikme = `uygulama_ts − ilgili pencerenin son kaydının uretim_ts`. Kayıt/s ve akışın sürekliliği aynı tablodan hesaplanır. SUMO gerçek zamana bağlanmalıdır (ör. adım başına bekleme veya `--step-length` / zaman ölçeği), yoksa pencereler anlamsızlaşır. |
| SUMO Docker içinde mi, host'ta mı? | Karar verilmedi | PDF §9 "tek Docker Compose komutu" istediği için SUMO + köprü de bir konteynerde çalışmalı (ör. `eclipse-sumo` pip paketi ya da resmî imaj). GUI gösterimi host'ta isteğe bağlı kalabilir. |

## 11. Eksikler ve riskler

**Simülasyon aşamasına ait eksikler (sonraki aşamaya geçmeden kapatılması önerilir):**
1. **Giriş gecikmesi metriklerde yok** (yüksek risk). S3'te araç başına ortalama 144–215 s, S2'de ~90 s gecikme raporlanmıyor ve ağa hiç giremeyen araçlar sayılmıyor. Adaptif kontrolün K3'te sağlayacağı iyileşme bu yüzden görünmeyebilir ya da yanlış ölçülebilir. `departDelay`, `timeLoss` ve "ağa giremeyen araç" sayısı metriklere eklenmeli.
2. **S3 kapatması giriş kenarını da kapsıyor** (`89795741#1`). Kuyruğun büyük kısmı ağ dışında birikiyor. Bu bir tasarım kararı olarak bilinçli kabul edilmeli ya da yalnızca `89795741#2` kapatılarak etki yeniden ölçülmeli.
3. **Alternatif sinyal planları yok.** Ağdaki `programID="0"` planı doğrulanmamış bir netconvert planıdır ve kullanılmamalıdır.
4. **Kontrol yöntemi parametresi yok.** Adaptif koşu, sabit koşu çıktılarının üzerine yazar.
5. Kavşak bazında hız ve doluluk hesaplanıyor ama raporlanmıyor. Kavşak bazında throughput yok.
6. Senaryo adları koda gömülü; yeni senaryo için kod değişikliği gerekiyor.
7. E2 detektörleri 150 m ile sınırlı. S2 ve S3'te tepe kuyruk sürekli bu sınırda.

**Bütün proje için eksikler:** eşik tabanlı adaptif kontrol, Kafka, Spark, ClickHouse, Grafana, Docker Compose,
sistem gecikmesi ölçümü, sabit ve adaptif yüzde karşılaştırma tablo ve grafikleri, akademik final raporu ve mimari çizim (PDF §9).

**Süreç ve teslim riskleri:**
- **Commit geçmişi:** Yalnızca 1 commit var (`adf5d53`). PDF §11'e göre düzensiz ya da orantısız commit 0 puan nedenidir. Bundan sonra her ekip üyesinin düzenli commit yapması gerekir.
- **Teslim tarihi 25 Aralık 2026, saat 17.00** (PDF §10). Bugün 12 Aralık; kalan süre 13 gün. Veri altyapısının tamamı ve adaptif kontrol henüz yok.
- **Belge çelişkisi:** MADQN/QMIX/MAPPO (Görsel 2) ile PDF §2 çelişiyor; hocaya sorulmalı.
- **Eskimiş belgeler:**
  - `sonuclar/degerlendirme_raporu.md` eski plana göre yazılmış (90 s döngü, tam ağ, "proje henüz git deposu değil"). Başında güncelleme notu var, ama tablo hâlâ eski bilgiyi gösteriyor.
  - README "Bilinen sınırlamalar" bölümündeki K3 kuyruk değerleri (19.4 → 26.4) güncel tabloyla (19.2 → 26.9) tutarsız.
  - README madde 8'deki S3 değerleri yalnızca tohum 42'ye ait.
- **README kuralı:** README'de öğrenci adı ya da numarası bulunmuyor (PDF §11). Uygun.

## 12. Bir sonraki geliştirme aşamasına geçiş planı

**Aşama 0: Simülasyon temelinin düzeltilmesi (kısa, önce yapılmalı)**
1. `sonuclari_ozetle.py`: `departDelay`, `timeLoss`, ağa giremeyen araç sayısı, kavşak hız/doluluk ve kavşak throughput'u raporlara eklenmeli.
2. S3 kapatma kapsamı karara bağlanmalı (giriş kenarı dahil mi, değil mi) ve gerekçe README'ye yazılmalı.
3. `senaryo_calistir.py`: `--kontrol sabit|adaptif` seçeneği ve `sonuclar/<senaryo>/<kontrol>/t<tohum>` klasör yapısı; senaryo listesi YAML'dan okunmalı.
4. YAML: kavşak başına alternatif planlar (A/B/C) ve `sinyal_planlari_olustur.py` ile doğrulama. Bütün planlar ayrı `programID` ile tek bir ek dosyaya yazılmalı.
5. Eskimiş raporlar güncellenmeli.

**Aşama 1: Python + TraCI köprüsü (Kafka olmadan)**
- Abonelikle adım başına kavşak kaydı; JSON şeması.
- Aynı süreç içinde basit bir eşik kontrolcüsü (düşük/orta/yüksek, ardışık pencere, hysteresis, minimum aralık).
- S1–S3 × 3 tohumda sabit ve adaptif koşular, yüzde değişim tablosu. Bu, mimari kurulmadan önce kontrol mantığını doğrular.

**Aşama 2: Servisleşme**
- Kafka (topic adları YAML'da), Spark Structured Streaming pencereleri, ayrı karar servisi, karar topic'i → köprü → `setProgram`.

**Aşama 3: Depolama ve görselleştirme**
- ClickHouse tabloları (kayıtlar, göstergeler, kararlar, gecikmeler) ve Grafana panelleri (3 kavşak, seçili plan, kuyruk/bekleme, karar zaman çizelgesi, uçtan uca gecikme).

**Aşama 4: Paketleme ve rapor**
- Tek `docker compose up` ile çalışma, README çalıştırma adımları, temiz makinede deneme.
- Akademik rapor: mimari çizimi, eşik mantığı, sonuç tablo ve grafikleri.

---

## Son karar

| Soru | Cevap |
|---|---|
| 1. Harita ve senaryo hazırlama aşaması tamamlandı mı? | **Evet, büyük ölçüde.** Ağ, kavşaklar, sinyaller ve üç senaryo hazır ve testlerden geçiyor. Tek önemli açık, S2/S3'teki giriş gecikmesinin metriklere yansımaması. Bu bir ölçüm eksiğidir; senaryo tasarımında bir hata değildir. |
| 2. Üç kavşak ve trafik ışıkları yeterli mi? | **Evet.** Kavşaklar OSM'deki gerçek sinyallere dayanıyor, birbirine bağlı ve birbirini etkiliyor; planlar çakışmasız (bütün testler GEÇTİ). |
| 3. S1–S3 hocanın senaryolarını karşılıyor mu? | **Evet.** S1 normal; S2 ani talep artışı ve yan yol katılımı; S3 tek şerit kapasite azalması. S2'deki iki etki birleşik olduğu için ayrı ayrı ölçülemiyor. |
| 4. Araç sayısı, girişler ve yoğunluk değiştirilebiliyor mu? | **Evet**, YAML üzerinden. Yeni senaryo eklemek ise Python değişikliği gerektiriyor. |
| 5. Yol veya şerit kapasitesi azaltılabiliyor mu? | **Şerit: evet** (YAML, zaman aralıklı, hız sınırıyla). **Tam yol kapatma: hayır**; ayrıca sade ağda alternatif güzergâh yok. |
| 6. Sabit zamanlı kontrol hazır mı? | **Evet.** |
| 7. Adaptif kontrol hazır mı? | **Hayır.** Alternatif plan yok, eşik mantığı yok, TraCI ile kontrol kodu yok. |
| 8. Python + TraCI veri toplama aşamasına geçilebilir mi? | **Evet.** TraCI ile anlık okuma ve `setProgram`/`setPhaseDuration` bu denetimde çalıştı. |
| 9. Geçmeden önce mutlaka tamamlanması gerekenler | (a) Giriş gecikmesi ve ağa giremeyen araç metrikleri; (b) doğrulanmış alternatif sinyal planları; (c) çıktıları karıştırmayan bir `--kontrol` parametresi; (d) düzenli commit alışkanlığı. |

**SUMO simülasyon ortamı hazır mı?** → **EVET, bir koşulla.** Ortam çalışıyor, tekrarlanabilir (bayt bayt aynı rota ve
plan üretimi) ve doğrulanmış. Koşul: adaptif karşılaştırmaya başlamadan önce giriş gecikmesi metriklere eklenmeli.

**Hocanın bütün proje isterleri tamamlandı mı?** → **HAYIR.** Tamamlanan yalnızca PDF §3 "Veri Setinin Hazırlanması
(Harita Kurulumu ve Senaryoların Çalıştırılması)" bölümü ve sabit zamanlı baz koşulardır. Şunların hiçbiri yok:
- eşik tabanlı adaptif kontrol,
- sabit ve adaptif karşılaştırması,
- Kafka, Spark, ClickHouse, Grafana, Docker Compose,
- sistem gecikmesi ölçümü,
- final raporu.
