"""ClickHouse ayarları: bilgisayardan (betikler/clickhouse_ozet.py, ileride Grafana) bağlantı.

ClickHouse Docker Compose ile çalışır (docker-compose.yml -> clickhouse) ve Kafka topic'lerini KENDİSİ okur
(Kafka motoru); Python tarafı yazma yapmaz, yalnızca sorgular. Şema: docker/clickhouse/init/01_tablolar.sh

Tablolar (veritabanı: trafik):
  olcumler      trafik.olcumler     şerit bazında canlı E2 ölçümleri (her 5 simülasyon saniyesi)
  gostergeler   trafik.gostergeler  Spark'ın kavşak bazında 10 / 60 / 100 s pencere göstergeleri
  kararlar      trafik.kararlar     karar servisinin her 100 s pencere ve kavşak kararı
  kosular       trafik.kosular      koşu başladı / bitti olayları
  hatalar       (hepsi)             çözülemeyen mesajlar (ham hâliyle)

Kullanıcı ve şifre docker-compose.yml'deki CLICKHOUSE_KULLANICI / CLICKHOUSE_SIFRE ile aynı olmalı
(varsayılan trafik / trafik; yalnızca bu bilgisayarda erişilen yerel geliştirme kurulumu).
Bu dosya rota ve sinyal dosyalarını etkilemez.
"""
import os

CLICKHOUSE = {
    "url": os.environ.get("CLICKHOUSE_URL", "http://localhost:8123"),
    "veritabani": os.environ.get("CLICKHOUSE_VERITABANI", "trafik"),
    "kullanici": os.environ.get("CLICKHOUSE_KULLANICI", "trafik"),
    "sifre": os.environ.get("CLICKHOUSE_SIFRE", "trafik"),
    "zaman_asimi_s": 10,
}
