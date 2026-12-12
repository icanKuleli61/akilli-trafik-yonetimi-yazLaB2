"""Eşik tabanlı adaptif sinyal kontrolü (PDF §5): planlar, ölçüm kolları ve karar eşikleri.

Nasıl çalışır? (betikler/adaptif_kontrol.py)
  1. Her adımda her kavşağın giriş şeritlerindeki E2 detektörlerinden DURAN araç sayısı okunur (TraCI) ve
     kollar "ana" (Milli Egemenlik Cd.) ile "yan" (diğer kollar) olarak toplanır.
  2. Her PENCERE_S saniyede pencere ortalaması alınır ve kavşak düzeyi belirlenir:
       toplam kuyruk <  ESIKLER[K]["orta"]               -> düşük
       ESIKLER[K]["orta"] <= kuyruk < ESIKLER[K]["yuksek"] -> orta
       kuyruk >= ESIKLER[K]["yuksek"]                     -> yüksek
  3. "yüksek" ARDISIK_PENCERE kez üst üste görülürse: yan kollardaki kuyruk ana caddedekinden büyükse C planı,
     değilse B planı seçilir (B ile C arasında geçiş için PLAN_SECIM_PAYI kadar belirgin fark gerekir).
     "düşük" ARDISIK_PENCERE kez üst üste görülürse A (baz) plana dönülür.
     "orta" düzeyde mevcut plan korunur (hysteresis bandı).
  4. Bir kavşakta iki plan değişikliği arasında en az MIN_KONTROL_ARALIGI_S saniye geçer.
  5. Yeni plan döngü başında (faz 0 başlarken) devreye girer. Bütün planlar aynı fazları aynı sırayla kullanır,
     yalnızca yeşil süreleri farklıdır; bu yüzden geçişte ışık durumu değişmez, sarı ve tümü kırmızı geçişleri
     korunur ve çakışan yeşil oluşmaz (her adımda ayrıca denetlenir).

Planlar:
  A = sinyal_ayarlari.py'deki sabit plan (burada tekrar yazılmaz)
  B = ana cadde (MEC) ağırlıklı,  C = yan kol ağırlıklı.
  Her liste, sabit plandaki fazların yeşil süreleridir (aynı sırayla). Toplamı A ile aynı olmalı (döngü 100 s);
  her değer sinyal_ayarlari.MIN_YESIL..MAX_YESIL aralığında olmalı. sinyal_planlari_olustur.py denetler.
"""

PLANLAR = {
    #        faz sırası: Gökçe | MEC KD düz+sol | MEC iki yön            (A: 23, 12, 50)
    "K1": {"B": [15, 12, 58],
           "C": [33, 12, 40]},
    #        faz sırası: MEC K1'den | MEC iki yön | MEC K3'ten | Harmanlık | Maliye   (A: 7, 27, 18, 7, 16)
    "K2": {"B": [7, 33, 20, 5, 10],
           "C": [5, 21, 14, 10, 25]},
    #        faz sırası: MEC iki yön | MEC GB düz+sol | Zübeyde doğu | Zübeyde batı | Erbakan   (A: 28, 10, 12, 9, 16)
    "K3": {"B": [36, 12, 9, 7, 11],
           "C": [20, 8, 16, 12, 19]},
}

# Kuyruk ölçümünde kolların gruplanması: kavşağa giren kenarlar (harita_bilgisi.md -> "Giriş yolları").
# Bir kavşağın bütün giriş kenarları iki gruptan birinde olmalı (adaptif_kontrol.py denetler).
KOLLAR = {
    "K1": {"ana": ["491330753#0", "491330757#2"], "yan": ["1475093417#3"]},
    "K2": {"ana": ["491330753#1", "140007532#5"], "yan": ["672324862#2", "677773132"]},
    "K3": {"ana": ["140007548#0", "89795741#2"], "yan": ["140007524#3", "140007545#3", "326231525#0"]},
}

# Kavşak düzeyi eşikleri: bir pencere (100 s) boyunca giriş kollarında ortalama DURAN araç sayısı (araç).
# Seçim kuralı: "orta" ~ S1'deki (normal trafik) ortalama kuyruk, "yuksek" ~ S1'deki pencerelerin %90'lık dilimi
# (S1, tohum 42/43/44, 100 s pencereler: K1 ort 4.2 / %90 6.3; K2 16.5 / 24.0; K3 19.7 / 25.8 araç).
# Yani normal trafikte kavşak çoğunlukla A planında kalır; kuyruk normalin üst sınırını iki döngü aşarsa plan değişir.
ESIKLER = {
    "K1": {"orta": 5, "yuksek": 7},
    "K2": {"orta": 17, "yuksek": 25},
    "K3": {"orta": 20, "yuksek": 26},
}

PENCERE_S = 100                # ölçüm penceresi (s) = bir sinyal döngüsü: kuyruğun kırmızı/yeşil salınımı ortalamada kaybolur
ARDISIK_PENCERE = 2            # düzeyin plan değiştirmek için üst üste görülmesi gereken pencere sayısı
MIN_KONTROL_ARALIGI_S = 200    # aynı kavşakta iki plan değişikliği arasındaki en kısa süre (2 döngü)
PLAN_SECIM_PAYI = 1.25         # B <-> C hysteresis'i: B'den C'ye ancak yan kuyruk > ana x 1.25 ise geçilir
                               # (C'den B'ye: ana > yan x 1.25). A'dan çıkışta büyük olan grup seçilir.
PROGRAM_ON_EKI = "adaptif_"    # SUMO program adları: adaptif_A, adaptif_B, adaptif_C
