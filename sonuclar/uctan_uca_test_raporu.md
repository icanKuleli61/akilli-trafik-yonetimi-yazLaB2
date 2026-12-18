# Uçtan uca test raporu

`python betikler/uctan_uca_test.py` üretir (ayarlar: `ayarlar/test_ayarlari.py`). Test, bütün sistemi gerçek servislerle çalıştırır: SUMO (TraCI) → Kafka → Spark → karar servisi → SUMO, ClickHouse ve Grafana.

- **Sonuç: GEÇTİ**: 24 denetim geçti, 0 kaldı, 0 uyarı.
- Tarih: 2026-12-18 11:33, süre 3.8 dk; ortam: Docker (simulasyon servisi); Eclipse SUMO sumo 1.28.0.
- Koşular: S1 sabit t42 (`S1_sabit_t42_20261218T113340`), S2 adaptif t42 (`S2_adaptif_t42_20261218T113434`).

## Ön koşul: servisler

| Denetim | Sonuç | Ayrıntı |
|---|---|---|
| Kafka erişilebilir, topic'ler var | ✓ GEÇTİ | kafka:29092; trafik.olcumler, trafik.kosular, trafik.gostergeler, trafik.kararlar |
| Karar servisi ve ClickHouse Kafka'yı dinliyor | ✓ GEÇTİ | 5 tüketici grubu etkin |
| Spark akış sorguları çalışıyor | ✓ GEÇTİ | etkin sorgu 2 (http://spark-gostergeler:4040) |
| ClickHouse tabloları var | ✓ GEÇTİ | olcumler, gostergeler, kararlar, kosular, hatalar |
| Grafana panosu ClickHouse'u okuyor | ✓ GEÇTİ | Grafana 12.3.0, pano 'Adaptif Trafik Sinyal Kontrolü — Canlı İzleme' (12 panel), veri kaynağından okunan ölçüm 762520 |

## Koşu: S1 sabit tohum 42

| Denetim | Sonuç | Ayrıntı |
|---|---|---|
| SUMO koşusu tamamlandı | ✓ GEÇTİ | 19 s, çıkış kodu 0 |
| SUMO -> Kafka: bütün ölçümler teslim edildi | ✓ GEÇTİ | kayıt 17050, gönderilen 17050, teslim 17050, hata 0 (koşu S1_sabit_t42_20261218T113340) |
| Kafka -> ClickHouse: ölçümlerin hepsi saklandı | ✓ GEÇTİ | 17050 / 17050, kayıp 0, çift 0, olaylar ['kosu_basladi', 'kosu_bitti'], SUMO -> ClickHouse ort. 0.55 s |
| Süreklilik: her adım ve her detektör kaydı var | ✓ GEÇTİ | eksik adım 0, eksik kayıtlı adım 0, en uzun boşluk 0.04 s |
| Kafka -> Spark: pencere göstergelerinin hepsi üretildi | ✓ GEÇTİ | 1476 / 1476 (pencereler [10, 60, 100] s), SUMO -> Spark ort. 8.40 s |
| Tekrarlanabilirlik: trafik metrikleri depodaki deney tablosuyla aynı | ✓ GEÇTİ | 24 metrik aynı (sonuclar/metrik_ozeti.csv) |
| Grafana: koşunun verisi panoda okunabiliyor | ✓ GEÇTİ | Grafana'nın okuduğu ölçüm 17050 / 17050 |

## Koşu: S2 adaptif tohum 42

| Denetim | Sonuç | Ayrıntı |
|---|---|---|
| SUMO koşusu tamamlandı | ✓ GEÇTİ | 134 s, çıkış kodu 0 |
| SUMO -> Kafka: bütün ölçümler teslim edildi | ✓ GEÇTİ | kayıt 19800, gönderilen 19800, teslim 19800, hata 0 (koşu S2_adaptif_t42_20261218T113434) |
| Kafka -> ClickHouse: ölçümlerin hepsi saklandı | ✓ GEÇTİ | 19800 / 19800, kayıp 0, çift 0, olaylar ['kosu_basladi', 'kosu_bitti'], SUMO -> ClickHouse ort. 0.64 s |
| Süreklilik: her adım ve her detektör kaydı var | ✓ GEÇTİ | eksik adım 0, eksik kayıtlı adım 0, en uzun boşluk 2.99 s |
| Kafka -> Spark: pencere göstergelerinin hepsi üretildi | ✓ GEÇTİ | 1719 / 1719 (pencereler [10, 60, 100] s), SUMO -> Spark ort. 1.91 s |
| Spark -> karar servisi: her pencere ve kavşak için karar | ✓ GEÇTİ | 132 / 132 |
| Karar servisi -> SUMO: kararlar alındı ve uygulandı | ✓ GEÇTİ | SUMO'nun aldığı 132, eksik 0; plan değişikliği: karar servisi 16, SUMO'da uygulanan 16 |
| Uçtan uca gecikme (ölçüm -> karar) p95 <= 5.0 s | ✓ GEÇTİ | ort. 2.21 s, p95 2.74 s, maks 3.04 s |
| Tekrarlanabilirlik: kararlar önceki koşularla aynı | ✓ GEÇTİ | 132 kararın hepsi karar servisiyle yapılmış önceki 13 / 13 tamamlanmış S2 t42 koşusuyla aynı |
| Tekrarlanabilirlik: trafik metrikleri depodaki deney tablosuyla aynı | ✓ GEÇTİ | 24 metrik aynı (sonuclar/metrik_ozeti.csv) |
| Grafana: koşunun verisi panoda okunabiliyor | ✓ GEÇTİ | Grafana'nın okuduğu karar 132 / 132 |

## Hata tablosu

| Denetim | Sonuç | Ayrıntı |
|---|---|---|
| Test boyunca çözülemeyen Kafka mesajı yok | ✓ GEÇTİ | ClickHouse hatalar tablosuna yeni satır: 0 |

## Neyi kanıtlar?

- **Veri hattı kayıpsız:** SUMO'nun ürettiği her ölçüm Kafka'ya teslim edildi ve ClickHouse'a tam bir kez yazıldı; her simülasyon adımı var.
- **Analiz katmanı:** Spark, her koşu ve kavşak için beklenen bütün pencere göstergelerini üretti.
- **Kapalı çevrim:** karar servisi her pencere ve kavşak için karar verdi; SUMO bu kararların hepsini aldı ve istenen plan değişikliklerinin hepsini TraCI ile uyguladı. Kararlar Spark'ta değil, ayrı serviste verilir (PDF §4).
- **Tekrarlanabilirlik:** aynı rota + aynı tohumla kapalı çevrimin bütün kararları, ClickHouse'taki karar servisiyle yapılmış önceki aynı koşularla karşılaştırılır; trafik sonuçları depodaki deney tablosuyla (`metrik_ozeti.csv`) karşılaştırılır.
- **İzleme:** Grafana panosu aynı veriyi ClickHouse'tan okuyor.
