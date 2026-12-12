"""Trafik senaryoları: S1 normal, S2 yüksek yoğunluk, S3 kapasite azalması.

Üç senaryo da aynı ağı ve aynı sinyal planlarını kullanır; farkları yalnızca talep ve kapasitedir.

Alanlar:
  toplam_arac        None  -> arac_ayarlari.py'deki hacimler aynen kullanılır (mevcut davranış).
                     sayı  -> bütün akışlar (ana + yan yol + arka plan) aynı oranda ölçeklenir; senaryonun
                              BEKLENEN araç sayısı bu değer olur. Gerçekleşen sayı tohuma göre birkaç yüzde
                              oynar (Poisson); ayrıca arka plan yolculuklarının bir kısmı koridora girmediği
                              için birkaç on araç eksik çıkar. Örnek: "toplam_arac": 2000
  genel_carpan       ana akışlara ve arka plana uygulanan çarpan (1.0 = değişiklik yok)
  giris_carpanlari   belirli bir girişte zamana bağlı yoğunluk artışı:
                       {"GİRİŞ": [[başlangıç_s, bitiş_s, çarpan], ...]}   (giriş adları: arac_ayarlari.GIRISLER)
                     Aralık dışında çarpan 1.0'dır.
  yan_yol_carpani    Gökçe Sk. yan yol akışının çarpanı
  serit_kapatma      None ya da bir şerit kapatma tanımı (aşağıda S3)
  yeniden_rotalama_orani  0.0: araçlar rota dosyasındaki yolu izler (sabit/adaptif adil karşılaştırma için 0 kalmalı)

Kapatılabilecek şeritler (SUMO şerit kimliği = <kenar>_<şerit no>, 0 = en sağ şerit):
  K1: MEC kuzeydoğu yaklaşımı 491330753#0_0/_1 | MEC (K2'den) 491330757#2_0/_1 | Gökçe Sk. 1475093417#3_0/_1
  K2: MEC (K1'den) 491330753#1_0/_1 | MEC (K3'ten) 140007532#5_0/_1 | Maliye Cd. 672324862#2_0/_1
  K3: MEC (K2'den) 140007548#0_0/_1 | MEC güneybatı 89795741#2_0/_1 (öncesi 89795741#1_0/_1)
      Zübeyde doğu 140007524#3_0/_1 | Zübeyde batı 140007545#3_0/_1
  Tek şeritli kollar (Harmanlık Sk. 677773132_0, Erbakan Blv. 326231525#0_0) kapatılamaz: bu bir yolun tamamen
  kapanması olur ve ağda alternatif güzergâh yoktur (senaryo_hazirla.py bunu reddeder).
  Tam liste: haritalar/secilen_bolge/harita_bilgisi.md
"""

SENARYOLAR = {
    "S1": {
        "klasor": "S1_normal",
        "ad": "S1 - Normal trafik (baz senaryo)",
        "toplam_arac": None,
        "genel_carpan": 1.0,
        "giris_carpanlari": {},
        "yan_yol_carpani": 1.0,
        "yeniden_rotalama_orani": 0.0,
        "serit_kapatma": None,
    },
    "S2": {
        "klasor": "S2_yuksek_yogunluk",
        "ad": "S2 - Yüksek yoğunluk (ana yönde ani talep artışı + yan yoldan yüksek katılım)",
        "toplam_arac": None,
        "genel_carpan": 1.05,
        # Zirve etkisi: 600-2700 s (10.-45. dk) arasında ani artış, ardından kısmi düşüş
        "giris_carpanlari": {
            "MEC_GB": [[0, 600, 1.0], [600, 2700, 1.6], [2700, 3600, 1.3]],      # K3'e giren ana yön
            "MEC_KD": [[0, 600, 1.0], [600, 2700, 1.4], [2700, 3600, 1.2]],      # K1'e giren ana yön
            "MALIYE": [[0, 600, 1.0], [600, 2700, 1.6], [2700, 3600, 1.2]],      # K2'ye giren yan kol
            "ZUBEYDE_D": [[0, 600, 1.0], [600, 2700, 1.4], [2700, 3600, 1.1]],   # K3'e giren yan kol
        },
        "yan_yol_carpani": 3.0,   # Gökçe Sk. katılımı 120 -> 360 araç/saat (K1)
        "yeniden_rotalama_orani": 0.0,
        "serit_kapatma": None,
    },
    "S3": {
        "klasor": "S3_kapasite_azalmasi",
        "ad": "S3 - Kapasite azalması (K3 güneybatı yaklaşımı, Milli Egemenlik Cd. sağ şerit kapalı)",
        "toplam_arac": None,
        "genel_carpan": 1.0,      # talep S1 ile aynı: fark yalnızca kapasite azalmasından gelir
        "giris_carpanlari": {},
        "yan_yol_carpani": 1.0,
        "yeniden_rotalama_orani": 0.0,
        "serit_kapatma": {
            "aciklama": "Milli Egemenlik Cd. kuzeydoğu yönü, K3 yaklaşımı (son ~188 m) sağ şerit kapalı - yol çalışması",
            # Kapatılan şeritler (yukarıdaki listeden). Not: 89795741#1 aynı zamanda MEC_GB giriş kenarıdır;
            # kapatma sırasında araçların bir kısmı ağa girmeden bekler (metriklerde ort_giris_gecikmesi_s).
            "seritler": ["89795741#1_0", "89795741#2_0"],
            "etkilenen_kavsak": "K3",   # doğrulamada etkinin ölçüldüğü kavşak
            "baslangic": 600,           # s
            "bitis": 3600,              # s
            "hiz_siniri_kmh": 30,       # açık kalan şeritte geçici hız sınırı (None: sınır yok)
            "onceden_bilgi_s": 300,     # kapatmadan bu kadar önce yola çıkanlar da kapatmayı bilerek rota seçer
        },
    },
}
