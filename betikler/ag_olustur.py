"""OSM verisinden SUMO yol ağını (.net.xml) ve bina/alan poligonlarını (.poly.xml) üretir.

Kullanım:  python betikler/ag_olustur.py
Girdi : harita.osm_kirpilmis (osm_kirp.py çıktısı)
Çıktı : harita.ag_tam (.net.xml; tanımlı değilse harita.ag) ve harita.poligon (.poly.xml)
Sonraki adım: python betikler/ag_sadelestir.py (simülasyon ağı harita.ag)

Trafik ışıkları yalnızca OSM'deki highway=traffic_signals düğümlerinden üretilir. Çalışma kavşakları
(K1, K2, K3) yapılandırmadaki OSM düğüm numaralarıyla eşleştirilip yeniden adlandırılır; ağda
eşleşmeyen bir trafik ışığı kalırsa betik uyarır.
"""
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

from ortak import KOK, ayarlari_oku, basliktaki_mutlak_yollari_kaldir, sumo_araci

ay = ayarlari_oku()
osm = os.path.join(KOK, ay["harita"]["osm_kirpilmis"])
# Tam koridor ağı; simülasyonda kullanılan sadeleştirilmiş ağ bundan ag_sadelestir.py ile üretilir
net = os.path.join(KOK, ay["harita"].get("ag_tam", ay["harita"]["ag"]))
ara_dizin = os.path.join(os.path.dirname(net), "ara_ciktilar")
os.makedirs(ara_dizin, exist_ok=True)
on_ek = os.path.basename(net).replace(".net.xml", "")
ham_net = os.path.join(ara_dizin, f"{on_ek}_osm_donusum_ham.net.xml")
poly = os.path.join(KOK, ay["harita"]["poligon"])

# Simülasyona alınacak OSM yol tipleri (servis yolları / otoparklar / yaya yolları alınmaz)
YOL_TIPLERI = ",".join([
    "highway.primary", "highway.primary_link",
    "highway.secondary", "highway.secondary_link",
    "highway.tertiary", "highway.tertiary_link",
    "highway.residential", "highway.unclassified", "highway.living_street",
])

# Ayrık taşıt yollu kavşaklarda netconvert'in birleştiremediği OSM düğümleri tek kavşak yapılır
# (yapılandırmada kavsaklar.<K>.birlestir). Geometri değişmez; yalnızca kavşak alanı tek düğüm olur.
birlestirme = os.path.join(ara_dizin, f"{on_ek}_kavsak_birlestirme.nod.xml")
with open(birlestirme, "w", encoding="utf-8") as f:
    f.write("<nodes>\n")
    for kimlik, k in ay["kavsaklar"].items():
        if k.get("birlestir"):
            f.write(f'    <join nodes="{" ".join(map(str, k["birlestir"]))}"/>  <!-- {kimlik} -->\n')
    f.write("</nodes>\n")

def koridor_cokgeni():
    """K kavşaklarını birleştiren eksen çevresinde dikdörtgen koridor (boylam,enlem listesi).

    Uçlar `uc_uzatma_m` kadar uzatılır, eksene dik genişlik ±`tampon_m`. Ayar yoksa sınır kutusu kullanılır.
    """
    kor = ay["harita"].get("koridor")
    if not kor:
        return ay["harita"]["sinir_kutusu"]
    import math
    noktalar = [ay["kavsaklar"][k]["konum"] for k in kor["eksen"]]          # [enlem, boylam]
    lat0 = sum(p[0] for p in noktalar) / len(noktalar)
    mx = 111320.0 * math.cos(math.radians(lat0))                             # boylam derecesi -> metre
    my = 111320.0
    (a_la, a_lo), (b_la, b_lo) = noktalar[0], noktalar[-1]
    ax_, ay_ = (b_lo - a_lo) * mx, (b_la - a_la) * my
    uz = math.hypot(ax_, ay_)
    ux, uy = ax_ / uz, ay_ / uz                                              # eksen birim vektörü
    nx, ny = -uy, ux                                                         # dik vektör
    u, t = kor["uc_uzatma_m"], kor["tampon_m"]
    koseler = []
    for (bx, by, su) in [(0, 0, -u), (ax_, ay_, u)]:
        for sn in ([-t, t] if su < 0 else [t, -t]):
            x, y = bx + ux * su + nx * sn, by + uy * su + ny * sn
            koseler.append(f"{a_lo + x / mx:.6f},{a_la + y / my:.6f}")
    return ",".join(koseler)


SINIR = koridor_cokgeni()
print("Simülasyon alanı sınırı (boylam,enlem):", SINIR)

komut = [
    sumo_araci("netconvert"),
    "--osm-files", osm,
    "--node-files", birlestirme,
    # SUMO varsayılan OSM tipleri + Türkiye şehir içi hız sınırları (sonraki dosya öncekini geçersiz kılar)
    "--type-files", ",".join([os.path.join(os.environ["SUMO_HOME"], "data", "typemap", "osmNetconvert.typ.xml"),
                              os.path.join(KOK, ay["harita"]["yol_tipleri"])]),
    "--output-file", ham_net,
    "--keep-edges.by-type", YOL_TIPLERI,
    "--keep-edges.by-vclass", "passenger",
    "--keep-edges.in-geo-boundary", SINIR,        # koridor çokgeni (ya da batı,güney,doğu,kuzey kutusu)
    "--remove-edges.isolated",
    "--keep-edges.components", "1",          # yalnızca en büyük bağlı bileşen
    "--geometry.remove",
    "--roundabouts.guess",
    "--junctions.join",                      # çift yönlü bölünmüş yol kavşaklarını tek kavşak yap
    "--junctions.corner-detail", "5",
    "--tls.guess-signals",                   # OSM'deki gerçek sinyal düğümlerini kavşak sinyaline taşı
    "--tls.join",
    "--tls.discard-simple",                  # kavşak olmayan yaya geçidi sinyallerini çıkar
    "--tls.default-type", "static",
    "--tls.yellow.time", str(ay["sinyal"]["sari_sure"]),
    "--osm.turn-lanes",
    "--output.street-names",
    "--output.original-names",
    "--proj.utm",
    "--no-turnarounds.tls",
    "--verbose",
]
print("netconvert çalışıyor...")
r = subprocess.run(komut, capture_output=True, text=True, encoding="utf-8", errors="replace")
print(r.stdout[-1500:])
if r.returncode != 0:
    print(r.stderr[-4000:])
    sys.exit("netconvert başarısız")
