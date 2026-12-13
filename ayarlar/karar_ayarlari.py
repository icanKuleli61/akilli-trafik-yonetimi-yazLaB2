"""Karar servisi ayarları (betikler/karar_servisi.py; docker-compose.yml -> karar-servisi) ve SUMO tarafında
kararların nasıl alındığı (betikler/adaptif_kontrol.py -> ServisKontrolcu).

Eşik kuralının kendisi (eşikler, ardışık pencere, hysteresis, minimum kontrol aralığı, B/C planları)
ayarlar/adaptif_ayarlar.py içindedir; burada yalnızca kararın NEREDE verildiği ve nasıl taşındığı ayarlanır.
Bu dosya rota ve sinyal dosyalarını etkilemez.
"""
import os

KARAR = {
    # Adaptif koşuda kararı kim verir? (ana.py --karar ile koşu bazında da seçilebilir)
    #   "servis": Kafka -> Spark -> karar servisi -> Kafka -> SUMO (PDF §4; Docker servisleri çalışıyor olmalı)
    #   "yerel" : SUMO ile aynı Python sürecinde, TraCI ölçümüyle (Docker gerekmez; eski yöntem)
    "kaynak": os.environ.get("KARAR_KAYNAGI", "servis"),

    # --- SUMO tarafı (ServisKontrolcu) ---
    # True : her pencere sonunda simülasyon o pencerenin kararlarını bekler (tekrarlanabilir deney; varsayılan)
    # False: simülasyon beklemez, hiz_carpani ile yavaşlatılır; karar geldiğinde bir sonraki döngü başında uygulanır
    "senkron": True,
    "bekleme_zaman_asimi_s": 20,    # bir pencerenin kararları bu kadar (gerçek) saniyede gelmezse plan değişmez
                                    # (Spark'ın zaman_asimi_s değerinden küçük olmalı: 30 s)
    "ardisik_bos_pencere_siniri": 2,   # bu kadar pencere üst üste HİÇ karar gelmezse koşu hata ile durur
                                       # (karar servisi / Spark çalışmıyor: anlamsız bir "adaptif" sonuç üretilmez)
    "hiz_carpani": 20,              # yalnızca senkron=False: simülasyon gerçek zamanın en fazla 20 katı hızda akar

    # --- karar servisi ---
    "tuketici_grubu": "karar-servisi",   # Kafka tüketici grubu (servis yeniden başlarsa kaldığı yerden okur)
    "baslangic": os.environ.get("KARAR_BASLANGIC", "latest"),   # grup offset'i yoksa: latest | earliest
    "durum_temizleme_s": 600,       # bu kadar (gerçek) saniye göstergesi gelmeyen koşunun durumu bellekten silinir
    "ilerleme_araligi_s": 30,       # terminale özet satırı yazma aralığı
    "uretici": {                    # confluent-kafka üretici ayarları (kararlar beklenmeden gönderilir)
        "enable.idempotence": True,
        "acks": "all",
        "linger.ms": 0,
    },
}
