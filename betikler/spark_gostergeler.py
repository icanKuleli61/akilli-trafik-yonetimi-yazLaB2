"""Spark Structured Streaming: Kafka'daki canlı ölçümlerden kavşak bazında pencere göstergeleri.

Çalıştırma (Docker Compose; Kafka ile birlikte):
    docker compose up -d --build            # kafka + spark-gostergeler
    docker compose logs -f spark-gostergeler
Ayarlar: ayarlar/spark_ayarlari.py (pencereler, tolerans, başlangıç), ayarlar/kafka_ayarlari.py (topic'ler).

Akış:
    trafik.olcumler (JSON, anahtar=kavşak)
      -> from_json + şema (sema=1, kosu_id/kavşak/zaman_s dolu olanlar; bozuk mesajlar ayrıca sayılır)
      -> groupBy(kosu_id, kavsak).applyInPandasWithState(...)   her koşu-kavşak için ayrı durum ve filigran
         (pencere hesabı: betikler/pencere_gostergeleri.py; simülasyon zamanına göre 10 s ve 60 s pencereler)
      -> foreachBatch: trafik.gostergeler topic'i (anahtar=kavşak) + terminal

Tekrar işleme: Spark, okuduğu Kafka offset'lerini ve koşu-kavşak durumlarını checkpoint'e yazar; servis yeniden
başlarsa kaldığı yerden devam eder (aynı mesajlar ikinci kez işlenmez). Kafka'ya yazma en az bir kez (at-least-once)
olduğundan bir hata/yeniden başlatma sonrası aynı gösterge iki kez yazılabilir: tüketici (kosu_id, kavsak, pencere_s,
pencere_baslangic_s) ile tekilleştirmelidir. Aynı ölçüm iki kez gelirse durum içinde atılır (gec_veya_tekrar_toplam).
Kararlar burada verilmez (PDF §4: analiz ve kontrol katmanları ayrı); bu servis yalnızca gösterge üretir.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # proje kökü (ayarlar)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                    # betikler

import pandas as pd  # noqa: E402
from pyspark.sql import SparkSession  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402
from pyspark.sql import types as T  # noqa: E402
from pyspark.sql.streaming.state import GroupStateTimeout  # noqa: E402

import ayarlar  # noqa: E402
import pencere_gostergeleri as pg  # noqa: E402

AY = ayarlar.sozluk()
SP = AY["spark"]
SUNUCU = AY["kafka"]["sunucu"]
TOPIC_GIRDI = AY["kafka_topicler"]["olcumler"]["ad"]
TOPIC_CIKTI = AY["kafka_topicler"]["gostergeler"]["ad"]
PENCERE_AYARI = {"pencereler_s": SP["pencereler_s"], "gecikme_toleransi_s": SP["gecikme_toleransi_s"],
                 "ornek_araligi_s": AY["canli_veri"]["kayit_araligi_s"]}

# canli_veri.py kaydı + kafka_yayinci.py'nin eklediği sema ve kosu_id (bkz. betikler/canli_veri.py)
GIRDI_SEMASI = T.StructType([
    T.StructField("sema", T.LongType()), T.StructField("kosu_id", T.StringType()),
    T.StructField("zaman_s", T.DoubleType()), T.StructField("duvar_saati", T.DoubleType()),
    T.StructField("senaryo", T.StringType()), T.StructField("kontrol", T.StringType()),
    T.StructField("tohum", T.LongType()), T.StructField("kavsak", T.StringType()),
    T.StructField("serit", T.StringType()), T.StructField("kenar", T.StringType()),
    T.StructField("kol", T.StringType()), T.StructField("detektor", T.StringType()),
    T.StructField("program", T.StringType()), T.StructField("faz", T.LongType()),
    T.StructField("arac_sayisi", T.LongType()), T.StructField("duran_arac", T.LongType()),
    T.StructField("kuyruk_arac", T.LongType()), T.StructField("kuyruk_m", T.DoubleType()),
    T.StructField("ort_hiz_ms", T.DoubleType()), T.StructField("doluluk_yuzde", T.DoubleType()),
    T.StructField("ort_bekleme_s", T.DoubleType()),
])
_TIP = {"string": T.StringType(), "long": T.LongType(), "double": T.DoubleType()}
CIKTI_SEMASI = T.StructType([T.StructField(ad, _TIP[tip]) for ad, tip in pg.CIKTI_ALANLARI])
CIKTI_KOLONLARI = [ad for ad, _ in pg.CIKTI_ALANLARI]


def topicleri_hazirla():
    """Girdi ve çıktı topic'leri yoksa oluşturur (Kafka'da otomatik oluşturma kapalı)."""
    from confluent_kafka.admin import AdminClient, NewTopic
    admin = AdminClient({"bootstrap.servers": SUNUCU})
    for deneme in range(30):
        try:
            mevcut = set(admin.list_topics(timeout=5).topics)
            break
        except Exception as e:  # noqa: BLE001
            print(f"[spark] Kafka bekleniyor ({SUNUCU}): {e}", flush=True)
            time.sleep(2)
    else:
        raise SystemExit(f"Kafka'ya ulaşılamadı: {SUNUCU}")
    eksik = [NewTopic(t["ad"], num_partitions=t["bolum"], replication_factor=1)
             for t in (AY["kafka_topicler"]["olcumler"], AY["kafka_topicler"]["gostergeler"]) if t["ad"] not in mevcut]
    for ad, gelecek in (admin.create_topics(eksik).items() if eksik else []):
        try:
            gelecek.result(timeout=15)
            print(f"[spark] topic oluşturuldu: {ad}", flush=True)
        except Exception as e:  # noqa: BLE001
            if "TOPIC_ALREADY_EXISTS" not in str(e):
                raise


def durum_fonksiyonu(anahtar, parcalar, durum):
    """applyInPandasWithState: bir (kosu_id, kavsak) grubunun bu partideki kayıtları + önceki durumu."""
    d = json.loads(durum.get[0]) if durum.exists else pg.bos_durum()
    simdi = time.time()
    if durum.hasTimedOut:
        d, satirlar = pg.isle(d, None, PENCERE_AYARI, simdi, kapat=True)
        durum.remove()
    else:
        liste = [p for p in parcalar if len(p)]
        yeni = pd.concat(liste, ignore_index=True) if liste else None
        d, satirlar = pg.isle(d, yeni, PENCERE_AYARI, simdi)
        durum.update((json.dumps(d),))
        durum.setTimeoutDuration(int(SP["zaman_asimi_s"] * 1000))
    if satirlar:
        yield pd.DataFrame(satirlar, columns=CIKTI_KOLONLARI)


def _f(x, fmt):
    return "-" if x is None or (isinstance(x, float) and x != x) else format(x, fmt)


def konsola_yaz(satirlar, parti):
    if SP["konsol"] == "yok" or not satirlar:
        return
    secilen = satirlar
    if SP["konsol"] == "ozet":   # her koşu-kavşak-pencere için yalnızca en son pencere
        son = {}
        for r in satirlar:
            k = (r["kosu_id"], r["kavsak"], r["pencere_s"])
            if k not in son or r["pencere_baslangic_s"] > son[k]["pencere_baslangic_s"]:
                son[k] = r
        secilen = sorted(son.values(), key=lambda r: (r["kosu_id"], r["pencere_s"], r["kavsak"]))
    print(f"[spark] parti {parti}: {len(satirlar)} pencere kapandı"
          + (" (her koşu-kavşak için son pencere gösteriliyor)" if SP["konsol"] == "ozet" else ""), flush=True)
    print(f"  {'koşu':<32}{'kvş':<4}{'pnc':>4}{'sim. zaman':>14}{'araç':>7}{'kuyruk':>8}{'ana/yan':>11}"
          f"{'maxKuy m':>9}{'hız m/s':>8}{'dol. %':>7}{'bekl. s':>8}{'kapsam':>7}  {'program':<11}{'gecikme s':>9}")
    for r in secilen:
        print(f"  {r['kosu_id']:<32}{r['kavsak']:<4}{r['pencere_s']:>4}"
              f"{_f(r['pencere_baslangic_s'], '.0f'):>7}-{_f(r['pencere_bitis_s'], '.0f'):<6}"
              f"{_f(r['ort_arac'], '.1f'):>7}{_f(r['ort_kuyruk_arac'], '.1f'):>8}"
              f"{_f(r['ana_ort_kuyruk_arac'], '.1f') + '/' + _f(r['yan_ort_kuyruk_arac'], '.1f'):>11}"
              f"{_f(r['maks_kuyruk_m'], '.0f'):>9}{_f(r['ort_hiz_ms'], '.2f'):>8}{_f(r['ort_doluluk_yuzde'], '.1f'):>7}"
              f"{_f(r['ort_bekleme_s'], '.1f'):>8}{_f(r['kapsam'], '.2f'):>7}  {str(r['program']):<11}"
              f"{_f(r['gecikme_s'], '.2f'):>9}", flush=True)


def partiyi_yaz(df, parti):
    """foreachBatch: göstergeleri Kafka'ya yazar ve terminalde gösterir."""
    df = df.persist()
    try:
        if df.isEmpty():
            return
        if SP["kafka_cikti"]:
            (df.select(F.col("kavsak").alias("key"), F.to_json(F.struct(*CIKTI_KOLONLARI), {"ignoreNullFields": "false"}).alias("value"))
               .write.format("kafka").option("kafka.bootstrap.servers", SUNUCU).option("topic", TOPIC_CIKTI)
               .save())
        konsola_yaz([r.asDict() for r in df.collect()], parti)
    finally:
        df.unpersist()


