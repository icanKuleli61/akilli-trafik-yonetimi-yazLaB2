"""Uçtan uca test: bütün sistemi gerçek servislerle çalıştırır ve her halkayı denetler. Ayarlar: ayarlar/test_ayarlari.py

Çalıştırma (servisler açık olmalı: docker compose up -d --build):
  docker compose run --rm simulasyon python betikler/uctan_uca_test.py               # S1 sabit + S2 adaptif (~4 dk)
  docker compose run --rm simulasyon python betikler/uctan_uca_test.py --kosu S3 adaptif 43
  python betikler/uctan_uca_test.py                   # bilgisayarda (SUMO kurulu, SUMO_HOME tanımlı)

Ne denetlenir?
  0. Ön koşul: Kafka (4 topic), Spark (2 akış sorgusu), karar servisi ve ClickHouse Kafka tüketicileri çalışıyor;
     ClickHouse tabloları ve Grafana panosu var. Biri eksikse koşu başlamaz (adaptif koşu kararları beklerken
     dakikalarca takılmasın diye).
  Her koşu için (SUMO gerçekten çalıştırılır, --ozet-yok: depodaki deney tabloları değişmez):
  1. SUMO -> Kafka:            gönderilen = teslim edilen = kaydedilen ölçüm, teslim hatası 0
  2. Kafka -> ClickHouse:      ölçümlerin hepsi geldi (kayıp 0, çift kayıt 0), koşu başladı / bitti olayları var
  3. Süreklilik:               her simülasyon adımı (5 s) ve her detektör kaydı var
  4. Kafka -> Spark:           beklenen her pencere göstergesi (10 / 60 / 100 s) üretildi
  5. Spark -> karar servisi:   (adaptif) her 100 s pencere ve her kavşak için bir karar
  6. Karar servisi -> SUMO:    (adaptif) SUMO'nun aldığı karar = karar servisinin verdiği, eksik 0; uygulanan plan
                               değişikliği sayısı = karar servisinin istediği
  7. Gecikme:                  (adaptif) ölçüm -> karar p95 <= sınır
  8. Tekrarlanabilirlik:       (adaptif) 132 kararın hepsi ClickHouse'taki önceki tamamlanmış aynı koşularla
                               (aynı senaryo + tohum) aynı; trafik metrikleri depodaki deney tablosuyla
                               (metrik_ozeti.csv) aynı. Tablo eski bir adaptif sürümüyle üretilmişse (plan
                               değişikliği sayısı farklı) fark UYARI olarak yazılır: --deney tabloyu yeniler.
  9. Grafana:                  pano, koşunun verisini ClickHouse'tan okuyabiliyor
  10. Hata tablosu:            test boyunca çözülemeyen Kafka mesajı yok

Sonuç ekrana ve sonuclar/uctan_uca_test_raporu.md dosyasına yazılır. Çıkış kodu: 0 = hepsi geçti, 1 = kalan var.
"""
import argparse
import contextlib
import csv
import datetime
import io
import json
import logging
import math
import os
import platform
import subprocess
import sys
import time
import urllib.request

BETIKLER = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(BETIKLER)
sys.path.insert(0, KOK)
sys.path.insert(0, BETIKLER)

import performans as pf  # noqa: E402  (ClickHouse sorguları ve koşu ölçümü; stdout'u UTF-8 yapar)

AY = pf.AY
TS = AY["test"]
TOPICLER = AY["kafka_topicler"]
KAFKA = AY["kafka"]["sunucu"]
TABLOLAR = ["olcumler", "gostergeler", "kararlar", "kosular", "hatalar"]

GECTI, KALDI, UYARI = "GEÇTİ", "KALDI", "UYARI"
ISARET = {GECTI: "✓", KALDI: "✗", UYARI: "!"}


class Sonuclar:
    """Denetim sonuçlarını bölüm bölüm toplar ve ekrana yazar."""

    def __init__(self):
        self.bolumler = []          # [(başlık, [(ad, durum, ayrıntı), ...])]

    def bolum(self, baslik):
        self.bolumler.append((baslik, []))
        print(f"\n== {baslik}", flush=True)

    def ekle(self, ad, kosul, ayrinti="", durum=None):
        durum = durum or (GECTI if kosul else KALDI)
        self.bolumler[-1][1].append((ad, durum, ayrinti))
        print(f"  [{ISARET[durum]}] {ad}" + (f": {ayrinti}" if ayrinti else ""), flush=True)
        return durum == GECTI

    def say(self, durum):
        return sum(1 for _, s in self.bolumler for _, d, _ in s if d == durum)


