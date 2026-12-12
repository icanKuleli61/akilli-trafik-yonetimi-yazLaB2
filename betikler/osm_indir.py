"""Seçilen bölgenin OSM verisini Overpass API'den indirir (yol, bina, arazi kullanımı, dönüş yasakları).

Alan `ayarlar/harita_ayarlari.py -> HARITA["indirme_kutusu"]` değerinden okunur. Dosya zaten varsa
yeniden indirilmez (ham veri değiştirilmez); yeniden indirmek için --zorla verilir ve yeni ada yazılır.

Kullanım: python betikler/osm_indir.py [--zorla]
"""
import os
import sys
import time
import urllib.parse
import urllib.request

from ortak import ayarlari_oku, tam_yol

SUNUCULAR = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]


def indir(kutu, hedef):
    b, g, d, k = [float(x) for x in kutu.split(",")]          # batı,güney,doğu,kuzey
    bb = f"{g},{b},{k},{d}"                                    # Overpass sırası: güney,batı,kuzey,doğu
    sorgu = (f'[out:xml][timeout:120];('
             f'way["highway"]({bb});way["building"]({bb});way["landuse"]({bb});'
             f'way["leisure"]({bb});way["natural"]({bb});way["amenity"]({bb});'
             f'relation["type"="restriction"]({bb}););(._;>;);out meta;')
    veri = urllib.parse.urlencode({"data": sorgu}).encode()
    bekle = 5
    for _ in range(5):
        for s in SUNUCULAR:
            try:
                istek = urllib.request.Request(s, data=veri, headers={"User-Agent": "sumo-research-client"})
                with urllib.request.urlopen(istek, timeout=180) as yanit:
                    icerik = yanit.read()
                if b"<osm" in icerik[:500] and b"<remark" not in icerik[-3000:]:
                    with open(hedef, "wb") as f:
                        f.write(icerik)
                    print(f"İndirildi: {hedef} ({len(icerik)} bayt, {s})")
                    return True
                print("  geçersiz yanıt:", s, icerik[:150])
            except Exception as e:  # ağ hatası: sıradaki sunucu
                print("  hata:", s, str(e)[:100])
        time.sleep(bekle)
        bekle *= 2
    return False


if __name__ == "__main__":
    ay = ayarlari_oku()
    hedef = tam_yol(ay["harita"]["osm"])
    if os.path.exists(hedef) and "--zorla" not in sys.argv:
        print("Ham OSM verisi zaten var, indirilmedi:", hedef)
        sys.exit(0)
    if os.path.exists(hedef):
        hedef = hedef.replace(".osm.xml", time.strftime("_%Y%m%d_%H%M%S.osm.xml"))
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    sys.exit(0 if indir(ay["harita"]["indirme_kutusu"], hedef) else 1)
