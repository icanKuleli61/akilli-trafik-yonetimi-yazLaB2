"""İndirilen OSM dosyasını sınır kutusuna göre kırpar.

Overpass, kutuyla kesişen yolları bütün olarak döndürür; bu yüzden bazı caddeler kutunun
1-1.5 km dışına taşar. Bu betik, yolların yalnızca (kenar payı eklenmiş) kutu içindeki
kısımlarını bırakır; kutu dışına taşan yollar kutunun hemen dışındaki ilk düğümde kesilir.
Ham indirilen dosya değiştirilmez; kırpılmış kopya ayrı dosyaya yazılır.

Kullanım: python betikler/osm_kirp.py
"""
import math
import xml.etree.ElementTree as ET

from ortak import ayarlari_oku, tam_yol

ay = ayarlari_oku()
ham = tam_yol(ay["harita"]["osm"])
cikti = tam_yol(ay["harita"]["osm_kirpilmis"])
bati, guney, dogu, kuzey = map(float, ay["harita"]["sinir_kutusu"].split(","))
pay = float(ay["harita"].get("kirpma_payi_m", 0))
dlat = pay / 111320.0
dlon = pay / (111320.0 * math.cos(math.radians((guney + kuzey) / 2)))
bati, dogu, guney, kuzey = bati - dlon, dogu + dlon, guney - dlat, kuzey + dlat

agac = ET.parse(ham)
kok = agac.getroot()
konum = {}
for n in kok.findall("node"):
    konum[n.get("id")] = (float(n.get("lat")), float(n.get("lon")))


def icinde(nid):
    if nid not in konum:
        return False
    la, lo = konum[nid]
    return guney <= la <= kuzey and bati <= lo <= dogu


yeni_id = -1
eklenecek, silinecek = [], []
for w in kok.findall("way"):
    nds = [nd.get("ref") for nd in w.findall("nd")]
    ic = [icinde(n) for n in nds]
    if all(ic):
        continue
    # kutu içindeki ardışık parçaları bul; her parçaya dışarıdaki bir komşu düğüm eklenir
    parcalar, i = [], 0
    while i < len(nds):
        if ic[i]:
            j = i
            while j + 1 < len(nds) and ic[j + 1]:
                j += 1
            bas, son = max(i - 1, 0), min(j + 1, len(nds) - 1)
            parcalar.append(nds[bas:son + 1])
            i = j + 1
        else:
            i += 1
    silinecek.append(w)
    kapali = nds[0] == nds[-1]
    if kapali and not any(ic):
        continue
    etiketler = [t for t in w.findall("tag")]
    for k, p in enumerate(parcalar):
        if len(p) < 2:
            continue
        yw = ET.Element("way", dict(w.attrib))
        if k > 0:  # ilk parça orijinal kimliği korur
            yw.set("id", str(yeni_id)); yeni_id -= 1
        for r in p:
            ET.SubElement(yw, "nd", ref=r)
        for t in etiketler:
            yw.append(t)
        eklenecek.append(yw)

for w in silinecek:
    kok.remove(w)
for w in eklenecek:
    kok.append(w)
# hiçbir yolda kullanılmayan ve kutu dışında kalan düğümleri at
kullanilan = {nd.get("ref") for w in kok.findall("way") for nd in w.findall("nd")}
for n in list(kok.findall("node")):
    if n.get("id") not in kullanilan and not icinde(n.get("id")):
        kok.remove(n)
# yalnızca dönüş yasağı ilişkilerini (type=restriction) koru; diğer ilişkiler ağ için gereksiz
for r in list(kok.findall("relation")):
    tip = {t.get("k"): t.get("v") for t in r.findall("tag")}.get("type")
    if tip != "restriction":
        kok.remove(r)
# OSM sırasını koru (bounds/meta, düğümler, yollar, ilişkiler): netconvert bu sıraya dayanır
SIRA = {"node": 1, "way": 2, "relation": 3}
kok[:] = sorted(list(kok), key=lambda e: SIRA.get(e.tag, 0))
agac.write(cikti, encoding="utf-8", xml_declaration=True)
print(f"Kırpıldı: {len(silinecek)} yol kesildi, {len(eklenecek)} parça yazıldı -> {cikti}")
