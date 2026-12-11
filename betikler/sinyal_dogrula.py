"""K1, K2, K3 trafik ışıklarının ayrıntılı doğrulaması (statik + TraCI ile çalışma anında).

Statik (ağ + yapılandırma):
  - Her bağlantı: hangi yaklaşım/şerit -> hangi çıkış, hareket türü (sağ / düz / sol)
  - Her faz: yeşil olan hareketler; çakışan (kesişen ya da aynı çıkışa birleşen) iki bağlantı aynı anda yeşil mi
  - Her yeşil -> kırmızı geçişinde sarı ve ardından güvenlik (tüm-kırmızı) geçişi var mı
  - Döngü içinde hiç yeşil almayan (sürekli kırmızı) bağlantı var mı

Çalışma anında (S1, S2, S3; varsayılan tohum; senaryonun kendi ek dosyalarıyla):
  - Her adımda SUMO'nun o an uyguladığı ışık durumunda çakışan iki yeşil var mı
  - Kavşağa giren her araç: hangi bağlantıdan, ışık o an kırmızı / sarı / yeşil miydi
  - Kavşak içi çarpışma denetimi (--collision.check-junctions): araçlar birbirinin yolunu kesiyor mu
  - Her bağlantının toplam yeşil süresi ve geçen araç sayısı

Çıktı: sonuclar/sinyal_dogrulama_raporu.md
Kullanım: python betikler/sinyal_dogrula.py [S1 S2 S3]
"""
import os
import sys
from collections import defaultdict

from ortak import ayarlari_oku, sumo_araci, tam_yol
import sumolib  # noqa: E402
import traci  # noqa: E402
from sinyal_planlari_olustur import catisma_matrisi, fazlari_genislet  # noqa: E402
from senaryo_hazirla import senaryo_ek_dosyalari  # noqa: E402
from talep_olustur import rota_yolu, rota_guncel, talep_uret  # noqa: E402

ay = ayarlari_oku()
NET = tam_yol(ay["harita"]["ag"])
K = [k for k in ay["kavsaklar"] if k.startswith("K")]
YON = {"r": "sağ", "s": "düz", "l": "sol", "t": "U dönüşü", "R": "sağ", "L": "sol"}
satirlar = []
hata_sayisi = 0


def yaz(s=""):
    satirlar.append(s)
    print(s)


def kisa_ad(kenar):
    return kenar.getName() or f"adsız sokak ({kenar.getID()})"


def baglanti_bilgisi(net):
    """K -> {linkIndex: (connection, açıklama)} ve K -> çakışma çiftleri {(i, j): 'kesişme'|'birleşme'}"""
    foes = catisma_matrisi(NET)
    bilgi, cakisma = {}, {}
    for k in K:
        tls = net.getTLS(k)
        b = {}
        for gelen, giden, li in tls.getConnections():
            c = next(c for c in gelen.getOutgoing() if c.getToLane() == giden and c.getTLLinkIndex() == li)
            b[li] = (c, f"{kisa_ad(gelen.getEdge())} [şerit {gelen.getIndex()}] -> {kisa_ad(giden.getEdge())} "
                        f"({YON.get(c.getDirection(), c.getDirection())})")
        bilgi[k] = b
        f = foes[ay["kavsaklar"][k]["dugum"]]
        cift = {}
        for i, (ci, _) in b.items():
            for j, (cj, _) in b.items():
                if i < j and (cj.getJunctionIndex() in f.get(ci.getJunctionIndex(), set())
                              or ci.getJunctionIndex() in f.get(cj.getJunctionIndex(), set())):
                    cift[(i, j)] = "birleşme" if ci.getToLane() == cj.getToLane() else "kesişme"
        cakisma[k] = cift
    return bilgi, cakisma


