"""Simülasyon ortamının uçtan uca doğrulaması (TraCI + çıktı analizi).

Kontroller:
  1. Ağ sorunsuz yükleniyor mu?
  2. En az 3 sinyalize kavşak var mı; çalışma kavşakları OSM'de gerçekten sinyalli mi?
  3. Kavşaklar birbirine bağlı mı (yol ağı üzerinden ardışık)?
  4. Sinyal planları çakışmasız mı; trafik ışıkları çalışıyor mu (faz geçişleri, döngü)?
  5. Araçlar oluşturuluyor ve rotalarını tamamlıyor mu?
  6. Araçlar kırmızıda duruyor, yeşilde geçiyor mu (kırmızıda kavşağa giren araç yok mu)?
  7. S2'de yoğunluk S1'e göre artıyor mu?
  8. S3'te kapasite azalmasının etkisi görülüyor mu?
Çıktı: sonuclar/dogrulama_raporu.md ve sonuclar/grafikler/*.png

Kullanım: python betikler/dogrula.py   (önce: python betikler/ana.py --senaryo hepsi --kontrol sabit)
Senaryo kontrolleri sabit zamanlı koşuları (sonuclar/<senaryo>/sabit/t<tohum>/) kullanır.
"""
import math
import os
import re
import xml.etree.ElementTree as ET
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from ortak import KOK, ayarlari_oku, kosu_dizini, sumo_araci, tam_yol  # noqa: E402
import sumolib  # noqa: E402
import traci  # noqa: E402
from sinyal_planlari_olustur import catisma_matrisi, dogrula as plan_dogrula, fazlari_genislet  # noqa: E402
from sonuclari_ozetle import kosu_ozeti  # noqa: E402
from talep_olustur import rota_yolu  # noqa: E402

ay = ayarlari_oku()
NET = tam_yol(ay["harita"]["ag"])
K = [k for k in ay["kavsaklar"] if k.startswith("K")]
GRAFIK = tam_yol("sonuclar/grafikler")
os.makedirs(GRAFIK, exist_ok=True)
sonuclar = []   # (kontrol, durum, ayrıntı)


def kaydet(ad, basarili, ayrinti):
    sonuclar.append((ad, "GEÇTİ" if basarili else "KALDI", ayrinti))
    print(f"[{'GEÇTİ' if basarili else 'KALDI'}] {ad}: {ayrinti}")


def mesafe_m(a, b):
    R = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    x = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))


# 1-3) Ağ, sinyaller, bağlantılar -------------------------------------------------------------
def ag_kontrolleri():
    net = sumolib.net.readNet(NET, withPrograms=True)
    kenar = [e for e in net.getEdges() if not e.isSpecial()]
    kaydet("1. Ağ yükleniyor", len(kenar) > 0,
           f"{len(kenar)} kenar, {len(net.getNodes())} düğüm, {len(net.getTrafficLights())} trafik ışığı")

    # OSM'deki gerçek sinyal düğümleri
    osm = ET.parse(tam_yol(ay["harita"]["osm"])).getroot()
    konum = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in osm.iter("node")}
    sinyal = [konum[n.get("id")] for n in osm.iter("node")
              if any(t.get("k") == "highway" and t.get("v") == "traffic_signals" for t in n.findall("tag"))]
    ayr = []
    hepsi_osm = True
    for k in K:
        merkez = [konum[str(i)] for i in ay["kavsaklar"][k]["osm_dugumleri"]]
        lat = sum(p[0] for p in merkez) / len(merkez)
        lon = sum(p[1] for p in merkez) / len(merkez)
        yakin = sum(1 for s in sinyal if mesafe_m((lat, lon), s) < 60)
        hepsi_osm &= yakin > 0
        tls = net.getTLS(k)
        ayr.append(f"{k}: {len(tls.getConnections())} bağlantı, OSM'de 60 m içinde {yakin} sinyal düğümü")
    tls_sayisi = len(net.getTrafficLights())
    kaydet("2. Tam 3 sinyalize kavşak (OSM kaynaklı)", len(K) == 3 and tls_sayisi == 3 and hepsi_osm,
           f"ağdaki trafik ışığı sayısı: {tls_sayisi}; " + "; ".join(ayr))

    # Ardışık kavşaklar arası en kısa yol (araç ağı üzerinden)
    ayr, bagli = [], True
    ciftler = [(a, b) for a, b in zip(K, K[1:])] + [(b, a) for a, b in zip(K, K[1:])]
    for a, b in ciftler:
        na, nb = net.getNode(ay["kavsaklar"][a]["dugum"]), net.getNode(ay["kavsaklar"][b]["dugum"])
        en_iyi = None
        for e1 in na.getOutgoing():
            for e2 in nb.getIncoming():
                yol, maliyet = net.getShortestPath(e1, e2, vClass="passenger")
                if yol and (en_iyi is None or maliyet < en_iyi[1]):
                    en_iyi = (yol, maliyet)
        if en_iyi:
            uz = sum(e.getLength() for e in en_iyi[0])
            ara = [e.getToNode() for e in en_iyi[0][:-1]
                   if e.getToNode().getType() == "traffic_light"]
            ayr.append(f"{a}->{b}: {uz:.0f} m (arada başka sinyal: {len(ara)})")
        else:
            bagli = False
            ayr.append(f"{a}->{b}: bağlantı YOK")
    kaydet("3. Kavşaklar birbirine bağlı", bagli, "; ".join(ayr))
    return net


