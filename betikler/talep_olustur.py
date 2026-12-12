"""Senaryo ve tohuma göre tekrarlanabilir trafik talebi (rota dosyası) üretir.

Adımlar:
  1. Ana akışlar: her giriş noktası için Poisson geliş süreci (yapılandırmadaki araç/saat,
     senaryo çarpanları ve zaman pencereleri), hedef ve araç tipi rastgele (tohumlu) seçilir.
  2. Yan yol akışı: yan yoldan (Gökçe Sk.) koridora katılan araçlar (via ile zorunlu ara kenar).
  3. Arka plan: randomTrips.py ile mahalle içi rastgele yolculuklar. Yapılandırmada harita.ag_tam varsa
     yolculuklar tam ağda üretilip rotalanır ve sadeleştirilmiş ağa izdüşürülür (rotanın korunan yollar
     üzerindeki en uzun kesintisiz parçası; korunan yollara hiç girmeyen araçlar çıkarılır).
  4. duarouter ile tüm yolculuklar için rota hesaplanır (simülasyon ağı: harita.ag).

Aynı (senaryo, tohum) çifti her zaman aynı rota dosyasını üretir; böylece sabit zamanlı ve
adaptif kontrol aynı talep altında karşılaştırılabilir.

Kullanım: python betikler/talep_olustur.py --senaryo S1 --tohum 42
Çıktı   : simulasyon/rotalar/<senaryo_klasoru>/<senaryo_klasoru>_t<tohum>.rou.xml
"""
import argparse
import json
import os
import random
import subprocess
import sys
import xml.etree.ElementTree as ET

from ortak import SUMO_HOME, ayarlari_oku, sumo_araci, tam_yol

ARAC_TIPLERI = tam_yol("simulasyon/araclar/arac_tipleri.add.xml")


def rota_yolu(ay, senaryo, tohum):
    klasor = ay["senaryolar"][senaryo]["klasor"]
    return tam_yol(f"simulasyon/rotalar/{klasor}/{klasor}_t{tohum}.rou.xml")


def rota_guncel(ay, rota):
    """Rota dosyası var ve ağdan, talep ayarlarından ve araç tiplerinden daha yeni mi?"""
    from ortak import TALEP_AYAR_DOSYALARI
    if not os.path.exists(rota):
        return False
    kaynaklar = [tam_yol(ay["harita"]["ag"]), ARAC_TIPLERI] + list(TALEP_AYAR_DOSYALARI)
    return os.path.getmtime(rota) >= max(os.path.getmtime(k) for k in kaynaklar)


def _pencereli_ortalama_carpan(pencereler, sure):
    """Zaman pencereli çarpanın [0, sure) aralığındaki ortalaması (pencere dışı = 1.0)."""
    toplam = 0.0
    for bas, son, c in pencereler:
        bas, son = max(0, bas), min(sure, son)
        if son > bas:
            toplam += (son - bas) * (c - 1.0)
    return 1.0 + toplam / sure


def beklenen_arac_sayisi(ay, senaryo, olcek=1.0):
    """Senaryonun beklenen araç sayısı (ana akışlar + yan yol + arka plan yolculuk talebi).
    Arka plan yolculuklarının koridora girmeyen kısmı (~%25) simülasyondan çıkarıldığı için gerçekleşen sayı
    biraz daha düşüktür; ayrıca Poisson nedeniyle tohuma göre birkaç yüzde oynar."""
    sc = ay["senaryolar"][senaryo]
    sure = ay["simulasyon"]["talep_suresi"]
    t = ay["talep"]
    ana = sum(a["arac_saat"] * olcek * sc["genel_carpan"] * sure / 3600.0
              * _pencereli_ortalama_carpan(sc["giris_carpanlari"].get(a["giris"], []), sure) for a in t["akislar"])
    yan = t["yan_yol_akisi"]["arac_saat"] * olcek * sc["yan_yol_carpani"] * sure / 3600.0
    arka = t["arka_plan"]["arac_saat"] * olcek * sc["genel_carpan"] * sure / 3600.0
    return ana + yan + arka


def talep_olcegi(ay, senaryo):
    """senaryolar.py -> toplam_arac verilmişse bütün akışlara uygulanacak ölçek; verilmemişse 1.0 (mevcut hacimler)."""
    hedef = ay["senaryolar"][senaryo].get("toplam_arac")
    if not hedef:
        return 1.0
    return hedef / beklenen_arac_sayisi(ay, senaryo)


