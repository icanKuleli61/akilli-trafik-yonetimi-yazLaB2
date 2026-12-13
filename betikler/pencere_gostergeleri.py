"""Kavşak bazında pencere göstergeleri: Spark'tan bağımsız, saf pandas çekirdeği.

betikler/spark_gostergeler.py bu modülü Spark Structured Streaming içinde, her (kosu_id, kavşak) için ayrı durum
tutarak (applyInPandasWithState) çağırır. Spark'sız da test edilebilir.

Pencereler SİMÜLASYON zamanına (zaman_s) göre kurulur: [başlangıç, bitiş) aralıklı, örtüşmeyen (tumbling) 10 s ve
60 s pencereler. Duvar saati kullanılmaz, çünkü simülasyon gerçek zamandan çok daha hızlı akar (bir saatlik trafik
~20 s'de): 10 s'lik bir duvar saati penceresi trafikte ~2000 s'ye denk gelirdi.

Filigran (watermark) her (kosu_id, kavşak) için ayrıdır: o koşu-kavşağın görülen en büyük zaman_s'inden
gecikme_toleransi_s çıkarılır; bitişi filigranın gerisinde kalan pencereler kapanır ve BİR KEZ yayımlanır.
(Spark'ın withWatermark'ı bütün akış için tektir; art arda gelen koşularda simülasyon zamanı 0'dan yeniden
başladığından ikinci koşunun bütün kayıtları "geç" sayılırdı. Bu yüzden durum koşu-kavşak bazında tutulur.)

Göstergeler (yalnızca mesajlarda gerçekten bulunan alanlardan; bir kayıt = bir şeridin bir andaki ölçümü):
  ort_arac / maks_arac              her örnek anında kavşağın şeritlerindeki arac_sayisi toplamı -> ortalama / en büyük
  ort_kuyruk_arac / maks_kuyruk_arac  her anda duran_arac toplamı (getLastStepHaltingNumber; adaptif kontrolcünün
                                    kuyruk tanımıyla aynı) -> ortalama / en büyük
  ana_ort_kuyruk_arac / yan_ort_kuyruk_arac  aynı toplam, yalnızca ana / yan kol şeritleri
  maks_kuyruk_m                     pencerede tek bir şeritte görülen en uzun kuyruk (getJamLengthMeters);
                                    detektör 150 m olduğundan ~150 m = detektör doldu (gerçek kuyruk daha uzun olabilir)
  ort_hiz_ms                        araç sayısıyla ağırlıklı ortalama hız (hızı null olan / aracı 0 olan kayıtlar dışarıda)
  ort_doluluk_yuzde / maks_doluluk_yuzde  şerit doluluklarının ortalaması / en büyüğü (bütün detektörler 150 m)
  ort_bekleme_s                     araç sayısıyla ağırlıklı ortalama anlık bekleme süresi (vehicle.getWaitingTime)
  program, program_sayisi           penceredeki son sinyal programı; pencerede görülen farklı program sayısı
Veri kalitesi:
  ornek_sayisi / beklenen_ornek     pencerede görülen farklı örnek anı / pencere_s ÷ kayıt aralığı
  kapsam                            kayit_sayisi ÷ (beklenen_ornek × kavşağın detektör sayısı); 1 = eksiksiz
  kapanis                           "filigran" (normal) ya da "zaman_asimi" (koşu bitti / veri kesildi: son, eksik pencere)
  gec_veya_tekrar_toplam            bu koşu-kavşak için şimdiye kadar atılan geç ya da tekrar gelen kayıt sayısı
Zaman damgaları (uçtan uca gecikme ölçümünün ilk parçası):
  son_kayit_duvar_saati             penceredeki en yeni kaydın SUMO tarafında yazıldığı an (canli_veri.py, duvar_saati)
  son_kafka_zamani                  o kaydın Kafka zaman damgası
  gosterge_duvar_saati, gecikme_s   göstergenin üretildiği an; gecikme_s = gosterge_duvar_saati - son_kayit_duvar_saati
"""
import json
import math

import pandas as pd

KIMLIK = ["senaryo", "kontrol", "tohum"]
TAMPON_ALANLARI = ["zaman_s", "detektor", "kol", "arac_sayisi", "duran_arac", "kuyruk_m", "ort_hiz_ms",
                   "doluluk_yuzde", "ort_bekleme_s", "program", "duvar_saati", "kafka_zamani"]

