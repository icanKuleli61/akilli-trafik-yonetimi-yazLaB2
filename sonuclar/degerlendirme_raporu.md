# Değerlendirme Raporu — SUMO Simülasyon Ortamı (1. aşama)

> **Güncelleme (11 Aralık 2026, sinyal düzenlemesi):** Bu rapordaki sinyal planı ve metrikler, izinli sol dönüşlü eski plana aittir. Çakışmasız yeni plan ve güncel metrikler için `sonuclar/sinyal_duzenleme_raporu.md` ve `README.md`.

Tarih: 11 Aralık 2026. Kaynaklar: `hocanin_isterleri/` içindeki PDF ve iki görsel, `sonuclar/dogrulama_raporu.md`,
`sonuclar/osm_dogrulama_raporu.md`, `sonuclar/senaryo_karsilastirma.md`, `ekran_goruntuleri/`.

Durum etiketleri: **Tamamlandı** · **Kısmen Tamamlandı** · **Eksik**. "Kapsam dışı" notu, bu aşamada bilerek
yapılmayan (Kafka, Spark, adaptif kontrol vb.) maddeleri gösterir. Bu maddeler bitmiş sayılmaz.

---

## 1. Hocanın proje isterlerine uygunluk

Hocanın belgelerinden çıkan temel cevaplar:
- **Kavşak sayısı:** En az üç (PDF §3: "en az üç bağlantılı sinyalize kavşak").
- **Sinyalizasyon:** Evet, sinyalize olmalı.
- **Gerçek bölge:** Evet, gerçek bir konum isteniyor; OSM "tercihen" öneriliyor.
- **Trafik talebi:** Gerçek sayım zorunlu değil; talep sentetik ve tekrarlanabilir olabilir.
- **Senaryolar:** En az bir normal ve iki yoğunluk/bozulma senaryosu gerekiyor (görsel 2: S1 normal, S2 talep artışı, S3 kapasite azalması).
- **Araç türleri:** Belgelerde araç türü şartı yok; üç tür bizim tercihimiz.

### 1a. Simülasyon ortamı maddeleri (bu aşamanın hedefi)

| İster (kaynak) | Mevcut durum | Değerlendirme |
|---|---|---|
| Gerçek bir konumdan seçilmiş ağ (PDF §3, görsel 1) | Adapazarı / Sakarya, Milli Egemenlik Cd. OSM verisinden üretildi; ayrıntı 2. bölümde | **Tamamlandı** |
| En az 3 bağlantılı sinyalize kavşak, birbirini etkileyen (PDF §3) | Ağda tam 3 trafik ışığı var: K1, K2, K3. Aralarında 268–339 m var ve arada başka sinyal yok. K2'nin kuyruğu S2'de K1 ve K3'ü de etkiliyor. | **Tamamlandı** |
| Yol geometrisi ve bağlantılar OSM'den (PDF §3, §6) | netconvert ile OSM'den dönüştürüldü. Düğümler OSM konumuna 0,01 m içinde oturuyor. | **Tamamlandı** |
| Sentetik, kontrollü ve tekrarlanabilir talep (PDF §3) | Talep `yapilandirma/ayarlar.yaml` dosyasından sabit tohumlarla (42, 43, 44) üretiliyor | **Tamamlandı** |
| 1 normal + 2 yoğunluk/bozulma senaryosu (PDF §3, görsel 2) | S1 normal; S2 ana yönde ani talep artışı ve yan yoldan yüksek katılım; S3 tek şerit kapasite azalması | **Tamamlandı** |
| Senaryolar aynı ağda (PDF §3) | Üç senaryo aynı `adapazari_uc_kavsak.net.xml` ağını kullanıyor | **Tamamlandı** |
| Sabit zamanlı kontrol (PDF §7, görsel 2) | K1–K3 için sabit zamanlı planlar var: 90 s çevrim, sarı ve tümü kırmızı ara fazları, koordineli ofsetler | **Tamamlandı** |
| Her senaryo ≥3 tohum, ortalama ile raporlama (PDF §7) | 3 senaryo × 3 tohum koşuldu; ortalama ± std tablosu var | **Tamamlandı** |
| Trafik metrikleri: bekleme, kuyruk, seyahat süresi, throughput, hız, duruş (PDF §8); CO₂ (görsel 2) | Hepsi hesaplanıyor (`senaryo_karsilastirma.md`) | **Tamamlandı** |
| Python + TraCI ile veri okuma (PDF §4, §6) | TraCI doğrulama betiğinde kullanılıyor (ışık durumları, kırmızı ihlali). Kafka üreticisi yok. | **Kısmen Tamamlandı** |
| Yapılandırma kod içine gömülmemiş; başka ağla tekrar kullanılabilir (PDF §4) | Bölge, kavşaklar, sinyaller, talep ve senaryolar tek YAML dosyasında; betikler kavşakları buradan okuyor | **Tamamlandı** |
| README'de çalıştırma adımları; README'de öğrenci adı ve numarası yok (PDF §9, §11) | README var; ad ve numara içermiyor | **Tamamlandı** |
| Başka bilgisayarda yeniden çalışma (PDF §9) | `kurulum.py` OSM'den başlayarak her şeyi yeniden üretiyor. Başka bir makinede denenmedi. | **Kısmen Tamamlandı** |

