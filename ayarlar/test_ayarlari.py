"""Uçtan uca test ayarları (betikler/uctan_uca_test.py).

Test, bütün zinciri gerçek servislerle çalıştırır: SUMO (TraCI) -> Kafka -> Spark -> karar servisi -> SUMO, ve
ClickHouse + Grafana. Her koşu için veri kaybı, süreklilik, gösterge / karar sayıları, gecikme ve trafik
sonuçlarının depodaki deney tablosuyla aynılığı denetlenir.
Bu dosya rota ve sinyal dosyalarını etkilemez.
"""
import os

TEST = {
    # Çalıştırılacak koşular: (senaryo, kontrol, tohum). Sabit koşu ~15 s, adaptif koşu (karar servisiyle) ~3 dk.
    "kosular": [("S1", "sabit", 42), ("S2", "adaptif", 42)],
    # Koşu bittikten sonra ClickHouse'a bütün kayıtların gelmesi için en fazla bekleme (s). Spark'ın son pencereleri
    # zaman aşımıyla kapanır (spark_ayarlari.py -> zaman_asimi_s = 30 s); bu yüzden 30 s'den büyük olmalı.
    "veri_bekleme_s": 120,
    # Ölçüm -> karar gecikmesinin (p95) üst sınırı (s, gerçek zaman). Ölçülen değer ~3 s (performans_raporu.md).
    "gecikme_p95_siniri_s": 5.0,
    # Trafik metrikleri depodaki deney tablosuyla (sonuclar/metrik_ozeti.csv) bu göreli farka kadar aynı sayılır.
    # SUMO deterministiktir: aynı rota + aynı tohum + aynı SUMO sürümü = aynı sonuç (fark 0 beklenir).
    "metrik_toleransi": 1e-9,
    "metrik_tablosu": "sonuclar/metrik_ozeti.csv",
    # Grafana (panonun ClickHouse'tan veri okuyabildiği denetlenir). Container içinden: http://grafana:3000
    "grafana_url": os.environ.get("GRAFANA_URL", "http://localhost:3000"),
    # Spark arayüzü (akış sorgularının çalıştığı buradan denetlenir). Container içinden: http://spark-gostergeler:4040
    "spark_ui_url": os.environ.get("SPARK_UI_URL", "http://localhost:4040"),
    "grafana_pano_uid": "trafik-canli",
    "grafana_veri_kaynagi_uid": "clickhouse",
    "rapor": "sonuclar/uctan_uca_test_raporu.md",
}
