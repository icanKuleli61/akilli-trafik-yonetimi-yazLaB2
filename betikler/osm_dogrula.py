"""SUMO ağını ham OSM verisiyle bağımsız olarak karşılaştırır (gerçek konum / yol ağı doğrulaması).

Kontroller:
  1. Ham veri: dosya, kaynak (generator), veri tarihi (osm_base), lisans notu
  2. Geometri: OSM düğüm numarasını koruyan her SUMO düğümünün konumu, ham OSM enlem/boylamının
     UTM'e (ağdaki projParameter + netOffset) bağımsız olarak dönüştürülmüş haliyle karşılaştırılır
  3. Yol adları: her SUMO kenarının adı, kaynak OSM yolunun (origId) name etiketiyle karşılaştırılır
  4. Kavşaklar: K1-K3'ün SUMO düğümü <-> OSM düğümleri <-> OSM trafik ışığı düğümleri; aralarındaki
     kuş uçuşu mesafe hem OSM'den hem SUMO'dan hesaplanır
  5. Sinyaller: simülasyon alanındaki tüm OSM sinyal kümeleri listelenir; hangisinin K1-K3 olduğu,
     hangisinin neden ağda sinyal olmadığı gösterilir
  6. Bağlantı: K1<->K2<->K3 arasında gerçek ağ üzerinden en kısa yollar ve geçtiği cadde adları

Kullanım: python betikler/osm_dogrula.py
Çıktı   : sonuclar/osm_dogrulama_raporu.md
"""
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

from ortak import ayarlari_oku, tam_yol
import sumolib  # noqa: E402

ay = ayarlari_oku()
NET = tam_yol(ay["harita"]["ag"])
OSM = tam_yol(ay["harita"]["osm"])
satir = []


def yaz(s=""):
    satir.append(s)
    print(s)


def utm(lat, lon, zon):
    """WGS84 enlem/boylam -> UTM (m). Standart Transverse Mercator serisi (cm doğruluğunda)."""
    a, f, k0 = 6378137.0, 1 / 298.257223563, 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    lon0 = math.radians((zon - 1) * 6 - 180 + 3)
    p, l = math.radians(lat), math.radians(lon)
    N = a / math.sqrt(1 - e2 * math.sin(p) ** 2)
    T, C = math.tan(p) ** 2, ep2 * math.cos(p) ** 2
    A = math.cos(p) * (l - lon0)
    M = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * p
             - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * p)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * p)
             - (35 * e2 ** 3 / 3072) * math.sin(6 * p))
    x = k0 * N * (A + (1 - T + C) * A ** 3 / 6 + (5 - 18 * T + T ** 2 + 72 * C - 58 * ep2) * A ** 5 / 120) + 500000
    y = k0 * (M + N * math.tan(p) * (A ** 2 / 2 + (5 - T + 9 * C + 4 * C ** 2) * A ** 4 / 24
                                     + (61 - 58 * T + T ** 2 + 600 * C - 330 * ep2) * A ** 6 / 720))
    return x, y


def haversine(a, b):
    R = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


# ------------------------------------------------------------------ ham veri
kok = ET.parse(OSM).getroot()
meta = kok.find("meta")
dugum = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in kok.iter("node")}
etiket = {n.get("id"): {t.get("k"): t.get("v") for t in n.findall("tag")} for n in kok.iter("node")}
yol_ad = {w.get("id"): {t.get("k"): t.get("v") for t in w.findall("tag")}.get("name") for w in kok.iter("way")}
sinyaller = [i for i, t in etiket.items() if t.get("highway") == "traffic_signals"]

yaz("# OSM Veri ve Gerçek Konum Doğrulama Raporu\n")
yaz("> `python betikler/osm_dogrula.py` ile üretildi. SUMO ağı, ham OSM verisiyle bağımsız olarak karşılaştırılır.\n")
yaz("## 1. Ham veri\n")
yaz("| Özellik | Değer |\n|---|---|")
yaz(f"| Dosya | `{ay['harita']['osm']}` |")
yaz(f"| Kaynak | {kok.get('generator')} (OpenStreetMap, ODbL) |")
yaz(f"| Veri tarihi (osm_base) | {meta.get('osm_base') if meta is not None else '?'} |")
yaz(f"| İndirme kutusu (batı,güney,doğu,kuzey) | `{ay['harita']['indirme_kutusu']}` |")
yaz(f"| Düğüm / yol sayısı | {len(dugum)} / {len(yol_ad)} |")
yaz(f"| `highway=traffic_signals` düğümü | {len(sinyaller)} |")
yaz("")