# 4) Sinyal planları ---------------------------------------------------------------------------
def plan_kontrolu(net):
    foes = catisma_matrisi(NET)
    hatalar = []
    for tls_id, plan in ay["sinyal"]["planlar"].items():
        tls = net.getTLS(tls_id)
        n = 1 + max(c[2] for c in tls.getConnections())
        hatalar += plan_dogrula(tls_id, tls, fazlari_genislet(tls_id, plan, n),
                                foes[ay["kavsaklar"][tls_id]["dugum"]])
    kaydet("4a. Çakışan hareketlere aynı anda yeşil verilmiyor", not hatalar,
           "tüm fazlarda çakışan yeşil (G ya da g) çifti yok; her yeşil->kırmızı geçişinde sarı var" if not hatalar
           else "; ".join(hatalar[:5]))


# 4b-6) TraCI ile S1 koşusu ---------------------------------------------------------------------
def traci_kontrolleri():
    s = ay["simulasyon"]
    rota = rota_yolu(ay, "S1", s["varsayilan_tohum"])
    komut = [sumo_araci("sumo"), "-n", NET, "-r", rota,
             "-a", ",".join([tam_yol("simulasyon/araclar/arac_tipleri.add.xml"),
                             tam_yol("simulasyon/trafik_isiklari/sabit_zamanli.add.xml")]),
             "--seed", str(s["varsayilan_tohum"]), "--time-to-teleport", str(s["isinlanma_suresi"]),
             "--no-step-log", "--no-warnings", "--end", str(s["bitis"])]
    traci.start(komut)
    baglantilar = {k: traci.trafficlight.getControlledLinks(k) for k in K}
    global traci_faz_sayisi
    traci_faz_sayisi = {k: traci.trafficlight.getAllProgramLogics(k)[0].phases for k in K}
    traci_faz_sayisi = {k: next(p.phases for p in traci.trafficlight.getAllProgramLogics(k)
                                if p.programID == ay["sinyal"]["program_kimligi"]) for k in K}
    via_link = {k: {} for k in K}
    for k in K:
        for i, liste in enumerate(baglantilar[k]):
            for (gelen, giden, via) in liste:
                via_link[k][via] = (i, gelen)
    faz_gecisi = defaultdict(int)
    gorulen_faz = defaultdict(set)
    onceki_durum = {k: traci.trafficlight.getRedYellowGreenState(k) for k in K}
    onceki_via = {k: {v: set() for v in via_link[k]} for k in K}
    ihlal, kirmizi_bekleyen, yesil_gecis = 0, set(), 0
    ihlal_ornek = []
    program_ok = all(traci.trafficlight.getProgram(k) == ay["sinyal"]["program_kimligi"] for k in K)
    while traci.simulation.getMinExpectedNumber() > 0 and traci.simulation.getTime() < s["bitis"]:
        traci.simulationStep()
        t = traci.simulation.getTime()
        for k in K:
            durum = traci.trafficlight.getRedYellowGreenState(k)
            gorulen_faz[k].add(traci.trafficlight.getPhase(k))
            if durum != onceki_durum[k]:
                faz_gecisi[k] += 1
            for via, (i, gelen) in via_link[k].items():
                simdi = set(traci.lane.getLastStepVehicleIDs(via))
                yeni = simdi - onceki_via[k][via]
                if yeni:
                    if durum[i] == "r" and onceki_durum[k][i] == "r":
                        ihlal += len(yeni)
                        ihlal_ornek.append(f"{k} bağlantı {i} t={t:.0f}")
                    elif durum[i] in "Gg":
                        yesil_gecis += len(yeni)
                onceki_via[k][via] = simdi
                if durum[i] == "r" and int(t) % 10 == 0:
                    L = traci.lane.getLength(gelen)
                    for v in traci.lane.getLastStepVehicleIDs(gelen):
                        if traci.vehicle.getSpeed(v) < 0.1 and L - traci.vehicle.getLanePosition(v) < 15:
                            kirmizi_bekleyen.add(v)
            onceki_durum[k] = durum
    toplam_cikan = traci.simulation.getArrivedNumber()
    traci.close()

    beklenen = {k: len(traci_faz_sayisi[k]) for k in K}
    calisiyor = program_ok and all(len(gorulen_faz[k]) == beklenen[k] and faz_gecisi[k] > 50 for k in K)
    kaydet("4b. Trafik ışıkları çalışıyor", calisiyor,
           "; ".join(f"{k}: {faz_gecisi[k]} durum değişimi, {len(gorulen_faz[k])}/{beklenen[k]} faz görüldü" for k in K)
           + f"; etkin program: {ay['sinyal']['program_kimligi']}")
    kaydet("6a. Kırmızı ışıkta kavşağa giren araç yok", ihlal == 0,
           f"ihlal sayısı = {ihlal}" + (f" (örn. {ihlal_ornek[:3]})" if ihlal else ""))
    kaydet("6b. Araçlar kırmızıda duruyor / yeşilde geçiyor", len(kirmizi_bekleyen) > 100 and yesil_gecis > 1000,
           f"kırmızıda durak çizgisinde bekleyen farklı araç: {len(kirmizi_bekleyen)}; "
           f"yeşilde K1-K3'ten geçen araç: {yesil_gecis}")
    return toplam_cikan


