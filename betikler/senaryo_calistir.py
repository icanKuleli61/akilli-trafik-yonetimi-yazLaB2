"""Senaryoları (gerekirse birden çok tohumla) çalıştırır ve çıktıları sonuclar/ altına yazar.

Örnekler:
  python betikler/senaryo_calistir.py --senaryo S1                 # varsayılan tohum, arayüzsüz
  python betikler/senaryo_calistir.py --senaryo S2 --gui           # sumo-gui ile
  python betikler/senaryo_calistir.py --senaryo hepsi --tum-tohumlar   # S1-S3 x 3 tohum
Çıktılar: sonuclar/<senaryo_klasoru>/t<tohum>/{tripinfo, ozet, istatistik, e2_kuyruk}.xml
"""
import argparse
import os
import subprocess
import sys

from ortak import ayarlari_oku, sumo_araci, tam_yol
from senaryo_hazirla import POLY, ETIKET, senaryo_ek_dosyalari, sumocfg_yaz
from talep_olustur import rota_guncel, rota_yolu, talep_uret
from sonuclari_ozetle import kosu_ozeti, senaryo_ortalamalari, tablo_yaz

ay = ayarlari_oku()


def calistir(senaryo, tohum, gui=False):
    sc = ay["senaryolar"][senaryo]
    rota = rota_yolu(ay, senaryo, tohum)
    if not rota_guncel(ay, rota):       # ağ / yapılandırma değiştiyse rota yeniden üretilir
        talep_uret(senaryo, tohum)
    dizin = tam_yol(f"sonuclar/{sc['klasor']}/t{tohum}")
    os.makedirs(dizin, exist_ok=True)
    ekler = senaryo_ek_dosyalari(senaryo, dizin, dizin)
    if gui:
        ekler += [POLY, ETIKET]
    cfg = sumocfg_yaz(os.path.join(dizin, "kosu.sumocfg"), rota, ekler,
                      {"tripinfo-output": os.path.join(dizin, "tripinfo.xml"),
                       "summary-output": os.path.join(dizin, "ozet.xml"),
                       "statistic-output": os.path.join(dizin, "istatistik.xml")},
                      tohum, sc["yeniden_rotalama_orani"], gui=gui)
    komut = [sumo_araci("sumo-gui" if gui else "sumo"), "-c", cfg, "--no-warnings"]
    print(f"\n>>> {sc['ad']} | tohum {tohum} | {'sumo-gui' if gui else 'sumo'}")
    r = subprocess.run(komut, capture_output=not gui, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print((r.stderr or "")[-3000:])
        sys.exit(f"SUMO hata ile bitti ({senaryo}, tohum {tohum})")
    return dizin


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--senaryo", default="hepsi", choices=["S1", "S2", "S3", "hepsi"])
    p.add_argument("--tohum", type=int)
    p.add_argument("--tum-tohumlar", action="store_true", help="yapilandirmadaki tüm tohumlarla çalıştır")
    p.add_argument("--gui", action="store_true", help="sumo-gui ile aç")
    a = p.parse_args()
    senaryolar = ["S1", "S2", "S3"] if a.senaryo == "hepsi" else [a.senaryo]
    tohumlar = ay["simulasyon"]["tohumlar"] if a.tum_tohumlar else [a.tohum or ay["simulasyon"]["varsayilan_tohum"]]
    ozet = {}
    for s in senaryolar:
        for t in tohumlar:
            d = calistir(s, t, a.gui)
            if not a.gui:
                ozet[f"{s} t{t}"] = kosu_ozeti(d)
    if ozet:
        tablo_yaz(ozet, tam_yol("sonuclar/metrik_ozeti.csv"))
        if a.tum_tohumlar and a.senaryo == "hepsi":
            senaryo_ortalamalari(ozet, tam_yol("sonuclar/senaryo_karsilastirma.md"))


if __name__ == "__main__":
    main()