uyarilar = [s for s in r.stderr.splitlines() if s.startswith("Warning")]
print(f"netconvert tamamlandı ({len(uyarilar)} uyarı).")
for u in uyarilar[:60]:
    print("  ", u)

# 2. geçiş: OSM sinyal düğümleriyle eşleşen kavşakların trafik ışığı kimliklerini K1, K2, ... yap
kok = ET.parse(ham_net).getroot()
sinyalli = {j.get("id") for j in kok.findall("junction") if j.get("type", "").startswith("traffic_light")}
tum_dugumler = {j.get("id") for j in kok.findall("junction") if j.get("type") != "internal"}
eslesme = {}
for kimlik, k in ay["kavsaklar"].items():
    osm_id = {str(x) for x in k["osm_dugumleri"]}
    # 1) netconvert'in OSM sinyal düğümlerinden kurduğu sinyalli kavşak
    adaylar = [j for j in sinyalli if osm_id & set(j.replace("cluster_", "").split("_"))]
    # 2) yaklaşım sinyalleri birleştirilemediyse: açıkça birleştirilen kavşak düğümü
    if not adaylar and k.get("birlestir"):
        birles = {str(x) for x in k["birlestir"]}
        adaylar = [j for j in tum_dugumler if birles <= set(j.replace("cluster_", "").split("_"))]
        if len(adaylar) == 1:
            print(f"  {kimlik}: OSM yaklaşım sinyallerinden ({len(osm_id)} adet) sinyalize edildi")
    if len(adaylar) != 1:
        sys.exit(f"{kimlik}: OSM düğümleri {sorted(osm_id)} ağda tek bir sinyalli kavşakla eşleşmedi: {adaylar}")
    eslesme[kimlik] = adaylar[0]
    print(f"  {kimlik}: {adaylar[0]}  <- OSM {sorted(osm_id)}")
fazla = sorted(sinyalli - set(eslesme.values()))
if fazla:
    print("UYARI: K kimliği verilmemiş sinyalli kavşak(lar):", fazla)

yama = os.path.join(ara_dizin, f"{on_ek}_tls_yeniden_adlandirma.nod.xml")
with open(yama, "w", encoding="utf-8") as f:
    f.write("<nodes>\n")
    for kimlik, dugum in eslesme.items():
        f.write(f'    <node id="{dugum}" type="traffic_light" tl="{kimlik}"/>\n')
    f.write("</nodes>\n")
# --no-turnarounds.tls kuralı açıkça birleştirilen kavşaklara da uygulanır: sinyalli kavşaktaki U dönüşleri kaldırılır
k_dugumleri = set(eslesme.values())
kenar_hedef = {e.get("id"): e.get("to") for e in kok.findall("edge") if e.get("function") != "internal"}
u_donusleri = [c for c in kok.findall("connection")
               if c.get("dir") == "t" and kenar_hedef.get(c.get("from")) in k_dugumleri]
baglanti_yama = os.path.join(ara_dizin, f"{on_ek}_u_donusu_kaldirma.con.xml")
with open(baglanti_yama, "w", encoding="utf-8") as f:
    f.write("<connections>\n")
    for c in u_donusleri:
        f.write(f'    <delete from="{c.get("from")}" to="{c.get("to")}" fromLane="{c.get("fromLane")}" toLane="{c.get("toLane")}"/>\n')
    f.write("</connections>\n")
print(f"Sinyalli kavşaklarda kaldırılan U dönüşü bağlantısı: {len(u_donusleri)}")

r = subprocess.run([sumo_araci("netconvert"), "--sumo-net-file", ham_net, "--node-files", yama,
                    "--connection-files", baglanti_yama,
                    "--tls.default-type", "static", "--tls.yellow.time", str(ay["sinyal"]["sari_sure"]),
                    "--output-file", net], capture_output=True, text=True, encoding="utf-8", errors="replace")
if r.returncode != 0:
    print(r.stderr[-3000:])
    sys.exit("TLS yeniden adlandırma başarısız")
print("Trafik ışığı kimlikleri:", ", ".join(eslesme), "->", net)
basliktaki_mutlak_yollari_kaldir(net)        # depoya bilgisayara özgü yol girmesin

typemap = os.path.join(os.environ["SUMO_HOME"], "data", "typemap", "osmPolyconvert.typ.xml")
r = subprocess.run([sumo_araci("polyconvert"), "--net-file", net, "--osm-files", osm,
                    "--type-file", typemap, "--output-file", poly, "--ignore-errors"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
if r.returncode != 0:
    print(r.stderr[-2000:])
    sys.exit("polyconvert başarısız")
basliktaki_mutlak_yollari_kaldir(poly)
print("polyconvert tamamlandı:", poly)
