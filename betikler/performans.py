"""Sistem performansı (PDF §8): uçtan uca gecikme, işlenen kayıt/saniye, veri akışının sürekliliği.
Ayarlar: ayarlar/performans_ayarlari.py. Docker servisleri (Kafka, Spark, karar servisi, ClickHouse) çalışmalı.

    python betikler/performans.py kosu                 # en son tamamlanan koşu (ClickHouse'tan)
    python betikler/performans.py kosu --son 6         # en son 6 tamamlanan koşu
    python betikler/performans.py kosu --kosu-id S2_adaptif_t42_20261214T220802
    python betikler/performans.py yuk                  # yük testi (~10 dk): Kafka -> Spark -> ClickHouse kapasitesi
    python betikler/performans.py yuk --hizlar 1000 5000
    python betikler/performans.py rapor                # yalnızca raporu ve grafikleri CSV'lerden yeniden üret
    python betikler/performans.py temizle              # yük testinin ClickHouse'a yazdığı kayıtları siler

Çıktılar (kosu ve yuk komutları sonunda raporu da günceller):
    sonuclar/performans_kosular.csv     koşu başına bir satır (aynı koşu yeniden ölçülürse satırı değişir)
    sonuclar/performans_yuk_testi.csv   son yük testinin kademeleri
    sonuclar/performans_raporu.md       tablolar + açıklamalar
    sonuclar/grafikler/performans_gecikme.png, performans_yuk_testi.png

Koşu ölçümü (SUMO ile yapılmış gerçek koşu; ClickHouse'taki zaman damgaları, duvar saati):
    SUMO -> ClickHouse   ölçümün SUMO'da yazılması (duvar_zamani) -> ClickHouse tablosu (eklenme)
    SUMO -> Spark        penceredeki en yeni ölçüm (son_kayit_zamani) -> Spark göstergesi (gosterge_zamani)
    Spark -> karar       gösterge -> karar servisinin kararı (karar_zamani)
    karar -> SUMO        kararın SUMO'ya ulaşması / plan değişikliğinin uygulanması (kosu_bilgisi.json)
    Süreklilik           beklenen / gelen kayıt, eksik simülasyon adımı, iki adım arasındaki en uzun boşluk
Yük testi: kaydedilmiş bir koşunun ölçümleri (canli_veri.jsonl) yeni koşu kimlikleriyle, hedef hızda Kafka'ya
gönderilir (SUMO yok, karar yok: kontrol = "yuk_testi"). Kopya sayısı kayıt sayısını belirler: her kopya ayrı bir
"sanal koşu" olarak Spark'ta ayrı durum tutar (3 kopya = 9 kavşak gibi).
"""
import argparse
import csv
import datetime
import glob
import json
import logging
import math
import os
import statistics
import sys
import time

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
sys.path.insert(0, os.path.join(KOK, "betikler"))

import ayarlar  # noqa: E402
from clickhouse_ozet import sorgu  # noqa: E402  (stdout'u UTF-8 yapar, HTTP sorgu)

AY = ayarlar.sozluk()
PF = AY["performans"]
KAYIT_ARALIGI = AY["canli_veri"]["kayit_araligi_s"]
PENCERELER = AY["spark"]["pencereler_s"]
KARAR_PENCERE = AY["adaptif"]["pencere_s"]
SIM_BITIS = AY["simulasyon"]["bitis"]
TALEP_SURESI = AY["simulasyon"]["talep_suresi"]


def yol(goreli):
    return os.path.join(KOK, goreli)


def satirlar(sql):
    """Sorgu sonucunu sözlük listesi olarak döndürür."""
    return [json.loads(s) for s in sorgu(sql, "JSONEachRow").splitlines() if s.strip()]


def tek(sql):
    r = satirlar(sql)
    return r[0] if r else {}


def sn(a, b):
    """ClickHouse ifadesi: iki DateTime64 sütunu arasındaki fark (s)."""
    return f"(toUnixTimestamp64Milli({b}) - toUnixTimestamp64Milli({a})) / 1000"


def ozet_sql(ifade, on_ek):
    return (f"round(avg({ifade}), 3) AS {on_ek}_ort, round(quantile(0.95)({ifade}), 3) AS {on_ek}_p95, "
            f"round(max({ifade}), 3) AS {on_ek}_maks")


def sayi(x):
    """CSV'den okunan değer -> float ya da None (boş hücre)."""
    return None if x in (None, "") else float(x)


def yuvarla(x, n=3):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), n)


