"""Betiklerin ortak yardımcıları: proje kökü, yapılandırma okuma, SUMO araç yolları."""
import os
import shutil
import sys

import yaml

for _akis in (sys.stdout, sys.stderr):
    try:
        _akis.reconfigure(encoding="utf-8")
    except Exception:
        pass

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AYAR_DOSYASI = os.path.join(KOK, "yapilandirma", "ayarlar.yaml")

if "SUMO_HOME" not in os.environ:
    sys.exit("SUMO_HOME ortam değişkeni tanımlı değil. SUMO kurulumunu kontrol edin.")
SUMO_HOME = os.environ["SUMO_HOME"]
sys.path.append(os.path.join(SUMO_HOME, "tools"))


def ayarlari_oku(yol=AYAR_DOSYASI):
    """Yapılandırmayı okur. Ağ üretilmişse her kavşağın SUMO düğüm kimliğini (dugum) trafik ışığından doldurur."""
    with open(yol, encoding="utf-8") as f:
        ay = yaml.safe_load(f)
    ag = os.path.join(KOK, ay["harita"]["ag"])
    if os.path.exists(ag) and any(not k.get("dugum") for k in ay["kavsaklar"].values()):
        for kimlik, dugum in tls_dugumleri(ag).items():
            if kimlik in ay["kavsaklar"]:
                ay["kavsaklar"][kimlik].setdefault("dugum", dugum)
    return ay


def tls_dugumleri(ag):
    """Ağdaki her trafik ışığının (tl kimliği) denetlediği kavşak düğümü."""
    import xml.etree.ElementTree as ET
    kenar_hedef, sonuc = {}, {}
    for olay, e in ET.iterparse(ag):
        if e.tag == "edge" and e.get("function") != "internal":
            kenar_hedef[e.get("id")] = e.get("to")
        elif e.tag == "connection" and e.get("tl") and e.get("tl") not in sonuc:
            sonuc[e.get("tl")] = kenar_hedef.get(e.get("from"))
    return sonuc


def sumo_araci(ad):
    """SUMO_HOME/bin altındaki aracın tam yolunu döndürür (netconvert, sumo, sumo-gui ...)."""
    aday = os.path.join(SUMO_HOME, "bin", ad + (".exe" if os.name == "nt" else ""))
    if os.path.exists(aday):
        return aday
    bulunan = shutil.which(ad)
    if bulunan:
        return bulunan
    sys.exit(f"SUMO aracı bulunamadı: {ad}")


def tam_yol(goreli):
    return os.path.join(KOK, goreli)


def basliktaki_mutlak_yollari_kaldir(dosya):
    """SUMO araçlarının çıktı dosyasının başına yazdığı yorum bloğundaki (<configuration> ... -->) proje kök yolunu
    kaldırır; yollar proje köküne göreli kalır. Yalnızca ilk yorum bloğu değişir, ağ / poligon içeriği aynen kalır.
    Böylece depoya giren dosyalarda bilgisayara özgü yol ve kullanıcı adı bulunmaz."""
    with open(dosya, encoding="utf-8", newline="") as f:     # satır sonları olduğu gibi korunur
        metin = f.read()
    son = metin.find("-->")
    if son < 0:
        return 0
    bas, govde = metin[:son], metin[son:]
    sayi = 0
    for kok in {KOK + os.sep, KOK.replace("\\", "/") + "/", KOK + "/", KOK.replace("/", "\\") + "\\"}:
        sayi += bas.count(kok)
        bas = bas.replace(kok, "")
    if sayi:
        with open(dosya, "w", encoding="utf-8", newline="") as f:
            f.write(bas + govde)
    return sayi

