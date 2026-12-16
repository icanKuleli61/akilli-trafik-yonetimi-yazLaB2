"""Karar servisi: Spark'ın pencere göstergelerinden eşik tabanlı sinyal planı kararı (PDF §4-5).

Çalıştırma (Docker Compose; Kafka ve Spark ile birlikte):
    docker compose up -d --build
    docker compose logs -f karar-servisi
Docker'sız (bilgisayarda, Kafka localhost:9092):  python betikler/karar_servisi.py
Ayarlar: ayarlar/karar_ayarlari.py (servis), ayarlar/adaptif_ayarlar.py (eşikler, planlar, hysteresis).

Akış:
    trafik.gostergeler (Spark, anahtar=kavşak)
      -> yalnızca pencere_s = PENCERE_S (100 s), kapanis = "filigran", kontrol = "adaptif" olan göstergeler
      -> her (kosu_id, kavşak) için ayrı durum: esik_karari.EsikKarar (düzey, ardışık pencere sayaçları,
         etkin plan, son değişiklik zamanı)
      -> trafik.kararlar (anahtar=kosu_id): HER pencere için bir karar mesajı (plan değişmese de);
         SUMO tarafı (adaptif_kontrol.ServisKontrolcu) plan_degisimi=true olanı bir sonraki döngü başında uygular.

Analiz (Spark) ile kontrol (bu servis) ayrıdır: Spark yalnızca gösterge üretir, karar burada verilir; SUMO'ya
dokunan tek süreç TraCI istemcisidir. Bu servis TraCI ya da SUMO bilmez, yalnızca Kafka ile konuşur.

Karar mesajı:
  {"sema": 1, "kosu_id", "senaryo", "kontrol", "tohum", "kavsak", "pencere_s", "pencere_baslangic_s",
   "pencere_bitis_s", "ana_kuyruk", "yan_kuyruk", "toplam_kuyruk", "esik_orta", "esik_yuksek", "duzey",
   "yuksek_sayac", "dusuk_sayac", "etkin_plan", "hedef_plan", "sonuc" (ayni | degistir | bekle),
   "plan_degisimi" (bool), "yeni_plan" (değişiklik varsa), "kapsam",
   "son_kayit_duvar_saati" (penceredeki en yeni ölçümün SUMO'da yazıldığı an), "gosterge_duvar_saati" (Spark),
   "karar_duvar_saati" (bu servis)}

Notlar:
  * Minimum kontrol aralığı karar anına (pencere bitişi, simülasyon zamanı) göre sayılır; SUMO planı bir sonraki
    döngü başında uygular.
  * Aynı gösterge iki kez gelirse (Spark en az bir kez yazar) ikincisi atılır: (kosu_id, kavşak, pencere başlangıcı).
  * Durum bellektedir: servis bir koşunun ortasında yeniden başlarsa o koşunun sayaçları sıfırdan başlar.
"""
import json
import os
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # proje kökü (ayarlar)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                    # betikler

import ayarlar  # noqa: E402
from esik_karari import DEGISTIR, EsikKarar  # noqa: E402

AY = ayarlar.sozluk()
AD = AY["adaptif"]
KA = AY["karar"]
SUNUCU = AY["kafka"]["sunucu"]
TOPIC_GIRDI = AY["kafka_topicler"]["gostergeler"]["ad"]
TOPIC_CIKTI = AY["kafka_topicler"]["kararlar"]["ad"]
SEMA = 1


def yaz(mesaj):
    print(f"[karar] {mesaj}", flush=True)


def topicleri_hazirla():
    """Projenin bütün topic'lerini (kafka_ayarlari.TOPICLER) yoksa oluşturur (Kafka'da otomatik oluşturma kapalı).
    Hepsi oluşturulur ki ClickHouse gibi tüketiciler ilk koşudan önce de bütün topic'leri bulsun."""
    from confluent_kafka.admin import AdminClient, NewTopic
    admin = AdminClient({"bootstrap.servers": SUNUCU})
    for _ in range(30):
        try:
            mevcut = set(admin.list_topics(timeout=5).topics)
            break
        except Exception as e:  # noqa: BLE001
            yaz(f"Kafka bekleniyor ({SUNUCU}): {e}")
            time.sleep(2)
    else:
        raise SystemExit(f"Kafka'ya ulaşılamadı: {SUNUCU}")
    eksik = [NewTopic(t["ad"], num_partitions=t["bolum"], replication_factor=1)
             for t in AY["kafka_topicler"].values() if t["ad"] not in mevcut]
    for ad, gelecek in (admin.create_topics(eksik).items() if eksik else []):
        try:
            gelecek.result(timeout=15)
            yaz(f"topic oluşturuldu: {ad}")
        except Exception as e:  # noqa: BLE001
            if "TOPIC_ALREADY_EXISTS" not in str(e):
                raise


