"""Spark Structured Streaming ayarları (betikler/spark_gostergeler.py; docker-compose.yml -> spark-gostergeler).

Spark, Kafka'daki trafik.olcumler topic'ini okur, K1/K2/K3 için simülasyon zamanına göre 10 s ve 60 s'lik
pencerelerde gösterge üretir; sonuçları terminale yazar ve trafik.gostergeler topic'ine gönderir.
Ortam değişkenleri (docker-compose.yml ya da `SPARK_BASLANGIC=earliest docker compose up -d` gibi) değerleri ezer.
Bu dosya rota ve sinyal dosyalarını etkilemez.
"""
import os

SPARK = {
    # Örtüşmeyen pencere uzunlukları (simülasyon saniyesi). 100 s = adaptif_ayarlar.PENCERE_S: karar servisi bu
    # pencerelerle karar verir (bir sinyal döngüsü); 10 s ve 60 s izleme içindir.
    "pencereler_s": [10, 60, 100],
    "gecikme_toleransi_s": 10,         # bir pencere, kavşağın en yeni kaydı bitişini bu kadar geçince kapanır
    "zaman_asimi_s": 30,               # bir koşu-kavşaktan bu kadar (gerçek) saniye veri gelmezse açık pencereler kapanır
    "tetik_araligi": "1 second",       # mikro-parti aralığı (senkron karar beklemesini doğrudan etkiler)
    "en_fazla_mesaj_tetik": 50000,     # bir mikro-partide okunacak en fazla Kafka mesajı
    # İlk başlangıçta nereden okunacağı: "latest" (yalnızca yeni mesajlar) ya da "earliest" (topic'in başından).
    # Checkpoint varsa Spark kaldığı yerden devam eder; bu ayar yalnızca checkpoint yokken geçerlidir.
    "baslangic": os.environ.get("SPARK_BASLANGIC", "latest"),
    "checkpoint": os.environ.get("SPARK_CHECKPOINT", "/veri/spark/checkpoint/gostergeler"),
    "kafka_cikti": True,               # göstergeleri trafik.gostergeler topic'ine yaz
    "konsol": os.environ.get("SPARK_KONSOL", "ozet"),   # "ozet": parti başına kavşağın son pencereleri, "hepsi", "yok"
    "ilerleme_araligi_s": 15,          # işlenen kayıt/saniye satırının yazılma aralığı
}