# ------------------------------------------------------------------------------------------------ yardımcılar
def http_json(url, veri=None, zaman_asimi=10):
    istek = urllib.request.Request(url, data=json.dumps(veri).encode() if veri is not None else None,
                                   headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=zaman_asimi) as y:
        return json.loads(y.read().decode("utf-8"))


def http_metin(url, zaman_asimi=10):
    with urllib.request.urlopen(url, timeout=zaman_asimi) as y:
        return y.read().decode("utf-8", "replace")


def kafka_yonetici():
    from confluent_kafka.admin import AdminClient
    sessiz = logging.getLogger("uctan_uca.kafka")     # librdkafka bağlantı iletileri ekrana basılmasın
    sessiz.addHandler(logging.NullHandler())
    sessiz.propagate = False
    return AdminClient({"bootstrap.servers": KAFKA, "logger": sessiz})


def grafana_sorgu(sql):
    """Grafana'nın ClickHouse veri kaynağı üzerinden sorgu (panoların kullandığı yol). Tek değer döndürür."""
    cevap = http_json(f"{TS['grafana_url']}/api/ds/query", {
        "from": "now-24h", "to": "now",
        "queries": [{"refId": "A", "datasource": {"uid": TS["grafana_veri_kaynagi_uid"]},
                     "rawSql": sql, "format": 1, "queryType": "table"}]})
    sonuc = cevap["results"]["A"]
    if sonuc.get("error"):
        raise RuntimeError(sonuc["error"])
    return sonuc["frames"][0]["data"]["values"][0][0]


