"""Eşik tabanlı adaptif sinyal kontrolü: SUMO tarafı (TraCI). Ayarlar: ayarlar/adaptif_ayarlar.py, karar_ayarlari.py

Kararın nerede verildiğine göre iki kontrolcü vardır (ayarlar/karar_ayarlari.py -> "kaynak", ya da ana.py --karar):

  "servis" (varsayılan, PDF §4: analiz ve kontrol katmanları ayrı)  ->  ServisKontrolcu
      SUMO --TraCI--> canli_veri.py --> Kafka trafik.olcumler --> Spark (100 s pencere göstergeleri)
        --> trafik.gostergeler --> karar_servisi.py (eşik kuralı) --> trafik.kararlar --> ServisKontrolcu --TraCI--> SUMO
      Bu süreç ölçüm yapmaz ve karar vermez; yalnızca karar servisinin kararını uygular.
      Senkron modda (varsayılan) her pencere sonunda simülasyon, o pencerenin kararları gelene kadar bekler:
      simülasyon gerçek zamandan ~300 kat hızlı aktığından, beklemeden gelen bir karar trafikte çok geç kalırdı.
      Böylece sonuçlar tekrarlanabilir olur ve gecikme (SUMO -> Spark -> karar -> SUMO) her pencerede ölçülür.

  "yerel" (önceki yöntem, karşılaştırma ve Docker'sız deneme için)  ->  AdaptifKontrolcu
      Her adımda E2 detektörlerinden duran araç okunur, pencere ortalamasıyla aynı süreçte karar verilir.

Kural her iki durumda da betikler/esik_karari.py'dedir (tek yerde yazılı).

Uygulama (ikisinde aynı): yeni plan döngü başında (faz 0 başlarken) traci.trafficlight.setProgram() ile devreye
girer. Bütün planlar aynı faz durumlarını aynı sırayla kullanır; ışık durumu değişmez, sarı / tümü kırmızı geçişleri
korunur. Her adımda çakışan iki bağlantının aynı anda yeşil olup olmadığı denetlenir ve kaydedilir.

Bu modül betikler/senaryo_calistir.py tarafından kullanılır (python betikler/ana.py --kontrol adaptif).
"""
import csv
import json
import logging
import math
import os
import statistics
import time
from collections import defaultdict

import traci

from esik_karari import BEKLE, DEGISTIR, EsikKarar

log = logging.getLogger("adaptif_kontrol")


