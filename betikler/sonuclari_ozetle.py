"""Bir veya daha fazla koşunun çıktılarından performans metriklerini hesaplar.

Metrikler (hocanın 8. bölümündeki trafik metrikleri):
  bekleme süresi, kuyruk uzunluğu, seyahat süresi, throughput, ortalama hız, duruş sayısı,
  ayrıca CO2 emisyonu ve ışınlanma (kilitlenme) sayısı.
  ayrıca CO2 emisyonu, ışınlanma (kilitlenme) sayısı, ağa giriş gecikmesi ve ağa hiç giremeyen araç sayısı.
Isınma süresi (ayarlar/genel_ayarlar.py: isinma_suresi) öncesinde kalkan araçlar ortalamalara katılmaz.

Çıktılar (betikler/ana.py her çalıştırmada diskteki bütün koşulardan yeniden üretir):
  sonuclar/metrik_ozeti.csv            her koşu bir satır (senaryo, kontrol, tohum)
  sonuclar/senaryo_karsilastirma.md    sabit zamanlı kontrolde S1 / S2 / S3 (tohum ortalaması ± std)
  sonuclar/kontrol_karsilastirma.md    her senaryoda sabit ve adaptif kontrol, yüzde değişim

Kullanım:
  python betikler/sonuclari_ozetle.py                 # sonuclar/ altındaki tüm koşular
"""
import csv
import json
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
    sure, bekleme, durus, hiz, co2, giris = [], [], [], [], 0.0, []
    varis_pencere = 0
    for _, el in ET.iterparse(yol):
        if el.tag != "tripinfo":
            continue
        n += 1
        kalkis = float(el.get("depart"))
        gecikme = float(el.get("departDelay", 0))
        if kalkis - gecikme >= ISINMA:          # planlanan kalkışı ısınmadan sonra olanlar
            giris.append(gecikme)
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
        # ağa giriş gecikmesi: araç, giriş şeridi dolu olduğu için ağın dışında bekledi (bekleme süresine dahil değil)
        "ort_giris_gecikmesi_s": ort(giris),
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


def kosu_bilgisi(dizin):
    yol = os.path.join(dizin, "kosu_bilgisi.json")
    if not os.path.exists(yol):
        return {}
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def isinlanma(yol):
    if not os.path.exists(yol):
        return float("nan")
    for _, el in ET.iterparse(yol):
        if el.tag == "teleports":
            return int(el.get("total"))
    return 0


def kosu_ozeti(dizin):
    o = tripinfo_ozeti(os.path.join(dizin, "tripinfo.xml"))
    bilgi = kosu_bilgisi(dizin)
    o["bilgi"] = bilgi
    # rota dosyasında olup simülasyon bitene kadar ağa hiç giremeyen araçlar (tripinfo'da yer almazlar)
    o["giremeyen_arac"] = bilgi["rota_arac_sayisi"] - o["arac_sayisi"] if "rota_arac_sayisi" in bilgi else float("nan")
    o["isinlanma"] = isinlanma(os.path.join(dizin, "istatistik.xml"))
    e2 = os.path.join(dizin, "e2_kuyruk.xml")
    o["kavsaklar"] = e2_ozeti(e2) if os.path.exists(e2) else {}
    return o


ANA_METRIKLER = ["arac_sayisi", "tamamlanma_orani_%", "ort_seyahat_suresi_s", "ort_bekleme_suresi_s",
                 "ort_durus_sayisi", "ort_hiz_kmh", "throughput_arac_saat", "co2_arac_basi_g", "isinlanma",
                 "ort_giris_gecikmesi_s", "giremeyen_arac"]
# Karşılaştırmada "küçük daha iyi" olan metrikler (yüzde değişimin işareti için)
KUCUK_IYI = {"ort_seyahat_suresi_s", "ort_bekleme_suresi_s", "ort_durus_sayisi", "co2_arac_basi_g", "isinlanma",
             "ort_giris_gecikmesi_s", "giremeyen_arac", "K1_ort_kuyruk", "K2_ort_kuyruk", "K3_ort_kuyruk"}


