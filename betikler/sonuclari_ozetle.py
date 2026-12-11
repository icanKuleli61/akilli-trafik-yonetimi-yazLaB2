"""Bir veya daha fazla koşunun çıktılarından performans metriklerini hesaplar.

Metrikler (hocanın 8. bölümündeki trafik metrikleri):
  bekleme süresi, kuyruk uzunluğu, seyahat süresi, throughput, ortalama hız, duruş sayısı,
  ayrıca CO2 emisyonu ve ışınlanma (kilitlenme) sayısı.
Isınma süresi (yapilandirma: simulasyon.isinma_suresi) öncesinde kalkan araçlar ortalamalara katılmaz.

Kullanım:
  python betikler/sonuclari_ozetle.py                 # sonuclar/ altındaki tüm koşular
  python betikler/sonuclari_ozetle.py sonuclar/S1_normal/t42
"""
import csv
import glob
import os
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

from ortak import KOK, ayarlari_oku

ay = ayarlari_oku()
ISINMA = ay["simulasyon"]["isinma_suresi"]
TALEP = ay["simulasyon"]["talep_suresi"]


def tripinfo_ozeti(yol):
    n = tamam = 0
    sure, bekleme, durus, hiz, co2 = [], [], [], [], 0.0
    varis_pencere = 0
    for _, el in ET.iterparse(yol):
        if el.tag != "tripinfo":
            continue
        n += 1
        kalkis = float(el.get("depart"))
        bitmedi = el.get("arrival") in (None, "-1", "-1.00") or float(el.get("arrival", -1)) < 0
        if not bitmedi:
            tamam += 1
            if ISINMA <= float(el.get("arrival")) < TALEP:
                varis_pencere += 1
        em = el.find("emissions")
        if em is not None:
            co2 += float(em.get("CO2_abs", 0))
        if kalkis >= ISINMA and not bitmedi:
            d = float(el.get("duration"))
            sure.append(d)
            bekleme.append(float(el.get("waitingTime")))
            durus.append(float(el.get("waitingCount")))
            hiz.append(float(el.get("routeLength")) / d if d > 0 else 0.0)
        el.clear()
    ort = (lambda x: statistics.fmean(x) if x else float("nan"))
    return {
        "arac_sayisi": n, "tamamlanan": tamam, "tamamlanma_orani_%": 100.0 * tamam / n if n else 0,
        "ort_seyahat_suresi_s": ort(sure), "ort_bekleme_suresi_s": ort(bekleme),
        "ort_durus_sayisi": ort(durus), "ort_hiz_kmh": ort(hiz) * 3.6,
        "throughput_arac_saat": varis_pencere * 3600.0 / (TALEP - ISINMA),
        "co2_toplam_kg": co2 / 1e6, "co2_arac_basi_g": (co2 / 1e3 / n) if n else 0,
    }


def e2_ozeti(yol):
    """Kavşak başına: her periyotta giriş şeritlerindeki toplam kuyruk (araç) — ortalama ve en büyük."""
    toplam = defaultdict(lambda: defaultdict(float))     # kavşak -> periyot -> kuyruk(araç)
    maks_m = defaultdict(float)
    dolu = defaultdict(list)
    hizlar = defaultdict(list)
    for _, el in ET.iterparse(yol):
        if el.tag != "interval":
            continue
        k = el.get("id").split("_")[1]
        bas = float(el.get("begin"))
        if ISINMA <= bas < TALEP:
            # periyot boyunca adım başına ortalama kuyruk (araç) = jamLengthInVehiclesSum / periyot
            toplam[k][bas] += float(el.get("jamLengthInVehiclesSum", 0)) / (float(el.get("end")) - bas)
            maks_m[k] = max(maks_m[k], float(el.get("maxJamLengthInMeters", 0)))
            dolu[k].append(float(el.get("meanOccupancy", 0)))
            if float(el.get("meanSpeed", -1)) >= 0 and float(el.get("nVehSeen", 0)) > 0:
                hizlar[k].append(float(el.get("meanSpeed")))
        el.clear()
    sonuc = {}
    for k in sorted(toplam):
        degerler = list(toplam[k].values())
        sonuc[k] = {"ort_kuyruk_arac": statistics.fmean(degerler), "max_kuyruk_arac": max(degerler),
                    "max_kuyruk_m": maks_m[k], "ort_doluluk_%": statistics.fmean(dolu[k]),
                    "ort_hiz_kmh": statistics.fmean(hizlar[k]) * 3.6 if hizlar[k] else float("nan")}
    return sonuc