# Çıktı alanları ve Spark tipleri (spark_gostergeler.py şemayı buradan kurar). Boş olabilenler double.
CIKTI_ALANLARI = [
    ("sema", "long"), ("kosu_id", "string"), ("senaryo", "string"), ("kontrol", "string"), ("tohum", "long"),
    ("kavsak", "string"), ("pencere_s", "long"), ("pencere_baslangic_s", "double"), ("pencere_bitis_s", "double"),
    ("ornek_sayisi", "long"), ("beklenen_ornek", "long"), ("kayit_sayisi", "long"), ("detektor_sayisi", "long"),
    ("kapsam", "double"),
    ("ort_arac", "double"), ("maks_arac", "double"),
    ("ort_kuyruk_arac", "double"), ("maks_kuyruk_arac", "double"),
    ("ana_ort_kuyruk_arac", "double"), ("yan_ort_kuyruk_arac", "double"), ("maks_kuyruk_m", "double"),
    ("ort_hiz_ms", "double"), ("ort_doluluk_yuzde", "double"), ("maks_doluluk_yuzde", "double"),
    ("ort_bekleme_s", "double"), ("program", "string"), ("program_sayisi", "long"),
    ("kapanis", "string"), ("gec_veya_tekrar_toplam", "long"),
    ("son_kayit_duvar_saati", "double"), ("son_kafka_zamani", "double"),
    ("gosterge_duvar_saati", "double"), ("gecikme_s", "double"),
]
GOSTERGE_SEMA_SURUMU = 1


def bos_durum():
    return {"tampon": [], "kapali": {}, "son_zaman": None, "detektorler": [], "gec_veya_tekrar": 0, "kimlik": {}}


def _sayi(x, basamak=4):
    """NaN/None -> None; aksi hâlde yuvarlanmış float (JSON ve Spark için)."""
    if x is None:
        return None
    x = float(x)
    return None if math.isnan(x) else round(x, basamak)


def _agirlikli(deger, agirlik):
    m = deger.notna() & (agirlik > 0)
    toplam = agirlik[m].sum()
    return float((deger[m] * agirlik[m]).sum() / toplam) if toplam > 0 else None


def pencere_hesapla(w, pencere_s, baslangic, durum, ayar, kapanis, simdi):
    """w: penceredeki kayıtlar (DataFrame). Bir gösterge satırı (dict) döndürür."""
    beklenen_ornek = int(round(pencere_s / ayar["ornek_araligi_s"]))
    det_say = len(durum["detektorler"])
    satir = {"sema": GOSTERGE_SEMA_SURUMU, **durum["kimlik"], "pencere_s": int(pencere_s),
             "pencere_baslangic_s": float(baslangic), "pencere_bitis_s": float(baslangic + pencere_s),
             "ornek_sayisi": int(w["zaman_s"].nunique()), "beklenen_ornek": beklenen_ornek,
             "kayit_sayisi": int(len(w)), "detektor_sayisi": det_say,
             "kapsam": _sayi(len(w) / (beklenen_ornek * det_say)) if det_say else None,
             "kapanis": kapanis, "gec_veya_tekrar_toplam": int(durum["gec_veya_tekrar"]),
             "gosterge_duvar_saati": _sayi(simdi, 6)}
    bos = {k: None for k in ("ort_arac", "maks_arac", "ort_kuyruk_arac", "maks_kuyruk_arac", "ana_ort_kuyruk_arac",
                             "yan_ort_kuyruk_arac", "maks_kuyruk_m", "ort_hiz_ms", "ort_doluluk_yuzde",
                             "maks_doluluk_yuzde", "ort_bekleme_s", "program", "program_sayisi",
                             "son_kayit_duvar_saati", "son_kafka_zamani", "gecikme_s")}
    if w.empty:
        return {**satir, **bos}
    anlar = w.groupby("zaman_s").agg(arac=("arac_sayisi", "sum"), kuyruk=("duran_arac", "sum"))
    kol_kuyruk = {kol: w[w["kol"] == kol].groupby("zaman_s")["duran_arac"].sum().reindex(anlar.index, fill_value=0)
                  for kol in ("ana", "yan")}
    son_duvar = w["duvar_saati"].max()
    return {**satir,
            "ort_arac": _sayi(anlar["arac"].mean()), "maks_arac": _sayi(anlar["arac"].max()),
            "ort_kuyruk_arac": _sayi(anlar["kuyruk"].mean()), "maks_kuyruk_arac": _sayi(anlar["kuyruk"].max()),
            "ana_ort_kuyruk_arac": _sayi(kol_kuyruk["ana"].mean()),
            "yan_ort_kuyruk_arac": _sayi(kol_kuyruk["yan"].mean()),
            "maks_kuyruk_m": _sayi(w["kuyruk_m"].max()),
            "ort_hiz_ms": _sayi(_agirlikli(w["ort_hiz_ms"], w["arac_sayisi"])),
            "ort_doluluk_yuzde": _sayi(w["doluluk_yuzde"].mean()),
            "maks_doluluk_yuzde": _sayi(w["doluluk_yuzde"].max()),
            "ort_bekleme_s": _sayi(_agirlikli(w["ort_bekleme_s"], w["arac_sayisi"])),
            "program": w.sort_values("zaman_s", kind="stable")["program"].iloc[-1],
            "program_sayisi": int(w["program"].nunique()),
            "son_kayit_duvar_saati": _sayi(son_duvar, 6), "son_kafka_zamani": _sayi(w["kafka_zamani"].max(), 6),
            "gecikme_s": _sayi(simdi - son_duvar, 4) if pd.notna(son_duvar) else None}