def sayi_veya_metin(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return x


def sayi_esit(a, b, tol):
    """CSV'deki iki değer aynı mı (sayıysa göreli tolerans, boş/nan ise ikisi de boş/nan)."""
    if a == b:
        return True
    try:
        x, y = float(a), float(b)
    except ValueError:
        return False
    if math.isnan(x) or math.isnan(y):
        return math.isnan(x) and math.isnan(y)
    return abs(x - y) <= tol * max(abs(x), abs(y), 1.0)


# ------------------------------------------------------------------------------------------------ ön koşul
def on_kosul(s):
    s.bolum("Ön koşul: servisler")
    tamam = True
    # Kafka + topic'ler
    try:
        yon = kafka_yonetici()
        var = set(yon.list_topics(timeout=10).topics)
        eksik = [t["ad"] for t in TOPICLER.values() if t["ad"] not in var]
        tamam &= s.ekle("Kafka erişilebilir, topic'ler var", not eksik,
                        f"{KAFKA}; " + (f"eksik: {eksik}" if eksik else ", ".join(t["ad"] for t in TOPICLER.values())))
        # Kafka tüketicileri: karar servisi ve ClickHouse'un Kafka motorları (grupta en az bir etkin üye)
        gruplar = [AY["karar"]["tuketici_grubu"]] + [f"clickhouse-{a}" for a in ("olcumler", "gostergeler", "kararlar", "kosular")]
        etkin = {}
        for g, f in yon.describe_consumer_groups(gruplar).items():
            try:
                etkin[g] = len(f.result().members)
            except Exception:
                etkin[g] = 0
        bos = [g for g in gruplar if not etkin.get(g)]
        tamam &= s.ekle("Karar servisi ve ClickHouse Kafka'yı dinliyor", not bos,
                        (f"üyesi olmayan tüketici grubu: {bos}" if bos else f"{len(gruplar)} tüketici grubu etkin"))
    except Exception as e:
        tamam &= s.ekle("Kafka erişilebilir", False, f"{KAFKA}: {e}")
    # Spark: iki akış sorgusu (göstergeler + geçersiz mesaj sayacı) çalışıyor
    try:
        sayfa = http_metin(f"{TS['spark_ui_url']}/StreamingQuery/")
        import re
        m = re.search(r"Active Streaming Queries \((\d+)\)", sayfa)
        n = int(m.group(1)) if m else 0
        tamam &= s.ekle("Spark akış sorguları çalışıyor", n >= 2, f"etkin sorgu {n} ({TS['spark_ui_url']})")
    except Exception as e:
        tamam &= s.ekle("Spark arayüzüne ulaşılabiliyor", False, f"{TS['spark_ui_url']}: {e}")
    # ClickHouse tabloları
    try:
        var = {r["name"] for r in pf.satirlar("SELECT name FROM system.tables WHERE database = currentDatabase()")}
        eksik = [t for t in TABLOLAR if t not in var]
        tamam &= s.ekle("ClickHouse tabloları var", not eksik, f"eksik: {eksik}" if eksik else ", ".join(TABLOLAR))
    except SystemExit as e:
        tamam &= s.ekle("ClickHouse erişilebilir", False, str(e).splitlines()[0])
    # Grafana: sağlık, pano, veri kaynağı
    try:
        saglik = http_json(f"{TS['grafana_url']}/api/health")
        pano = http_json(f"{TS['grafana_url']}/api/dashboards/uid/{TS['grafana_pano_uid']}")
        panel = len(pano["dashboard"].get("panels", []))
        n = grafana_sorgu("SELECT count() FROM olcumler")
        tamam &= s.ekle("Grafana panosu ClickHouse'u okuyor", saglik.get("database") == "ok" and panel > 0,
                        f"Grafana {saglik.get('version')}, pano '{pano['dashboard']['title']}' ({panel} panel), "
                        f"veri kaynağından okunan ölçüm {n}")
    except Exception as e:
        tamam &= s.ekle("Grafana erişilebilir", False, f"{TS['grafana_url']}: {e}")
    return tamam


# ------------------------------------------------------------------------------------------------ koşu
def kosu_calistir(senaryo, kontrol, tohum):
    """ana.py ile koşuyu çalıştırır; özet satırlarını ekrana aktarır. Dönüş: (çıkış kodu, son satırlar)."""
    komut = [sys.executable, os.path.join(BETIKLER, "ana.py"), "--senaryo", senaryo, "--kontrol", kontrol,
             "--tohum", str(tohum), "--ozet-yok"]
    if kontrol == "adaptif":
        komut += ["--karar", "servis"]
    son = []
    with subprocess.Popen(komut, cwd=KOK, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                          encoding="utf-8", errors="replace") as p:
        for satir in p.stdout:
            son = (son + [satir.rstrip()])[-40:]
            if any(k in satir for k in (">>>", "plan değişikliği", "karar servisi:", "canlı veri:", "kafka:",
                                        "[WARNING]", "[ERROR]", "Traceback")):
                print("    " + satir.strip(), flush=True)
    return p.returncode, son


def veriyi_bekle(kosu_id, kontrol, gonderilen):
    """ClickHouse'a ölçümlerin, Spark göstergelerinin ve kararların hepsi gelene kadar (en çok veri_bekleme_s) bekler."""
    bitis = time.time() + TS["veri_bekleme_s"]
    olcum = None
    while True:
        try:
            olcum = pf.kosu_olc(kosu_id)
        except SystemExit:
            olcum = None
        tamam = (olcum is not None and olcum["olcum_kayit"] >= gonderilen
                 and (olcum["gosterge"] or 0) >= olcum["beklenen_gosterge"]
                 and (kontrol != "adaptif" or (olcum.get("karar") or 0) >= (olcum.get("beklenen_karar") or 0)))
        if tamam or time.time() > bitis:
            return olcum
        time.sleep(5)


def karar_imzalari(senaryo, tohum, beklenen):
    """Aynı senaryo + tohumla karar servisiyle yapılmış, kararları tam (beklenen sayıda) olan adaptif koşuların karar
    dizisi imzası. İmza: (pencere bitişi, kavşak, düzey, hedef plan, plan değişti mi) dizisinin özeti.

    Yalnızca SUMO'nun kararları gerçekten beklediği (karar servisiyle yapılan) koşular alınır: o koşularda her
    pencereden sonraki ilk ölçüm, o pencerenin kararından sonra yazılır. `--karar yerel` koşusunda SUMO beklemez
    (karar servisi yine de karar yayınlar ama SUMO uygulamaz); bu koşular karşılaştırmaya girmez."""
    aralik = AY["canli_veri"]["kayit_araligi_s"]
    sonraki = math.ceil(AY["spark"]["gecikme_toleransi_s"] / aralik) * aralik + aralik
    return {r["kosu_id"]: r["imza"] for r in pf.satirlar(f"""
        WITH k AS (SELECT kosu_id, pencere_bitis_s, max(karar_zamani) AS kz FROM kararlar FINAL
                   WHERE senaryo = '{senaryo}' AND tohum = {tohum} AND kontrol = 'adaptif'
                   GROUP BY kosu_id, pencere_bitis_s),
             o AS (SELECT kosu_id, zaman_s, min(duvar_zamani) AS ilk FROM olcumler
                   WHERE senaryo = '{senaryo}' AND tohum = {tohum} AND kontrol = 'adaptif' GROUP BY kosu_id, zaman_s),
             servis AS (SELECT k.kosu_id AS kosu_id FROM k INNER JOIN o
                        ON o.kosu_id = k.kosu_id AND o.zaman_s = k.pencere_bitis_s + {sonraki}
                        GROUP BY k.kosu_id HAVING countIf(o.ilk > k.kz) >= 0.9 * count())
        SELECT kosu_id, toString(cityHash64(groupArraySorted(100000)(
                   (pencere_bitis_s, kavsak, duzey, hedef_plan, plan_degisimi)))) AS imza
        FROM kararlar FINAL WHERE senaryo = '{senaryo}' AND tohum = {tohum} AND kontrol = 'adaptif'
              AND kosu_id IN (SELECT kosu_id FROM servis)
        GROUP BY kosu_id HAVING count() = {int(beklenen)}""")}


def metrik_karsilastir(senaryo, kontrol, tohum, dizin):
    """Koşunun trafik metrikleri (sonuclari_ozetle.py ile) depodaki metrik_ozeti.csv satırıyla aynı mı?"""
    from sonuclari_ozetle import kosu_ozeti, tablo_yaz
    ad = f"{senaryo} {kontrol} t{tohum}"
    with contextlib.redirect_stdout(io.StringIO()):
        yeni = tablo_yaz({ad: kosu_ozeti(dizin)})[0]
    yol = os.path.join(KOK, TS["metrik_tablosu"])
    with open(yol, encoding="utf-8") as f:
        eski = next((r for r in csv.DictReader(f) if r["kosu"] == ad), None)
    if eski is None:
        return None, f"{TS['metrik_tablosu']} dosyasında '{ad}' satırı yok (önce --deney)", yeni
    farkli = [(k, eski[k], yeni.get(k)) for k in eski
              if k not in ("kosu", "senaryo", "kontrol", "tohum")
              and not sayi_esit(str(eski[k]), "" if yeni.get(k) is None else str(yeni.get(k)), TS["metrik_toleransi"])]
    return farkli, f"{len(eski) - 4} metrik", yeni


def kosu_test(s, senaryo, kontrol, tohum):
    from ortak import kosu_dizini
    s.bolum(f"Koşu: {senaryo} {kontrol} tohum {tohum}")
    dizin = kosu_dizini(AY, senaryo, kontrol, tohum)
    bilgi_yolu = os.path.join(dizin, "kosu_bilgisi.json")
    t0 = time.time()
    kod, son = kosu_calistir(senaryo, kontrol, tohum)
    sure = time.time() - t0
    yeni_bilgi = os.path.exists(bilgi_yolu) and os.path.getmtime(bilgi_yolu) >= t0
    if not s.ekle("SUMO koşusu tamamlandı", kod == 0 and yeni_bilgi, f"{sure:.0f} s, çıkış kodu {kod}"):
        print("\n".join("    | " + x for x in son))
        return None
    with open(bilgi_yolu, encoding="utf-8") as f:
        bilgi = json.load(f)
    cv = bilgi.get("canli_veri") or {}
    kf = cv.get("kafka") or {}
    kosu_id = kf.get("kosu_id")
    gonderilen = kf.get("gonderilen") or 0
    s.ekle("SUMO -> Kafka: bütün ölçümler teslim edildi",
           kosu_id and gonderilen == kf.get("teslim_edilen") == cv.get("kayit_sayisi") and not kf.get("teslim_hatasi")
           and not kf.get("kuyruk_dolu_dusen"),
           f"kayıt {cv.get('kayit_sayisi')}, gönderilen {gonderilen}, teslim {kf.get('teslim_edilen')}, "
           f"hata {kf.get('teslim_hatasi')} (koşu {kosu_id})")
    if not kosu_id:
        return None

    olcum = veriyi_bekle(kosu_id, kontrol, gonderilen)
    if olcum is None:
        s.ekle("Kafka -> ClickHouse", False, f"{TS['veri_bekleme_s']} s içinde hiç ölçüm gelmedi")
        return {"kosu_id": kosu_id}
    olaylar = {r["olay"] for r in pf.satirlar(f"SELECT DISTINCT olay FROM kosular WHERE kosu_id = '{kosu_id}'")}
    s.ekle("Kafka -> ClickHouse: ölçümlerin hepsi saklandı",
           olcum["olcum_kayit"] == gonderilen and olcum["kayip"] == 0 and olcum["cift_kayit"] == 0
           and {"kosu_basladi", "kosu_bitti"} <= olaylar,
           f"{olcum['olcum_kayit']} / {gonderilen}, kayıp {olcum['kayip']}, çift {olcum['cift_kayit']}, "
           f"olaylar {sorted(olaylar)}, SUMO -> ClickHouse ort. {pf.f(olcum['sumo_clickhouse_ort_s'])} s")
    s.ekle("Süreklilik: her adım ve her detektör kaydı var",
           olcum["eksik_adim"] == 0 and olcum["eksik_kayitli_adim"] == 0,
           f"eksik adım {olcum['eksik_adim']}, eksik kayıtlı adım {olcum['eksik_kayitli_adim']}, "
           f"en uzun boşluk {pf.f(olcum['en_uzun_bosluk_s'])} s")
    s.ekle("Kafka -> Spark: pencere göstergelerinin hepsi üretildi",
           olcum["gosterge"] == olcum["beklenen_gosterge"],
           f"{olcum['gosterge']} / {olcum['beklenen_gosterge']} (pencereler {AY['spark']['pencereler_s']} s), "
           f"SUMO -> Spark ort. {pf.f(olcum['sumo_spark_ort_s'])} s")

    if kontrol == "adaptif":
        sv = ((bilgi.get("adaptif") or {}).get("servis")) or {}
        s.ekle("Spark -> karar servisi: her pencere ve kavşak için karar",
               olcum.get("karar") == olcum.get("beklenen_karar"),
               f"{olcum.get('karar')} / {olcum.get('beklenen_karar')}")
        sumo_degisim = (bilgi.get("adaptif") or {}).get("plan_degisikligi")
        s.ekle("Karar servisi -> SUMO: kararlar alındı ve uygulandı",
               sv.get("alinan_karar") == olcum.get("karar") and sv.get("eksik_karar") == 0
               and sumo_degisim == olcum.get("plan_degisimi"),
               f"SUMO'nun aldığı {sv.get('alinan_karar')}, eksik {sv.get('eksik_karar')}; plan değişikliği: "
               f"karar servisi {olcum.get('plan_degisimi')}, SUMO'da uygulanan {sumo_degisim}")
        p95 = olcum.get("olcum_karar_p95_s")
        s.ekle(f"Uçtan uca gecikme (ölçüm -> karar) p95 <= {TS['gecikme_p95_siniri_s']} s",
               p95 is not None and p95 <= TS["gecikme_p95_siniri_s"],
               f"ort. {pf.f(olcum.get('olcum_karar_ort_s'))} s, p95 {pf.f(p95)} s, "
               f"maks {pf.f(olcum.get('olcum_karar_maks_s'))} s")

    if kontrol == "adaptif" and olcum.get("karar"):
        imzalar = karar_imzalari(senaryo, tohum, olcum["beklenen_karar"])
        bu = imzalar.pop(kosu_id, None)
        ayni = [k for k, v in imzalar.items() if v == bu]
        if not imzalar:
            s.ekle("Tekrarlanabilirlik: kararlar önceki koşularla aynı", False,
                   "ClickHouse'ta karşılaştırılacak önceki tamamlanmış koşu yok (ilk koşu)", durum=UYARI)
        else:
            s.ekle("Tekrarlanabilirlik: kararlar önceki koşularla aynı", bu is not None and len(ayni) == len(imzalar),
                   f"{olcum['karar']} kararın hepsi karar servisiyle yapılmış önceki {len(ayni)} / {len(imzalar)} "
                   f"tamamlanmış {senaryo} t{tohum} koşusuyla aynı" + ("" if len(ayni) == len(imzalar) else
                                        f"; farklı: {sorted(set(imzalar) - set(ayni))[:3]}"))

    farkli, ayrinti, yeni = metrik_karsilastir(senaryo, kontrol, tohum, dizin)
    ad = "Tekrarlanabilirlik: trafik metrikleri depodaki deney tablosuyla aynı"
    if farkli is None:
        s.ekle(ad, False, ayrinti, durum=UYARI)
    elif not farkli:
        s.ekle(ad, True, f"{ayrinti} aynı ({TS['metrik_tablosu']})")
    else:
        fark = "; ".join(f"{k} {pf.f(sayi_veya_metin(a))} -> {pf.f(sayi_veya_metin(b))}" for k, a, b in farkli[:4])
        plan = dict((k, (a, b)) for k, a, b in farkli).get("plan_degisikligi")
        if kontrol == "adaptif" and plan:
            # tablo bu karar mantığıyla üretilmemiş: sistem hatası değil, tablo eski
            s.ekle(ad, False, f"depodaki tablo eski bir adaptif sürümüyle üretilmiş (plan değişikliği {plan[0]}, bu "
                              f"koşuda {plan[1]}); `ana.py --deney` tabloyu yeniler. Fark: {fark}", durum=UYARI)
        else:
            s.ekle(ad, False, f"farklı: {fark}")
    try:
        n = grafana_sorgu(f"SELECT count() FROM kararlar FINAL WHERE kosu_id = '{kosu_id}'" if kontrol == "adaptif"
                          else f"SELECT uniqExact(zaman_s, detektor) FROM olcumler WHERE kosu_id = '{kosu_id}'")
        beklenen = olcum.get("karar") if kontrol == "adaptif" else olcum["olcum_kayit"]
        s.ekle("Grafana: koşunun verisi panoda okunabiliyor", int(n) == beklenen,
               f"Grafana'nın okuduğu {'karar' if kontrol == 'adaptif' else 'ölçüm'} {n} / {beklenen}")
    except Exception as e:
        s.ekle("Grafana: koşunun verisi panoda okunabiliyor", False, str(e))
    return {"kosu_id": kosu_id, "olcum": olcum, "sure_s": sure}


# ------------------------------------------------------------------------------------------------ rapor
def rapor_yaz(s, kosular, baslangic, sure):
    gecen, kalan, uyari = s.say(GECTI), s.say(KALDI), s.say(UYARI)
    try:
        surum = subprocess.run([os.path.join(os.environ.get("SUMO_HOME", ""), "bin", "sumo"), "--version"],
                               capture_output=True, text=True).stdout.splitlines()[0]
    except Exception:
        surum = "?"
    ortam = "Docker (simulasyon servisi)" if os.path.exists("/.dockerenv") else f"bilgisayar ({platform.system()})"
    m = ["# Uçtan uca test raporu", "",
         "`python betikler/uctan_uca_test.py` üretir (ayarlar: `ayarlar/test_ayarlari.py`). Test, bütün sistemi gerçek "
         "servislerle çalıştırır: SUMO (TraCI) → Kafka → Spark → karar servisi → SUMO, ClickHouse ve Grafana.", "",
         f"- **Sonuç: {'GEÇTİ' if not kalan else 'KALDI'}**: {gecen} denetim geçti, {kalan} kaldı, {uyari} uyarı.",
         f"- Tarih: {baslangic:%Y-%m-%d %H:%M}, süre {sure / 60:.1f} dk; ortam: {ortam}; {surum}.",
         f"- Koşular: " + ", ".join(f"{a} {b} t{c}" + (f" (`{k['kosu_id']}`)" if k and k.get("kosu_id") else "")
                                    for (a, b, c), k in kosular) + ".", ""]
    for baslik, satirlar in s.bolumler:
        m += [f"## {baslik}", "", "| Denetim | Sonuç | Ayrıntı |", "|---|---|---|"]
        m += [f"| {ad} | {ISARET[d]} {d} | {a.replace('|', '/')} |" for ad, d, a in satirlar]
        m.append("")
    m += ["## Neyi kanıtlar?", "",
          "- **Veri hattı kayıpsız:** SUMO'nun ürettiği her ölçüm Kafka'ya teslim edildi ve ClickHouse'a tam bir kez "
          "yazıldı; her simülasyon adımı var.",
          "- **Analiz katmanı:** Spark, her koşu ve kavşak için beklenen bütün pencere göstergelerini üretti.",
          "- **Kapalı çevrim:** karar servisi her pencere ve kavşak için karar verdi; SUMO bu kararların hepsini aldı "
          "ve istenen plan değişikliklerinin hepsini TraCI ile uyguladı. Kararlar Spark'ta değil, ayrı serviste "
          "verilir (PDF §4).",
          "- **Tekrarlanabilirlik:** aynı rota + aynı tohumla kapalı çevrimin bütün kararları, ClickHouse'taki karar "
          "servisiyle yapılmış önceki aynı koşularla karşılaştırılır; trafik sonuçları depodaki deney tablosuyla "
          "(`metrik_ozeti.csv`) karşılaştırılır.",
          "- **İzleme:** Grafana panosu aynı veriyi ClickHouse'tan okuyor.", ""]
    yol = os.path.join(KOK, TS["rapor"])
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(m))
    return yol


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--kosu", nargs=3, action="append", metavar=("SENARYO", "KONTROL", "TOHUM"),
                   help="çalıştırılacak koşu (birden çok verilebilir); varsayılan: " +
                        ", ".join(f"{a} {b} {c}" for a, b, c in TS["kosular"]))
    p.add_argument("--rapor-yok", action="store_true", help="rapor dosyasını yazma (yalnızca ekrana)")
    a = p.parse_args()
    kosular = [(k[0], k[1], int(k[2])) for k in a.kosu] if a.kosu else TS["kosular"]
    for sen, kon, _ in kosular:
        if sen not in AY["senaryolar"] or kon not in ("sabit", "adaptif"):
            p.error(f"geçersiz koşu: {sen} {kon} (senaryo: {list(AY['senaryolar'])}, kontrol: sabit | adaptif)")

    baslangic, t0 = datetime.datetime.now(), time.time()
    print(f"[test] uçtan uca test: {', '.join(f'{x} {y} t{z}' for x, y, z in kosular)} | Kafka {KAFKA} | "
          f"ClickHouse {AY['clickhouse']['url']} | Grafana {TS['grafana_url']}", flush=True)
    s = Sonuclar()
    sonuc = []
    if on_kosul(s):
        for k in kosular:
            sonuc.append((k, kosu_test(s, *k)))
        s.bolum("Hata tablosu")
        try:
            n = pf.tek(f"SELECT count() AS n FROM hatalar WHERE eklenme >= fromUnixTimestamp64Milli({int(t0 * 1000)})")["n"]
            s.ekle("Test boyunca çözülemeyen Kafka mesajı yok", n == 0, f"ClickHouse hatalar tablosuna yeni satır: {n}")
        except SystemExit as e:
            s.ekle("Hata tablosu okunabildi", False, str(e).splitlines()[0])
    else:
        print("\n[test] ön koşul sağlanmadı: koşular çalıştırılmadı. Servisler açık mı? docker compose ps -a")
        sonuc = [(k, None) for k in kosular]
    sure = time.time() - t0
    gecen, kalan, uyari = s.say(GECTI), s.say(KALDI), s.say(UYARI)
    if not a.rapor_yok:
        print(f"\n[test] rapor: {os.path.relpath(rapor_yaz(s, sonuc, baslangic, sure), KOK)}")
    print(f"\n[test] SONUÇ: {'GEÇTİ' if not kalan else 'KALDI'} | {gecen} geçti, {kalan} kaldı, {uyari} uyarı "
          f"| {sure / 60:.1f} dk")
    sys.exit(1 if kalan else 0)


if __name__ == "__main__":
    main()