class AdaptifKontrolcu:
    """Karar kaynağı "yerel": ölçüm + karar + uygulama aynı süreçte."""
    kaynak = "yerel"

    def __init__(self, ay, cakisma_ciftleri):
        """cakisma_ciftleri: kavşak -> {(i, j), ...} birbirini kesen / aynı şeride birleşen bağlantı çiftleri."""
        self.ay = ay
        self.ad = ay["adaptif"]
        self.K = list(self.ad["kollar"])
        self.on_ek = self.ad["program_on_eki"]
        self.cakisma = cakisma_ciftleri
        self.karar = EsikKarar(self.ad, self.K)
        self.det = {k: {"ana": [], "yan": []} for k in self.K}
        self.top = {k: {"ana": 0.0, "yan": 0.0} for k in self.K}
        self.adim_sayisi = 0
        self.bekleyen = {k: None for k in self.K}
        self.onceki_faz = {}
        self.pencereler = []     # (t, kavşak, ana, yan, toplam, düzey, etkin plan, hedef plan)
        self.kararlar = []       # (t, kavşak, eski plan, yeni plan, düzey, ana, yan, durum aynı mı)
        self.cakisan_yesil = 0
        self.durum_degisen_gecis = 0

    @property
    def plan(self):
        return self.karar.plan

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
            eksik = {self.on_ek + p for p in self.karar.gecerli_planlar(k)} - programlar
            if eksik:
                raise SystemExit(f"{k}: SUMO'da yüklü olmayan adaptif plan(lar): {sorted(eksik)}")
            self.onceki_faz[k] = traci.trafficlight.getPhase(k)

    def _olc(self, k):
        for g in ("ana", "yan"):
            self.top[k][g] += sum(traci.lanearea.getLastStepHaltingNumber(d) for d in self.det[k][g])

    def adim(self):
        """Her simulationStep() sonrasında çağrılır."""
        t = traci.simulation.getTime()
        self.adim_sayisi += 1
        for k in self.K:
            self._olc(k)
            durum = traci.trafficlight.getRedYellowGreenState(k)
            self.cakisan_yesil += sum(1 for i, j in self.cakisma[k] if durum[i] in "Gg" and durum[j] in "Gg")
            # bekleyen plan değişikliği: faz 0 yeni başladıysa uygula
            faz = traci.trafficlight.getPhase(k)
            if self.bekleyen[k] and faz == 0 and self.onceki_faz[k] != 0:
                self._uygula(k, t, durum)
            self.onceki_faz[k] = traci.trafficlight.getPhase(k)
        if int(t) % self.ad["pencere_s"] == 0:
            self._pencere_sonu(t)

    def adim_sonu(self):
        """Canlı veri toplayıcısından sonra çağrılır (yerel kontrolde iş yok)."""

    def _pencere_sonu(self, t):
        n = max(self.adim_sayisi, 1)
        for k in self.K:
            ana, yan = self.top[k]["ana"] / n, self.top[k]["yan"] / n
            etkin = self.plan[k]
            duzey, hedef, sonuc = self.karar.degerlendir(k, t, ana, yan)
            if sonuc == DEGISTIR:
                self.bekleyen[k] = (hedef, duzey, ana, yan)
            elif sonuc != BEKLE:
                self.bekleyen[k] = None
            self.pencereler.append((t, k, round(ana, 2), round(yan, 2), round(ana + yan, 2), duzey, etkin, hedef))
            self.top[k] = {"ana": 0.0, "yan": 0.0}
        self.adim_sayisi = 0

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
        self.karar.uygulandi(k, yeni, t)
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

    def kapat(self):
        """Koşu bittiğinde çağrılır (yerel kontrolde iş yok)."""

    def ozet(self):
        sayac = defaultdict(int)
        for _, k, _, _, _, _, _, _ in self.kararlar:
            sayac[k] += 1
        return {"karar_kaynagi": self.kaynak, "plan_degisikligi": len(self.kararlar),
                "kavsak_basina_degisiklik": dict(sayac), "son_planlar": dict(self.plan),
                "calisma_aninda_cakisan_yesil": self.cakisan_yesil,
                "isik_durumu_degisen_gecis": self.durum_degisen_gecis}


