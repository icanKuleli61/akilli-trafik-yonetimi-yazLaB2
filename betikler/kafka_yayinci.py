"""Canlı veri kayıtlarını Kafka'ya gönderen üretici (confluent-kafka). Ayarlar: ayarlar/kafka_ayarlari.py

Kullanım: betikler/canli_veri.py içindeki toplayıcı her kaydı JSONL'e yazdıktan sonra gonder() çağırır.

Mesajlar
  trafik.olcumler  anahtar = kavşak (K1/K2/K3). Değer = canli_veri.jsonl satırının AYNISI + "sema" ve "kosu_id":
                   {"sema": 1, "kosu_id": "S2_adaptif_t42_20261212T031500", "zaman_s": 600.0, "duvar_saati": ...,
                    "senaryo": "S2", "kontrol": "adaptif", "tohum": 42, "kavsak": "K3", "serit": ..., ...}
  trafik.kosular   anahtar = kosu_id. {"sema", "olay": "kosu_basladi" | "kosu_bitti", "kosu_id", "senaryo",
                   "kontrol", "tohum", "duvar_saati", ...}

Hata yönetimi (simülasyon hiçbir durumda Kafka'yı beklemez ve Kafka yüzünden durmaz):
  * Koşu başında broker'a baglanti_denetim_s içinde ulaşılamazsa uyarı yazılır, bu koşuda Kafka kullanılmaz
    (zorunlu=True ise koşu başlamaz).
  * produce() engellemez: mesaj istemcinin kuyruğuna girer, arka planda gönderilir. Bağlantı koparsa istemci
    yeniden bağlanmayı dener; mesajlar message.timeout.ms boyunca kuyrukta bekler, sonra "teslim_hatasi" sayılır.
    Üretici idempotenttir: yeniden gönderilen mesaj Kafka'da çift oluşmaz, kavşak içindeki sıra korunur.
  * Kuyruk dolarsa (BufferError) mesaj düşürülür ve "kuyruk_dolu_dusen" sayılır.
  * Koşu sonunda kuyruk en fazla kapanis_bekleme_s boyunca boşaltılır; teslim edilemeyen sayısı raporlanır.
  * Sayılar kosu_bilgisi.json -> canli_veri.kafka alanına yazılır; hatalar "kafka_yayinci" log kaydıyla basılır
    (aynı hata türü sınırlı sayıda yazılır). İstemci kütüphanesinin (librdkafka) kendi bağlantı iletileri
    "kafka_yayinci.istemci" adıyla loglanır.
"""
import datetime
import json
import logging
import time

log = logging.getLogger("kafka_yayinci")
istemci_log = logging.getLogger("kafka_yayinci.istemci")   # librdkafka'nın kendi iletileri (bağlantı koptu vb.)


