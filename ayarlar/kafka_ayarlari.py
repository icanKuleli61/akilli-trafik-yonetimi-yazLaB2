"""Kafka ayarları: bağlantı, topic adları ve üretici davranışı.

Canlı veri toplayıcısının (betikler/canli_veri.py) her kaydı, JSONL dosyasına yazılmasının yanında Kafka'ya da
gönderilir (betikler/kafka_yayinci.py). Kafka için canlı veri açık olmalıdır (canli_veri_ayarlari.py -> etkin).

Kafka'yı başlatmak:   docker compose up -d        (proje kökünde; docker-compose.yml)
Mesajları izlemek:    python betikler/kafka_tuket.py --ozet

Kafka'ya ulaşılamazsa koşu durmaz: uyarı yazılır, kayıtlar yalnızca JSONL dosyasına yazılır (zorunlu=False).
Bu dosya rota ve sinyal dosyalarını etkilemez.
"""
import os

KAFKA = {
    "etkin": True,
    # Ortam değişkeniyle değiştirilebilir (ör. ileride container içinden: KAFKA_SUNUCU=kafka:29092)
    "sunucu": os.environ.get("KAFKA_SUNUCU", "localhost:9092"),
    "istemci_kimligi": "sumo-traci-uretici",
    "baglanti_denetim_s": 3,       # koşu başında broker'a ulaşılabiliyor mu (bu süre içinde yanıt yoksa Kafka atlanır)
    "zorunlu": False,              # True: Kafka'ya ulaşılamazsa koşu başlamaz
    "kapanis_bekleme_s": 15,       # koşu sonunda kuyruktaki mesajların teslimi için en fazla bekleme
    # confluent-kafka (librdkafka) üretici ayarları
    "uretici": {
        "enable.idempotence": True,            # bağlantı kopup yeniden gönderilen mesaj çift yazılmaz, sıra korunur
        "acks": "all",                         # idempotence bunu gerektirir (tek broker'da "1" ile aynı)
        "linger.ms": 20,                       # mesajları 20 ms toplayıp paket hâlinde gönder
        "message.timeout.ms": 30000,           # bir mesaj 30 s içinde teslim edilemezse hata sayılır
        "queue.buffering.max.messages": 500000,  # bağlantı koparsa bekletilebilecek mesaj sayısı
    },
}

# Topic'ler: ad, bölüm (partition) sayısı ve içerik. Üretici, eksik olanları başlangıçta oluşturur.
TOPICLER = {
    "olcumler": {
        "ad": "trafik.olcumler",
        "bolum": 3,
        "anahtar": "kavsak",       # mesaj anahtarı = kavşak (K1/K2/K3): bir kavşağın mesajları sırasını korur
        "aciklama": "Şerit bazında canlı E2 ölçümleri (sabit + adaptif), her kayıt_araligi_s saniyede bir",
    },
    "kosular": {
        "ad": "trafik.kosular",
        "bolum": 1,
        "anahtar": "kosu_id",
        "aciklama": "Koşu başladı / bitti olayları (senaryo, kontrol, tohum, kayıt sayıları)",
    },
    "gostergeler": {
        "ad": "trafik.gostergeler",
        "bolum": 3,
        "anahtar": "kavsak",
        "aciklama": "Spark'ın kavşak bazında 10 s / 60 s / 100 s pencere göstergeleri (betikler/spark_gostergeler.py)",
    },
    "kararlar": {
        "ad": "trafik.kararlar",
        "bolum": 1,                # tek bölüm: kararlar üretildiği sırayla okunur
        "anahtar": "kosu_id",
        "aciklama": "Karar servisinin her 100 s pencere için kavşak kararı: düzey, hedef plan, plan değişti mi "
                    "(betikler/karar_servisi.py)",
    },
}

MESAJ_SEMA_SURUMU = 1   # mesaj biçimi değişirse artırılır (tüketiciler buna bakar)