# 5, 7, 8) Senaryo çıktıları -------------------------------------------------------------------
def senaryo_kontrolleri():
    tohum = ay["simulasyon"]["varsayilan_tohum"]
    oz = {}
    for sen, sc in ay["senaryolar"].items():
        d = kosu_dizini(ay, sen, "sabit", tohum)
        if not os.path.exists(os.path.join(d, "tripinfo.xml")):
            raise SystemExit(f"Önce senaryoları çalıştırın: python betikler/ana.py --senaryo hepsi --kontrol sabit (eksik: {d})")
        oz[sen] = kosu_ozeti(d)
    s1, s2, s3 = oz["S1"], oz["S2"], oz["S3"]
    tipler = defaultdict(int)
    for v in ET.parse(rota_yolu(ay, "S1", tohum)).getroot().iter("vehicle"):
        tipler[v.get("type")] += 1
    girisler = len({v.find("route").get("edges").split()[0]
                    for v in ET.parse(rota_yolu(ay, "S1", tohum)).getroot().iter("vehicle")})
    kaydet("5. Araçlar oluşturuluyor ve rotalarını tamamlıyor",
           s1["tamamlanma_orani_%"] >= 99.0 and s1["isinlanma"] == 0,
           f"S1: {s1['arac_sayisi']} araç ({dict(tipler)}), {girisler} farklı başlangıç kenarı, "
           f"tamamlanma %{s1['tamamlanma_orani_%']:.1f}, ışınlanma {s1['isinlanma']}")

    def kuyruk(o):
        return sum(v["ort_kuyruk_arac"] for v in o["kavsaklar"].values())
    kaydet("7. S2'de yoğunluk S1'e göre artıyor",
           s2["ort_bekleme_suresi_s"] > 1.5 * s1["ort_bekleme_suresi_s"] and kuyruk(s2) > 1.5 * kuyruk(s1),
           f"araç: {s1['arac_sayisi']} -> {s2['arac_sayisi']}; ort. bekleme {s1['ort_bekleme_suresi_s']:.1f} -> "
           f"{s2['ort_bekleme_suresi_s']:.1f} s; K1-K3 toplam ort. kuyruk {kuyruk(s1):.1f} -> {kuyruk(s2):.1f} araç; "
           f"ort. hız {s1['ort_hiz_kmh']:.1f} -> {s2['ort_hiz_kmh']:.1f} km/sa")
    kap = ay["senaryolar"]["S3"]["serit_kapatma"]
    kk = kap["etkilenen_kavsak"]
    q1, q3 = s1["kavsaklar"][kk]["ort_kuyruk_arac"], s3["kavsaklar"][kk]["ort_kuyruk_arac"]
    kaydet("8. S3'te kapasite azalmasının etkisi görülüyor",
           q3 > 1.2 * q1 and s3["ort_bekleme_suresi_s"] > 1.05 * s1["ort_bekleme_suresi_s"]
           and s3["ort_seyahat_suresi_s"] > s1["ort_seyahat_suresi_s"] and s3["isinlanma"] == 0,
           f"kapatılan yaklaşımın kavşağı {kk}: ort. kuyruk {q1:.1f} -> {q3:.1f} araç, en uzun kuyruk "
           f"{s1['kavsaklar'][kk]['max_kuyruk_m']:.0f} -> {s3['kavsaklar'][kk]['max_kuyruk_m']:.0f} m; ağ ort. bekleme "
           f"{s1['ort_bekleme_suresi_s']:.1f} -> {s3['ort_bekleme_suresi_s']:.1f} s; seyahat süresi "
           f"{s1['ort_seyahat_suresi_s']:.0f} -> {s3['ort_seyahat_suresi_s']:.0f} s; yolculuk talebi S1 ile aynı "
           f"({s1['arac_sayisi']} / {s3['arac_sayisi']} araç); ışınlanma {s3['isinlanma']}")
    return oz


