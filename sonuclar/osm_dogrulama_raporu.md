# OSM Veri ve Gerçek Konum Doğrulama Raporu

> `python betikler/osm_dogrula.py` ile üretildi. SUMO ağı, ham OSM verisiyle bağımsız olarak karşılaştırılır.

## 1. Ham veri

| Özellik | Değer |
|---|---|
| Dosya | `haritalar/secilen_bolge/adapazari_uc_kavsak.osm.xml` |
| Kaynak | Overpass API 0.7.62.11 87bfad18 (OpenStreetMap, ODbL) |
| Veri tarihi (osm_base) | 2026-12-11T12:46:36Z |
| İndirme kutusu (batı,güney,doğu,kuzey) | `30.3830,40.7640,30.3960,40.7750` |
| Düğüm / yol sayısı | 3160 / 522 |
| `highway=traffic_signals` düğümü | 21 |

## 2. Geometri: SUMO düğümleri ↔ OSM koordinatları

OSM düğüm numarasını koruyan 32 SUMO düğümünün konumu, ham OSM enlem/boylamından bağımsız UTM 36 dönüşümüyle hesaplanan konumla karşılaştırıldı:

- ortanca sapma **0.01 m**, %95'lik **0.01 m**, en büyük **0.01 m**
- Yani ağdaki düğümler OSM'deki gerçek konumlarına santimetre düzeyinde oturur. Birleştirilmiş kavşak kümeleri (`cluster_...`) bu karşılaştırmaya girmez; onların konumu 4. bölümde ayrıca kontrol edilir.

## 3. Yol adları

- 44 SUMO kenarının kaynağı 22 OSM yoludur; bunların **22** tanesi ham dosyada bulundu (0 bulunamadı).
- Ad eşleşmesi: **39** kenar OSM adıyla birebir aynı, 5 kenar OSM'de de adsız, **0** kenar farklı.
- Ağdaki başlıca caddeler (kenar sayısı): Milli Egemenlik Caddesi (17), Harmanlık Sokak (6), Zübeyde Hanım Caddesi (6), Gökçe Sokak (4), Maliye Caddesi (3), Prof. Dr. Necmettin Erbakan Bulvarı (2), Kudüs Caddesi (1)

## 4. K1, K2, K3: konum ve sinyal kaynağı

| Kavşak | SUMO düğümü | OSM düğümlerinin merkezi (enlem, boylam) | Yapılandırmadaki konum farkı | 60 m içindeki OSM sinyal düğümü | Kavşaktaki caddeler (SUMO) |
|---|---|---|---|---|---|
| K1 | `cluster_1040766687_618274137` | 40.77207, 30.39235 | 0 m | 2 (618274137, 1040766687) | Gökçe Sokak; Milli Egemenlik Caddesi |
| K2 | `cluster_1040766432_4834255427_4834550056_4834550057` | 40.76974, 30.39003 | 0 m | 4 (1040766432, 4834255427, 4834550056, 4834550057) | Harmanlık Sokak; Maliye Caddesi; Milli Egemenlik Caddesi |
| K3 | `cluster_1534154620_1534154728_3328521258_3328521278` | 40.76701, 30.38761 | 2 m | 4 (4834255431, 6432734044, 6432734045, 6432734046) | Milli Egemenlik Caddesi; Prof. Dr. Necmettin Erbakan Bulvarı; Zübeyde Hanım Caddesi |

| Kavşak çifti | Kuş uçuşu (OSM enlem/boylam) | Kuş uçuşu (SUMO koordinatı) |
|---|---|---|
| K1–K2 | 324 m | 324 m |
| K2–K3 | 365 m | 365 m |
| K1–K3 | 689 m | 689 m |

## 5. Simülasyon alanındaki OSM sinyalleri

| Sinyal kümesi (OSM düğümleri) | Konum | Ağın dikdörtgen sınırı içinde mi | Ağdaki karşılığı |
|---|---|---|---|
| 26566596, 1541983060 | 40.76469, 30.39523 | hayır | alan dışı (bilinçli olarak dışarıda bırakıldı) |
| 618274137, 1040766687 | 40.77207, 30.39235 | evet | **K1** (trafik ışığı `K1`) |
| 1040765880, 1040766380, 13532691905 | 40.77356, 30.39453 | hayır | alan dışı (bilinçli olarak dışarıda bırakıldı) |
| 1040766432, 4834255427, 4834550056, 4834550057 | 40.76974, 30.39003 | evet | **K2** (trafik ışığı `K2`) |
| 3734498604, 4834550051 | 40.77300, 30.39482 | hayır | alan dışı (bilinçli olarak dışarıda bırakıldı) |
| 4834255431, 6432734044, 6432734045, 6432734046 | 40.76702, 30.38759 | evet | **K3** (trafik ışığı `K3`) |
| 11812475760 | 40.77574, 30.40158 | hayır | alan dışı (bilinçli olarak dışarıda bırakıldı) |
| 14238843662, 14238843663, 14238843667 | 40.77419, 30.38942 | hayır | alan dışı (bilinçli olarak dışarıda bırakıldı) |

Ağdaki trafik ışığı sayısı: **3** (K1, K2, K3).

## 6. Kavşaklar arası gerçek yol bağlantısı

| Yön | En kısa yol (ağ üzerinden) | Geçtiği caddeler |
|---|---|---|
| K1 → K2 | 304 m | Milli Egemenlik Caddesi |
| K2 → K3 | 339 m | Milli Egemenlik Caddesi |
| K3 → K2 | 323 m | Milli Egemenlik Caddesi |
| K2 → K1 | 287 m | Milli Egemenlik Caddesi |

## 7. Doğrulanamayanlar

- OSM gönüllü katkıyla oluşturulan bir veridir. Sinyallerin, şerit sayılarının ve tek yön bilgilerinin **sahadaki güncel durumu** (saha gözlemi, uydu görüntüsü ya da belediye verisi) ile karşılaştırılmadı.
- Gerçek sinyal süreleri ve fazları OSM'de yoktur; simülasyondaki sabit zamanlı planlar tasarımdır, gerçek kavşak programları değildir.
- Gerçek trafik sayımı kullanılmadı (hocanın belgesine göre zorunlu değil); talep sentetiktir.