def isle(durum, yeni, ayar, simdi, kapat=False):
    """Bir koşu-kavşağın durumunu yeni kayıtlarla günceller, kapanan pencereleri döndürür.

    durum: bos_durum() biçiminde sözlük (JSON'a çevrilebilir). yeni: DataFrame ya da None.
    ayar: {"pencereler_s": [10, 60], "gecikme_toleransi_s": 10, "ornek_araligi_s": 5}
    kapat=True: koşu bitti / zaman aşımı; açık bütün pencereler (verisi olan son pencereye kadar) kapatılır.
    Dönüş: (yeni durum, gösterge satırları listesi)
    """
    tampon = pd.DataFrame(durum["tampon"], columns=TAMPON_ALANLARI)
    if yeni is not None and len(yeni):
        if not durum["kimlik"]:
            ilk = yeni.iloc[0]
            durum["kimlik"] = {"kosu_id": ilk["kosu_id"], "kavsak": ilk["kavsak"],
                               **{k: (int(ilk[k]) if k == "tohum" else ilk[k]) for k in KIMLIK}}
        yeni = yeni[TAMPON_ALANLARI]
        # geç kalanlar: en kısa penceresi zaten kapanmış kayıtlar (tekrar gelenlerin çoğu da buraya düşer)
        kesim = max(durum["kapali"].values()) if durum["kapali"] else -math.inf
        gec = yeni["zaman_s"] < kesim
        # tekrarlar: aynı (zaman_s, detektor) tamponda ya da aynı partide zaten var
        birlesik = pd.concat([tampon.assign(_yeni=False), yeni[~gec].assign(_yeni=True)], ignore_index=True)
        tekrar = birlesik.duplicated(["zaman_s", "detektor"], keep="first") & birlesik["_yeni"]
        durum["gec_veya_tekrar"] += int(gec.sum()) + int(tekrar.sum())
        tampon = birlesik[~tekrar].drop(columns="_yeni")
        durum["detektorler"] = sorted(set(durum["detektorler"]) | set(yeni["detektor"]))
        enb = float(yeni["zaman_s"].max())
        durum["son_zaman"] = enb if durum["son_zaman"] is None else max(durum["son_zaman"], enb)

    satirlar = []
    if durum["son_zaman"] is not None and (len(tampon) or kapat):
        filigran = durum["son_zaman"] - ayar["gecikme_toleransi_s"]
        for p in ayar["pencereler_s"]:
            anahtar = str(p)
            bas = durum["kapali"].get(anahtar)
            if bas is None:
                if tampon.empty:
                    continue
                bas = math.floor(tampon["zaman_s"].min() / p) * p
            while (bas + p <= filigran) or (kapat and bas <= durum["son_zaman"]):
                w = tampon[(tampon["zaman_s"] >= bas) & (tampon["zaman_s"] < bas + p)]
                satirlar.append(pencere_hesapla(w, p, bas, durum, ayar, "zaman_asimi" if kapat else "filigran", simdi))
                bas += p
            durum["kapali"][anahtar] = bas
        alt = min(durum["kapali"].values()) if durum["kapali"] else -math.inf
        tampon = tampon[tampon["zaman_s"] >= alt]

    durum["tampon"] = json.loads(tampon.to_json(orient="records"))   # NaN -> null
    return durum, satirlar