def tablo_yaz(ozetler, cikti_csv=None):
    satirlar = []
    for ad, o in ozetler.items():
        b = o.get("bilgi", {})
        s = {"kosu": ad, "senaryo": b.get("senaryo", ""), "kontrol": b.get("kontrol", ""), "tohum": b.get("tohum", ""),
             **{m: o[m] for m in ANA_METRIKLER}}
        if b.get("kontrol") == "adaptif":
            s["plan_degisikligi"] = b.get("adaptif", {}).get("plan_degisikligi")
        for k, v in o["kavsaklar"].items():
            s[f"{k}_ort_kuyruk"] = v["ort_kuyruk_arac"]
            s[f"{k}_max_kuyruk_m"] = v["max_kuyruk_m"]
            s[f"{k}_ort_hiz_kmh"] = v["ort_hiz_kmh"]
            s[f"{k}_ort_doluluk_%"] = v["ort_doluluk_%"]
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
        print("  " + "  ".join(f"{k}={s[k]:.1f}" for k in basliklar if k[:1] == "K" and k[1:2].isdigit() and k in s
                               and k.endswith(("_ort_kuyruk", "_max_kuyruk_m"))))
    return satirlar


def tum_kosular():
    """Diskteki bütün koşular (sonuclar/<klasör>/<kontrol>/t<tohum>/kosu_bilgisi.json) -> {"S1 sabit t42": özet}.
    Sıra: ayarlardaki senaryo sırası, sabit önce, tohum."""
    sonuc = {}
    for yol in glob.glob(os.path.join(KOK, "sonuclar", "*", "*", "t*", "kosu_bilgisi.json")):
        d = os.path.dirname(yol)
        b = kosu_bilgisi(d)
        if b.get("senaryo") in ay["senaryolar"] and os.path.exists(os.path.join(d, "tripinfo.xml")):
            sonuc[(list(ay["senaryolar"]).index(b["senaryo"]), b["kontrol"] != "sabit", b["tohum"])] = (
                f"{b['senaryo']} {b['kontrol']} t{b['tohum']}", d)
    return {ad: kosu_ozeti(d) for _, (ad, d) in sorted(sonuc.items())}


def tumunu_ozetle(sessiz=False):
    """Diskteki bütün koşulardan metrik tablosunu ve karşılaştırma raporlarını yeniden üretir."""
    ozet = tum_kosular()
    if not ozet:
        print("Özetlenecek koşu yok (önce: python betikler/ana.py).")
        return ozet
    if not sessiz:
        tablo_yaz(ozet, os.path.join(KOK, "sonuclar", "metrik_ozeti.csv"))
    sabit = {ad: o for ad, o in ozet.items() if ad.split()[1] == "sabit"}
    if sabit:
        senaryo_ortalamalari(sabit, os.path.join(KOK, "sonuclar", "senaryo_karsilastirma.md"))
    kontrol_karsilastirmasi(ozet, os.path.join(KOK, "sonuclar", "kontrol_karsilastirma.md"))
    return ozet


def _deger(o, m):
    if m[:1] == "K" and m.endswith("_ort_kuyruk"):
        return o["kavsaklar"][m.split("_")[0]]["ort_kuyruk_arac"]
    return o[m]


