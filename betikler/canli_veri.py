"""Canlı veri toplama (TraCI) ve sabit / adaptif koşular için ortak TraCI çalıştırma döngüsü.

Ayarlar: ayarlar/canli_veri_ayarlari.py. Çıktı: sonuclar/<senaryo>/<sabit|adaptif>/t<tohum>/canli_veri.jsonl
Kafka açıksa (ayarlar/kafka_ayarlari.py) her kayıt ayrıca trafik.olcumler topic'ine gönderilir (kafka_yayinci.py).

Her `kayit_araligi_s` simülasyon saniyesinde, K1-K3'ün her E2 detektörü (bir giriş şeridi, durma çizgisinden geriye
150 m) için bir satır yazılır. Değerler o adımın ANLIK değerleridir (ortalama değildir; pencereleme sonraki
aşamada yapılacak). Bütün alanlar TraCI'dan okunur (detektör değerleri ve araç bekleme süreleri abonelikle, yani
her adımda tek pakette; adlar aşağıdaki get* fonksiyonlarının döndürdüğü değişkenlerle aynıdır):

  zaman_s        simülasyon zamanı (s)                        traci.simulation.getTime
  duvar_saati    kaydın yazıldığı an, Unix zamanı (s)          time.time()   (uçtan uca gecikme ölçümü için)
  senaryo, kontrol, tohum                                       koşunun kimliği
  kavsak, serit, kenar, detektor                                detektör kimliği E2_<kavşak>_<şerit>
  kol            "ana" / "yan" (ayarlar/adaptif_ayarlar.py -> KOLLAR)
  program, faz   kavşağın o anki sinyal programı ve faz no     traci.trafficlight.getProgram / getPhase
  arac_sayisi    detektör alanındaki araç sayısı               traci.lanearea.getLastStepVehicleNumber
  duran_arac     hızı < 0.1 m/s olan araç sayısı               traci.lanearea.getLastStepHaltingNumber
  kuyruk_arac    kuyruktaki araç sayısı                         traci.lanearea.getJamLengthVehicle
  kuyruk_m       kuyruk uzunluğu (m)                            traci.lanearea.getJamLengthMeters
  ort_hiz_ms     araçların ortalama hızı (m/s); araç yoksa null traci.lanearea.getLastStepMeanSpeed
  doluluk_yuzde  detektör alanının araçlarla dolu oranı (%)    traci.lanearea.getLastStepOccupancy
  ort_bekleme_s  alandaki araçların o anki kesintisiz bekleme   traci.vehicle.getWaitingTime (araç başına,
                 süresi ortalaması (s); araç yoksa null          lanearea.getLastStepVehicleIDs ile)

Not (SUMO'nun ölçüm tanımı, testlerde gözlendi): duran_arac, kuyruk_arac, kuyruk_m, ort_hiz_ms ve doluluk_yuzde adım
BOYUNCA alanda bulunan araçlardan hesaplanır (adım içinde detektörden çıkan araç dahil); arac_sayisi ve ort_bekleme_s
ise adım SONUNDA alanda olan araçlardır. Bu yüzden kayıtların küçük bir kısmında (~%1) arac_sayisi = 0 iken hız /
doluluk dolu, duran_arac > arac_sayisi ya da araç yeni girmişken hız null olabilir. Değerler TraCI'nın verdiği gibi
yazılır; düzeltilmez.

Toplayıcı yalnızca okuma yapar; simülasyonun durumunu değiştirmez (sabit koşunun sonuçları TraCI'sız koşuyla aynıdır).
"""
import json
import os
import time

import traci
import traci.constants as tc

# Detektör başına abonelik (her adımda tek pakette gelir; kayıt anında ayrıca TraCI çağrısı gerekmez)
DETEKTOR_DEGISKENLERI = (tc.LAST_STEP_VEHICLE_NUMBER, tc.LAST_STEP_VEHICLE_HALTING_NUMBER, tc.JAM_LENGTH_VEHICLE,
                         tc.JAM_LENGTH_METERS, tc.LAST_STEP_MEAN_SPEED, tc.LAST_STEP_OCCUPANCY,
                         tc.LAST_STEP_VEHICLE_ID_LIST)