class ServisKontrolcu(AdaptifKontrolcu):
    """Karar kaynağı "servis": kararlar Kafka'daki trafik.kararlar topic'inden gelir (betikler/karar_servisi.py).

    Bu süreç ölçmez, karar vermez; ışık güvenliği denetimi ve döngü başında uygulama yerel kontrolcüyle aynıdır.
    traci_kos() (canli_veri.py) baslat()'tan önce `yayinci` alanına Kafka üreticisini koyar: koşu kimliği oradan
    alınır ve senkron beklemeden önce ölçümlerin Kafka'ya ulaştığından emin olmak için üretici boşaltılır.
    """
    kaynak = "servis"

    def __init__(self, ay, cakisma_ciftleri):
        super().__init__(ay, cakisma_ciftleri)
        self.ka = ay["karar"]
        self.topic = ay["kafka_topicler"]["kararlar"]["ad"]
        self.sunucu = ay["kafka"]["sunucu"]
        self.pencere = self.ad["pencere_s"]
        aralik = ay["canli_veri"]["kayit_araligi_s"]
        if self.pencere % aralik:
            raise SystemExit(f"adaptif PENCERE_S ({self.pencere}) canlı veri kayıt aralığının ({aralik}) katı olmalı")
        if self.pencere not in ay["spark"]["pencereler_s"]:
            raise SystemExit(f"Spark {self.pencere} s pencere üretmiyor: spark_ayarlari.py -> pencereler_s "
                             f"{ay['spark']['pencereler_s']} içine {self.pencere} eklenmeli")
        # Spark bir pencereyi, kavşağın en yeni kaydı pencere bitişini gecikme_toleransi_s kadar geçince kapatır.
        # Kayıtlar `aralik` saniyede bir yazıldığından bu, bitişten `bekleme_payi` sonraki kayıtla olur.
        self.bekleme_payi = math.ceil(ay["spark"]["gecikme_toleransi_s"] / aralik) * aralik
        self.yayinci = None
        self.tuketici = None
        self.kosu_id = None
        self.gelen = {}              # (pencere_baslangic_s, kavşak) -> (karar mesajı, alınma duvar saati)
        self.islenen = set()         # işlenmiş (pencere_baslangic_s, kavşak)
        self.gecikmeler = []         # her karar için zaman damgaları (karar_gecikmeleri.csv)
        self.uygulanacak = {k: None for k in self.K}   # bekleyen değişikliğin gecikme satırı
        self.beklenen_pencere = 0
        self.eksik_karar = 0
        self.ardisik_bos = 0
        self.bekleme_toplam_s = 0.0
        self.baslangic_duvar = None

    # ------------------------------------------------------------------ başlangıç
    def baslat(self):
        super().baslat()
        if not self.yayinci or not self.yayinci.durum["etkin"]:
            neden = self.yayinci.durum["hata"] if self.yayinci else "canlı veri kapalı (canli_veri_ayarlari.py)"
            raise SystemExit("Karar kaynağı 'servis' için Kafka ve canlı veri gerekli; servisleri başlatın "
                             f"(docker compose up -d) ya da --karar yerel kullanın. Neden: {neden}")
        self.kosu_id = self.yayinci.kosu_id
        from confluent_kafka import Consumer, TopicPartition
        c = Consumer({"bootstrap.servers": self.sunucu, "group.id": f"sumo-{self.kosu_id}",
                      "enable.auto.commit": False, "auto.offset.reset": "latest"})
        bolumler = c.list_topics(self.topic, timeout=10).topics[self.topic].partitions
        if not bolumler:
            raise SystemExit(f"Kafka'da {self.topic} topic'i yok")
        # yalnızca bundan sonra gelen kararlar: her bölümün şu anki sonundan başla (ilk pencereden önce atanır)
        atama = []
        for b in bolumler:
            _, son = c.get_watermark_offsets(TopicPartition(self.topic, b), timeout=10)
            atama.append(TopicPartition(self.topic, b, son))
        c.assign(atama)
        self.tuketici = c
        self.baslangic_duvar = time.time()
        log.info("karar servisi bekleniyor: %s (koşu %s, %s)", self.topic, self.kosu_id,
                 "senkron" if self.ka["senkron"] else f"serbest, hız x{self.ka['hiz_carpani']}")

    # ------------------------------------------------------------------ yerel ölçüm ve karar yok
    def _olc(self, k):
        pass

    def _pencere_sonu(self, t):
        pass

    # ------------------------------------------------------------------ kararları al
    def _al(self, sure):
        """En fazla `sure` saniye bekleyerek gelen mesajları alır; bu koşuya ait kararları saklar."""
        m = self.tuketici.poll(sure)
        while m is not None:
            if m.error():
                log.warning("Kafka karar tüketici hatası: %s", m.error())
            else:
                alinma = time.time()
                try:
                    d = json.loads(m.value())
                except ValueError:
                    d = {}
                if d.get("kosu_id") == self.kosu_id:
                    self.gelen[(d["pencere_baslangic_s"], d["kavsak"])] = (d, alinma)
            m = self.tuketici.poll(0)

    def adim_sonu(self):
        """Canlı veri toplayıcısı bu adımın kaydını Kafka'ya verdikten SONRA çağrılır."""
        t = traci.simulation.getTime()
        if self.ka["senkron"]:
            w_bit = t - self.bekleme_payi
            if t != int(t) or w_bit < self.pencere or int(w_bit) % self.pencere:
                return
            self._senkron_bekle(float(w_bit - self.pencere))
        else:
            self._al(0)
            for anahtar in sorted(set(self.gelen) - self.islenen):
                self._karar_isle(*self.gelen[anahtar])
            hiz = self.ka["hiz_carpani"]
            if hiz:   # simülasyonu gerçek zamanın `hiz` katında akıt (kararların yetişebilmesi için)
                ileri = self.baslangic_duvar + t / hiz - time.time()
                if ileri > 0:
                    time.sleep(ileri)

    def _senkron_bekle(self, w_bas):
        """[w_bas, w_bas + pencere) penceresinin bütün kavşak kararları gelene kadar (en çok zaman aşımı) bekler."""
        self.beklenen_pencere += 1
        bas = time.time()
        if self.yayinci.uretici:
            self.yayinci.uretici.flush(5)      # bu pencereyi kapatacak ölçümler Kafka'ya ulaşsın
        son = bas + self.ka["bekleme_zaman_asimi_s"]
        while True:
            eksik = [k for k in self.K if (w_bas, k) not in self.gelen]
            kalan = son - time.time()
            if not eksik or kalan <= 0:
                break
            self._al(min(kalan, 0.5))
        self.bekleme_toplam_s += time.time() - bas
        self.ardisik_bos = self.ardisik_bos + 1 if len(eksik) == len(self.K) else 0
        if self.ardisik_bos >= self.ka["ardisik_bos_pencere_siniri"]:
            raise SystemExit(f"Karar servisinden {self.ardisik_bos} pencere üst üste hiç karar gelmedi: Spark ve karar "
                             "servisi çalışıyor mu? (docker compose ps; docker compose logs karar-servisi). "
                             "Docker'sız denemek için: --karar yerel")
        if eksik:
            self.eksik_karar += len(eksik)
            if self.eksik_karar <= 3 * len(self.K):
                log.warning("%.0f-%.0f s penceresi için karar gelmedi: %s (%.0f s beklendi; Spark ve karar servisi "
                            "çalışıyor mu? docker compose ps) -> bu kavşaklarda plan değişmez", w_bas,
                            w_bas + self.pencere, eksik, self.ka["bekleme_zaman_asimi_s"])
        for k in self.K:
            if (w_bas, k) in self.gelen:
                self._karar_isle(*self.gelen[(w_bas, k)])

    def _karar_isle(self, d, alinma):
        k = d["kavsak"]
        anahtar = (d["pencere_baslangic_s"], k)
        if anahtar in self.islenen or k not in self.K:
            return
        self.islenen.add(anahtar)
        ana, yan = d["ana_kuyruk"], d["yan_kuyruk"]
        self.pencereler.append((d["pencere_bitis_s"], k, ana, yan, d["toplam_kuyruk"], d["duzey"], self.plan[k],
                                d["hedef_plan"]))
        satir = {"kavsak": k, "pencere_baslangic_s": d["pencere_baslangic_s"],
                 "pencere_bitis_s": d["pencere_bitis_s"], "duzey": d["duzey"], "hedef_plan": d["hedef_plan"],
                 "plan_degisimi": d["plan_degisimi"], "son_kayit_duvar_saati": d.get("son_kayit_duvar_saati"),
                 "gosterge_duvar_saati": d.get("gosterge_duvar_saati"), "karar_duvar_saati": d["karar_duvar_saati"],
                 "alinma_duvar_saati": round(alinma, 6), "uygulama_duvar_saati": None, "uygulama_zaman_s": None}
        self.gecikmeler.append(satir)
        if d["plan_degisimi"] and d["hedef_plan"] in self.karar.gecerli_planlar(k):
            self.bekleyen[k] = (d["hedef_plan"], d["duzey"], ana, yan)
            self.uygulanacak[k] = satir

    def _uygula(self, k, t, onceki_durum):
        super()._uygula(k, t, onceki_durum)
        satir = self.uygulanacak[k]
        if satir:
            satir["uygulama_duvar_saati"] = round(time.time(), 6)
            satir["uygulama_zaman_s"] = t
            self.uygulanacak[k] = None

    # ------------------------------------------------------------------ kapanış ve kayıt
    def kapat(self):
        if self.tuketici:
            self.tuketici.close()
            self.tuketici = None

    ALANLAR = ["kavsak", "pencere_baslangic_s", "pencere_bitis_s", "duzey", "hedef_plan", "plan_degisimi",
               "son_kayit_duvar_saati", "gosterge_duvar_saati", "karar_duvar_saati", "alinma_duvar_saati",
               "uygulama_duvar_saati", "uygulama_zaman_s"]

    def kaydet(self, dizin):
        super().kaydet(dizin)
        with open(os.path.join(dizin, "karar_gecikmeleri.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=self.ALANLAR)
            w.writeheader()
            w.writerows(self.gecikmeler)

    def gecikme_ozeti(self):
        """Duvar saati farkları (s). Bütün parçalar aynı bilgisayarın saatini kullanır (Docker konteynerleri dahil)."""
        def fark(a, b, yalniz_uygulanan=False):
            return [r[b] - r[a] for r in self.gecikmeler
                    if r[a] is not None and r[b] is not None and (r["uygulama_duvar_saati"] or not yalniz_uygulanan)]

        def ist(x):
            if not x:
                return None
            s = sorted(x)
            return {"ort": round(statistics.fmean(s), 4), "medyan": round(statistics.median(s), 4),
                    "p95": round(s[min(len(s) - 1, int(math.ceil(0.95 * len(s))) - 1)], 4),
                    "maks": round(s[-1], 4), "n": len(s)}
        return {
            "sumo_spark_s": ist(fark("son_kayit_duvar_saati", "gosterge_duvar_saati")),
            "spark_karar_s": ist(fark("gosterge_duvar_saati", "karar_duvar_saati")),
            "karar_sumo_s": ist(fark("karar_duvar_saati", "alinma_duvar_saati")),
            "uctan_uca_karar_s": ist(fark("son_kayit_duvar_saati", "alinma_duvar_saati")),
            "uctan_uca_uygulama_s": ist(fark("son_kayit_duvar_saati", "uygulama_duvar_saati", True)),
        }

    def ozet(self):
        o = super().ozet()
        o["servis"] = {"senkron": self.ka["senkron"], "kosu_id": self.kosu_id, "topic": self.topic,
                       "beklenen_pencere": self.beklenen_pencere, "alinan_karar": len(self.gecikmeler),
                       "eksik_karar": self.eksik_karar, "bekleme_toplam_s": round(self.bekleme_toplam_s, 2),
                       "gecikme": self.gecikme_ozeti()}
        return o


def adaptif_kos(komut, ay, cikti_dizini, kosu=None, canli_dosya=None, kaynak=None):
    """SUMO'yu TraCI ile başlatır, adaptif kontrolcüyü her adımda çalıştırır (döngü: canli_veri.traci_kos).
    kaynak: "servis" | "yerel" (varsayılan: karar_ayarlari.py). Dönüş: (adaptif özet, canlı veri özeti ya da None)."""
    import sumolib
    from canli_veri import traci_kos
    from ortak import tam_yol
    from sinyal_dogrula import baglanti_bilgisi
    kaynak = kaynak or ay["karar"]["kaynak"]
    if kaynak not in ("servis", "yerel"):
        raise SystemExit(f"Bilinmeyen karar kaynağı: {kaynak} (servis | yerel)")
    net = sumolib.net.readNet(tam_yol(ay["harita"]["ag"]), withPrograms=True)
    _, cakisma = baglanti_bilgisi(net)
    sinif = ServisKontrolcu if kaynak == "servis" else AdaptifKontrolcu
    kont = sinif(ay, {k: set(c) for k, c in cakisma.items()})
    canli_ozet = traci_kos(komut, ay, kosu or {}, canli_dosya, kontrolcu=kont)
    kont.kaydet(cikti_dizini)
    return kont.ozet(), canli_ozet