def kontrol_karsilastirmasi(ozetler, cikti_md):
    """Her senaryoda sabit ve adaptif kontrol: yalnızca iki kontrolde de bulunan tohumlar kullanılır (aynı rota
    dosyası ve aynı SUMO tohumu); tohum ortalaması ± std ve yüzde değişim."""
    gruplar = defaultdict(dict)         # senaryo -> tohum -> kontrol -> özet
    for ad, o in ozetler.items():
        sen, kon, t = ad.split()
        gruplar[sen].setdefault(t, {})[kon] = o
    with open(cikti_md, "w", encoding="utf-8") as f:
        f.write("# Sabit zamanlı ve adaptif kontrol karşılaştırması\n\n")
        f.write("`python betikler/ana.py` tarafından üretildi. Her senaryoda yalnızca iki kontrolle de çalıştırılmış "
                "tohumlar kullanılır: aynı rota dosyası (MD5 denetlenir), aynı SUMO tohumu, aynı süre. Hücre: tohum "
                f"ortalaması ± std. Isınma süresi ({ISINMA} s) öncesinde kalkan araçlar dışlanmıştır. "
                "**Değişim** = (adaptif − sabit) / sabit; ✓ iyileşme, ✗ kötüleşme.\n\n")
        yazilan = 0
        for sen in ay["senaryolar"]:
            ciftler = {t: d for t, d in gruplar.get(sen, {}).items() if "sabit" in d and "adaptif" in d}
            if not ciftler:
                continue
            yazilan += 1
            uyumsuz = [t for t, d in ciftler.items()
                       if d["sabit"]["bilgi"].get("rota_md5") != d["adaptif"]["bilgi"].get("rota_md5")]
            kav = sorted({k for d in ciftler.values() for o in d.values() for k in o["kavsaklar"]})
            f.write(f"## {ay['senaryolar'][sen]['ad']}\n\nTohumlar: {', '.join(sorted(ciftler))}"
                    + (f" — **UYARI: rota dosyası farklı: {uyumsuz}**" if uyumsuz else " (rota dosyaları aynı)") + ". ")
            degisim = [d["adaptif"]["bilgi"].get("adaptif", {}).get("plan_degisikligi", 0) for d in ciftler.values()]
            f.write(f"Adaptif plan değişikliği (koşu başına): {', '.join(map(str, degisim))}.\n\n")
            f.write("| Metrik | Sabit | Adaptif | Değişim |\n|---|---|---|---|\n")
            for m in ANA_METRIKLER + [f"{k}_ort_kuyruk" for k in kav]:
                a = [_deger(d["sabit"], m) for d in ciftler.values()]
                b = [_deger(d["adaptif"], m) for d in ciftler.values()]
                sa, sb = statistics.fmean(a), statistics.fmean(b)
                sd = (lambda v: statistics.stdev(v) if len(v) > 1 else 0.0)
                if sa:
                    yuzde = 100.0 * (sb - sa) / abs(sa)
                    iyi = (yuzde < 0) if m in KUCUK_IYI else (yuzde > 0)
                    isaret = "" if abs(yuzde) < 0.05 else (" ✓" if iyi else " ✗")
                    deg = f"{yuzde:+.1f}%{isaret}"
                else:
                    deg = "—" if sb == sa else f"{sb - sa:+.1f}"
                f.write(f"| {m} | {sa:.1f} ± {sd(a):.1f} | {sb:.1f} ± {sd(b):.1f} | {deg} |\n")
            f.write("\n")
        if not yazilan:
            f.write("Henüz iki kontrolle de çalıştırılmış senaryo yok. Örnek: "
                    "`python betikler/ana.py --senaryo S1 --kontrol hepsi --tum-tohumlar`\n")
    print("Kontrol karşılaştırması:", cikti_md)


def senaryo_ortalamalari(ozetler, cikti_md):
    """'S1 sabit t42' biçimindeki koşu adlarını senaryoya göre gruplar; ortalama ± std tablo yazar."""
    gruplar = defaultdict(list)
    for ad, o in ozetler.items():
        gruplar[ad.split()[0]].append((ad, o))
    kavsaklar = sorted({k for o in ozetler.values() for k in o["kavsaklar"]})
    satirlar = ANA_METRIKLER + [f"{k}_ort_kuyruk" for k in kavsaklar]

    deger = _deger
    with open(cikti_md, "w", encoding="utf-8") as f:
        f.write("# Senaryo karşılaştırması (sabit zamanlı kontrol)\n\n")
        f.write("Her hücre: tohumlar üzerinden ortalama ± standart sapma. "
                f"Isınma süresi ({ISINMA} s) öncesinde kalkan araçlar dışlanmıştır.\n\n")
        f.write("Tohumlar: " + ", ".join(f"{s}: {[a.split()[-1] for a, _ in g]}" for s, g in sorted(gruplar.items())) + "\n\n")
        f.write("| Metrik | " + " | ".join(sorted(gruplar)) + " |\n|---|" + "---|" * len(gruplar) + "\n")
        for m in satirlar:
            hucre = []
            for s in sorted(gruplar):
                v = [deger(o, m) for _, o in gruplar[s]]
                sd = statistics.stdev(v) if len(v) > 1 else 0.0
                hucre.append(f"{statistics.fmean(v):.1f} ± {sd:.1f}")
            f.write(f"| {m} | " + " | ".join(hucre) + " |\n")
    print("Karşılaştırma tablosu:", cikti_md)


if __name__ == "__main__":
    tumunu_ozetle()