class KafkaYayinci:
    def __init__(self, ay, kosu):
        """kosu: {"senaryo": ..., "kontrol": ..., "tohum": ...}"""
        self.k = ay["kafka"]
        self.topicler = ay["kafka_topicler"]
        self.sema = ay["kafka_sema_surumu"]
        self.kosu = kosu
        zaman = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
        self.kosu_id = f"{kosu.get('senaryo')}_{kosu.get('kontrol')}_t{kosu.get('tohum')}_{zaman}"
        self.uretici = None
        self.durum = {"etkin": False, "sunucu": self.k["sunucu"], "kosu_id": self.kosu_id,
                      "topic": self.topicler["olcumler"]["ad"], "gonderilen": 0, "teslim_edilen": 0,
                      "teslim_hatasi": 0, "kuyruk_dolu_dusen": 0, "teslim_bekleyen": 0, "hata": None}
        self._hata_logu = {}

    # ------------------------------------------------------------------ bağlantı
    def baglan(self):
        """Broker'a ulaşılabiliyorsa topic'leri denetler/oluşturur ve üreticiyi açar. Dönüş: Kafka kullanılacak mı."""
        try:
            from confluent_kafka import Producer
            from confluent_kafka.admin import AdminClient, NewTopic
        except ImportError:
            return self._baglanamadi("confluent-kafka kurulu değil (pip install -r requirements.txt)")
        ortak = {"bootstrap.servers": self.k["sunucu"], "logger": istemci_log}
        try:
            admin = AdminClient(ortak)
            mevcut = set(admin.list_topics(timeout=self.k["baglanti_denetim_s"]).topics)
        except Exception as e:  # noqa: BLE001  (KafkaException: broker'a ulaşılamadı)
            return self._baglanamadi(f"{self.k['sunucu']} adresindeki Kafka'ya ulaşılamadı ({e})")
        eksik = [NewTopic(t["ad"], num_partitions=t["bolum"], replication_factor=1)
                 for t in self.topicler.values() if t["ad"] not in mevcut]
        if eksik:
            for ad, gelecek in admin.create_topics(eksik, operation_timeout=10).items():
                try:
                    gelecek.result(timeout=15)
                    log.info("Kafka topic oluşturuldu: %s", ad)
                except Exception as e:  # noqa: BLE001  (aynı anda başka üretici oluşturmuş olabilir)
                    if "TOPIC_ALREADY_EXISTS" not in str(e):
                        return self._baglanamadi(f"topic oluşturulamadı: {ad} ({e})")
        self.uretici = Producer({**ortak, "client.id": self.k["istemci_kimligi"], **self.k["uretici"]})
        self.durum["etkin"] = True
        self._olay("kosu_basladi")
        return True

    def _baglanamadi(self, neden):
        self.durum["hata"] = neden
        if self.k["zorunlu"]:
            raise SystemExit(f"Kafka zorunlu ama kullanılamıyor: {neden}")
        log.warning("%s -> bu koşu Kafka'sız sürüyor (kayıtlar yalnızca JSONL dosyasına yazılır)", neden)
        return False

    # ------------------------------------------------------------------ gönderim
    def gonder(self, kayit):
        """Bir canlı veri kaydını trafik.olcumler topic'ine gönderir (engellemez)."""
        if not self.uretici:
            return
        t = self.topicler["olcumler"]
        deger = {"sema": self.sema, "kosu_id": self.kosu_id, **kayit}
        self._uret(t["ad"], str(kayit[t["anahtar"]]), deger)

    def _olay(self, olay, ek=None):
        t = self.topicler["kosular"]
        self._uret(t["ad"], self.kosu_id, {"sema": self.sema, "olay": olay, "kosu_id": self.kosu_id, **self.kosu,
                                           "duvar_saati": round(time.time(), 6), **(ek or {})}, sayac=False)

    def _uret(self, topic, anahtar, deger, sayac=True):
        try:
            self.uretici.produce(topic, key=anahtar.encode("utf-8"),
                                 value=json.dumps(deger, ensure_ascii=False).encode("utf-8"),
                                 on_delivery=self._teslim if sayac else self._olay_teslim)
            if sayac:
                self.durum["gonderilen"] += 1
        except BufferError:
            self.durum["kuyruk_dolu_dusen"] += 1
            self._hata("kuyruk_dolu", "Kafka üretici kuyruğu dolu: mesaj düşürüldü")
        except Exception as e:  # noqa: BLE001
            self.durum["kuyruk_dolu_dusen"] += 1
            self._hata("uretim", f"Kafka'ya mesaj eklenemedi: {e}")
        self.uretici.poll(0)        # teslim geri çağrılarını çalıştır (engellemez)

    def _teslim(self, hata, mesaj):
        if hata is None:
            self.durum["teslim_edilen"] += 1
        else:
            self.durum["teslim_hatasi"] += 1
            self._hata("teslim", f"Kafka teslim hatası: {hata}")

    def _olay_teslim(self, hata, mesaj):
        if hata is not None:
            self._hata("olay", f"Kafka koşu olayı teslim edilemedi: {hata}")

    def _hata(self, tur, mesaj, sinir=5):
        n = self._hata_logu.get(tur, 0) + 1
        self._hata_logu[tur] = n
        if self.durum["hata"] is None:
            self.durum["hata"] = mesaj
        if n <= sinir:
            log.warning("%s%s", mesaj, " (bu tür sonraki hatalar yalnızca sayılır)" if n == sinir else "")

    # ------------------------------------------------------------------ kapanış
    def kapat(self, ek=None):
        """Koşu bitti olayını gönderir, kuyruğu boşaltır; durum sözlüğünü döndürür."""
        if self.uretici:
            self._olay("kosu_bitti", {"gonderilen": self.durum["gonderilen"], **(ek or {})})
            kalan = self.uretici.flush(self.k["kapanis_bekleme_s"])
            self.durum["teslim_bekleyen"] = kalan
            if kalan or self.durum["teslim_hatasi"] or self.durum["kuyruk_dolu_dusen"]:
                log.warning("Kafka: %d mesajdan %d teslim edildi, %d teslim hatası, %d düşürüldü, %d teslim edilemeden "
                            "kaldı", self.durum["gonderilen"], self.durum["teslim_edilen"], self.durum["teslim_hatasi"],
                            self.durum["kuyruk_dolu_dusen"], kalan)
            self.uretici = None
        return self.durum