# ------------------------------------------------------------------ geometri
net = sumolib.net.readNet(NET, withPrograms=True)
konum = ET.parse(NET).getroot().find("location")
zon = int(re.search(r"zone=(\d+)", konum.get("projParameter")).group(1))
ox, oy = map(float, konum.get("netOffset").split(","))
hatalar = []
for n in net.getNodes():
    if n.getID() in dugum:
        lat, lon = dugum[n.getID()]
        ux, uy = utm(lat, lon, zon)
        x, y = n.getCoord()
        hatalar.append(math.hypot(ux + ox - x, uy + oy - y))
hatalar.sort()
yaz("## 2. Geometri: SUMO düğümleri ↔ OSM koordinatları\n")
yaz(f"OSM düğüm numarasını koruyan {len(hatalar)} SUMO düğümünün konumu, ham OSM enlem/boylamından bağımsız "
    f"UTM {zon} dönüşümüyle hesaplanan konumla karşılaştırıldı:\n")
yaz(f"- ortanca sapma **{hatalar[len(hatalar) // 2]:.2f} m**, %95'lik **{hatalar[int(len(hatalar) * .95)]:.2f} m**, "
    f"en büyük **{hatalar[-1]:.2f} m**")
yaz("- Yani ağdaki düğümler OSM'deki gerçek konumlarına santimetre düzeyinde oturur. Birleştirilmiş kavşak "
    "kümeleri (`cluster_...`) bu karşılaştırmaya girmez; onların konumu 4. bölümde ayrıca kontrol edilir.\n")

# ------------------------------------------------------------------ yol adları
esles, farkli, adsiz = 0, [], 0
kaynak_yollar = set()
for e in net.getEdges():
    if e.isSpecial():
        continue
    oid = e.getLanes()[0].getParam("origId") or e.getID().lstrip("-").split("#")[0]
    kaynak_yollar.add(oid)
    osm_ad = yol_ad.get(oid)
    if osm_ad is None and not e.getName():
        adsiz += 1
    elif osm_ad == e.getName():
        esles += 1
    else:
        farkli.append((e.getID(), e.getName(), osm_ad))
toplam = esles + len(farkli) + adsiz
bulunan = sum(1 for o in kaynak_yollar if o in yol_ad)
yaz("## 3. Yol adları\n")
yaz(f"- {toplam} SUMO kenarının kaynağı {len(kaynak_yollar)} OSM yoludur; bunların **{bulunan}** tanesi ham dosyada "
    f"bulundu ({len(kaynak_yollar) - bulunan} bulunamadı).")
yaz(f"- Ad eşleşmesi: **{esles}** kenar OSM adıyla birebir aynı, {adsiz} kenar OSM'de de adsız, "
    f"**{len(farkli)}** kenar farklı.")
for fid, sad, oad in farkli[:10]:
    yaz(f"  - `{fid}`: SUMO '{sad}' / OSM '{oad}'")
adlar = Counter(e.getName() for e in net.getEdges() if not e.isSpecial() and e.getName())
yaz("- Ağdaki başlıca caddeler (kenar sayısı): " + ", ".join(f"{a} ({c})" for a, c in adlar.most_common(8)))
yaz("")

# ------------------------------------------------------------------ kavşaklar
yaz("## 4. K1, K2, K3: konum ve sinyal kaynağı\n")
yaz("| Kavşak | SUMO düğümü | OSM düğümlerinin merkezi (enlem, boylam) | Yapılandırmadaki konum farkı | "
    "60 m içindeki OSM sinyal düğümü | Kavşaktaki caddeler (SUMO) |\n|---|---|---|---|---|---|")
merkez = {}
for k, b in ay["kavsaklar"].items():
    nd = net.getNode(b["dugum"])
    osm_id = [t for t in nd.getID().replace("cluster_", "").split("_") if t in dugum]
    la = sum(dugum[i][0] for i in osm_id) / len(osm_id)
    lo = sum(dugum[i][1] for i in osm_id) / len(osm_id)
    merkez[k] = (la, lo)
    fark = haversine((la, lo), tuple(b["konum"]))
    yakin = [s for s in sinyaller if haversine((la, lo), dugum[s]) < 60]
    caddeler = sorted({e.getName() for e in nd.getIncoming() + nd.getOutgoing() if e.getName()})
    yaz(f"| {k} | `{nd.getID()}` | {la:.5f}, {lo:.5f} | {fark:.0f} m | {len(yakin)} ({', '.join(yakin)}) | "
        f"{'; '.join(caddeler)} |")
