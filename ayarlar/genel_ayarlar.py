"""Genel simülasyon ayarları: süre, tohumlar (seed), ölçüm ve sumo-gui görünümü.

Değiştirdikten sonra yalnızca çalıştırın: python betikler/ana.py --senaryo S1 --kontrol sabit
(rota dosyaları gerekiyorsa kendiliğinden yeniden üretilir).
"""

SIMULASYON = {
    "adim_uzunlugu": 1.0,        # saniye
    "talep_suresi": 3600,        # araçlar 0..3600 s arasında yola çıkar
    "bitis": 4500,               # simülasyon bitişi (kalan araçların boşalması için ek süre)
    "isinma_suresi": 300,        # metriklerde dışlanan ilk süre (s)
    # Tohumlar: aynı tohum = aynı araçlar (sayı, kalkış zamanı, hedef, tür) + aynı sürücü davranışı.
    # Hocanın isteği "en az 3 farklı tohum" (PDF §7); 42/43/44 değerleri bizim seçimimiz.
    "varsayilan_tohum": 42,      # --tohum verilmezse ve sumo-gui başlatıcılarında kullanılır
    "tohumlar": [42, 43, 44],    # --tum-tohumlar ile hepsi çalışır
    "isinlanma_suresi": 300,     # time-to-teleport: kilitlenen araç bu kadar bekleyince ışınlanır
    "detektor_uzunlugu": 150,    # kavşak girişlerindeki E2 kuyruk detektörü uzunluğu (m)
    "detektor_periyodu": 60,     # E2 çıktı aralığı (s)
}

# sumo-gui görünümü (yalnızca görsel; trafik sonuçlarını etkilemez)
GORUNUM = {
    "koridoru_yatay_goster": True,   # K1-K3 ekseni yatay (False: kuzey yukarı)
    "yakinlastirma": 245,            # üç kavşak aynı karede
    "yakin_cekim_yakinlastirma": 900,  # K1 / K2 / K3 yakın çekim görünümleri
    "gecikme_ms": 80,                # adım başına gecikme
    "serit_cizim_genisletme": 1.0,   # şerit çizim katsayısı
    "arka_plan_soluklugu": 0.6,      # OSM arka plan poligonlarının soldurulması
}