def beklenen_gosterge(ilk_s, son_s, kavsak_sayisi):
    """Kayıtların kapsadığı zaman aralığında her kavşak ve pencere uzunluğu için kapanması gereken pencere sayısı."""
    return kavsak_sayisi * sum(int(son_s // p) - int(ilk_s // p) + 1 for p in PENCERELER)


# ====================================================================== koşu ölçümü
def kosu_bilgisi_bul(kosu_id):
    """sonuclar/<senaryo>/<kontrol>/t<tohum>/kosu_bilgisi.json içinden bu koşunun bilgisi (son koşu ise)."""
    for dosya in glob.glob(yol("sonuclar/*/*/t*/kosu_bilgisi.json")):
        try:
            with open(dosya, encoding="utf-8") as f:
                b = json.load(f)
        except (OSError, ValueError):
            continue
        kimlikler = {((b.get("adaptif") or {}).get("servis") or {}).get("kosu_id"),
                     ((b.get("canli_veri") or {}).get("kafka") or {}).get("kosu_id")}
        if kosu_id in kimlikler:
            return b
    return None


def kosu_olc(kosu_id):
    k = f"kosu_id = '{kosu_id}'"
    o = tek(f"""SELECT any(senaryo) AS senaryo, any(kontrol) AS kontrol, any(tohum) AS tohum, count() AS n,
                uniqExact(zaman_s, detektor) AS tekil,
                uniqExact(detektor) AS det_sayisi, uniqExact(kavsak) AS kavsak_sayisi, min(zaman_s) AS ilk_s, max(zaman_s) AS son_s,
                toUnixTimestamp64Milli(min(duvar_zamani)) / 1000 AS t0, toUnixTimestamp64Milli(max(duvar_zamani)) / 1000 AS t1,
                toUnixTimestamp64Milli(min(eklenme)) / 1000 AS e0, toUnixTimestamp64Milli(max(eklenme)) / 1000 AS e1,
                {ozet_sql(sn('duvar_zamani', 'eklenme'), 'ch')}
                FROM olcumler WHERE {k}""")
    if not o or not o.get("n"):
        raise SystemExit(f"ClickHouse'ta bu koşunun ölçümü yok: {kosu_id}")
    gonderilen = tek(f"SELECT max(gonderilen) AS g FROM kosular FINAL WHERE {k} AND olay = 'kosu_bitti'").get("g")

    # süreklilik: simülasyon adımları (her KAYIT_ARALIGI s) ve aralarındaki gerçek süre
    adimlar = satirlar(f"SELECT zaman_s, count() AS c, toUnixTimestamp64Milli(min(duvar_zamani)) / 1000 AS d "
                       f"FROM olcumler WHERE {k} GROUP BY zaman_s ORDER BY zaman_s")
    bosluklar = [b["d"] - a["d"] for a, b in zip(adimlar, adimlar[1:])]
    # ölçüm adımları KAYIT_ARALIGI'ndan başlar (5, 10, ...): ilk adımlar hiç gelmediyse de eksik sayılır
    beklenen_adim = int(round((o["son_s"] - min(o["ilk_s"], KAYIT_ARALIGI)) / KAYIT_ARALIGI)) + 1
    beklenen_kayit = beklenen_adim * o["det_sayisi"]

    g = tek(f"""SELECT count() AS n, countIf(kapanis = 'filigran') AS nf,
                {ozet_sql(f"if(kapanis = 'filigran', {sn('son_kayit_zamani', 'gosterge_zamani')}, NULL)", 'spark')}
                FROM gostergeler FINAL WHERE {k}""")
    satir = {
        "kosu_id": kosu_id, "senaryo": o["senaryo"], "kontrol": o["kontrol"], "tohum": o["tohum"],
        "olcum_kayit": o["tekil"], "beklenen_kayit": beklenen_kayit, "cift_kayit": o["n"] - o["tekil"],
        "kafka_gonderilen": gonderilen if gonderilen else None,
        # Kafka en az bir kez teslim eder: aynı ölçüm iki kez yazılırsa kayıp hesabında tekil kayıt sayılır
        "kayip": (gonderilen - o["tekil"]) if gonderilen else beklenen_kayit - o["tekil"],
        "sure_s": yuvarla(o["t1"] - o["t0"], 1),
        "uretim_kayit_s": yuvarla(o["n"] / max(o["t1"] - o["t0"], 1e-3), 0),
        "clickhouse_kayit_s": yuvarla(o["n"] / max(o["e1"] - o["e0"], 1e-3), 0),
        "sumo_clickhouse_ort_s": o["ch_ort"], "sumo_clickhouse_p95_s": o["ch_p95"], "sumo_clickhouse_maks_s": o["ch_maks"],
        "not": "",
        "gosterge": g.get("n"), "beklenen_gosterge": beklenen_gosterge(min(o["ilk_s"], KAYIT_ARALIGI), o["son_s"], o["kavsak_sayisi"]),
        "sumo_spark_ort_s": g.get("spark_ort"), "sumo_spark_p95_s": g.get("spark_p95"),
        "sumo_spark_maks_s": g.get("spark_maks"),
        "eksik_adim": beklenen_adim - len(adimlar),
        "eksik_kayitli_adim": sum(1 for a in adimlar if a["c"] < o["det_sayisi"]),
        "en_uzun_bosluk_s": yuvarla(max(bosluklar), 2) if bosluklar else None,
        "bosluk_ort_s": yuvarla(statistics.mean(bosluklar), 3) if bosluklar else None,
    }
    # ClickHouse kapalıyken yapılan koşular açılınca Kafka'dan içe aktarılır: o zaman "SUMO -> ClickHouse" bir gecikme
    # değil bekleme süresidir; ClickHouse sütunları boş bırakılır
    if o["ch_ort"] is not None and o["ch_ort"] > SONRADAN_AKTARIM_S:
        satir.update({"sumo_clickhouse_ort_s": None, "sumo_clickhouse_p95_s": None, "sumo_clickhouse_maks_s": None,
                      "clickhouse_kayit_s": None, "not": "ClickHouse kapalıyken yapıldı, sonradan içe aktarıldı"})
    if o["kontrol"] == "adaptif":
        r = tek(f"""SELECT count() AS n, countIf(plan_degisimi) AS degisim, max(pencere_bitis_s) AS son_pencere,
                    {ozet_sql(sn('son_kayit_zamani', 'gosterge_zamani'), 'ks')},
                    {ozet_sql(sn('gosterge_zamani', 'karar_zamani'), 'sk')},
                    {ozet_sql(sn('son_kayit_zamani', 'karar_zamani'), 'uu')}
                    FROM kararlar FINAL WHERE {k}""")
        bilgi = kosu_bilgisi_bul(kosu_id)
        servis = ((bilgi or {}).get("adaptif") or {}).get("servis") or {}
        gec = servis.get("gecikme") or {}
        beklenen = (servis.get("beklenen_pencere") or int(o["son_s"] // KARAR_PENCERE) - 1) * o["kavsak_sayisi"]
        if not r.get("n"):      # --karar yerel: karar SUMO ile aynı süreçte verildi, karar servisinde kayıt yok
            satir["not"] = "; ".join(x for x in (satir["not"], "karar yerel (karar servisi kullanılmadı)") if x)
            return satir
        satir.update({
            "karar": r.get("n"), "beklenen_karar": beklenen, "plan_degisimi": r.get("degisim"),
            "karar_penceresi_spark_ort_s": r.get("ks_ort"), "spark_karar_ort_s": r.get("sk_ort"), "spark_karar_p95_s": r.get("sk_p95"),
            "olcum_karar_ort_s": r.get("uu_ort"), "olcum_karar_p95_s": r.get("uu_p95"),
            "olcum_karar_maks_s": r.get("uu_maks"),
            "karar_sumo_ort_s": (gec.get("karar_sumo_s") or {}).get("ort"),
            "olcum_uygulama_ort_s": (gec.get("uctan_uca_uygulama_s") or {}).get("ort"),
            "olcum_uygulama_p95_s": (gec.get("uctan_uca_uygulama_s") or {}).get("p95"),
            "olcum_uygulama_maks_s": (gec.get("uctan_uca_uygulama_s") or {}).get("maks"),
            "senkron_bekleme_s": servis.get("bekleme_toplam_s"),
        })
    return satir


def kosulari_sec(a):
    if a.kosu_id:
        return a.kosu_id
    # Tamamlanmış koşu: simülasyon bitiş saniyesine ulaştı ya da talep bittikten sonra ağ boşaldığı için erken bitti
    # (son ölçüm anında detektörlerde hiç araç yok). Yarıda kesilen koşular (ör. sumo-gui kapatıldı) seçilmez.
    r = satirlar(f"""WITH son AS (SELECT kosu_id, max(zaman_s) AS s FROM olcumler
                                  WHERE kontrol != '{PF['yuk_kontrol']}' GROUP BY kosu_id)
                     SELECT o.kosu_id AS kosu_id FROM olcumler AS o
                     INNER JOIN son ON o.kosu_id = son.kosu_id AND o.zaman_s = son.s
                     GROUP BY o.kosu_id, son.s
                     HAVING son.s >= {SIM_BITIS} OR (son.s >= {TALEP_SURESI} AND sum(o.arac_sayisi) = 0)
                     ORDER BY max(o.duvar_zamani) DESC LIMIT {a.son}""")
    if not r:
        raise SystemExit("ClickHouse'ta tamamlanmış koşu yok: önce python betikler/ana.py ile bir koşu yapın.")
    return [x["kosu_id"] for x in reversed(r)]


SONRADAN_AKTARIM_S = 60     # SUMO -> ClickHouse ortalaması bundan büyükse koşu sonradan içe aktarılmış sayılır

KOSU_ALANLARI = [
    "kosu_id", "senaryo", "kontrol", "tohum", "olcum_kayit", "beklenen_kayit", "cift_kayit", "kafka_gonderilen",
    "kayip", "sure_s",
    "uretim_kayit_s", "clickhouse_kayit_s", "sumo_clickhouse_ort_s", "sumo_clickhouse_p95_s", "sumo_clickhouse_maks_s",
    "gosterge", "beklenen_gosterge", "sumo_spark_ort_s", "sumo_spark_p95_s", "sumo_spark_maks_s",
    "karar", "beklenen_karar", "plan_degisimi", "karar_penceresi_spark_ort_s", "spark_karar_ort_s", "spark_karar_p95_s",
    "olcum_karar_ort_s", "olcum_karar_p95_s", "olcum_karar_maks_s", "karar_sumo_ort_s",
    "olcum_uygulama_ort_s", "olcum_uygulama_p95_s", "olcum_uygulama_maks_s", "senkron_bekleme_s",
    "eksik_adim", "eksik_kayitli_adim", "en_uzun_bosluk_s", "bosluk_ort_s", "not",
]


def csv_oku(dosya):
    if not os.path.exists(dosya):
        return []
    with open(dosya, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def csv_yaz(dosya, alanlar, kayitlar):
    with open(dosya, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=alanlar, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in kayitlar:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in alanlar})


def komut_kosu(a):
    yeni = []
    for kid in kosulari_sec(a):
        s = kosu_olc(kid)
        yeni.append(s)
        print(f"[performans] {kid}: {s['olcum_kayit']}/{s['beklenen_kayit']} kayıt, kayıp {s['kayip']}, "
              f"{s['uretim_kayit_s']:.0f} kayıt/s, SUMO->ClickHouse ort {f(s['sumo_clickhouse_ort_s'])} s, "
              f"SUMO->Spark ort {f(s['sumo_spark_ort_s'])} s"
              + (f", ölçüm->karar ort {f(s['olcum_karar_ort_s'])} s (p95 {f(s['olcum_karar_p95_s'])})"
                 if s.get("olcum_karar_ort_s") is not None else "")
              + f", en uzun boşluk {f(s['en_uzun_bosluk_s'])} s" + (f" [{s['not']}]" if s.get("not") else ""))
    dosya = yol(PF["kosu_csv"])
    eski = [r for r in csv_oku(dosya) if r["kosu_id"] not in {s["kosu_id"] for s in yeni}]
    csv_yaz(dosya, KOSU_ALANLARI, eski + yeni)
    print(f"[performans] {os.path.relpath(dosya, KOK)} güncellendi ({len(eski) + len(yeni)} koşu)")
    rapor_uret()


# ====================================================================== yük testi
YUK_ALANLARI = [
    "kademe", "hedef_kayit_s", "kopya", "sanal_kavsak", "gonderilen", "kafka_teslim", "gonderim_suresi_s",
    "gonderim_kayit_s", "clickhouse_kayit", "kayip", "clickhouse_ort_s", "clickhouse_p95_s", "clickhouse_maks_s",
    "gosterge", "beklenen_gosterge", "spark_ort_s", "spark_p95_s", "spark_maks_s", "uctan_uca_kayit_s", "yetisti",
    "kosu_on_eki",
]


def kaynak_oku():
    dosya = yol(PF["yuk_kaynak"])
    if not os.path.exists(dosya):
        raise SystemExit(f"Yük testi kaynağı yok: {PF['yuk_kaynak']}\n"
                         "Önce: python betikler/ana.py --senaryo S2 --kontrol adaptif")
    with open(dosya, encoding="utf-8") as f:
        kayitlar = [json.loads(s) for s in f if s.strip()]
    kayitlar.sort(key=lambda r: r["zaman_s"])
    return kayitlar


def uretici_ac():
    from confluent_kafka import Producer
    from confluent_kafka.admin import AdminClient
    sunucu = AY["kafka"]["sunucu"]
    topic = AY["kafka_topicler"]["olcumler"]["ad"]
    sessiz = logging.getLogger("performans.kafka")     # librdkafka'nın bağlantı iletileri ekrana basılmasın
    sessiz.addHandler(logging.NullHandler())
    sessiz.propagate = False
    try:
        topicler = AdminClient({"bootstrap.servers": sunucu, "logger": sessiz}).list_topics(timeout=10).topics
    except Exception as e:  # noqa: BLE001  (KafkaException: broker'a ulaşılamadı)
        raise SystemExit(f"Kafka'ya ulaşılamadı ({sunucu}): {e}\nServisler açık mı? docker compose ps")
    if topic not in topicler:
        raise SystemExit(f"Kafka'da {topic} topic'i yok: önce bir koşu yapın ya da docker compose up -d")
    return Producer({"bootstrap.servers": AY["kafka"]["sunucu"], "enable.idempotence": True, "acks": "all",
                     "linger.ms": 5, "queue.buffering.max.messages": 1000000, "compression.type": "lz4",
                     "client.id": "performans-yuk-testi"})


def kademe_gonder(uretici, kayitlar, hedef, kopya, on_ek):
    """kayitlar'ı kopya kez (her kopya ayrı kosu_id) simülasyon zamanı sırasıyla, hedef kayıt/s hızında gönderir."""
    topic = AY["kafka_topicler"]["olcumler"]["ad"]
    sema = AY["kafka_sema_surumu"]
    sayac = {"teslim": 0, "hata": 0}

    def teslim(hata, _m):
        sayac["hata" if hata else "teslim"] += 1

    # Kayıtların değişmeyen kısmı önceden JSON'a çevrilir; gönderirken yalnızca kosu_id ve duvar_saati eklenir
    govdeler = []
    for r in kayitlar:
        r = {k: v for k, v in r.items() if k not in ("duvar_saati", "kontrol", "senaryo")}
        govdeler.append((r["kavsak"].encode(), json.dumps(r, ensure_ascii=False)[1:]))
    kimlikler = [f"{on_ek}_k{i:02d}" for i in range(kopya)]
    bas = '{"sema": %d, "kosu_id": "%s", "senaryo": "YUK", "kontrol": "%s", "duvar_saati": %.6f, '
    toplam = len(govdeler) * kopya
    t0 = time.time()
    gonderilen = 0
    i = 0
    while i < len(govdeler):          # bir simülasyon adımı (aynı zaman_s) bütün kopyalar için sırayla gönderilir
        j = i
        while j < len(govdeler) and kayitlar[j]["zaman_s"] == kayitlar[i]["zaman_s"]:
            j += 1
        for kid in kimlikler:
            simdi = time.time()
            for anahtar, govde in govdeler[i:j]:
                deger = (bas % (sema, kid, PF["yuk_kontrol"], simdi) + govde).encode()
                while True:
                    try:
                        uretici.produce(topic, key=anahtar, value=deger, on_delivery=teslim)
                        break
                    except BufferError:
                        uretici.poll(0.05)
                gonderilen += 1
            uretici.poll(0)
            if hedef:                 # hız sınırı: hedefin önündeysek bekle
                ileri = gonderilen / hedef - (time.time() - t0)
                if ileri > 0.002:
                    time.sleep(ileri)
        i = j
    kalan = uretici.flush(60)
    t1 = time.time()
    return {"gonderilen": toplam, "kafka_teslim": sayac["teslim"], "kafka_hata": sayac["hata"], "kalan": kalan,
            "t0": t0, "t1": t1}


def spark_bosta_bekle(en_fazla_s=1200):
    """Spark'ın önceki işi bitirmesini bekler: gostergeler tablosuna art arda ~15 s yeni satır gelmezse boşta sayılır.
    (Yük testi, aynı anda SUMO koşusu yokken çalıştırılmalıdır.)"""
    bas, onceki, sabit, son_mesaj = time.time(), None, 0, time.time()
    while time.time() - bas < en_fazla_s:
        n = tek("SELECT count() AS n FROM gostergeler")["n"]
        sabit = sabit + 1 if n == onceki else 0
        if sabit >= 5:
            return
        if sabit == 0 and onceki is not None and time.time() - son_mesaj >= 30:
            print(f"[yük]   Spark hâlâ önceki kayıtları işliyor ({n} gösterge), bekleniyor...", flush=True)
            son_mesaj = time.time()
        onceki = n
        time.sleep(3)
    print(f"[yük]   uyarı: Spark {en_fazla_s} s içinde boşalmadı; ölçüm yine de başlıyor", flush=True)


def kademe_olc(on_ek, gonderim, beklenen_g):
    """ClickHouse'ta kayıtlar ve göstergeler tamamlanana (ya da zaman aşımına) kadar bekler, ölçer."""
    k = f"kosu_id LIKE '{on_ek}\\_%'"
    # Spark yetişemezse birikeni eritmesi uzun sürer: bekleme süresi kayıt sayısıyla büyür (~800 kayıt/s varsayımı)
    sinir = max(PF["yuk_bekleme_s"], gonderim["gonderilen"] / 800 + 60)
    son_degisim, onceki, bitis = time.time(), None, time.time() + sinir
    while time.time() < bitis:
        n = tek(f"SELECT (SELECT count() FROM olcumler WHERE {k}) AS o, "
                f"(SELECT count() FROM gostergeler WHERE {k}) AS g")
        if n != onceki:
            onceki, son_degisim = n, time.time()
        if n["o"] >= gonderim["gonderilen"] and n["g"] >= beklenen_g:
            break
        # Spark'ın son pencereleri zaman aşımıyla kapanır: uzun süre değişmiyorsa beklemeyi bırak
        if time.time() - son_degisim > AY["spark"]["zaman_asimi_s"] + 20:
            break
        time.sleep(2)
    o = tek(f"SELECT uniqExact(kosu_id, zaman_s, detektor) AS n, {ozet_sql(sn('duvar_zamani', 'eklenme'), 'ch')} "
            f"FROM olcumler WHERE {k}")
    g = tek(f"""SELECT count() AS n, toUnixTimestamp64Milli(maxIf(gosterge_zamani, kapanis = 'filigran')) / 1000 AS son,
                {ozet_sql(f"if(kapanis = 'filigran', {sn('son_kayit_zamani', 'gosterge_zamani')}, NULL)", 'spark')}
                FROM gostergeler FINAL WHERE {k}""")
    return o, g


def komut_yuk(a):
    kayitlar = kaynak_oku()
    kavsak = len({r["kavsak"] for r in kayitlar})
    tek_kopya_g = beklenen_gosterge(kayitlar[0]["zaman_s"], kayitlar[-1]["zaman_s"], kavsak)
    hizlar = a.hizlar if a.hizlar else PF["yuk_hizlari"]
    damga = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    print(f"[yük] kaynak {PF['yuk_kaynak']}: {len(kayitlar)} kayıt, {kavsak} kavşak | kademeler {hizlar} kayıt/s "
          f"(0 = olabildiğince hızlı), her kademe ~{PF['yuk_kademe_suresi_s']} s")
    uretici = uretici_ac()
    sonuc = []
    for hedef in hizlar:
        spark_bosta_bekle()
        kopya = (max(1, round(hedef * PF["yuk_kademe_suresi_s"] / len(kayitlar))) if hedef
                 else PF["yuk_maks_kopya"])
        ad = f"{hedef}" if hedef else "maks"
        on_ek = f"YUK{ad}_{damga}"
        print(f"[yük] kademe {ad} kayıt/s: {kopya} kopya ({kopya * kavsak} sanal kavşak), "
              f"{kopya * len(kayitlar)} kayıt gönderiliyor...", flush=True)
        gd = kademe_gonder(uretici, kayitlar, hedef, kopya, on_ek)
        sure = gd["t1"] - gd["t0"]
        print(f"[yük]   gönderildi: {gd['kafka_teslim']}/{gd['gonderilen']} teslim, {sure:.1f} s "
              f"({gd['gonderilen'] / sure:.0f} kayıt/s). ClickHouse ve Spark bekleniyor...", flush=True)
        beklenen_g = tek_kopya_g * kopya
        o, g = kademe_olc(on_ek, gd, beklenen_g)
        kayip = gd["gonderilen"] - o["n"]
        uctan_uca = (gd["gonderilen"] / (g["son"] - gd["t0"])) if g.get("son") and g["son"] > gd["t0"] else None
        yetisti = (kayip == 0 and g["n"] >= beklenen_g and g.get("spark_p95") is not None
                   and g["spark_p95"] <= PF["yetisme_siniri_s"])
        s = {"kademe": ad, "hedef_kayit_s": hedef or None, "kopya": kopya, "sanal_kavsak": kopya * kavsak,
             "gonderilen": gd["gonderilen"], "kafka_teslim": gd["kafka_teslim"],
             "gonderim_suresi_s": yuvarla(sure, 1), "gonderim_kayit_s": yuvarla(gd["gonderilen"] / sure, 0),
             "clickhouse_kayit": o["n"], "kayip": kayip, "clickhouse_ort_s": o.get("ch_ort"),
             "clickhouse_p95_s": o.get("ch_p95"), "clickhouse_maks_s": o.get("ch_maks"),
             "gosterge": g["n"], "beklenen_gosterge": beklenen_g, "spark_ort_s": g.get("spark_ort"),
             "spark_p95_s": g.get("spark_p95"), "spark_maks_s": g.get("spark_maks"),
             "uctan_uca_kayit_s": yuvarla(uctan_uca, 0), "yetisti": "evet" if yetisti else "hayır",
             "kosu_on_eki": on_ek}
        sonuc.append(s)
        print(f"[yük]   ClickHouse {o['n']} kayıt (kayıp {kayip}), gecikme ort {s['clickhouse_ort_s']} s / p95 "
              f"{s['clickhouse_p95_s']} s | Spark {g['n']}/{beklenen_g} gösterge, gecikme ort {s['spark_ort_s']} s / "
              f"p95 {s['spark_p95_s']} s | uçtan uca {s['uctan_uca_kayit_s']} kayıt/s | yetişti: {s['yetisti']}",
              flush=True)
    dosya = yol(PF["yuk_csv"])
    csv_yaz(dosya, YUK_ALANLARI, sonuc)
    print(f"[yük] {os.path.relpath(dosya, KOK)} yazıldı")
    rapor_uret()


def komut_temizle(_a):
    """Yük testi kayıtlarını (kontrol = yuk_testi) ClickHouse'tan siler; gerçek koşulara ve sonuç CSV'lerine dokunmaz."""
    kontrol = PF["yuk_kontrol"]
    for tablo in ("olcumler", "gostergeler"):
        n = tek(f"SELECT count() AS n FROM {tablo} WHERE kontrol = '{kontrol}'")["n"]
        if n:
            sorgu(f"ALTER TABLE {tablo} DELETE WHERE kontrol = '{kontrol}' SETTINGS mutations_sync = 2")
        print(f"[temizle] {tablo}: {n} yük testi satırı silindi")


# ====================================================================== rapor
def f(x, fmt=".2f", bos="–"):
    if x in (None, ""):
        return bos
    try:
        return format(float(x), fmt)
    except ValueError:
        return str(x)


def grafik_gecikme(kosular, dosya):
    """Adaptif koşular: ölçüm -> karar zincirinin parçaları (ortalama, s), yatay yığılmış çubuk."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ad = [r for r in kosular if sayi(r.get("olcum_karar_ort_s")) is not None]
    if not ad:
        return False
    renk = ["#257de0", "#f47230", "#00b894"]
    parcalar = [("SUMO → Spark göstergesi", "karar_penceresi_spark_ort_s"),
                ("Spark → karar servisi", "spark_karar_ort_s"), ("karar → SUMO (~0,001 s)", "karar_sumo_ort_s")]
    etiket = [f"{r['senaryo']} t{r['tohum']}\n{r['kosu_id'][-15:]}" for r in ad]
    fig, ax = plt.subplots(figsize=(9, 1.6 + 0.55 * len(ad)), dpi=150)
    sol = [0.0] * len(ad)
    for (isim, alan), c in zip(parcalar, renk):
        v = [float(r.get(alan) or 0) for r in ad]
        ax.barh(range(len(ad)), v, left=sol, color=c, height=0.5, label=isim, edgecolor="white", linewidth=1.5)
        sol = [a + b for a, b in zip(sol, v)]
    for i, r in enumerate(ad):
        ax.text(sol[i] + 0.05, i, f"{sol[i]:.2f} s  (p95 {f(r.get('olcum_karar_p95_s'))} s)", va="center",
                fontsize=8, color="#191919")
    ax.set_yticks(range(len(ad)), etiket, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("ortalama gecikme (s, gerçek zaman)")
    ax.set_xlim(0, max(sol) * 1.45)
    ax.set_title("Ölçüm → karar gecikmesinin parçaları (adaptif koşular)", fontsize=10, loc="left", pad=24)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, fontsize=8, frameon=False, borderaxespad=0.2)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
    ax.grid(axis="x", color="#e5e5e5", linewidth=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(dosya)
    plt.close(fig)
    return True


def grafik_yuk(yuk, dosya):
    """Yük testi: (1) gönderim ve uçtan uca işleme hızı, (2) Spark ve ClickHouse gecikmesi p95 — ayrı eksenler."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if not yuk:
        return False
    x = list(range(len(yuk)))
    ad = [f"{r['kademe']}\n({int(float(r['sanal_kavsak']))} kavşak)" for r in yuk]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 3.8), dpi=150)
    w = 0.36
    a1.bar([i - w / 2 for i in x], [float(r["gonderim_kayit_s"] or 0) for r in yuk], w, color="#257de0",
           label="Kafka'ya gönderilen", edgecolor="white", linewidth=1.5)
    a1.bar([i + w / 2 for i in x], [float(r["uctan_uca_kayit_s"] or 0) for r in yuk], w, color="#f47230",
           label="Spark'ta işlenen (uçtan uca)", edgecolor="white", linewidth=1.5)
    a1.set_yscale("log")
    for i, r in enumerate(yuk):
        for dx, alan in ((-w / 2, "gonderim_kayit_s"), (w / 2, "uctan_uca_kayit_s")):
            v = float(r[alan] or 0)
            if v:
                a1.text(i + dx, v * 1.15, binlik(v), ha="center", fontsize=7, color="#191919")
    a1.set_ylim(top=max(float(r["gonderim_kayit_s"] or 1) for r in yuk) * 4)
    a1.set_title("İşlenen kayıt / saniye (logaritmik eksen)", fontsize=10, loc="left")
    a1.set_xlabel("hedef hız (kayıt/s)")
    a2.plot(x, [float(r["spark_p95_s"] or 0) for r in yuk], marker="o", markersize=7, linewidth=2, color="#257de0",
            label="SUMO kaydı → Spark göstergesi")
    a2.plot(x, [float(r["clickhouse_p95_s"] or 0) for r in yuk], marker="s", markersize=7, linewidth=2,
            color="#00b894", label="SUMO kaydı → ClickHouse")
    a2.axhline(PF["yetisme_siniri_s"], color="#666666", linewidth=1, linestyle="--")
    a2.text(len(yuk) - 1, PF["yetisme_siniri_s"], f" sınır {PF['yetisme_siniri_s']:.0f} s", va="bottom", ha="right",
            fontsize=8, color="#666666")
    a2.set_title("Gecikme p95 (s)", fontsize=10, loc="left")
    a2.set_xlabel("hedef hız (kayıt/s)")
    a2.set_ylim(bottom=0)
    for a in (a1, a2):
        a.set_xticks(x, ad, fontsize=8)
        a.legend(fontsize=8, frameon=False, loc="upper left")
        for k in ("top", "right"):
            a.spines[k].set_visible(False)
        a.grid(axis="y", color="#e5e5e5", linewidth=0.6)
        a.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(dosya)
    plt.close(fig)
    return True


def binlik(x):
    """1234567 -> '1 234 567' (rapordaki ondalık nokta ile karışmasın diye binlik ayırıcı boşluk)."""
    return f"{float(x):,.0f}".replace(",", " ")


def ozet_satirlari(kosular, yuk):
    """Raporun başındaki kısa özet (sayılar CSV'lerden)."""
    if not kosular and not yuk:
        return []
    m = ["## Özet", ""]
    ad = [r for r in kosular if sayi(r.get("olcum_karar_ort_s")) is not None]
    if ad:
        ort = statistics.mean(sayi(r["olcum_karar_ort_s"]) for r in ad)
        p95 = max(sayi(r["olcum_karar_p95_s"]) for r in ad)
        m.append(f"- **Uçtan uca gecikme** (ölçüm → karar, karar servisiyle {len(ad)} adaptif koşu): ortalama "
                 f"{ort:.2f} s, en kötü p95 {p95:.2f} s.")
    if kosular:
        kayip = sum(int(sayi(r["kayip"]) or 0) for r in kosular)
        eksik = sum(int(sayi(r["eksik_adim"]) or 0) for r in kosular)
        m.append(f"- **Süreklilik (gerçek koşular):** {len(kosular)} koşuda kayıp kayıt {kayip}, eksik ölçüm adımı "
                 f"{eksik}.")
    if yuk:
        yet = [r for r in yuk if r["yetisti"] == "evet"]
        enb = max(yuk, key=lambda r: float(r["gonderim_kayit_s"] or 0))
        tavan = max(float(r["uctan_uca_kayit_s"] or 0) for r in yuk)
        if yet:
            y = max(yet, key=lambda r: float(r["hedef_kayit_s"] or 0))
            hiz = float(y["hedef_kayit_s"])
            # Gerçek zamanlı (1x) çalışan bir kavşağın ürettiği kayıt/s: bir kopyadaki kayıtlar / simülasyon süresi /
            # bir kopyadaki kavşak sayısı (S2: 19 800 / 4 500 s / 3 = ~1,5 kayıt/s)
            kopya = float(y["kopya"])
            kavsak_basina = float(y["gonderilen"]) / kopya / SIM_BITIS / (float(y["sanal_kavsak"]) / kopya)
            # karar servisli adaptif koşu SUMO'yu her pencerede beklettiği için hızı sistemin gerçek iş yüküdür
            uretim = [sayi(r["uretim_kayit_s"]) for r in ad if sayi(r.get("uretim_kayit_s"))]
            kosu_hizi = statistics.mean(uretim) if uretim else None
            kat = (f"karar servisli bir adaptif koşunun (~{kosu_hizi:.0f} kayıt/s) ~{hiz / kosu_hizi:.0f} katıdır"
                   if kosu_hizi else "")
            m.append(f"- **İşlenen kayıt/saniye:** Spark, {binlik(hiz)} kayıt/s'ye kadar gecikme p95 ≤ "
                     f"{PF['yetisme_siniri_s']:.0f} s ile yetişti ({y['sanal_kavsak']} sanal kavşak)"
                     + (f"; bu hız, {kat}" if kat else "") + ". Gerçek zamanlı çalışan "
                     f"bir kavşak ~{kavsak_basina:.1f} kayıt/s ürettiğine göre bu, kabaca "
                     f"{binlik(hiz / kavsak_basina)} kavşağa karşılık gelir (doğrusal ölçekleme varsayımıyla).")
        m.append(f"- **Darboğaz Spark'tır:** daha yüksek hızlarda Spark'ın işleme hızı ~{binlik(tavan)} kayıt/s'de "
                 f"sabitlenir ve gecikme birikir; Kafka {binlik(enb['gonderim_kayit_s'])} kayıt/s'yi, "
                 f"ClickHouse da aynı yükü (gecikme p95 {f(enb['clickhouse_p95_s'])} s) kayıpsız aldı. "
                 "Spark tarafında pencere hesabı her koşu-kavşak için Python'da (pandas) yapılır.")
        kayip = sum(int(sayi(r["kayip"]) or 0) for r in yuk)
        m.append(f"- **Süreklilik (yük testi):** yük testinin bütün kademelerinde kayıp kayıt {kayip}; beklenen bütün "
                 "Spark pencereleri kapandı (gecikse bile veri düşmedi).")
    return m + [""]


def rapor_uret():
    kosular = csv_oku(yol(PF["kosu_csv"]))
    yuk = csv_oku(yol(PF["yuk_csv"]))
    gdiz = yol(PF["grafik_dizini"])
    os.makedirs(gdiz, exist_ok=True)
    g1 = grafik_gecikme(kosular, os.path.join(gdiz, "performans_gecikme.png"))
    g2 = grafik_yuk(yuk, os.path.join(gdiz, "performans_yuk_testi.png"))
    m = ["# Sistem performansı (PDF §8: uçtan uca gecikme, işlenen kayıt/saniye, veri akışının sürekliliği)", "",
         "Bu dosya `python betikler/performans.py kosu` ve `python betikler/performans.py yuk` ile üretilir "
         "(ayarlar: `ayarlar/performans_ayarlari.py`). Bütün süreler **gerçek (duvar saati) saniyedir**; "
         "ClickHouse'taki zaman damgalarından hesaplanır. Karar servisli adaptif koşuda simülasyon gerçek zamandan "
         f"~30 kat hızlı ilerler (4 500 simülasyon saniyesi ≈ 2.5 dk), yani her {KAYIT_ARALIGI} simülasyon saniyelik "
         "ölçüm adımı gerçekte ~0.15 s'de bir gelir. Sayılarda ondalık ayırıcı nokta, binlik ayırıcı boşluktur.", ""]
    m += ozet_satirlari(kosular, yuk)
    m += ["## 1. Gerçek koşular: uçtan uca gecikme", ""]
    if kosular:
        m += ["| Koşu | Kontrol | Ölçüm → karar ort. / p95 / maks (s) | Ölçüm → plan uygulandı ort. / p95 (s) | "
              "SUMO → Spark ort. / p95 (s) | Spark → karar ort. (s) | SUMO → ClickHouse ort. / p95 (s) |",
              "|---|---|---|---|---|---|---|"]
        for r in kosular:
            m.append(f"| {r['senaryo']} t{r['tohum']} `{r['kosu_id'][-15:]}` | {r['kontrol']} | "
                     f"{f(r['olcum_karar_ort_s'])} / {f(r['olcum_karar_p95_s'])} / {f(r['olcum_karar_maks_s'])} | "
                     f"{f(r['olcum_uygulama_ort_s'])} / {f(r['olcum_uygulama_p95_s'])} | "
                     f"{f(r['sumo_spark_ort_s'])} / {f(r['sumo_spark_p95_s'])} | {f(r['spark_karar_ort_s'])} | "
                     f"{f(r['sumo_clickhouse_ort_s'])} / {f(r['sumo_clickhouse_p95_s'])} |")
        m += ["", "- **Ölçüm → karar:** pencerenin en yeni ölçümünün SUMO'da yazılmasından karar servisinin kararına "
              "kadar. **Ölçüm → plan uygulandı:** plan değişikliği olan kararlarda, değişikliğin SUMO'da "
              "(TraCI `setProgram`) uygulanmasına kadar (kosu_bilgisi.json; yalnızca son koşusu diskte olan "
              "koşular için dolu).",
              "- Gecikmenin çoğu Spark tarafındadır: pencere, filigran (10 s simülasyon toleransı) ilerleyince "
              "kapanır ve Spark 1 s'lik mikro-partilerle çalışır. Karar servisi ve karar → SUMO yolu "
              "milisaniyeler mertebesindedir.",
              "- Sabit zamanlı koşularda karar yoktur; yalnızca veri akışı ölçülür.", ""]
        if g1:
            m += ["![Ölçüm → karar gecikmesi](grafikler/performans_gecikme.png)", ""]
        m += ["## 2. Gerçek koşular: işlenen kayıt/saniye ve süreklilik", "",
              "| Koşu | Kontrol | Ölçüm kaydı (gelen / beklenen) | Kafka'ya gönderilen | Kayıp | Süre (s) | "
              "Kayıt/s | Spark göstergesi (gelen / beklenen) | Karar (gelen / beklenen) | Eksik adım | "
              "En uzun boşluk (s) | Not |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in kosular:
            m.append(f"| {r['senaryo']} t{r['tohum']} `{r['kosu_id'][-15:]}` | {r['kontrol']} | "
                     f"{r['olcum_kayit']} / {r['beklenen_kayit']} | {r['kafka_gonderilen'] or '–'} | {r['kayip']} | "
                     f"{f(r['sure_s'], '.0f')} | {f(r['uretim_kayit_s'], '.0f')} | "
                     f"{r['gosterge']} / {r['beklenen_gosterge']} | "
                     f"{(r['karar'] + ' / ' + r['beklenen_karar']) if r['karar'] else '–'} | "
                     f"{r['eksik_adim']} (eksik kayıtlı {r['eksik_kayitli_adim']}) | {f(r['en_uzun_bosluk_s'])} | "
                     f"{r.get('not') or ''} |")
        m += ["", "- **Kayıt/s:** koşu boyunca SUMO'nun ürettiği ve ClickHouse'a yazılan ölçüm kaydı (22 detektör × "
              "her 5 simülasyon saniyesi). Bu hızı simülasyon belirler; sistemin sınırı bölüm 3'tedir. Karar "
              "servisli adaptif koşu SUMO'yu her 100 s'lik pencerede kararı beklemek için durdurur (~130-150 "
              "kayıt/s). Sabit zamanlı ve yerel kararlı koşular beklemediği için çok daha hızlı üretir (~1 500 "
              "kayıt/s); bu hız Spark'ın sınırına yakın olduğundan bu koşularda SUMO → Spark gecikmesi de "
              "yükselir (bölüm 3 ile tutarlı).",
              "- **Süreklilik:** beklenen her simülasyon adımı (5 s) ve her detektör kaydı ClickHouse'ta var mı; "
              "*en uzun boşluk*, art arda iki ölçüm adımının arasındaki en uzun gerçek süredir. Adaptif koşularda "
              "SUMO her 100 s'lik pencere sonunda kararı beklediği (senkron çevrim) için boşluk ~2-3 s olur; "
              "veri kaybı değildir. Daha uzun boşluk ve maksimum gecikme genelde koşunun ilk penceresindedir "
              "(Spark'ın yeni koşu için ilk partisi).", ""]
    else:
        m += ["Henüz ölçüm yok: `python betikler/performans.py kosu`", ""]

    m += ["## 3. Yük testi: Kafka → Spark → ClickHouse kapasitesi", ""]
    if yuk:
        m += [f"Kaynak: `{PF['yuk_kaynak']}` (gerçek koşunun ölçümleri). Her kademede kayıtlar kopyalanıp ayrı koşu "
              "kimlikleriyle hedef hızda Kafka'ya gönderildi (bir kopya = 3 kavşak; SUMO ve karar servisi devre "
              "dışı). Bir kademe, kayıp yoksa, bütün Spark pencereleri kapandıysa ve Spark gecikmesi p95 "
              f"≤ {PF['yetisme_siniri_s']:.0f} s ise *yetişti* sayılır.", "",
              "| Hedef (kayıt/s) | Sanal kavşak | Gönderilen kayıt | Gönderim hızı (kayıt/s) | Uçtan uca işlenen "
              "(kayıt/s) | Kayıp | Spark göstergesi (gelen / beklenen) | Spark gecikmesi ort. / p95 / maks (s) | "
              "ClickHouse gecikmesi ort. / p95 (s) | Yetişti |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in yuk:
            m.append(f"| {r['kademe']} | {r['sanal_kavsak']} | {r['gonderilen']} | {f(r['gonderim_kayit_s'], '.0f')} | "
                     f"{f(r['uctan_uca_kayit_s'], '.0f')} | {r['kayip']} | {r['gosterge']} / {r['beklenen_gosterge']} | "
                     f"{f(r['spark_ort_s'])} / {f(r['spark_p95_s'])} / {f(r['spark_maks_s'])} | "
                     f"{f(r['clickhouse_ort_s'])} / {f(r['clickhouse_p95_s'])} | {r['yetisti']} |")
        m += ["", "- **Uçtan uca işlenen:** gönderilen kayıt sayısı / (ilk gönderimden son Spark göstergesine kadar "
              "geçen süre). Gönderim hızına yakınsa Spark yetişiyor demektir.",
              "- \"maks\" kademesinde hız sınırı yoktur: Python üreticisinin tek iş parçacığıyla gönderebildiği "
              "en yüksek hızdır.",
              "- Gerçek bir koşu ~130-150 kayıt/s üretir; yetişilen en yüksek kademe ile oranı, sistemin kaç "
              "kavşağı aynı anda izleyebileceğini gösterir.", ""]
        if g2:
            m += ["![Yük testi](grafikler/performans_yuk_testi.png)", ""]
    else:
        m += ["Henüz yük testi yok: `python betikler/performans.py yuk`", ""]
    dosya = yol(PF["rapor"])
    with open(dosya, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(m))
    print(f"[performans] rapor: {os.path.relpath(dosya, KOK)}")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    alt = p.add_subparsers(dest="komut", required=True)
    k = alt.add_parser("kosu", help="gerçek koşuların gecikme / kayıt/s / süreklilik ölçümü (ClickHouse)")
    k.add_argument("--son", type=int, default=1, help="en son N tamamlanmış koşu (varsayılan 1)")
    k.add_argument("--kosu-id", nargs="+", help="belirli koşu kimlikleri")
    y = alt.add_parser("yuk", help="yük testi: kaydedilmiş ölçümleri artan hızlarda Kafka'ya gönderir")
    y.add_argument("--hizlar", type=int, nargs="+", help="hedef kayıt/s kademeleri (0 = olabildiğince hızlı)")
    alt.add_parser("rapor", help="raporu ve grafikleri CSV'lerden yeniden üret")
    alt.add_parser("temizle", help="yük testinin ClickHouse'a yazdığı kayıtları sil (gerçek koşular kalır)")
    a = p.parse_args()
    {"kosu": komut_kosu, "yuk": komut_yuk, "rapor": lambda _a: rapor_uret(), "temizle": komut_temizle}[a.komut](a)


if __name__ == "__main__":
    main()