### 1b. Sonraki aşamaların maddeleri (bu aşamada bilerek yapılmadı)

| İster (kaynak) | Değerlendirme |
|---|---|
| Eşik tabanlı adaptif kontrol; düşük, orta ve yüksek yoğunluk düzeyleri; hysteresis (PDF §2, §5) | **Eksik** (kapsam dışı) |
| Önceden tanımlı alternatif sinyal planları (adaptif kontrolün seçeceği planlar, PDF §5) | **Eksik**: şu an her kavşakta tek sabit plan var |
| Senaryoların adaptif kontrolle de koşulması; sabit ile adaptif arasında % karşılaştırma (PDF §3, §7, §8) | **Eksik** (kapsam dışı) |
| Kafka, Spark Structured Streaming, ClickHouse, Grafana (PDF §4–§6) | **Eksik** (kapsam dışı) |
| Docker Compose ile tek komutla başlatma (PDF §1, §4, §9) | **Eksik** (kapsam dışı) |
| Sistem metrikleri: uçtan uca gecikme, kayıt/saniye (PDF §8) | **Eksik** (kapsam dışı) |
| Git ile düzenli, orantılı commit (PDF §6, §11; aksi halde 0 puan) | **Eksik**: proje klasörü henüz bir git deposu değil |
| MADQN, QMIX, MAPPO (yalnızca görsel 2'de var; PDF §2 "makine öğrenmesi veya pekiştirmeli öğrenme kullanmadan" diyor) | Kapsam dışı. Belgeler arasında çelişki var; hocaya sorulmalı. |

**Sonuç:** Hocanın "veri setinin hazırlanması" (harita ve senaryolar) bölümü tamamlandı. Projenin bütününe göre
eksik olanlar şunlar:
- adaptif kontrol ve alternatif sinyal planları,
- veri altyapısı: Kafka, Spark, ClickHouse, Grafana, Docker,
- git deposu.

## 2. Gerçek konum ve OSM veri doğrulaması

Ayrıntılar `sonuclar/osm_dogrulama_raporu.md` dosyasında (`python betikler/osm_dogrula.py`). Betik SUMO ağını ham OSM
dosyasıyla bağımsız olarak karşılaştırıyor.

| Soru | Bulgu | Değerlendirme |
|---|---|---|
| Ağ OSM'den mi alındı? | Ham dosya: `haritalar/secilen_bolge/adapazari_uc_kavsak.osm.xml`. Üreteci Overpass API, verinin OSM tarihi 2026-12-11T12:46:36Z, lisans ODbL. | **Tamamlandı** |
| Geometri örtüşüyor mu? | OSM numarasını koruyan 79 düğüm, OSM enlem/boylamından bağımsız UTM dönüşümüyle karşılaştırıldı: en büyük sapma 0,01 m | **Tamamlandı** |
| Yol adları eşleşiyor mu? | 170 kenarın 143'ü OSM adıyla birebir aynı. 27'si OSM'de de adsız. Farklı ad: 0. | **Tamamlandı** |
| K1–K3 gerçek konumlarla örtüşüyor mu? | K1 40.77207, 30.39235 (Milli Egemenlik × Gökçe Sk.); K2 40.76974, 30.39003 (× Maliye Cd. × Harmanlık Sk.); K3 40.76701, 30.38761 (× Zübeyde Hanım Cd. × Erbakan Blv.). Kavşaklardaki cadde adları OSM'den geliyor. | **Tamamlandı** |
| Kavşaklar bağlı mı? | Ağ üzerinde K1→K2 304 m, K2→K3 339 m, K3→K2 268 m, K2→K1 283 m; yolların tamamı Milli Egemenlik Caddesi üzerinde | **Tamamlandı** |
| Işıklar gerçek sinyalize kavşaklara mı dayanıyor? | Her kavşağın 60 m içinde OSM `highway=traffic_signals` düğümleri var (K1: 2, K2: 4, K3: 4). Ağda bunların dışında trafik ışığı yok; OSM'de olmayan ışık eklenmedi. Alan içindeki diğer 2 OSM sinyal kümesi koridor dışında ya da kesim ucunda kaldığı için ağa alınmadı. | **Tamamlandı** |
| Sahadaki güncel durum | OSM ile saha, uydu görüntüsü ya da belediye verisi karşılaştırılmadı. Sinyal süreleri OSM'de bulunmadığı için tasarım değerleridir, gerçek programlar değildir. | **Doğrulanamadı** |

## 3. Araç görsellerinin yeterliliği — **Tamamlandı**

- **Üç tür ayrı şekil ve renkle çiziliyor:**
  - otomobil: beyaz, otomobil gövdesi, 4,5 m;
  - hafif ticari: mavi, panelvan, 5,8 m;
  - ağır vasıta: turuncu, kamyon, 12 m.

  Yakın çekimlerde tür bir bakışta ayırt ediliyor; genel görünümün altında renk lejantı var.
- **Ölçüler:** Fiziksel ölçüler değiştirilmedi. GUI'de 1,2 kat büyütülmüş çiziliyorlar. Bu oranda kuyrukta üst üste
  binme yok: otomobil 1,55, kamyon 1,25 kata kadar çakışmasız çizilebiliyor.
- **Sınırlama:** Genel görünümde (üç kavşak bir arada) araçlar küçük kalıyor. Bu, 690 m'lik koridoru tek ekrana
  sığdırmanın doğal sonucu. Tür ayrımı için yakın çekim görünümleri kullanılmalı.

## 4. Kavşakların ve trafik ışıklarının görünürlüğü — **Tamamlandı**

- K1, K2 ve K3 her görünümde adıyla (ör. "K2 · Maliye Cd. / Harmanlık Sk.") etiketli. Sinyalli kavşaklar koyu,
  diğerleri açık gri çiziliyor.
- Işık durumu durma çizgilerinde kırmızı, sarı ve yeşil çubuklarla görülüyor; bunlar SUMO'nun gerçek bağlantı
  durumları. Kavşağın üzerinde **o an çalışan fazın adı** yazıyor (ör. "Milli Egemenlik iki yön (sol izinli)",
  "Kuzeydoğu kolu sarı", "Tüm yönler kırmızı").
- Önceki sürümdeki ve sinyal sanılabilecek renkli halkalar yok; yalnızca metin etiketleri var.
- Doğrulama:
  - çakışan yönlere aynı anda yeşil yok;
  - her yeşilden kırmızıya geçişte sarı var;
  - tüm fazlar çalışıyor (K1 6/6, K2 8/8, K3 8/8);
  - kırmızı ihlali 0.

## 5. S1, S2, S3'ün görsel farklılıkları — **Kısmen Tamamlandı**

- Her genel görünümde başlığın altında senaryo adı yazıyor (yeni).
- **Yakın çekimler:** Fark net görülüyor.
  - S1'de K1–K3 yaklaşımlarında birkaç araçlık kuyruklar var.
  - S2'de K2 ve K3 yaklaşımları iki şeritte dolu; Maliye Cd. kolunda da kuyruk var.
  - S3'te K3 güneybatı kolunda turuncu çalışma bandı görünüyor, araçlar tek şeride sıkışıyor.
- **Genel görünüm:** Fark gözle zor seçiliyor. Araçlar küçük ve sayısal fark (bekleme 29 → 72 s) görüntüye
  orantılı yansımıyor. Bu yüzden sunumda yakın çekimler ve `sonuclar/grafikler/kavsak_kuyruklari_S1_S2_S3.png` grafiği
  birlikte gösterilmeli.

## 6. S2 araç kuyruklarının değerlendirilmesi — **Tamamlandı**

- Kuyruklar fizik açısından doğal: araçlar kendi şeritlerinde, aralarında `minGap` boşluğuyla duruyor. Kırmızıda
  birikip yeşilde boşalıyorlar.
- Ortalama kuyruk (3 tohum):

  | Kavşak | S1 (araç) | S2 (araç) |
  |---|---|---|
  | K1 | 3,0 | 11,2 |
  | K2 | 8,4 | 31,1 |
  | K3 | 7,7 | 18,1 |

  En yoğun kavşak, merkezdeki K2.
- Sınırlamalar:
  - Bir tohumda (42) 3 araç 300 s sıkışma sonrası ışınlandı (3 tohum ortalaması 1,0).
  - E2 ölçümü 150 m ile sınırlı; daha uzun kuyruklar 150 m olarak görünüyor.
  - Bir yakın çekimde kavşak içinde dönen bir kamyonun başka bir araçla kısmen üst üste çizildiği görüldü.
    SUMO kavşak içinde araç gövdelerinin çarpışmasını modellemediği için bu yalnızca çizimle ilgili.

## 7. S3 şerit kapanması değerlendirmesi — **Kısmen Tamamlandı**

- **Kapanma gerçekten uygulanıyor:** K3 güneybatı yaklaşımında Milli Egemenlik Cd. sağ şeridi (iki kenar, ~188 m)
  10. ile 60. dakika arasında kapalı. Açık şeritte 30 km/sa sınır var; araçlar 5 dakika önceden yeniden rotalanıyor.
- **Görünürlük:** GUI'de turuncu bant ve "YOL ÇALIŞMASI" etiketi var. SUMO'nun kendi yönlendirici ve hız levhası
  simgeleri (sarı kutucuklar) gerçek nesneleri gösterdiği için bırakıldı.
- **Etki (3 tohum):**

  | Metrik | S1 | S3 |
  |---|---|---|
  | K3 ortalama kuyruk | 7,7 araç | 9,8 araç (+%27) |
  | Ağ ortalama bekleme | 29,1 s | 31,8 s (+%9) |
  | Ortalama seyahat süresi | 123,6 s | 130,4 s |
  | Işınlanma | — | 0 |

- **Eksik kalan:** Etki yerel ve orta düzeyde. S1 talebini tek şerit büyük ölçüde taşıyabiliyor. Etkiyi büyütmek
  ancak senaryo mantığını değiştirmekle mümkün (ör. S3 talebini artırmak ya da kapanmayı uzatmak). Bu, bu görevin
  "senaryo mantığını değiştirme" kuralına aykırı olduğu için yapılmadı.

## 8. Yapılan görsel değişiklikler (bu tur)

Hepsi yalnızca GUI görünüm dosyalarında. Ağ, sinyal planları, rotalar, araç tipleri ve senaryo tanımları değişmedi.

| Değişiklik | Neden |
|---|---|
| OSM arka plan poligonları (bina, park, arazi) GUI'de %60 soldurulmuş kopyadan çiziliyor (`simulasyon/gorunum/arka_plan_sade.poly.xml`) | Büyük renkli alanlar, özellikle K3 yanındaki koyu zeytin rengi blok, yollarla yarışıyordu. Ham `adapazari_uc_kavsak.poly.xml` değişmedi. |
| Yan sokak ve sinyalsiz kavşak rengi açıldı (185 → 208 gri) | Ana cadde ile yan sokaklar arasındaki hiyerarşi güçlendi; sokaklar simülasyonda aynen duruyor. |
| Ana yol renk eşiği 12 → 11 m/s | 40 km/sa'lik bağlantı kolu (`secondary_link`) yan sokak gibi açık çiziliyordu; artık ana yolla aynı. |
| Faz adı yazısı büyütüldü (40 → 52) | Aktif faz genel görünümde de okunuyor. |
| Genel görünüme senaryo adı eklendi (`senaryolar/*/senaryo_etiketi.add.xml`) | S1, S2 ve S3 ekranda birbirinden ayırt ediliyor. |
| S3 çalışma etiketi yeniden konumlandı, metni "turuncu şerit kapalı" oldu | Genel görünümde ekranın sol kenarında kesiliyordu. |
| **Denenip geri alınan:** şerit çizim genişliği 1,35 kat | Şerit ayırıcı çizgiler kayboldu ve yollar kavşak şekilleriyle hizasız göründü. Ayar 1,0'da bırakıldı (`serit_cizim_genisletme`). |

## 9. Hâlâ geliştirilmesi gerekenler

1. **Proje kapsamı (en önemlisi):**
   - git deposu ve düzenli commit (not şartı);
   - alternatif sinyal planları ve eşik tabanlı adaptif kontrol;
   - Kafka, Spark, ClickHouse, Grafana ve Docker Compose;
   - sabit ile adaptif kontrolün karşılaştırması.
2. **S3'ün etkisi** yerel ve orta düzeyde. Daha güçlü bir bozulma isteniyorsa senaryo tanımının değiştirilmesine
   sizin karar vermeniz gerekir.
3. **Genel görünümde araçlar küçük;** sunumda yakın çekim görünümleri ve kuyruk grafiği birlikte kullanılmalı.
4. **Gökçe Sk. (K1'in yan kolu)** OSM'de konut sokağı (30 km/sa) olduğu için açık gri çiziliyor; sinyal çubukları
   üzerinde görünüyor.
5. **Başka bir bilgisayarda** baştan kurulum (`kurulum.py`) denenmedi.

## 10. Test ve doğrulama sonuçları

Bu turdaki görsel değişikliklerden sonra çalıştırılanlar:

| Test | Sonuç |
|---|---|
| `senaryo_calistir.py --senaryo hepsi --tum-tohumlar` (S1, S2, S3 × tohum 42, 43, 44 = 9 koşu, başsız SUMO) | Tamamlandı. Metrik tablosu görsel değişiklik öncesi yedekle (`arsiv/v3_gorsel_iyilestirme_oncesi_20261211_1633/`) **satır satır aynı**. |
| `dogrula.py` (10 kontrol) | **10/10 geçti**. Son GUI değişikliklerinden sonra yeniden çalıştırıldı. |
| `osm_dogrula.py` (yeni) | Rapor üretildi; bulguları 2. bölümde |
| sumo-gui ile 3 senaryo × 4 görünüm ekran görüntüsü (`ekran_goruntuleri/`) | 12 görüntü alındı; genel görünümler ve S1-K1, S2-K2, S2-K3, S3-K3 yakın çekimleri tek tek incelendi |

**Not:** sumo-gui koşuları ekran görüntüsü alma betiğiyle otomatik yapıldı (S1 ve S3 1500. saniyeye, S2 1800.
saniyeye kadar). Etkileşimli olarak baştan sona izlenmedi. Trafik sonuçları başsız koşulardan ve doğrulama betiğinden
geliyor.

| Metrik (3 tohum ortalaması) | S1 | S2 | S3 |
|---|---|---|---|
| Araç sayısı | 2258 | 3208 | 2258 |
| Tamamlanma | %100 | %100 | %100 |
| Ortalama seyahat süresi (s) | 123,6 | 191,3 | 130,4 |
| Ortalama bekleme (s) | 29,1 | 72,5 | 31,8 |
| Ortalama hız (km/sa) | 29,1 | 22,4 | 27,3 |
| K1 / K2 / K3 ortalama kuyruk (araç) | 3,0 / 8,4 / 7,7 | 11,2 / 31,1 / 18,1 | 3,0 / 8,0 / 9,8 |
| Işınlanma | 0 | 1,0 | 0 |

## Değiştirilen dosyalar (bu tur)

Yedek: `arsiv/v3_gorsel_iyilestirme_oncesi_20261211_1633/` (değişiklik öncesi betikler, yapılandırma, simülasyon,
sonuçlar, ekran görüntüleri, README ve başlatıcılar).

| Dosya | Değişiklik |
|---|---|
| `betikler/senaryo_hazirla.py` | Soluk poligon kopyası ve senaryo adı etiketi üretimi; renk eşiği, yan sokak rengi, faz adı boyutu; S3 etiket konumu ve metni |
| `yapilandirma/ayarlar.yaml` | `gorunum` bölümüne `serit_cizim_genisletme: 1.0` ve `arka_plan_soluklugu: 0.6` eklendi |
| `betikler/osm_dogrula.py` | **Yeni**: OSM ile ağın bağımsız karşılaştırması |
| `simulasyon/gorunum/*` | Yeniden üretildi; `arka_plan_sade.poly.xml` yeni |
| `simulasyon/senaryolar/*/*.sumocfg`, `*/senaryo_etiketi.add.xml`, `S3/serit_kapatma.add.xml` | Yeniden üretildi (GUI ek dosya listesi ve etiketler) |
| `sonuclar/*` | Koşu çıktıları yeniden üretildi (değerler aynı); `osm_dogrulama_raporu.md` ve bu rapor yeni |
| `ekran_goruntuleri/*.png` | 12 görüntü yeniden alındı |
| `README.md` | Soluk arka plan, senaryo adı ve `osm_dogrula.py` notları |