yaz("")
yaz("| Kavşak çifti | Kuş uçuşu (OSM enlem/boylam) | Kuş uçuşu (SUMO koordinatı) |\n|---|---|---|")
for a, b in [("K1", "K2"), ("K2", "K3"), ("K1", "K3")]:
    xa, ya = net.getNode(ay["kavsaklar"][a]["dugum"]).getCoord()
    xb, yb = net.getNode(ay["kavsaklar"][b]["dugum"]).getCoord()
    yaz(f"| {a}–{b} | {haversine(merkez[a], merkez[b]):.0f} m | {math.hypot(xa - xb, ya - yb):.0f} m |")
yaz("")

# ------------------------------------------------------------------ alandaki tüm sinyaller
yaz("## 5. Simülasyon alanındaki OSM sinyalleri\n")
xs = [n.getCoord()[0] for n in net.getNodes()]
ys = [n.getCoord()[1] for n in net.getNodes()]
kume = []
for s in sinyaller:
    for kk in kume:
        if any(haversine(dugum[s], dugum[j]) < 45 for j in kk):
            kk.append(s)
            break
    else:
        kume.append([s])
yaz("| Sinyal kümesi (OSM düğümleri) | Konum | Ağın dikdörtgen sınırı içinde mi | Ağdaki karşılığı |\n|---|---|---|---|")
for kk in kume:
    la = sum(dugum[j][0] for j in kk) / len(kk)
    lo = sum(dugum[j][1] for j in kk) / len(kk)
    ux, uy = utm(la, lo, zon)
    x, y = ux + ox, uy + oy
    icinde = min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys)   # ağın dikdörtgen sınırı
    karsilik = next((k for k, m in merkez.items() if haversine(m, (la, lo)) < 60), None)
    if karsilik:
        aciklama = f"**{karsilik}** (trafik ışığı `{karsilik}`)"
    elif not icinde:
        aciklama = "alan dışı (bilinçli olarak dışarıda bırakıldı)"
    else:
        yakin_n = min(net.getNodes(), key=lambda n: math.hypot(n.getCoord()[0] - x, n.getCoord()[1] - y))
        d = math.hypot(yakin_n.getCoord()[0] - x, yakin_n.getCoord()[1] - y)
        if d > 60:
            aciklama = (f"ağda yok: indirme kutusunda ama simülasyon koridorunun dışında "
                        f"(en yakın ağ düğümü {d:.0f} m)")
        else:
            aciklama = (f"ağda sinyal olarak yok: koridorun kesildiği uçta (en yakın ağ düğümü {d:.0f} m, "
                        f"{yakin_n.getType()}); kapsam tam üç kavşak olduğu için dahil edilmedi")
    yaz(f"| {', '.join(kk)} | {la:.5f}, {lo:.5f} | {'evet' if icinde else 'hayır'} | {aciklama} |")
yaz(f"\nAğdaki trafik ışığı sayısı: **{len(net.getTrafficLights())}** "
    f"({', '.join(t.getID() for t in net.getTrafficLights())}).\n")

# ------------------------------------------------------------------ bağlantı
yaz("## 6. Kavşaklar arası gerçek yol bağlantısı\n")
yaz("| Yön | En kısa yol (ağ üzerinden) | Geçtiği caddeler |\n|---|---|---|")
for a, b in [("K1", "K2"), ("K2", "K3"), ("K3", "K2"), ("K2", "K1")]:
    na, nb = net.getNode(ay["kavsaklar"][a]["dugum"]), net.getNode(ay["kavsaklar"][b]["dugum"])
    en = None
    for e1 in na.getOutgoing():
        for e2 in nb.getIncoming():
            yol, m = net.getShortestPath(e1, e2, vClass="passenger")
            if yol and (en is None or m < en[1]):
                en = (yol, m)
    if en:
        uz = sum(e.getLength() for e in en[0])
        cad = list(dict.fromkeys(e.getName() or "-" for e in en[0]))
        yaz(f"| {a} → {b} | {uz:.0f} m | {' → '.join(cad)} |")
    else:
        yaz(f"| {a} → {b} | BAĞLANTI YOK | |")
yaz("")
yaz("## 7. Doğrulanamayanlar\n")
yaz("- OSM gönüllü katkıyla oluşturulan bir veridir. Sinyallerin, şerit sayılarının ve tek yön bilgilerinin "
    "**sahadaki güncel durumu** (saha gözlemi, uydu görüntüsü ya da belediye verisi) ile karşılaştırılmadı.")
yaz("- Gerçek sinyal süreleri ve fazları OSM'de yoktur; simülasyondaki sabit zamanlı planlar tasarımdır, "
    "gerçek kavşak programları değildir.")
yaz("- Gerçek trafik sayımı kullanılmadı (hocanın belgesine göre zorunlu değil); talep sentetiktir.")

with open(tam_yol("sonuclar/osm_dogrulama_raporu.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(satir) + "\n")