def carpan(pencereler, t):
    for bas, son, c in pencereler:
        if bas <= t < son:
            return c
    return 1.0


def poisson_gelisler(rng, saatlik, pencereler, sure, genel):
    """Parçalı sabit hızlı Poisson süreci: kalınlaştırma (thinning) yöntemi."""
    tepe = saatlik * genel * max([1.0] + [p[2] for p in pencereler]) / 3600.0
    if tepe <= 0:
        return []
    t, sonuc = 0.0, []
    while True:
        t += rng.expovariate(tepe)
        if t >= sure:
            return sonuc
        anlik = saatlik * genel * carpan(pencereler, t) / 3600.0
        if rng.random() < anlik / tepe:
            sonuc.append(t)


def agirlikli(rng, sozluk):
    anahtarlar = list(sozluk)
    return rng.choices(anahtarlar, weights=[sozluk[a] for a in anahtarlar])[0]


def duarouter(ag, trips, cikti, ara, tohum):
    komut = [sumo_araci("duarouter"), "-n", ag, "--route-files", trips, "--additional-files", ARAC_TIPLERI,
             "-o", cikti, "--alternatives-output", cikti.replace(".rou.xml", ".rou.alt.xml"),
             "--vtype-output", os.path.join(ara, "arac_tipleri_kopya.xml"),   # tipler ayrı dosyadan yüklenir
             "--seed", str(tohum), "--ignore-errors", "--repair", "--remove-loops",
             "--no-step-log", "--no-warnings", "--write-costs", "false"]
    r = subprocess.run(komut, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-3000:])
        sys.exit("duarouter başarısız")


def kapatmali_ag(ay, kapatma, ara):
    """Yalnızca rota hesabı için: kapatılan şeritleri tüm araçlara yasaklanmış geçici ağ kopyası.
    Simülasyonda kullanılan ağ değişmez; kapatma çalışma anında rerouter ile uygulanır."""
    yama = os.path.join(ara, "kapatma_yamasi.edg.xml")
    hedef = os.path.join(ara, "kapatmali_ag_sadece_rotalama.net.xml")
    kenarlar = {}
    for serit in kapatma["seritler"]:
        e, i = serit.rsplit("_", 1)
        kenarlar.setdefault(e, []).append(i)
    with open(yama, "w", encoding="utf-8") as f:
        f.write("<edges>\n")
        for e, idx in kenarlar.items():
            f.write(f'    <edge id="{e}">\n')
            for i in idx:
                f.write(f'        <lane index="{i}" disallow="all"/>\n')
            f.write("    </edge>\n")
        f.write("</edges>\n")
    r = subprocess.run([sumo_araci("netconvert"), "-s", tam_yol(ay["harita"]["ag"]), "-e", yama, "-o", hedef,
                        "--no-warnings"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-2000:])
        sys.exit("kapatmalı ağ kopyası üretilemedi")
    return hedef


def arka_plani_izdusur(ay, yolculuklar, ara, tohum):
    """Tam ağda rotalanan arka plan yolculuklarını sadeleştirilmiş ağa izdüşürür.

    Her araç için rotanın korunan kenarlardan oluşan en uzun (metre) kesintisiz parçası alınır; parça tam ağda
    ardışık kenarlardan oluştuğu ve korunan kenarlar arasındaki bütün bağlantılar sade ağda aynen bulunduğu için
    sade ağda da geçerli bir yoldur (ag_sadelestir.py doğrular). Kalkış zamanı, rotanın çıkarılan ön kısmının
    serbest akış süresi kadar ötelenir. Parça via ile verilir; duarouter aynı yolu üretir.
    """
    import sumolib
    tam = sumolib.net.readNet(tam_yol(ay["harita"]["ag_tam"]), withInternal=False)
    korunan = {e.getID() for e in sumolib.net.readNet(tam_yol(ay["harita"]["ag"]), withInternal=False).getEdges()}
    kok = ET.Element("routes")
    for i, (t, a) in enumerate(yolculuklar):
        ET.SubElement(kok, "trip", id=f"ap{i}", depart=f"{t:.2f}", type=a["type"], **{"from": a["from"], "to": a["to"]})
    trips = os.path.join(ara, f"arka_plan_tam_ag_t{tohum}.trips.xml")
    ET.ElementTree(kok).write(trips, encoding="utf-8", xml_declaration=True)
    rotali = os.path.join(ara, f"arka_plan_tam_ag_t{tohum}.rou.xml")
    duarouter(tam_yol(ay["harita"]["ag_tam"]), trips, rotali, ara, tohum)
    rotalar = {v.get("id"): v.find("route").get("edges").split() for v in ET.parse(rotali).getroot().iter("vehicle")}
    sonuc, say = [], {"toplam": len(yolculuklar), "rotalanamayan_tam_agda": 0, "tamamen_korunan_yolda": 0,
                      "kisaltilan": 0, "cikarilan_korunan_yola_girmiyor": 0}
    for i, (t, a) in enumerate(yolculuklar):
        rota = rotalar.get(f"ap{i}")
        if not rota:
            say["rotalanamayan_tam_agda"] += 1
            continue
        parcalar, cur = [], []
        for e in rota:
            if e in korunan:
                cur.append(e)
            elif cur:
                parcalar.append(cur)
                cur = []
        if cur:
            parcalar.append(cur)
        if not parcalar:
            say["cikarilan_korunan_yola_girmiyor"] += 1
            continue
        en_uzun = max(parcalar, key=lambda p: sum(tam.getEdge(e).getLength() for e in p))
        if len(en_uzun) == len(rota):
            say["tamamen_korunan_yolda"] += 1
        else:
            say["kisaltilan"] += 1
        on = rota[:rota.index(en_uzun[0])]
        gecikme = sum(tam.getEdge(e).getLength() / tam.getEdge(e).getSpeed() for e in on)
        yeni = {"type": a["type"], "from": en_uzun[0], "to": en_uzun[-1], "kaynak": a["kaynak"]}
        if len(en_uzun) > 2:
            yeni["via"] = " ".join(en_uzun[1:-1])
        sonuc.append((t + gecikme, yeni))
    return sonuc, say