def gecersizleri_say(df, parti):
    n = df.count()
    if n:
        print(f"[spark] parti {parti}: {n} mesaj geçersiz (JSON çözülemedi, sema != 1 ya da kosu_id/kavsak/zaman_s boş)"
              " -> atıldı", flush=True)


def main():
    # Hazır dosyası (Docker sağlık denetimi): ilk mikro-parti bitince yazılır; simülasyon servisi bunu bekler ki
    # SUMO'nun ilk ölçümleri Spark Kafka'yı okumaya başlamadan gönderilmesin (başlangıç "latest")
    hazir_dosyasi = os.environ.get("HAZIR_DOSYASI")
    if hazir_dosyasi and os.path.exists(hazir_dosyasi):
        os.remove(hazir_dosyasi)
    topicleri_hazirla()
    spark = (SparkSession.builder.appName("trafik-gostergeler")
             .config("spark.sql.shuffle.partitions", "3")
             .config("spark.ui.showConsoleProgress", "false")
             .getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    print(f"[spark] Kafka {SUNUCU} | girdi {TOPIC_GIRDI} -> çıktı {TOPIC_CIKTI} | pencereler {SP['pencereler_s']} s "
          f"(simülasyon zamanı), tolerans {SP['gecikme_toleransi_s']} s, zaman aşımı {SP['zaman_asimi_s']} s | "
          f"başlangıç {SP['baslangic']} | checkpoint {SP['checkpoint']}", flush=True)

    ham = (spark.readStream.format("kafka")
           .option("kafka.bootstrap.servers", SUNUCU).option("subscribe", TOPIC_GIRDI)
           .option("startingOffsets", SP["baslangic"]).option("failOnDataLoss", "false")
           .option("maxOffsetsPerTrigger", SP["en_fazla_mesaj_tetik"]).load())
    cozulmus = ham.select(F.from_json(F.col("value").cast("string"), GIRDI_SEMASI).alias("m"),
                          F.col("timestamp").cast("double").alias("kafka_zamani"))
    gecerli_kosul = (F.col("m").isNotNull() & (F.col("m.sema") == 1) & F.col("m.kosu_id").isNotNull()
                     & F.col("m.kavsak").isNotNull() & F.col("m.zaman_s").isNotNull()
                     & F.col("m.detektor").isNotNull())
    gecerli = cozulmus.where(gecerli_kosul).select("m.*", "kafka_zamani")

    gostergeler = gecerli.groupBy("kosu_id", "kavsak").applyInPandasWithState(
        durum_fonksiyonu, outputStructType=CIKTI_SEMASI, stateStructType="durum string",
        outputMode="append", timeoutConf=GroupStateTimeout.ProcessingTimeTimeout)
    sorgu = (gostergeler.writeStream.queryName("gostergeler").outputMode("append")
             .foreachBatch(partiyi_yaz).trigger(processingTime=SP["tetik_araligi"])
             .option("checkpointLocation", SP["checkpoint"]).start())
    gecersiz = (cozulmus.where(~F.coalesce(gecerli_kosul, F.lit(False))).writeStream.queryName("gecersiz")
                .foreachBatch(gecersizleri_say).trigger(processingTime="10 seconds")
                .option("checkpointLocation", SP["checkpoint"] + "_gecersiz").start())

    son, son_parti = time.time(), -1      # işlenen kayıt/saniye (PDF §8): son rapordan bu yana biten partiler
    while sorgu.isActive:
        sorgu.awaitTermination(5)
        if hazir_dosyasi and sorgu.lastProgress and not os.path.exists(hazir_dosyasi):
            open(hazir_dosyasi, "w").close()
            print("[spark] hazır: ilk mikro-parti tamamlandı, Kafka okunuyor", flush=True)
        if time.time() - son >= SP["ilerleme_araligi_s"]:
            son = time.time()
            p = [x for x in sorgu.recentProgress if x["batchId"] > son_parti]
            if p:
                son_parti = p[-1]["batchId"]
            girdi = sum(x["numInputRows"] for x in p)
            if girdi:
                sure = sum(x["durationMs"].get("triggerExecution", 0) for x in p) / 1000
                print(f"[spark] partiler {p[0]['batchId']}-{son_parti}: {girdi} kayıt işlendi, işleme hızı "
                      f"{girdi / sure if sure else 0:.0f} kayıt/s (parti süresi toplam {sure:.1f} s)", flush=True)
    if gecersiz.isActive:
        gecersiz.stop()
    if sorgu.exception():
        raise SystemExit(f"Spark sorgusu durdu: {sorgu.exception()}")


if __name__ == "__main__":
    main()