def statik(net, bilgi, cakisma):
    global hata_sayisi
    yaz("## 1. Statik kontrol: bağlantılar ve fazlar\n")
    for k in K:
        b = bilgi[k]
        n = len(b)
        fazlar = fazlari_genislet(k, ay["sinyal"]["planlar"][k], n)
        yaz(f"### {k} — {ay['kavsaklar'][k]['ad']}\n")
        yaz("| linkIndex | Hareket (yaklaşım [şerit] -> çıkış) |\n|---|---|")
        for i in sorted(b):
            yaz(f"| {i} | {b[i][1]} |")
        kes = sum(1 for t in cakisma[k].values() if t == "kesişme")
        yaz(f"\nÇatışma matrisi (ağdan): {len(cakisma[k])} çakışan bağlantı çifti ({kes} kesişme, "
            f"{len(cakisma[k]) - kes} aynı çıkış şeridine birleşme).\n")
        yaz("| # | Durum | Süre (s) | Faz | Yeşil hareketler | Çakışan yeşil çifti |\n|---|---|---|---|---|---|")
        yesil_alan = set()
        for p, f in enumerate(fazlar):
            d = f["durum"]
            g = [i for i, ch in enumerate(d) if ch in "Gg"]
            yesil_alan.update(g)
            cak = [f"{i}-{j} ({t})" for (i, j), t in cakisma[k].items() if i in g and j in g]
            y = [i for i, ch in enumerate(d) if ch == "y"]
            cak += [f"sarı {i} - yeşil {j}" for i in y for j in g
                    if (min(i, j), max(i, j)) in cakisma[k]]
            hata_sayisi += len(cak)
            hareket = ", ".join(str(i) for i in g) if g else "— (tümü kırmızı)" if not y else f"sarı: {', '.join(map(str, y))}"
            yaz(f"| {p} | `{d}` | {f['sure']} | {f['ad']} | {hareket} | {', '.join(cak) if cak else 'yok'} |")
        sorunlar = []
        for p, f in enumerate(fazlar):
            d, s2 = f["durum"], fazlar[(p + 1) % len(fazlar)]["durum"]
            for i in range(n):
                if d[i] in "Gg" and s2[i] == "r":
                    sorunlar.append(f"faz {p}: bağlantı {i} sarısız kırmızıya geçiyor")
                if d[i] == "y" and s2[i] in "Gg":
                    sorunlar.append(f"faz {p}: bağlantı {i} sarıdan yeşile dönüyor")
        hic = [i for i in range(n) if i not in yesil_alan]
        if hic:
            sorunlar.append(f"hiç yeşil almayan bağlantı: {hic}")
        hata_sayisi += len(sorunlar)
        yaz(f"\nSarı/güvenlik geçişleri ve sürekli kırmızı kontrolü: {'sorun yok' if not sorunlar else '; '.join(sorunlar)}.\n")


