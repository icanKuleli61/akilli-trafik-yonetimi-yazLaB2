"""Sistem performansı ölçümü ayarları (betikler/performans.py). PDF §8, sistem metrikleri:
uçtan uca gecikme, işlenen kayıt/saniye, veri akışının sürekliliği.

İki ölçüm:
  * koşu    gerçek bir SUMO koşusunun (ana.py) ClickHouse'taki zaman damgalarından gecikme, kayıt/s, süreklilik
  * yük     kaydedilmiş bir koşunun canli_veri.jsonl'ünü Kafka'ya artan hızlarda yeniden gönderir; Kafka → Spark →
            ClickHouse zincirinin hangi hıza kadar yetiştiğini ölçer (SUMO ve karar servisi devrede değildir)
Bu dosya rota ve sinyal dosyalarını etkilemez.
"""

PERFORMANS = {
    # ---------------------------------------------------------------- yük testi
    # Yeniden gönderilecek kayıtlar: önce ana.py ile bu koşu yapılmış olmalı (S2 adaptif t42: 19 800 kayıt)
    "yuk_kaynak": "sonuclar/S2_yuksek_yogunluk/adaptif/t42/canli_veri.jsonl",
    # Hedef gönderim hızları (kayıt/s). 0 = olabildiğince hızlı (Kafka üreticisinin sınırı). Her kademeden önce
    # Spark'ın önceki kademeyi bitirmesi beklenir. Gerçek bir koşu ~130-150 kayıt/s üretir.
    "yuk_hizlari": [500, 1000, 2000, 4000, 0],
    # Her hız kademesi yaklaşık bu kadar sürer: kayıt sayısı hıza göre seçilir (kaynak koşu kopyalanarak)
    "yuk_kademe_suresi_s": 30,
    # "0" (olabildiğince hızlı) kademesinde gönderilecek koşu kopyası sayısı
    "yuk_maks_kopya": 10,
    # Gönderim bittikten sonra ClickHouse'ta bütün kayıtların / göstergelerin görünmesi için en az bekleme
    # (kayıt sayısı büyükse bekleme kendiliğinden uzar)
    "yuk_bekleme_s": 120,
    # Bir kademe "yetişti" sayılır: kayıp yok ve Spark gösterge gecikmesi p95 bu sınırın altında
    "yetisme_siniri_s": 5.0,
    # Yük testi kayıtlarının kontrol alanı: karar servisi yalnızca "adaptif" koşulara karar verdiği için bu
    # kayıtlar sinyal kararı üretmez; Grafana'nın "son koşu" seçimini de etkilemez (koşu olayı gönderilmez)
    "yuk_kontrol": "yuk_testi",

    # ---------------------------------------------------------------- çıktılar (proje köküne göre)
    "kosu_csv": "sonuclar/performans_kosular.csv",
    "yuk_csv": "sonuclar/performans_yuk_testi.csv",
    "rapor": "sonuclar/performans_raporu.md",
    "grafik_dizini": "sonuclar/grafikler",
}
