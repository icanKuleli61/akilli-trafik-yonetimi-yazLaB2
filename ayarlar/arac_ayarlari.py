"""Araç ayarları: giriş/çıkış yolları, saatlik araç sayıları (geliş sıklığı), hedefler ve araç türü oranları.

Bu dosya S1'in (baz durumun) talebini tanımlar. S2 ve S3 bunu `senaryolar.py` içindeki çarpanlarla değiştirir.

Nasıl çalışır?
  * Her giriş için `arac_saat` = saatte ortalama kaç araç girer. Araçlar Poisson sürecine göre gelir:
    ortalama aralık = 3600 / arac_saat saniye (ör. 650 araç/sa -> ortalama 5.5 s'de bir araç).
    Gerçekleşen sayı tohuma (seed) göre birkaç yüzde oynar.
  * `hedefler`: aracın hangi çıkışa gideceğinin olasılıkları (toplamı 1). Aradaki yolu duarouter en kısa
    süreye göre bulur (yol listesi yazmanız gerekmez).
  * Toplam araç sayısını tek sayıyla belirlemek için `senaryolar.py` -> `toplam_arac` kullanın.
  * Araç türlerinin fiziksel özellikleri (boy, azami hız, ivme) SUMO dosyasındadır:
    simulasyon/araclar/arac_tipleri.add.xml (türler: binek, hafif_ticari, agir_vasita)

Değiştirdikten sonra: python betikler/ana.py --senaryo S1 --kontrol sabit (rotalar kendiliğinden yenilenir).
"""

# Giriş ve çıkış noktaları: kısa ad -> SUMO kenar (edge) kimliği. Kenarlar mevcut ağdadır; yeni yol eklenmez.
GIRISLER = {
    "MEC_KD": "491330753#0",      # Milli Egemenlik Cd. kuzeydoğu girişi (K1'e doğru)
    "MEC_GB": "89795741#1",       # Milli Egemenlik Cd. güneybatı girişi (K3'e doğru)
    "ZUBEYDE_D": "140007524#1",   # Zübeyde Hanım Cd. doğu taşıt yolu (K3'e doğru)
    "ZUBEYDE_B": "140007545#1",   # Zübeyde Hanım Cd. batı taşıt yolu (K3'e doğru)
    "ERBAKAN": "326231525#0",     # Prof. Dr. Necmettin Erbakan Blv. (K3'e doğru, tek şerit)
    "MALIYE": "672324862#2",      # Maliye Cd. batı girişi (K2'ye doğru)
    "GOKCE": "138222575#3",       # Kudüs Cd. -> Gökçe Sk. (K1'e doğru yan yol)
}
CIKISLAR = {
    "MEC_KD": "491292367#1",      # Milli Egemenlik Cd. kuzeydoğu çıkışı
    "MEC_GB": "140007548#3",      # Milli Egemenlik Cd. güneybatı çıkışı
    "ERBAKAN": "326231520#0",     # Erbakan Blv. çıkışı
    "MALIYE": "140119082#2",      # Maliye Cd. batı çıkışı
    "HARMANLIK": "-140817749#3",  # Harmanlık Sk. (K2 doğusu, mahalle)
    "K1_DOGU": "140817816#0",     # K1 kuzey çıkışı (adsız sokak, Güz Sk. yönü)
}
YAN_YOL_ARA_KENAR = "1475093417#0"   # Gökçe Sk.: yan yol akışının K1'e katıldığı zorunlu ara kenar

# Ana akışlar (S1 baz hacimleri, araç/saat). Hangi giriş hangi kavşağı besler: MEC_KD -> K1, MALIYE -> K2,
# MEC_GB / ZUBEYDE_D / ZUBEYDE_B / ERBAKAN -> K3.
AKISLAR = [
    {"giris": "MEC_KD", "arac_saat": 650,
     "hedefler": {"MEC_GB": 0.55, "ERBAKAN": 0.13, "MALIYE": 0.14, "HARMANLIK": 0.08, "K1_DOGU": 0.10}},
    {"giris": "MEC_GB", "arac_saat": 650,
     "hedefler": {"MEC_KD": 0.55, "ERBAKAN": 0.10, "MALIYE": 0.14, "HARMANLIK": 0.08, "K1_DOGU": 0.13}},
    {"giris": "ZUBEYDE_D", "arac_saat": 200,
     "hedefler": {"MEC_KD": 0.45, "ERBAKAN": 0.20, "MEC_GB": 0.15, "MALIYE": 0.20}},
    {"giris": "ZUBEYDE_B", "arac_saat": 130,
     "hedefler": {"MEC_KD": 0.45, "ERBAKAN": 0.20, "MEC_GB": 0.15, "MALIYE": 0.20}},
    {"giris": "ERBAKAN", "arac_saat": 150,
     "hedefler": {"MEC_KD": 0.50, "MEC_GB": 0.30, "MALIYE": 0.20}},
    {"giris": "MALIYE", "arac_saat": 240,
     "hedefler": {"MEC_KD": 0.45, "MEC_GB": 0.35, "HARMANLIK": 0.10, "ERBAKAN": 0.10}},
]

# Yan yol: Gökçe Sk. üzerinden K1'e katılan akış (S2'de senaryolar.py -> yan_yol_carpani ile artar)
YAN_YOL_AKISI = {
    "girisler": ["GOKCE"],
    "arac_saat": 120,
    "uzerinden": "yan_yol",       # YAN_YOL_ARA_KENAR üzerinden geçmek zorunlu
    "hedefler": {"MEC_GB": 0.55, "MEC_KD": 0.30, "MALIYE": 0.15},
}

# Arka plan: randomTrips.py ile mahalle içi rastgele yolculuklar (tam ağda üretilir, simülasyon ağına kırpılır;
# koridora hiç girmeyenler çıkarılır, bu yüzden gerçekleşen sayı ~%75'idir)
ARKA_PLAN = {
    "arac_saat": 120,
    "min_mesafe": 250,
    "kenar_carpani": 5,           # fringe-factor: ağ kenarından başlama eğilimi
}

# Araç türü oranları (toplamı 1)
ARAC_KARISIMI = {"binek": 0.80, "hafif_ticari": 0.13, "agir_vasita": 0.07}       # ana akışlar ve yan yol
ARKA_PLAN_KARISIMI = {"binek": 0.88, "hafif_ticari": 0.12}                       # arka plan (ağır vasıta yok)