def dinamik(senaryo, bilgi, cakisma):
    global hata_sayisi
    s = ay["simulasyon"]
    tohum = s["varsayilan_tohum"]
    rota = rota_yolu(ay, senaryo, tohum)
    if not rota_guncel(ay, rota):
        talep_uret(senaryo, tohum)
    gecici = tam_yol(f"sonuclar/{ay['senaryolar'][senaryo]['klasor']}/sinyal_testi")
    os.makedirs(gecici, exist_ok=True)
    ekler = senaryo_ek_dosyalari(senaryo, gecici, gecici, detektorler=False)
    komut = [sumo_araci("sumo"), "-n", NET, "-r", rota, "-a", ",".join(ekler), "--seed", str(tohum),
             "--time-to-teleport", str(s["isinlanma_suresi"]), "--end", str(s["bitis"]),
             "--collision.check-junctions", "true", "--collision.action", "warn",
             "--no-step-log", "--no-warnings",
             "--device.rerouting.probability", str(ay["senaryolar"][senaryo]["yeniden_rotalama_orani"])]
    traci.start(komut)
    via = {k: {} for k in K}
    for k in K:
        for i, liste in enumerate(traci.trafficlight.getControlledLinks(k)):
            for (_, _, v) in liste:
                via[k][v] = i
    onceki_via = {k: {v: set() for v in via[k]} for k in K}
    onceki = {k: traci.trafficlight.getRedYellowGreenState(k) for k in K}
    giris = {k: defaultdict(lambda: defaultdict(int)) for k in K}   # k -> link -> durum -> sayı
    yesil_sure = {k: defaultdict(float) for k in K}
    calisma_cakisma = defaultdict(int)
    ornek_cakisma = []
    k_dugum = {":" + ay["kavsaklar"][k]["dugum"]: k for k in K}
    carpisma_k, carpisma_diger = set(), defaultdict(set)   # benzersiz araç çiftleri
    adim = s["adim_uzunlugu"]
    while traci.simulation.getMinExpectedNumber() > 0 and traci.simulation.getTime() < s["bitis"]:
        traci.simulationStep()
        t = traci.simulation.getTime()
        for c in traci.simulation.getCollisions():
            cift = tuple(sorted((c.collider, c.victim)))
            dugum = c.lane.rsplit("_", 2)[0] if c.lane.startswith(":") else c.lane
            if any(c.lane.startswith(kd + "_") for kd in k_dugum):
                carpisma_k.add((cift, c.lane))
            else:
                carpisma_diger[dugum].add(cift)
        for k in K:
            d = traci.trafficlight.getRedYellowGreenState(k)
            g = [i for i, ch in enumerate(d) if ch in "Gg"]
            for i in g:
                yesil_sure[k][i] += adim
            for (i, j) in cakisma[k]:
                if d[i] in "Gg" and d[j] in "Gg":
                    calisma_cakisma[k] += 1
                    if len(ornek_cakisma) < 5:
                        ornek_cakisma.append(f"{k} t={t:.0f} {i}-{j}")
            for v, i in via[k].items():
                simdi = set(traci.lane.getLastStepVehicleIDs(v))
                for _ in simdi - onceki_via[k][v]:
                    # aracın bağlantıya girdiği adımdaki (ve bir önceki adımdaki) ışık
                    if d[i] == "r" and onceki[k][i] == "r":
                        giris[k][i]["kırmızı"] += 1
                    elif "y" in (d[i], onceki[k][i]):
                        giris[k][i]["sarı"] += 1
                    else:
                        giris[k][i]["yeşil"] += 1
                onceki_via[k][v] = simdi
            onceki[k] = d
    isinlanma = traci.simulation.getStartingTeleportNumber() if hasattr(traci.simulation, "getStartingTeleportNumber") else None
    traci.close()

    yaz(f"### {senaryo} — {ay['senaryolar'][senaryo]['ad']} (tohum {tohum}, {s['bitis']} s)\n")
    kirmizi_top = 0
    for k in K:
        n = len(bilgi[k])
        kirmizi = sum(giris[k][i]["kırmızı"] for i in range(n))
        kirmizi_top += kirmizi
        yaz(f"**{k}** — çalışma anında çakışan yeşil: {calisma_cakisma[k]} adım; kırmızıda giren araç: {kirmizi}\n")
        yaz("| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |\n|---|---|---|---|---|---|")
        for i in range(n):
            yaz(f"| {i} | {bilgi[k][i][1]} | {yesil_sure[k][i]:.0f} | {giris[k][i]['yeşil']} | "
                f"{giris[k][i]['sarı']} | {giris[k][i]['kırmızı']} |")
        yaz("")
    yaz(f"Kavşak içi çarpışma denetimi (K1-K3): **{len(carpisma_k)}** araç çifti"
        + (f" (örn. {sorted(carpisma_k)[:3]})" if carpisma_k else "") + ".")
    diger = sum(len(v) for v in carpisma_diger.values())
    yaz(f"K1-K3 dışındaki (sinyalsiz) kavşaklarda: {diger} araç çifti"
        + (f" — {', '.join(f'{d}: {len(v)}' for d, v in carpisma_diger.items())}" if diger else "") + ".\n")
    hata_sayisi += sum(calisma_cakisma.values()) + kirmizi_top + len(carpisma_k)
    return {"cakisma": sum(calisma_cakisma.values()), "kirmizi": kirmizi_top, "carpisma": len(carpisma_k),
            "diger": diger, "ornek": ornek_cakisma}


def main():
    senaryolar = [a for a in sys.argv[1:] if a in ay["senaryolar"]] or list(ay["senaryolar"])
    net = sumolib.net.readNet(NET, withPrograms=True)
    bilgi, cakisma = baglanti_bilgisi(net)
    yaz("# Trafik Işığı Doğrulama Raporu (K1, K2, K3)\n")
    yaz("> `python betikler/sinyal_dogrula.py` ile üretildi. Çakışma = ağdaki SUMO çatışma matrisine göre birbirini "
        "kesen ya da aynı çıkış şeridine birleşen iki bağlantı. İzinli (yol vererek geçilen, `g`) yeşil de yeşil "
        "sayılır.\n")
    statik(net, bilgi, cakisma)
    yaz("## 2. Çalışma anında kontrol (TraCI)\n")
    ozet = {sc: dinamik(sc, bilgi, cakisma) for sc in senaryolar}
    yaz("## 3. Özet\n")
    yaz("| Senaryo | Çalışma anında çakışan yeşil (adım) | Kırmızıda kavşağa giren | K1-K3 içinde çarpışma | "
        "Diğer (sinyalsiz) kavşaklarda çarpışma |\n|---|---|---|---|---|")
    for sc, o in ozet.items():
        yaz(f"| {sc} | {o['cakisma']} | {o['kirmizi']} | {o['carpisma']} | {o['diger']} |")
    yaz(f"\n**Toplam sorun: {hata_sayisi}** — {'GEÇTİ' if hata_sayisi == 0 else 'KALDI'}")
    with open(tam_yol("sonuclar/sinyal_dogrulama_raporu.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")
    sys.exit(0 if hata_sayisi == 0 else 1)


if __name__ == "__main__":
    main()