class KosuDurumu:
    def __init__(self):
        self.karar = EsikKarar(AD, list(AD["kollar"]))
        self.son_pencere = {k: float("-inf") for k in AD["kollar"]}
        self.son_gorulme = time.time()
        self.karar_sayisi = 0
        self.degisiklik = 0


class KararServisi:
    def __init__(self):
        self.durumlar = {}           # kosu_id -> KosuDurumu
        self.sayac = {"gosterge": 0, "karar": 0, "degisiklik": 0, "atlanan": 0, "tekrar": 0, "gecersiz": 0}
        self.son_sayac = dict(self.sayac)
        self.teslim_hatasi = 0

    def isle(self, g):
        """Bir gösterge mesajı; karar mesajı (dict) ya da None döndürür."""
        self.sayac["gosterge"] += 1
        if g.get("sema") != 1 or not g.get("kosu_id") or g.get("kavsak") not in AD["kollar"]:
            self.sayac["gecersiz"] += 1
            return None
        if (g.get("pencere_s") != AD["pencere_s"] or g.get("kapanis") != "filigran"
                or g.get("kontrol") != "adaptif"):
            self.sayac["atlanan"] += 1      # izleme pencereleri (10 / 60 s), koşu sonu pencereleri, sabit koşular
            return None
        kosu_id, k = g["kosu_id"], g["kavsak"]
        d = self.durumlar.get(kosu_id)
        if d is None:
            d = self.durumlar[kosu_id] = KosuDurumu()
            yaz(f"yeni koşu: {kosu_id}")
        d.son_gorulme = time.time()
        pb = g["pencere_baslangic_s"]
        if pb <= d.son_pencere[k]:
            self.sayac["tekrar"] += 1
            return None
        d.son_pencere[k] = pb
        ana = g.get("ana_ort_kuyruk_arac") or 0.0      # boş pencere (araç yok) -> 0
        yan = g.get("yan_ort_kuyruk_arac") or 0.0
        t = g["pencere_bitis_s"]
        etkin = d.karar.plan[k]
        duzey, hedef, sonuc = d.karar.degerlendir(k, t, ana, yan)
        degisim = sonuc == DEGISTIR
        if degisim:
            d.karar.uygulandi(k, hedef, t)
            d.degisiklik += 1
            self.sayac["degisiklik"] += 1
            yaz(f"{kosu_id} {k} {t:>6.0f} s: {etkin} -> {hedef}  (düzey {duzey}, kuyruk ana {ana:.1f} / yan {yan:.1f})")
        d.karar_sayisi += 1
        self.sayac["karar"] += 1
        e = AD["esikler"][k]
        return {
            "sema": SEMA, "kosu_id": kosu_id, "senaryo": g.get("senaryo"), "kontrol": g.get("kontrol"),
            "tohum": g.get("tohum"), "kavsak": k, "pencere_s": g["pencere_s"], "pencere_baslangic_s": pb,
            "pencere_bitis_s": t, "ana_kuyruk": round(ana, 2), "yan_kuyruk": round(yan, 2),
            "toplam_kuyruk": round(ana + yan, 2), "esik_orta": e["orta"], "esik_yuksek": e["yuksek"],
            "duzey": duzey, "yuksek_sayac": d.karar.yuksek_sayac[k], "dusuk_sayac": d.karar.dusuk_sayac[k],
            "etkin_plan": etkin, "hedef_plan": hedef, "sonuc": sonuc, "plan_degisimi": degisim,
            "yeni_plan": hedef if degisim else None, "kapsam": g.get("kapsam"),
            "son_kayit_duvar_saati": g.get("son_kayit_duvar_saati"),
            "gosterge_duvar_saati": g.get("gosterge_duvar_saati"),
            "karar_duvar_saati": round(time.time(), 6),
        }

    def temizle(self):
        sinir = time.time() - KA["durum_temizleme_s"]
        for kosu_id in [k for k, d in self.durumlar.items() if d.son_gorulme < sinir]:
            d = self.durumlar.pop(kosu_id)
            yaz(f"koşu tamamlandı sayıldı: {kosu_id} ({d.karar_sayisi} karar, {d.degisiklik} plan değişikliği)")

    def ilerleme(self):
        fark = {k: self.sayac[k] - self.son_sayac[k] for k in self.sayac}
        self.son_sayac = dict(self.sayac)
        if fark["gosterge"]:
            yaz(f"son {KA['ilerleme_araligi_s']} s: {fark['gosterge']} gösterge okundu, {fark['karar']} karar "
                f"({fark['degisiklik']} plan değişikliği), atlanan {fark['atlanan']}, tekrar {fark['tekrar']}, "
                f"geçersiz {fark['gecersiz']} | açık koşu {len(self.durumlar)}")

    def _teslim(self, hata, mesaj):
        if hata is not None:
            self.teslim_hatasi += 1
            if self.teslim_hatasi <= 5:
                yaz(f"karar Kafka'ya yazılamadı: {hata}")