def kuyruk_zaman_serisi(dizin, kavsak):
    seri = defaultdict(float)
    for _, el in ET.iterparse(os.path.join(dizin, "e2_kuyruk.xml")):
        if el.tag == "interval" and el.get("id").split("_")[1] == kavsak:
            b = float(el.get("begin"))
            seri[b] += float(el.get("jamLengthInVehiclesSum", 0)) / (float(el.get("end")) - b)
        el.clear()
    x = sorted(seri)
    return [v / 60 for v in x], [seri[v] for v in x]


def grafikler():
    tohum = ay["simulasyon"]["varsayilan_tohum"]
    renk = {"S1": "#2b7bba", "S2": "#e08214", "S3": "#c0392b"}
    fig, eks = plt.subplots(len(K), 1, figsize=(12, 3.2 * len(K)), sharex=True)
    for ax, k in zip(eks.flat, K):
        for sen, sc in ay["senaryolar"].items():
            x, y = kuyruk_zaman_serisi(kosu_dizini(ay, sen, "sabit", tohum), k)
            ax.plot(x, y, label=sen, color=renk.get(sen), lw=1.6)
        kap = ay["senaryolar"]["S3"]["serit_kapatma"]
        ax.axvspan(kap["baslangic"] / 60, kap["bitis"] / 60, color=renk["S3"], alpha=0.06)
        ax.set_title(f"{k} – {ay['kavsaklar'][k]['ad']}", fontsize=10)
        ax.set_ylabel("giriş kollarında kuyruk (araç)")
        ax.grid(alpha=.3)
    eks[-1].set_xlabel("simülasyon zamanı (dk)")
    eks[0].legend(title="Senaryo")
    fig.suptitle(f"Kavşak kuyrukları – sabit zamanlı kontrol, tohum {tohum} (gölgeli: S3 şerit kapatma aralığı)")
    fig.tight_layout()
    yol = os.path.join(GRAFIK, "kavsak_kuyruklari_S1_S2_S3.png")
    fig.savefig(yol, dpi=110)
    print("Grafik:", yol)
    return yol


def rapor_yaz(oz, grafik):
    yol = tam_yol("sonuclar/dogrulama_raporu.md")
    with open(yol, "w", encoding="utf-8") as f:
        f.write("# Doğrulama Raporu\n\n")
        f.write("`python betikler/dogrula.py` tarafından otomatik üretilmiştir.\n\n")
        f.write("| Kontrol | Sonuç | Ayrıntı |\n|---|---|---|\n")
        for ad, d, a in sonuclar:
            f.write(f"| {ad} | **{d}** | {a} |\n")
        f.write("\n## Senaryo metrikleri (tohum %d, ısınma %d s sonrası)\n\n" % (
            ay["simulasyon"]["varsayilan_tohum"], ay["simulasyon"]["isinma_suresi"]))
        f.write("| Metrik | S1 | S2 | S3 |\n|---|---|---|---|\n")
        for m in ["arac_sayisi", "tamamlanma_orani_%", "ort_seyahat_suresi_s", "ort_bekleme_suresi_s",
                  "ort_durus_sayisi", "ort_hiz_kmh", "throughput_arac_saat", "co2_arac_basi_g", "isinlanma"]:
            f.write(f"| {m} | " + " | ".join(
                f"{oz[s][m]:.1f}" if isinstance(oz[s][m], float) else str(oz[s][m]) for s in ["S1", "S2", "S3"]) + " |\n")
        for k in K:
            f.write(f"| {k} ort. kuyruk (araç) | " + " | ".join(
                f"{oz[s]['kavsaklar'][k]['ort_kuyruk_arac']:.1f}" for s in ["S1", "S2", "S3"]) + " |\n")
        f.write(f"\n![Kavşak kuyrukları](grafikler/{os.path.basename(grafik)})\n")
    print("Rapor:", yol)


if __name__ == "__main__":
    net = ag_kontrolleri()
    plan_kontrolu(net)
    traci_kontrolleri()
    oz = senaryo_kontrolleri()
    g = grafikler()
    rapor_yaz(oz, g)
    basarisiz = [s for s in sonuclar if s[1] != "GEÇTİ"]
    print(f"\n{len(sonuclar) - len(basarisiz)}/{len(sonuclar)} kontrol geçti.")
