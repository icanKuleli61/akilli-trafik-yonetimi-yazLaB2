"""Betiklerin ortak yardımcıları: proje kökü, ayarları okuma, SUMO araç yolları, koşu klasörleri."""
import os
import shutil
import sys

for _akis in (sys.stdout, sys.stderr):
    try:
        _akis.reconfigure(encoding="utf-8")
    except Exception:
        pass

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)          # proje kökündeki `ayarlar` paketi için
import ayarlar  # noqa: E402

# Ayar dosyaları (Python). Değiştiklerinde rota / sinyal dosyaları kendiliğinden yeniden üretilir.
TALEP_AYAR_DOSYALARI = ayarlar.TALEP_DOSYALARI
SINYAL_AYAR_DOSYALARI = ayarlar.SINYAL_DOSYALARI
KONTROLLER = ["sabit", "adaptif"]

if "SUMO_HOME" not in os.environ:
    sys.exit("SUMO_HOME ortam değişkeni tanımlı değil. SUMO kurulumunu kontrol edin.")
SUMO_HOME = os.environ["SUMO_HOME"]
sys.path.append(os.path.join(SUMO_HOME, "tools"))


def ayarlari_oku():
    """Ayarları `ayarlar/` paketindeki Python dosyalarından okur. Ağ üretilmişse her kavşağın SUMO düğüm
    kimliğini (dugum) trafik ışığından doldurur."""
    ay = ayarlar.sozluk()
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


def kosu_dizini(ay, senaryo, kontrol, tohum):
    """Bir koşunun çıktı klasörü: sonuclar/<senaryo_klasoru>/<sabit|adaptif>/t<tohum>/"""
    return tam_yol(f"sonuclar/{ay['senaryolar'][senaryo]['klasor']}/{kontrol}/t{tohum}")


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