def main():
    from confluent_kafka import Consumer, Producer
    if AD["pencere_s"] not in AY["spark"]["pencereler_s"]:
        raise SystemExit(f"Spark {AD['pencere_s']} s pencere üretmiyor (spark_ayarlari.py -> pencereler_s)")
    # Hazır dosyası (Docker sağlık denetimi): topic bölümleri bu servise atanınca yazılır; simülasyon servisi bunu
    # bekler ki SUMO'nun ilk penceresinin göstergeleri karar servisi dinlemeye başlamadan gelmesin
    hazir_dosyasi = os.environ.get("HAZIR_DOSYASI")
    if hazir_dosyasi and os.path.exists(hazir_dosyasi):
        os.remove(hazir_dosyasi)

    def atandi(_tuketici, bolumler):
        if hazir_dosyasi and bolumler and not os.path.exists(hazir_dosyasi):
            open(hazir_dosyasi, "w").close()
            yaz(f"hazır: {len(bolumler)} bölüm atandı")

    topicleri_hazirla()
    tuketici = Consumer({"bootstrap.servers": SUNUCU, "group.id": KA["tuketici_grubu"],
                         "auto.offset.reset": KA["baslangic"], "enable.auto.commit": True})
    uretici = Producer({"bootstrap.servers": SUNUCU, "client.id": "karar-servisi", **KA["uretici"]})
    tuketici.subscribe([TOPIC_GIRDI], on_assign=atandi)
    servis = KararServisi()
    yaz(f"Kafka {SUNUCU} | girdi {TOPIC_GIRDI} ({AD['pencere_s']} s pencereler) -> çıktı {TOPIC_CIKTI} | "
        f"eşikler {AD['esikler']} | ardışık pencere {AD['ardisik_pencere']}, min. kontrol aralığı "
        f"{AD['min_kontrol_araligi_s']} s, plan seçim payı {AD['plan_secim_payi']}")

    calisiyor = [True]

    def dur(*_):
        calisiyor[0] = False
    signal.signal(signal.SIGTERM, dur)
    signal.signal(signal.SIGINT, dur)

    son_rapor = son_temizlik = time.time()
    try:
        while calisiyor[0]:
            m = tuketici.poll(0.5)
            if m is not None:
                if m.error():
                    yaz(f"Kafka hatası: {m.error()}")
                else:
                    try:
                        g = json.loads(m.value())
                    except ValueError:
                        servis.sayac["gecersiz"] += 1
                        g = None
                    karar = servis.isle(g) if isinstance(g, dict) else None
                    if karar:
                        uretici.produce(TOPIC_CIKTI, key=karar["kosu_id"].encode("utf-8"),
                                        value=json.dumps(karar, ensure_ascii=False).encode("utf-8"),
                                        on_delivery=servis._teslim)
            uretici.poll(0)
            simdi = time.time()
            if simdi - son_rapor >= KA["ilerleme_araligi_s"]:
                servis.ilerleme()
                son_rapor = simdi
            if simdi - son_temizlik >= 60:
                servis.temizle()
                son_temizlik = simdi
    finally:
        yaz("kapanıyor")
        uretici.flush(10)
        tuketici.close()


if __name__ == "__main__":
    main()