class CanliVeriToplayici:
    def __init__(self, ay, kosu, dosya, yayinci=None):
        """kosu: {"senaryo": ..., "kontrol": ..., "tohum": ...}; yayinci: KafkaYayinci ya da None"""
        self.ay = ay
        self.yayinci = yayinci
        self.kosu = kosu
        self.dosya = dosya
        self.aralik = ay["canli_veri"]["kayit_araligi_s"]
        self.detektorler = []          # (detektör, kavşak, şerit, kenar, kol)
        self.kayit_sayisi = 0
        self.f = None

    def baslat(self):
        """traci.start() sonrasında çağrılır."""
        kol = {e: g for k, gruplar in self.ay["adaptif"]["kollar"].items() for g, kenarlar in gruplar.items()
               for e in kenarlar}
        kavsaklar = [k for k in self.ay["kavsaklar"] if k.startswith("K")]
        for d in sorted(traci.lanearea.getIDList()):          # kimlik: E2_<kavşak>_<şerit>
            _, k, serit = d.split("_", 2)
            if k not in kavsaklar:
                continue
            kenar = serit.rsplit("_", 1)[0]
            self.detektorler.append((d, k, serit, kenar, kol.get(kenar)))
        eksik = [k for k in kavsaklar if not any(x[1] == k for x in self.detektorler)]
        if eksik:
            raise SystemExit(f"Canlı veri: {eksik} için E2 detektörü bulunamadı")
        self.kavsaklar = sorted({x[1] for x in self.detektorler})
        for d, *_ in self.detektorler:
            traci.lanearea.subscribe(d, DETEKTOR_DEGISKENLERI)
        # bekleme süresi için: ağa giren her araç VAR_WAITING_TIME'a abone edilir (ağdan çıkınca abonelik biter)
        traci.simulation.subscribe((tc.VAR_DEPARTED_VEHICLES_IDS,))
        self.f = open(self.dosya, "w", encoding="utf-8")

    def adim(self):
        """Her simulationStep() sonrasında çağrılır (adaptif kontrolcüden SONRA: o adımda uygulanan plan görünür)."""
        for v in traci.simulation.getSubscriptionResults().get(tc.VAR_DEPARTED_VEHICLES_IDS, ()):
            traci.vehicle.subscribe(v, (tc.VAR_WAITING_TIME,))
        t = traci.simulation.getTime()
        if int(t) % self.aralik != 0 or t != int(t):
            return
        duvar = round(time.time(), 6)
        isik = {k: (traci.trafficlight.getProgram(k), traci.trafficlight.getPhase(k)) for k in self.kavsaklar}
        arac_sonuc = traci.vehicle.getAllSubscriptionResults()
        for d, k, serit, kenar, kol in self.detektorler:
            r = traci.lanearea.getSubscriptionResults(d)
            hiz = r[tc.LAST_STEP_MEAN_SPEED]
            araclar = r[tc.LAST_STEP_VEHICLE_ID_LIST]
            bekleme = [arac_sonuc[v][tc.VAR_WAITING_TIME] if v in arac_sonuc else traci.vehicle.getWaitingTime(v)
                       for v in araclar]
            kayit = {
                "zaman_s": t, "duvar_saati": duvar, **self.kosu,
                "kavsak": k, "serit": serit, "kenar": kenar, "kol": kol, "detektor": d,
                "program": isik[k][0], "faz": isik[k][1],
                "arac_sayisi": r[tc.LAST_STEP_VEHICLE_NUMBER],
                "duran_arac": r[tc.LAST_STEP_VEHICLE_HALTING_NUMBER],
                "kuyruk_arac": r[tc.JAM_LENGTH_VEHICLE],
                "kuyruk_m": round(r[tc.JAM_LENGTH_METERS], 2),
                "ort_hiz_ms": round(hiz, 3) if hiz >= 0 else None,
                "doluluk_yuzde": round(r[tc.LAST_STEP_OCCUPANCY], 3),
                "ort_bekleme_s": round(sum(bekleme) / len(bekleme), 2) if bekleme else None,
            }
            self.f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
            self.kayit_sayisi += 1
            if self.yayinci:
                self.yayinci.gonder(kayit)

    def kapat(self):
        if self.f:
            self.f.close()
            self.f = None

    def ozet(self):
        return {"dosya": os.path.basename(self.dosya), "kayit_sayisi": self.kayit_sayisi,
                "kayit_araligi_s": self.aralik, "detektor_sayisi": len(self.detektorler),
                "kavsak_basina_detektor": {k: sum(1 for x in self.detektorler if x[1] == k) for k in self.kavsaklar}}


def traci_kos(komut, ay, kosu, canli_dosya=None, kontrolcu=None):
    """SUMO'yu TraCI ile çalıştırır. Her adımda önce kontrolcü (adaptif ise), sonra canlı veri toplayıcı çalışır.
    Döngü, adaptif kontrolün önceden kullandığı döngünün aynısıdır. Dönüş: canlı veri özeti (ya da None);
    Kafka açıksa özette "kafka" alanı (gönderilen / teslim edilen / hata sayıları) bulunur."""
    yayinci = None
    if canli_dosya and ay["kafka"]["etkin"]:
        from kafka_yayinci import KafkaYayinci
        yayinci = KafkaYayinci(ay, kosu)
        yayinci.baglan()                # ulaşılamazsa uyarı yazar; koşu Kafka'sız sürer
    toplayici = CanliVeriToplayici(ay, kosu, canli_dosya, yayinci) if canli_dosya else None
    if kontrolcu:
        kontrolcu.yayinci = yayinci     # karar servisi kullanan kontrolcü koşu kimliğini ve üreticiyi buradan alır
    traci.start(komut)
    try:
        if kontrolcu:
            kontrolcu.baslat()
        if toplayici:
            toplayici.baslat()
        bitis = ay["simulasyon"]["bitis"]
        while traci.simulation.getMinExpectedNumber() > 0 and traci.simulation.getTime() < bitis:
            traci.simulationStep()
            if kontrolcu:
                kontrolcu.adim()
            if toplayici:
                toplayici.adim()
            if kontrolcu:
                kontrolcu.adim_sonu()   # servis kontrolü: bu adımın ölçümleri gönderildikten sonra kararı bekler
    finally:
        if kontrolcu:
            kontrolcu.kapat()
        if toplayici:
            toplayici.kapat()
        traci.close()
        kafka_durum = yayinci.kapat({"kayit_sayisi": toplayici.kayit_sayisi}) if yayinci else None
    if not toplayici:
        return None
    ozet = toplayici.ozet()
    if kafka_durum is not None:
        ozet["kafka"] = kafka_durum
    return ozet
