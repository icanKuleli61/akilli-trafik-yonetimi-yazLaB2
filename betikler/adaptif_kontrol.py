"""Eşik tabanlı adaptif sinyal kontrolü (TraCI). Ayarlar: ayarlar/adaptif_ayarlar.py

Akış (her kavşak için ayrı):
  ölç (E2 detektörlerinde duran araç, ana / yan kol)  ->  pencere ortalaması  ->  düşük / orta / yüksek
  ->  ardışık pencere + minimum kontrol aralığı  ->  plan seç (A / B / C)  ->  döngü başında setProgram

Güvenlik: bütün planlar aynı faz durumlarını aynı sırayla kullanır. Plan değişikliği yalnızca faz 0 başlarken
yapılır ve yeni programın faz 0'ı ile devam edilir; ışık durumu değişmez, sarı / tümü kırmızı geçişleri korunur.
Ayrıca her adımda çakışan iki bağlantının aynı anda yeşil olup olmadığı denetlenir ve kaydedilir.

Bu modül betikler/senaryo_calistir.py tarafından kullanılır (python betikler/ana.py --kontrol adaptif).
"""
import csv
import os
from collections import defaultdict

import traci


class AdaptifKontrolcu:
    def __init__(self, ay, cakisma_ciftleri):
        """cakisma_ciftleri: kavşak -> {(i, j), ...} birbirini kesen / aynı şeride birleşen bağlantı çiftleri."""
        self.ay = ay
        self.ad = ay["adaptif"]
        self.K = list(self.ad["kollar"])
        self.on_ek = self.ad["program_on_eki"]
        self.cakisma = cakisma_ciftleri
        self.det = {k: {"ana": [], "yan": []} for k in self.K}
        self.top = {k: {"ana": 0.0, "yan": 0.0} for k in self.K}
        self.adim_sayisi = 0
        self.plan = {k: "A" for k in self.K}
        self.bekleyen = {k: None for k in self.K}
        self.son_degisim = {k: float("-inf") for k in self.K}
        self.yuksek_sayac = {k: 0 for k in self.K}
        self.dusuk_sayac = {k: 0 for k in self.K}
        self.onceki_faz = {}
        self.pencereler = []     # (t, kavşak, ana, yan, toplam, düzey, etkin plan, hedef plan)
        self.kararlar = []       # (t, kavşak, eski plan, yeni plan, düzey, ana, yan, durum aynı mı)
        self.cakisan_yesil = 0
        self.durum_degisen_gecis = 0

    def baslat(self):
        """traci.start() sonrasında çağrılır: detektörleri kollara ayırır, programları denetler."""
        kenar_grubu = {k: {e: g for g in ("ana", "yan") for e in self.ad["kollar"][k][g]} for k in self.K}
        for d in traci.lanearea.getIDList():           # kimlik: E2_<kavşak>_<şerit>
            _, k, serit = d.split("_", 2)
            if k not in self.K:
                continue
            kenar = serit.rsplit("_", 1)[0]
            if kenar not in kenar_grubu[k]:
                raise SystemExit(f"adaptif_ayarlar.KOLLAR[{k}] içinde '{kenar}' giriş kenarı yok (ana ya da yan olmalı)")
            self.det[k][kenar_grubu[k][kenar]].append(d)
        for k in self.K:
            if not self.det[k]["ana"] and not self.det[k]["yan"]:
                raise SystemExit(f"{k} için kuyruk detektörü bulunamadı (adaptif koşu detektörlerle çalışmalı)")
            programlar = {p.programID for p in traci.trafficlight.getAllProgramLogics(k)}
            eksik = {self.on_ek + p for p in ["A"] + list(self.ad["planlar"].get(k, {}))} - programlar
            if eksik:
                raise SystemExit(f"{k}: SUMO'da yüklü olmayan adaptif plan(lar): {sorted(eksik)}")
            self.onceki_faz[k] = traci.trafficlight.getPhase(k)

    def _duzey(self, k, toplam):
        e = self.ad["esikler"][k]
        return "yuksek" if toplam >= e["yuksek"] else "orta" if toplam >= e["orta"] else "dusuk"

    def adim(self):
        """Her simulationStep() sonrasında çağrılır."""
        t = traci.simulation.getTime()
        self.adim_sayisi += 1
        for k in self.K:
            for g in ("ana", "yan"):
                self.top[k][g] += sum(traci.lanearea.getLastStepHaltingNumber(d) for d in self.det[k][g])
            durum = traci.trafficlight.getRedYellowGreenState(k)
            self.cakisan_yesil += sum(1 for i, j in self.cakisma[k] if durum[i] in "Gg" and durum[j] in "Gg")
            # bekleyen plan değişikliği: faz 0 yeni başladıysa uygula
            faz = traci.trafficlight.getPhase(k)
            if self.bekleyen[k] and faz == 0 and self.onceki_faz[k] != 0:
                self._uygula(k, t, durum)
            self.onceki_faz[k] = traci.trafficlight.getPhase(k)
        if int(t) % self.ad["pencere_s"] == 0:
            self._pencere_sonu(t)

    def _pencere_sonu(self, t):
        n = max(self.adim_sayisi, 1)
        for k in self.K:
            ana, yan = self.top[k]["ana"] / n, self.top[k]["yan"] / n
            toplam = ana + yan
            duzey = self._duzey(k, toplam)
            if duzey == "yuksek":
                self.yuksek_sayac[k] += 1
                self.dusuk_sayac[k] = 0
            elif duzey == "dusuk":
                self.dusuk_sayac[k] += 1
                self.yuksek_sayac[k] = 0
            else:                       # orta: hysteresis bandı, mevcut plan korunur
                self.yuksek_sayac[k] = self.dusuk_sayac[k] = 0
            hedef = self.plan[k]
            if self.yuksek_sayac[k] >= self.ad["ardisik_pencere"]:
                hedef = self._yogun_plan(k, ana, yan)
            elif self.dusuk_sayac[k] >= self.ad["ardisik_pencere"]:
                hedef = "A"
            if hedef == self.plan[k]:
                self.bekleyen[k] = None
            elif t - self.son_degisim[k] >= self.ad["min_kontrol_araligi_s"] and hedef in (
                    ["A"] + list(self.ad["planlar"].get(k, {}))):
                self.bekleyen[k] = (hedef, duzey, ana, yan)
            self.pencereler.append((t, k, round(ana, 2), round(yan, 2), round(toplam, 2), duzey, self.plan[k], hedef))
            self.top[k] = {"ana": 0.0, "yan": 0.0}
        self.adim_sayisi = 0

    def _yogun_plan(self, k, ana, yan):
        """Yüksek yoğunlukta B (ana cadde) ya da C (yan kol) planı; B <-> C arasında hysteresis payı uygulanır."""
        var = self.ad["planlar"].get(k, {})
        pay = self.ad["plan_secim_payi"]
        if self.plan[k] == "B":
            secim = "C" if yan > ana * pay else "B"
        elif self.plan[k] == "C":
            secim = "B" if ana > yan * pay else "C"
        else:
            secim = "C" if yan > ana else "B"
        return secim if secim in var else self.plan[k]

    def _uygula(self, k, t, onceki_durum):
        yeni, duzey, ana, yan = self.bekleyen[k]
        # Faz 0 bu adımdan önce başladı (getPhase ancak simulationStep sonrasında 0 görünür); setPhase fazı tam
        # süresiyle yeniden başlattığı için geçen süre kadar kısaltılır: döngü 100 s kalır, ofset (koordinasyon) kaymaz.
        gecen = t - (traci.trafficlight.getNextSwitch(k) - traci.trafficlight.getPhaseDuration(k))
        traci.trafficlight.setProgram(k, self.on_ek + yeni)
        traci.trafficlight.setPhase(k, 0)
        if gecen > 0:
            traci.trafficlight.setPhaseDuration(k, traci.trafficlight.getPhaseDuration(k) - gecen)
        ayni = traci.trafficlight.getRedYellowGreenState(k) == onceki_durum
        if not ayni:
            self.durum_degisen_gecis += 1
        self.kararlar.append((t, k, self.plan[k], yeni, duzey, round(ana, 2), round(yan, 2), ayni))
        self.plan[k] = yeni
        self.son_degisim[k] = t
        self.bekleyen[k] = None

    def kaydet(self, dizin):
        with open(os.path.join(dizin, "sinyal_kararlari.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["zaman_s", "kavsak", "eski_plan", "yeni_plan", "duzey", "ana_kuyruk", "yan_kuyruk",
                        "isik_durumu_ayni"])
            w.writerows(self.kararlar)
        with open(os.path.join(dizin, "pencere_olcumleri.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["zaman_s", "kavsak", "ana_kuyruk", "yan_kuyruk", "toplam_kuyruk", "duzey", "etkin_plan",
                        "hedef_plan"])
            w.writerows(self.pencereler)

    def ozet(self):
        sayac = defaultdict(int)
        for _, k, _, _, _, _, _, _ in self.kararlar:
            sayac[k] += 1
        return {"plan_degisikligi": len(self.kararlar), "kavsak_basina_degisiklik": dict(sayac),
                "son_planlar": dict(self.plan), "calisma_aninda_cakisan_yesil": self.cakisan_yesil,
                "isik_durumu_degisen_gecis": self.durum_degisen_gecis}


def adaptif_kos(komut, ay, cikti_dizini, kosu=None, canli_dosya=None):
    """SUMO'yu TraCI ile başlatır, adaptif kontrolcüyü her adımda çalıştırır (döngü: canli_veri.traci_kos).
    Dönüş: (adaptif özet sözlüğü, canlı veri özeti ya da None)."""
    import sumolib
    from canli_veri import traci_kos
    from ortak import tam_yol
    from sinyal_dogrula import baglanti_bilgisi
    net = sumolib.net.readNet(tam_yol(ay["harita"]["ag"]), withPrograms=True)
    _, cakisma = baglanti_bilgisi(net)
    kont = AdaptifKontrolcu(ay, {k: set(c) for k, c in cakisma.items()})
    canli_ozet = traci_kos(komut, ay, kosu or {}, canli_dosya, kontrolcu=kont)
    kont.kaydet(cikti_dizini)
    return kont.ozet(), canli_ozet
