"""K1, K2, K3 sabit zamanlı sinyal planları (baz plan = adaptif kontrolün A planı).

Her faz bir "yeşil bağlantı kümesi" ve bir yeşil süresidir. Sarı (SARI_SURE) ve tümü kırmızı güvenlik geçişi
(TUM_KIRMIZI_SURE) fazların arasına otomatik eklenir. Bağlantı numaraları (linkIndex) için:
haritalar/secilen_bolge/harita_bilgisi.md

Örnek: K1'de Gökçe Sk. yeşilini 23 s'den 33 s'ye çıkarmak
  1. K1 -> "K1 Gökçe Sk. (tüm hareketler)" fazında "sure": 23 -> 33
  2. Döngü 100 s kalsın diye başka bir fazdan 10 s düşün (ör. "K1 MEC iki yön düz" 50 -> 40).
     Kavşakların döngüsü farklı olursa ofsetlerle kurulan yeşil dalga bozulur.
  3. python betikler/ana.py --senaryo S1 --kontrol sabit
     (sinyal dosyaları kendiliğinden yeniden üretilir ve doğrulanır; hata varsa çalıştırma durur)

Güvenlik denetimleri (betikler/sinyal_planlari_olustur.py):
  * aynı fazda yeşil olan iki bağlantı ne kesişir ne de aynı çıkış şeridine birleşir (ağın çatışma matrisi)
  * her yeşil -> kırmızı geçişinde sarı var; her bağlantı döngüde en az bir kez yeşil alıyor
  * her fazın yeşili MIN_YESIL ile MAX_YESIL arasında
"""

SARI_SURE = 3            # s, bütün kavşaklar
TUM_KIRMIZI_SURE = 2     # s, sarıdan sonra biten yönler kırmızıyken kavşağın boşalması
MIN_YESIL = 5            # s, bir fazın en kısa yeşili (sabit ve adaptif planlar için denetlenir)
MAX_YESIL = 60           # s, bir fazın en uzun yeşili
PROGRAM_KIMLIGI = "sabit_zamanli"   # SUMO'daki program adı

# Ortak döngü 100 s; ofsetler K3 -> K2 -> K1 (kuzeydoğu) yönünde yeşil dalga için seçildi.
# Ofset x: 0. faz simülasyonun x. saniyesinde başlar.
PLANLAR = {
    "K1": {
        # 0,1 MEC (kuzeydoğudan) düz | 2 MEC (kuzeydoğudan) sol -> adsız sokak
        # 3 MEC (K2'den) sağ -> adsız sokak | 4,5 MEC (K2'den) düz
        # 6 Gökçe sağ | 7 Gökçe düz -> adsız sokak | 8 Gökçe sol
        "ofset": 12,
        "fazlar": [
            {"ad": "K1 Gökçe Sk. (tüm hareketler)", "sure": 23, "yesil": [6, 7, 8]},
            {"ad": "K1 MEC kuzeydoğu kolu: düz + korumalı sol", "sure": 12, "yesil": [0, 1, 2]},
            {"ad": "K1 MEC iki yön düz (+ K2'den gelen sağ)", "sure": 50, "yesil": [0, 1, 3, 4, 5]},
        ],
    },
    "K2": {
        # 0 MEC (K1'den) sağ -> Maliye | 1,2 düz | 3 sol -> Harmanlık
        # 4 Harmanlık sağ | 5,6 düz -> Maliye | 7 sol
        # 8 MEC (K3'ten) sağ -> Harmanlık | 9,10 düz | 11 sol -> Maliye
        # 12 Maliye sağ | 13 düz -> Harmanlık | 14 sol
        "ofset": 18,
        "fazlar": [
            {"ad": "K2 MEC K1'den gelen kol: düz + korumalı sol", "sure": 7, "yesil": [0, 1, 2, 3, 4]},
            {"ad": "K2 MEC iki yön düz + sağlar", "sure": 27, "yesil": [0, 1, 2, 8, 9, 10]},
            {"ad": "K2 MEC K3'ten gelen kol: düz + korumalı sol", "sure": 18, "yesil": [8, 9, 10, 11, 12]},
            {"ad": "K2 Harmanlık Sk. (tüm hareketler)", "sure": 7, "yesil": [4, 5, 6, 7, 12]},
            {"ad": "K2 Maliye Cd. (tüm hareketler)", "sure": 16, "yesil": [0, 12, 13, 14]},
        ],
    },
    "K3": {
        # 0 MEC (K2'den) sağ -> Erbakan | 1,2 düz
        # 3 Zübeyde doğu sağ | 4 düz -> Erbakan | 5 sol | 6 Zübeyde batı sağ | 7 düz -> Erbakan | 8 sol
        # 9,10 MEC (güneybatıdan) düz | 11 sol -> Erbakan | 12 Erbakan sağ | 13 Erbakan sol
        "ofset": 0,
        "fazlar": [
            {"ad": "K3 MEC iki yön düz (+ K2'den gelen sağ)", "sure": 28, "yesil": [0, 1, 2, 9, 10]},
            {"ad": "K3 MEC güneybatı kolu: düz + korumalı sol", "sure": 10, "yesil": [9, 10, 11, 12]},
            {"ad": "K3 Zübeyde Hanım doğu taşıt yolu", "sure": 12, "yesil": [3, 4, 5, 12]},
            {"ad": "K3 Zübeyde Hanım batı taşıt yolu", "sure": 9, "yesil": [6, 7, 8, 12]},
            {"ad": "K3 Erbakan Blv. (+ uyumlu sağlar)", "sure": 16, "yesil": [0, 3, 12, 13]},
        ],
    },
}
