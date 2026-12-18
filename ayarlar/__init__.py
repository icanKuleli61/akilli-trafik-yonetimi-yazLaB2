"""Proje ayarları (Python). Betikler ayarları `betikler/ortak.py -> ayarlari_oku()` ile okur.

Hangi ayar nerede?
  genel_ayarlar.py    simülasyon süresi, tohumlar (seed), detektörler, sumo-gui görünümü
  arac_ayarlari.py    giriş/çıkış yolları, saatlik araç sayıları, hedefler, araç türü oranları
  senaryolar.py       S1 / S2 / S3: toplam araç, yoğunluk artışı, yan yol çarpanı, şerit kapatma
  sinyal_ayarlari.py  K1 / K2 / K3 sabit sinyal süreleri, sarı / tümü kırmızı, min / max yeşil
  adaptif_ayarlar.py  adaptif kontrol: B / C planları, ölçüm kolları, eşikler, pencere, hysteresis
  harita_ayarlari.py  OSM bölgesi, ağ dosyaları, kavşak tanımları (ağı yeniden üretmeden değiştirmeyin)
  canli_veri_ayarlari.py  TraCI ile canlı veri toplama (JSON Lines): açık/kapalı, kayıt aralığı
  kafka_ayarlari.py   Kafka bağlantısı, topic adları, üretici ayarları
  spark_ayarlari.py   Spark Structured Streaming: pencereler, tolerans, başlangıç
  karar_ayarlari.py   karar servisi: karar kaynağı (servis / yerel), senkron bekleme, Kafka tüketici
  clickhouse_ayarlari.py  ClickHouse bağlantısı (sorgu için; ClickHouse Kafka'yı kendisi okur)
  performans_ayarlari.py  sistem performansı ölçümü ve yük testi (betikler/performans.py)
  test_ayarlari.py    uçtan uca test: koşular, bekleme, gecikme sınırı (betikler/uctan_uca_test.py)
"""
import copy

from . import (adaptif_ayarlar, arac_ayarlari, canli_veri_ayarlari, clickhouse_ayarlari, genel_ayarlar, harita_ayarlari, kafka_ayarlari,
               karar_ayarlari, performans_ayarlari, senaryolar, sinyal_ayarlari, spark_ayarlari, test_ayarlari)

# Araç talebini (rota dosyalarını) etkileyen ayar dosyaları: bunlar değişince rotalar yeniden üretilir
TALEP_DOSYALARI = [genel_ayarlar.__file__, arac_ayarlari.__file__, senaryolar.__file__, harita_ayarlari.__file__]
# Sinyal dosyalarını etkileyen ayar dosyaları: bunlar değişince sinyal XML'leri yeniden üretilir
SINYAL_DOSYALARI = [sinyal_ayarlari.__file__, adaptif_ayarlar.__file__]


def sozluk():
    """Bütün ayarları betiklerin kullandığı tek bir sözlükte toplar (her çağrıda bağımsız bir kopya)."""
    ay = {
        "harita": harita_ayarlari.HARITA,
        "kavsaklar": harita_ayarlari.KAVSAKLAR,
        "sinyal": {
            "sari_sure": sinyal_ayarlari.SARI_SURE,
            "tum_kirmizi_sure": sinyal_ayarlari.TUM_KIRMIZI_SURE,
            "min_yesil": sinyal_ayarlari.MIN_YESIL,
            "max_yesil": sinyal_ayarlari.MAX_YESIL,
            "program_kimligi": sinyal_ayarlari.PROGRAM_KIMLIGI,
            "planlar": sinyal_ayarlari.PLANLAR,
        },
        "adaptif": {
            "planlar": adaptif_ayarlar.PLANLAR,
            "kollar": adaptif_ayarlar.KOLLAR,
            "esikler": adaptif_ayarlar.ESIKLER,
            "pencere_s": adaptif_ayarlar.PENCERE_S,
            "ardisik_pencere": adaptif_ayarlar.ARDISIK_PENCERE,
            "min_kontrol_araligi_s": adaptif_ayarlar.MIN_KONTROL_ARALIGI_S,
            "plan_secim_payi": adaptif_ayarlar.PLAN_SECIM_PAYI,
            "program_on_eki": adaptif_ayarlar.PROGRAM_ON_EKI,
        },
        "simulasyon": genel_ayarlar.SIMULASYON,
        "gorunum": genel_ayarlar.GORUNUM,
        "noktalar": {
            "giris": arac_ayarlari.GIRISLER,
            "cikis": arac_ayarlari.CIKISLAR,
            "yan_yol": arac_ayarlari.YAN_YOL_ARA_KENAR,
        },
        "arac_karisimi": arac_ayarlari.ARAC_KARISIMI,
        "arka_plan_karisimi": arac_ayarlari.ARKA_PLAN_KARISIMI,
        "talep": {
            "akislar": arac_ayarlari.AKISLAR,
            "yan_yol_akisi": arac_ayarlari.YAN_YOL_AKISI,
            "arka_plan": arac_ayarlari.ARKA_PLAN,
        },
        "senaryolar": senaryolar.SENARYOLAR,
        "canli_veri": canli_veri_ayarlari.CANLI_VERI,
        "kafka": kafka_ayarlari.KAFKA,
        "kafka_topicler": kafka_ayarlari.TOPICLER,
        "kafka_sema_surumu": kafka_ayarlari.MESAJ_SEMA_SURUMU,
        "spark": spark_ayarlari.SPARK,
        "karar": karar_ayarlari.KARAR,
        "clickhouse": clickhouse_ayarlari.CLICKHOUSE,
        "performans": performans_ayarlari.PERFORMANS,
        "test": test_ayarlari.TEST,
    }
    return copy.deepcopy(ay)
