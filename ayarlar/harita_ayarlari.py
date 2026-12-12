"""Harita ve kavşak ayarları (OSM kaynağı, ağ dosyaları, K1-K3 tanımları).

DİKKAT: Bu dosyadaki değerler SUMO ağını üretir. Değiştirmek ağı yeniden üretmeyi gerektirir
(python betikler/kurulum.py) ve kavşak bağlantı numaralarını (linkIndex) değiştirebilir. Günlük kullanımda
bu dosyaya dokunmanız gerekmez.
"""

HARITA = {
    "gorunen_ad": "Adapazarı (Sakarya) - Milli Egemenlik Caddesi",
    "bolge_adi": "Sakarya / Adapazarı - Milli Egemenlik Caddesi (Gökçe Sk. - Maliye Cd. - Zübeyde Hanım Cd.)",
    "indirme_kutusu": "30.3830,40.7640,30.3960,40.7750",   # batı,güney,doğu,kuzey — Overpass'tan indirilen alan
    "sinir_kutusu": "30.3850,40.7655,30.3942,40.7735",     # batı,güney,doğu,kuzey — simülasyona alınan alan
    "osm": "haritalar/secilen_bolge/adapazari_uc_kavsak.osm.xml",                 # ham veri (değiştirilmez)
    "osm_kirpilmis": "haritalar/secilen_bolge/adapazari_uc_kavsak_kirpilmis.osm.xml",
    # Simülasyon alanı: K3 -> K1 ekseni boyunca koridor
    "koridor": {
        "eksen": ["K3", "K1"],   # koridor ekseninin uç kavşakları
        "uc_uzatma_m": 170,      # eksenin iki ucundan dışarı uzatma (giriş yolları)
        "tampon_m": 120,         # eksene dik yarı genişlik
    },
    "kirpma_payi_m": 60,         # kutu dışına bırakılan giriş yolu payı (metre)
    "ag_tam": "haritalar/secilen_bolge/adapazari_uc_kavsak.net.xml",       # OSM'den tam koridor ağı
    "ag": "haritalar/secilen_bolge/adapazari_uc_kavsak_sade.net.xml",      # simülasyonda kullanılan ağ
    # Sadeleştirilmiş ağ = tam ağın alt kümesi; yeni yol ya da bağlantı eklenmez (sonuclar/ag_sadelestirme_raporu.md)
    "sadelestirme": {
        "korunan_yol_tipleri": ["highway.secondary", "highway.secondary_link"],
        "korunan_kollar": [
            {"ad": "K1 Gökçe Sk. yaklaşımı (Kudüs Cd. girişiyle)",
             "gerekce": "K1'in sinyalli kolu; S2'deki 'yan yoldan yüksek katılım' bu yoldan gelir",
             "kenarlar": ["138222575#3", "1475093417#0", "1475093417#1", "1475093417#2", "1475093417#3"]},
            {"ad": "K1 kuzey çıkışı (adsız tek yönlü sokak, Güz Sk. yönü)",
             "gerekce": "K1'in çıkış kolu (sol dönüş 2, düz 7, sağ 3); K1'in 30 m güneybatısında MEC'ten bu sokağa "
                        "sağa dönüş (140817776) de K1 yaklaşımını etkiler",
             "kenarlar": ["140817759#1", "140817816#0", "140817776"]},
            {"ad": "K2 Harmanlık Sk. kolu (giriş ve çıkış, ~175 m)",
             "gerekce": "K2'nin sinyalli kolu (giriş: bağlantı 4-7; çıkış: 3, 8, 13); kuyruk için ~175 m yaklaşım",
             "kenarlar": ["140817749#3", "140817749#4", "677773132", "491330758", "-140817749#4", "-140817749#3"]},
        ],
    },
    "yol_tipleri": "haritalar/secilen_bolge/sehir_ici_yol_tipleri.typ.xml",   # şehir içi hız sınırları
    "poligon": "haritalar/secilen_bolge/adapazari_uc_kavsak.poly.xml",
}

# Çalışma kavşakları: OSM'de highway=traffic_signals olarak işaretli gerçek sinyaller.
# SUMO düğüm kimliği (dugum) ağdan otomatik bulunur.
KAVSAKLAR = {
    "K1": {
        "ad": "Milli Egemenlik Cd. x Gökçe Sk.",
        "kisa_ad": "Gökçe Sk.",
        "konum": [40.77207, 30.39235],   # enlem, boylam
        "osm_dugumleri": [618274137, 1040766687],
    },
    "K2": {   # merkez kavşak
        "ad": "Milli Egemenlik Cd. x Maliye Cd. x Harmanlık Sk.",
        "kisa_ad": "Maliye Cd. / Harmanlık Sk.",
        "konum": [40.76974, 30.39003],
        "osm_dugumleri": [1040766432, 4834255427, 4834550056, 4834550057],
    },
    "K3": {
        "ad": "Milli Egemenlik Cd. x Zübeyde Hanım Cd. x Prof. Dr. Necmettin Erbakan Blv.",
        "kisa_ad": "Zübeyde Hanım Cd. / Erbakan Blv.",
        "konum": [40.76702, 30.38759],
        "osm_dugumleri": [4834255431, 6432734044, 6432734045, 6432734046],
        # Ayrık taşıt yollu kavşak: OSM'deki 4 düğüm tek kavşak olarak birleştirilir (yapay sinyal eklenmez)
        "birlestir": [1534154620, 1534154728, 3328521258, 3328521278],
    },
}
