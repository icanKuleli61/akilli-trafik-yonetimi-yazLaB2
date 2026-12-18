"""Projenin ana çalıştırma betiği: senaryo(lar)ı sabit zamanlı ve/veya adaptif kontrolle, bir ya da birden çok
tohumla çalıştırır ve sonuç tablolarını üretir. Bütün ayarlar ayarlar/ klasöründeki Python dosyalarındadır.

Örnekler:
  python betikler/ana.py --senaryo S1 --kontrol sabit                 # varsayılan tohum (42)
  python betikler/ana.py --senaryo S2 --kontrol adaptif --tohum 43
  python betikler/ana.py --senaryo S3 --kontrol hepsi --tum-tohumlar  # S3: sabit + adaptif, 3 tohum
  python betikler/ana.py --deney                                      # S1-S3 x sabit/adaptif x tüm tohumlar
  python betikler/ana.py --senaryo S1 --kontrol adaptif --gui         # sumo-gui ile izle
  python betikler/ana.py --senaryo S2 --kontrol adaptif --karar yerel # kararı karar servisi yerine yerel ver
  python betikler/ana.py --senaryo S2 --kontrol adaptif --ozet-yok    # sonuç tablolarını yeniden üretme

Her çalıştırmada:
  1. Sinyal ayarları değiştiyse sinyal XML'leri yeniden üretilir ve doğrulanır (hata varsa durur).
  2. Talep ayarları değiştiyse rota dosyaları yeniden üretilir (aynı ayar + aynı tohum = aynı dosya).
  3. Koşular sonuclar/<senaryo_klasoru>/<sabit|adaptif>/t<tohum>/ altına yazılır (birbirinin üzerine yazmaz).
  4. Diskteki bütün koşulardan sonuclar/metrik_ozeti.csv, senaryo_karsilastirma.md ve
     kontrol_karsilastirma.md yeniden üretilir.
"""
import argparse
import logging

from ortak import KONTROLLER, ayarlari_oku


def main(varsayilan_kontrol="sabit"):
    ay = ayarlari_oku()
    senaryolar = list(ay["senaryolar"])
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--senaryo", default="hepsi", choices=senaryolar + ["hepsi"])
    p.add_argument("--kontrol", default=varsayilan_kontrol, choices=KONTROLLER + ["hepsi"])
    p.add_argument("--tohum", type=int, help=f"tek tohum (varsayılan {ay['simulasyon']['varsayilan_tohum']})")
    p.add_argument("--tum-tohumlar", action="store_true",
                   help=f"ayarlardaki bütün tohumlar: {ay['simulasyon']['tohumlar']}")
    p.add_argument("--deney", action="store_true",
                   help="bütün deney: bütün senaryolar x sabit/adaptif x bütün tohumlar")
    p.add_argument("--gui", action="store_true", help="sumo-gui ile aç")
    p.add_argument("--ozet-yok", action="store_true",
                   help="koşudan sonra sonuç tablolarını (metrik_ozeti.csv, *_karsilastirma.md) yeniden üretme "
                        "(docker compose up ile yapılan tanıtım koşusu bunu kullanır: depodaki deney tabloları "
                        "tek bir koşuyla değişmesin)")
    p.add_argument("--karar", choices=["servis", "yerel"], default=ay["karar"]["kaynak"],
                   help="adaptif kontrolde kararı kim verir: servis (Kafka -> Spark -> karar servisi; Docker "
                        "servisleri açık olmalı) ya da yerel (SUMO ile aynı süreçte). Varsayılan: "
                        f"{ay['karar']['kaynak']} (karar_ayarlari.py)")
    p.add_argument("--cikti-dizini", metavar="KLASOR",
                   help="tek bir koşunun çıktılarını bu klasöre yaz (proje köküne göreli; ör. sonuclar/tanitim/"
                        "S2_adaptif). docker compose up ile yapılan tanıtım koşusu bunu kullanır: deney koşularının "
                        "klasörleri (sonuclar/<senaryo>/<kontrol>/t<tohum>/) değişmesin. Yalnızca tek senaryo, tek "
                        "kontrol ve tek tohumla kullanılabilir")
    a = p.parse_args()
    logging.basicConfig(level=logging.WARNING, format="    [%(levelname)s] %(name)s: %(message)s")
    if a.deney:
        a.senaryo, a.kontrol, a.tum_tohumlar = "hepsi", "hepsi", True
    if a.cikti_dizini and (a.senaryo == "hepsi" or a.kontrol == "hepsi" or a.tum_tohumlar):
        p.error("--cikti-dizini yalnızca tek bir koşuyla kullanılabilir (--senaryo, --kontrol ve tek --tohum)")

    # 1) sinyal dosyaları güncel mi? (ayar dosyaları değiştiyse yeniden üret + doğrula)
    import sinyal_planlari_olustur as spo
    if not spo.guncel_mi():
        print("Sinyal ayarları değişmiş: sinyal planları yeniden üretiliyor ve doğrulanıyor...")
        spo.main()

    from senaryo_calistir import calistir
    from sonuclari_ozetle import tumunu_ozetle
    calisacak = senaryolar if a.senaryo == "hepsi" else [a.senaryo]
    kontroller = KONTROLLER if a.kontrol == "hepsi" else [a.kontrol]
    tohumlar = ay["simulasyon"]["tohumlar"] if a.tum_tohumlar else [a.tohum or ay["simulasyon"]["varsayilan_tohum"]]
    print(f"Koşular: senaryo {calisacak} x kontrol {kontroller} x tohum {tohumlar}"
          + (f" | adaptif karar: {a.karar}" if "adaptif" in kontroller else ""))
    dizin = None
    if a.cikti_dizini:
        from ortak import tam_yol
        dizin = tam_yol(a.cikti_dizini)
        print(f"Çıktı klasörü: {a.cikti_dizini}")
    for s in calisacak:
        for t in tohumlar:
            for k in kontroller:
                calistir(s, t, k, a.gui, karar=a.karar, dizin=dizin)
    if not a.gui and not a.ozet_yok:
        tumunu_ozetle()


if __name__ == "__main__":
    main()
