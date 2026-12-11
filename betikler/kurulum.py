"""Tüm simülasyon ortamını OSM verisinden baştan üretir.

Sıra:
  0. osm_indir.py              OSM verisini indir (dosya zaten varsa atlanır; internet yalnızca ilk kez gerekir)
  1. osm_kirp.py               OSM verisini sınır kutusuna kırp
  2. ag_olustur.py             netconvert + K3 düğüm birleştirme + TLS adlandırma (K1, K2, K3) + polyconvert (tam ağ)
  2b. ag_sadelestir.py         tam ağdan simülasyon ağı: K1-K3 koridoru ve kolları (alt küme) + doğrulama
  3. sinyal_planlari_olustur.py  sabit zamanlı planlar + çakışma doğrulaması
  4. senaryo_hazirla.py        rotalar (varsayılan tohum), detektörler, S3 kapatma, .sumocfg, GUI ayarı
  5. harita_bilgisi_uret.py    haritalar/secilen_bolge/harita_bilgisi.md

Kullanım: python betikler/kurulum.py
"""
import os
import subprocess
import sys

BETIKLER = os.path.dirname(os.path.abspath(__file__))
ADIMLAR = ["osm_indir.py", "osm_kirp.py", "ag_olustur.py", "ag_sadelestir.py", "sinyal_planlari_olustur.py", "senaryo_hazirla.py", "harita_bilgisi_uret.py"]

for adim in ADIMLAR:
    print(f"\n========== {adim} ==========")
    ek = ["--rotalari-yenile"] if adim == "senaryo_hazirla.py" else []
    r = subprocess.run([sys.executable, os.path.join(BETIKLER, adim)] + ek)
    if r.returncode != 0:
        sys.exit(f"Adım başarısız: {adim}")
print("\nKurulum tamamlandı. GUI için: S1_GUI_ac.bat / S2_GUI_ac.bat / S3_GUI_ac.bat")
