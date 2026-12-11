"""sumo-gui'yi her senaryo için TraCI ile adım adım yürütür, belirli simülasyon anlarında ekran görüntüsü alır.

Görüntü TraCI ile (traci.gui.screenshot) tam istenen adımda alınır. Simülasyon hızla ilerletilir, son 20 adım
yavaşlatılır; böylece pencere güncel durumu çizer (hızlı ilerlerken sumo-gui eski bir kareyi kaydedebiliyor).
Görüntünün alındığı andaki gerçek ışık durumu (faz adı ve bağlantı durum dizisi) ekran_goruntuleri/isik_durumlari.md
dosyasına yazılır; görüntüdeki ışıklar bununla karşılaştırılabilir. (sumo-gui'nin <snapshot> ayarı da aynı nedenle
kullanılmıyor.)

Kullanım: python betikler/ekran_goruntusu_al.py [S1 S2 S3]
Not: Ekran kilitliyken OpenGL çizimi durduğu için görüntü alınamaz.
Çıktı   : ekran_goruntuleri/<senaryo>_<görünüm>_t<zaman>.png, ekran_goruntuleri/isik_durumlari.md
"""
import os
import sys
import time

from ortak import ayarlari_oku, sumo_araci, tam_yol
from senaryo_hazirla import gorunum_acisi, gui_ayarlari
import traci  # noqa: E402

ay = ayarlari_oku()
CIKTI = tam_yol("ekran_goruntuleri")
os.makedirs(CIKTI, exist_ok=True)
K = [k for k in ay["kavsaklar"] if k.startswith("K")]

# (görünüm adı, merkez kavşaklar, yakınlaştırma)
# Koridor görünümü yapılandırmadaki yakınlaştırmayı kullanır (None); yakın çekimler her kavşağa ortalanır.
YAKIN = ay.get("gorunum", {}).get("yakin_cekim_yakinlastirma", 900)
GORUNUMLER = [("koridor", ["K1", "K2", "K3"], None)] + [(f"{k}_yakin", [k], YAKIN) for k in ("K1", "K2", "K3")]
ANLAR = {"S1": [1500], "S2": [1800], "S3": [1500]}
# Her görünüm, kendi kavşağında bir yeşil fazın içine denk gelecek kadar kaydırılır (anlar, S1'de bir döngü
# boyunca TraCI'den okunan faz geçişlerinden seçildi; döngü 100 s): koridor -> K1 ve K3'te MEC iki yön düz,
# K2'de Maliye Cd.; K1/K2/K3 yakın -> o kavşakta "MEC iki yön düz" fazı.
KAYMA = {"koridor": 5, "K1_yakin": 70, "K2_yakin": 45, "K3_yakin": 15}

secilen = sys.argv[1:] or list(ay["senaryolar"])
kayit = ["# Ekran görüntülerindeki ışık durumları\n",
         "> `ekran_goruntusu_al.py` tarafından, görüntünün alındığı simülasyon adımında TraCI'den okunmuştur.",
         "> Durum dizisindeki her karakter bir bağlantıdır (linkIndex 0, 1, 2, ...): G yeşil, y sarı, r kırmızı.\n",
         "| Görüntü | Zaman (s) | Kavşak | Faz | Durum |", "|---|---|---|---|---|"]
bos = "NUL" if os.name == "nt" else "/dev/null"
for sen, sc in ay["senaryolar"].items():
    if sen not in secilen:
        continue
    cfg = tam_yol(f"simulasyon/senaryolar/{sc['klasor']}/{sc['klasor']}.sumocfg")
    ayar = tam_yol(f"ekran_goruntuleri/.gui_ayar_{sen}.xml")
    for gorunum, kav, zoom in GORUNUMLER:
        gui_ayarlari(ayar, kav, zoom, 0, aci=gorunum_acisi(["K1", "K3"]))
        traci.start([sumo_araci("sumo-gui"), "-c", cfg, "--gui-settings-file", ayar, "--start", "--quit-on-end",
                     "--window-size", "1600,1000", "--tripinfo-output", bos, "--summary-output", bos,
                     "--no-warnings"], label=f"{sen}_{gorunum}")
        for t in (t0 + KAYMA.get(gorunum, 0) for t0 in ANLAR[sen]):
            while traci.simulation.getTime() < t - 20:
                traci.simulationStep()
            while traci.simulation.getTime() < t - 1:     # pencerenin güncel kareyi çizmesi için yavaşla
                traci.simulationStep()
                time.sleep(0.1)
            time.sleep(0.5)
            dosya = os.path.join(CIKTI, f"{sen}_{gorunum}_t{t}.png")
            traci.gui.screenshot("View #0", dosya.replace("\\", "/"))
            traci.simulationStep()                       # görüntü bu adımın sonunda çizilip kaydedilir
            time.sleep(1)
            zaman = traci.simulation.getTime()
            for k in K:
                kayit.append(f"| {os.path.basename(dosya)} | {zaman:.0f} | {k} | {traci.trafficlight.getPhaseName(k)} | "
                             f"`{traci.trafficlight.getRedYellowGreenState(k)}` |")
        traci.simulationStep()
        traci.close()
        print(sen, gorunum, "tamam", flush=True)
    os.remove(ayar)
with open(os.path.join(CIKTI, "isik_durumlari.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(kayit) + "\n")
print("Ekran görüntüleri:", CIKTI)