def isinlanma(yol):
    if not os.path.exists(yol):
        return float("nan")
    for _, el in ET.iterparse(yol):
        if el.tag == "teleports":
            return int(el.get("total"))
    return 0


def kosu_ozeti(dizin):
    o = tripinfo_ozeti(os.path.join(dizin, "tripinfo.xml"))
    o["isinlanma"] = isinlanma(os.path.join(dizin, "istatistik.xml"))
    e2 = os.path.join(dizin, "e2_kuyruk.xml")
    o["kavsaklar"] = e2_ozeti(e2) if os.path.exists(e2) else {}
    return o


ANA_METRIKLER = ["arac_sayisi", "tamamlanma_orani_%", "ort_seyahat_suresi_s", "ort_bekleme_suresi_s",
                 "ort_durus_sayisi", "ort_hiz_kmh", "throughput_arac_saat", "co2_arac_basi_g", "isinlanma"]


def tablo_yaz(ozetler, cikti_csv=None):
    satirlar = []
    for ad, o in ozetler.items():
        s = {"kosu": ad, **{m: o[m] for m in ANA_METRIKLER}}
        for k, v in o["kavsaklar"].items():
            s[f"{k}_ort_kuyruk"] = v["ort_kuyruk_arac"]
            s[f"{k}_max_kuyruk_m"] = v["max_kuyruk_m"]
        satirlar.append(s)
    basliklar = list(dict.fromkeys(k for s in satirlar for k in s))
    if cikti_csv:
        with open(cikti_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=basliklar)
            w.writeheader()
            w.writerows(satirlar)
    for s in satirlar:
        print(f"\n[{s['kosu']}]")
        print("  " + "  ".join(f"{m}={s[m]:.1f}" if isinstance(s[m], float) else f"{m}={s[m]}" for m in ANA_METRIKLER))
        print("  " + "  ".join(f"{k}={s[k]:.1f}" for k in basliklar if k[:1] == "K" and k[1:2].isdigit() and k in s))
    return satirlar


if __name__ == "__main__":
    dizinler = sys.argv[1:] or sorted(d for d in glob.glob(os.path.join(KOK, "sonuclar", "S*", "t*")) if os.path.isdir(d))
    ozet = {os.path.relpath(d, os.path.join(KOK, "sonuclar")).replace("\\", "/"): kosu_ozeti(d) for d in dizinler}
    tablo_yaz(ozet, os.path.join(KOK, "sonuclar", "metrik_ozeti.csv"))


def senaryo_ortalamalari(ozetler, cikti_md):
    """'S1 t42' biçimindeki koşu adlarını senaryoya göre gruplar; ortalama ± std tablo yazar."""
    gruplar = defaultdict(list)
    for ad, o in ozetler.items():
        gruplar[ad.split()[0]].append((ad, o))
    kavsaklar = sorted({k for o in ozetler.values() for k in o["kavsaklar"]})
    satirlar = ANA_METRIKLER + [f"{k}_ort_kuyruk" for k in kavsaklar]

    def deger(o, m):
        return o["kavsaklar"][m.split("_")[0]]["ort_kuyruk_arac"] if m.endswith("_ort_kuyruk") else o[m]
    with open(cikti_md, "w", encoding="utf-8") as f:
        f.write("# Senaryo karşılaştırması (sabit zamanlı kontrol)\n\n")
        f.write("Her hücre: tohumlar üzerinden ortalama ± standart sapma. "
                f"Isınma süresi ({ISINMA} s) öncesinde kalkan araçlar dışlanmıştır.\n\n")
        f.write("Tohumlar: " + ", ".join(f"{s}: {[a.split()[1] for a, _ in g]}" for s, g in sorted(gruplar.items())) + "\n\n")
        f.write("| Metrik | " + " | ".join(sorted(gruplar)) + " |\n|---|" + "---|" * len(gruplar) + "\n")
        for m in satirlar:
            hucre = []
            for s in sorted(gruplar):
                v = [deger(o, m) for _, o in gruplar[s]]
                sd = statistics.stdev(v) if len(v) > 1 else 0.0
                hucre.append(f"{statistics.fmean(v):.1f} ± {sd:.1f}")
            f.write(f"| {m} | " + " | ".join(hucre) + " |\n")
    print("Karşılaştırma tablosu:", cikti_md)