def talep_uret(senaryo, tohum, sessiz=False):
    ay = ayarlari_oku()
    sc = ay["senaryolar"][senaryo]
    sure = ay["simulasyon"]["talep_suresi"]
    giris, cikis = ay["noktalar"]["giris"], ay["noktalar"]["cikis"]
    # Rastgele sayı akışı yalnızca tohuma bağlıdır (ortak rastgele sayılar): aynı tohumda S3'ün talebi
    # S1 ile birebir aynıdır; S2 aynı akıştan çarpanlarla türetilir.
    rng = random.Random(tohum)
    olcek = talep_olcegi(ay, senaryo)    # 1.0: ayarlardaki hacimler aynen (toplam_arac verilmemiş)
    hedef = rota_yolu(ay, senaryo, tohum)
    ara = os.path.join(os.path.dirname(hedef), "ara")
    os.makedirs(ara, exist_ok=True)
    yolculuklar = []  # (kalkış, öznitelikler)

    # 1) Ana akışlar
    for akis in ay["talep"]["akislar"]:
        g = akis["giris"]
        pencere = sc["giris_carpanlari"].get(g, [])
        for t in poisson_gelisler(rng, akis["arac_saat"] * olcek, pencere, sure, sc["genel_carpan"]):
            h = agirlikli(rng, akis["hedefler"])
            yolculuklar.append((t, {"type": agirlikli(rng, ay["arac_karisimi"]),
                                    "from": giris[g], "to": cikis[h], "kaynak": f"ana_{g}"}))
    # 2) Yan yoldan koridora katılım (via: yapılandırmadaki zorunlu ara kenar)
    yy = ay["talep"]["yan_yol_akisi"]
    for g in yy["girisler"]:
        oran = yy["arac_saat"] * olcek * sc["yan_yol_carpani"] / len(yy["girisler"])
        for t in poisson_gelisler(rng, oran, [], sure, 1.0):
            h = agirlikli(rng, yy["hedefler"])
            yolculuklar.append((t, {"type": agirlikli(rng, ay["arac_karisimi"]), "from": giris[g],
                                    "to": cikis[h], "via": ay["noktalar"][yy["uzerinden"]], "kaynak": f"yanyol_{g}"}))
    # 3) Arka plan: randomTrips.py
    ap = ay["talep"]["arka_plan"]
    ap_dosya = os.path.join(ara, f"arka_plan_t{tohum}.trips.xml")
    oran = ap["arac_saat"] * olcek * sc["genel_carpan"]
    komut = [sys.executable, os.path.join(SUMO_HOME, "tools", "randomTrips.py"),
             "-n", tam_yol(ay["harita"].get("ag_tam", ay["harita"]["ag"])), "-o", ap_dosya, "-b", "0", "-e", str(sure),
             "-r", ap_dosya.replace(".trips.xml", ".rou.xml"),       # yan ürün rota dosyası ara klasöre
             "--insertion-rate", str(oran), "--seed", str(tohum), "--random-depart",
             "--fringe-factor", str(ap["kenar_carpani"]), "--min-distance", str(ap["min_mesafe"]),
             "--vehicle-class", "passenger", "--prefix", "ap"]
    r = subprocess.run(komut, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stdout[-1500:], r.stderr[-1500:])
        sys.exit("randomTrips.py başarısız")
    arka_plan = [(float(tr.get("depart")), {"type": agirlikli(rng, ay["arka_plan_karisimi"]),
                                             "from": tr.get("from"), "to": tr.get("to"), "kaynak": "arka_plan"})
                 for tr in ET.parse(ap_dosya).getroot().iter("trip")]
    if ay["harita"].get("ag_tam"):
        arka_plan, izdusum = arka_plani_izdusur(ay, arka_plan, ara, tohum)
        with open(os.path.join(ara, f"arka_plan_izdusum_t{tohum}.json"), "w", encoding="utf-8") as f:
            json.dump(izdusum, f, ensure_ascii=False, indent=1)
        if not sessiz:
            print(f"    arka plan izdüşümü (tam ağ -> sade ağ): {izdusum}")
    yolculuklar.extend(arka_plan)

    # Yolculuk dosyası/dosyaları (kalkış zamanına göre sıralı)
    yolculuklar.sort(key=lambda y: y[0])
    kapatma = sc.get("serit_kapatma")
    # S3: yol çalışması önceden duyurulmuş kabul edilir; kapatmadan (önceden_bilgi_s kadar önce dahil)
    # sonra yola çıkan araçların rotası kapatma uygulanmış ağ kopyasında hesaplanır.
    esik = (kapatma["baslangic"] - kapatma.get("onceden_bilgi_s", 0)) if kapatma else float("inf")
    gruplar = {"normal": ET.Element("routes"), "kapatmali": ET.Element("routes")}
    sayac = {}
    for i, (t, a) in enumerate(yolculuklar):
        kaynak = a.pop("kaynak")
        sayac[kaynak] = sayac.get(kaynak, 0) + 1
        grup = "kapatmali" if (kapatma and esik <= t < kapatma["bitis"]) else "normal"
        ET.SubElement(gruplar[grup], "trip", id=f"{kaynak}_{i}", depart=f"{t:.2f}",
                      departLane="best", departSpeed="max", **a)

    # 4) duarouter ile rota hesaplama
    parcalar = []
    for grup, kok in gruplar.items():
        if len(kok) == 0:
            continue
        trips = os.path.join(ara, f"yolculuklar_{grup}_t{tohum}.trips.xml")
        ET.indent(kok)
        ET.ElementTree(kok).write(trips, encoding="utf-8", xml_declaration=True)
        ag = tam_yol(ay["harita"]["ag"]) if grup == "normal" else kapatmali_ag(ay, kapatma, ara)
        cikti = os.path.join(ara, f"rotalar_{grup}_t{tohum}.rou.xml")
        duarouter(ag, trips, cikti, ara, tohum)
        parcalar.append(cikti)
    # parçaları kalkış zamanına göre tek rota dosyasında birleştir
    araclar = [v for p in parcalar for v in ET.parse(p).getroot().findall("vehicle")]
    araclar.sort(key=lambda v: float(v.get("depart")))
    kok = ET.Element("routes")
    kok.append(ET.Comment(f" {sc['ad']} | tohum {tohum} | talep_olustur.py ile üretildi "))
    kok.extend(araclar)
    ET.indent(kok)
    ET.ElementTree(kok).write(hedef, encoding="utf-8", xml_declaration=True)
    rotali = sum(1 for _ in ET.parse(hedef).getroot().iter("vehicle"))
    if not sessiz:
        print(f"[{senaryo} t{tohum}] beklenen ~{beklenen_arac_sayisi(ay, senaryo, olcek):.0f} araç (ölçek {olcek:.3f}); "
              f"{len(yolculuklar)} yolculuk üretildi, {rotali} araç rotalandı -> {hedef}")
        for k in sorted(sayac):
            print(f"    {k:18s} {sayac[k]}")
    return hedef, len(yolculuklar), rotali


if __name__ == "__main__":
    ay = ayarlari_oku()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--senaryo", required=True, choices=list(ay["senaryolar"]))
    p.add_argument("--tohum", type=int, default=None)
    a = p.parse_args()
    talep_uret(a.senaryo, a.tohum if a.tohum is not None else ay["simulasyon"]["varsayilan_tohum"])
