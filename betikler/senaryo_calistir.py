"""Tek bir koşuyu (senaryo + kontrol yöntemi + tohum) çalıştırır. Komut satırı için betikler/ana.py kullanın.

Çıktılar: sonuclar/<senaryo_klasoru>/<sabit|adaptif>/t<tohum>/
  tripinfo.xml, ozet.xml, istatistik.xml, e2_kuyruk.xml   SUMO çıktıları
  kosu_bilgisi.json                                       senaryo, kontrol, tohum, rota dosyası (+ MD5), araç sayıları
  sinyal_kararlari.csv, pencere_olcumleri.csv             yalnızca adaptif: plan değişiklikleri ve pencere ölçümleri
  canli_veri.jsonl                                        sabit + adaptif: TraCI ile canlı E2 ölçümleri (canli_veri.py)

Sabit ve adaptif koşu aynı rota dosyasını, aynı SUMO tohumunu, aynı süreyi ve aynı ek dosyaları kullanır;
tek fark adaptif koşuda A/B/C planlarının yüklenmesi ve TraCI kontrolcüsüdür. Canlı veri açıkken
(ayarlar/canli_veri_ayarlari.py) iki kontrol de aynı TraCI döngüsüyle çalışır ve aynı biçimde veri yazar.

Eski kullanım da çalışır (yalnızca sabit kontrol):
  python betikler/senaryo_calistir.py --senaryo hepsi --tum-tohumlar
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

from ortak import KOK, ayarlari_oku, kosu_dizini, sumo_araci
from senaryo_hazirla import POLY, ETIKET, senaryo_ek_dosyalari, sumocfg_yaz
from talep_olustur import beklenen_arac_sayisi, rota_guncel, rota_yolu, talep_olcegi, talep_uret

ay = ayarlari_oku()


def calistir(senaryo, tohum, kontrol="sabit", gui=False, karar=None, dizin=None):
    """karar: adaptif kontrolde karar kaynağı "servis" | "yerel" (None: ayarlar/karar_ayarlari.py).
    dizin: çıktı klasörü (None: sonuclar/<senaryo_klasoru>/<kontrol>/t<tohum>/, deney koşularının yeri)."""
    sc = ay["senaryolar"][senaryo]
    rota = rota_yolu(ay, senaryo, tohum)
    if not rota_guncel(ay, rota):       # ağ / talep ayarları değiştiyse rota yeniden üretilir
        talep_uret(senaryo, tohum)
    dizin = dizin or kosu_dizini(ay, senaryo, kontrol, tohum)
    os.makedirs(dizin, exist_ok=True)
    ekler = senaryo_ek_dosyalari(senaryo, dizin, dizin, kontrol=kontrol)
    if gui:
        ekler += [POLY, ETIKET]
    cfg = sumocfg_yaz(os.path.join(dizin, "kosu.sumocfg"), rota, ekler,
                      {"tripinfo-output": os.path.join(dizin, "tripinfo.xml"),
                       "summary-output": os.path.join(dizin, "ozet.xml"),
                       "statistic-output": os.path.join(dizin, "istatistik.xml")},
                      tohum, sc["yeniden_rotalama_orani"], gui=gui)
    komut = [sumo_araci("sumo-gui" if gui else "sumo"), "-c", cfg, "--no-warnings"]
    print(f"\n>>> {sc['ad']} | kontrol: {kontrol} | tohum {tohum} | {'sumo-gui' if gui else 'sumo'}")
    adaptif_ozet = canli_ozet = None
    kosu = {"senaryo": senaryo, "kontrol": kontrol, "tohum": tohum}
    canli_dosya = os.path.join(dizin, ay["canli_veri"]["dosya_adi"]) if ay["canli_veri"]["etkin"] else None
    if kontrol == "adaptif":
        from adaptif_kontrol import adaptif_kos
        adaptif_ozet, canli_ozet = adaptif_kos(komut, ay, dizin, kosu, canli_dosya, karar)
        print(f"    adaptif ({adaptif_ozet['karar_kaynagi']}): {adaptif_ozet['plan_degisikligi']} plan değişikliği "
              f"{adaptif_ozet['kavsak_basina_degisiklik']}, çalışma anında çakışan yeşil: "
              f"{adaptif_ozet['calisma_aninda_cakisan_yesil']}")
        sv = adaptif_ozet.get("servis")
        if sv:
            g = sv["gecikme"]["uctan_uca_karar_s"]
            print(f"    karar servisi: {sv['alinan_karar']} karar alındı, {sv['eksik_karar']} eksik, "
                  f"toplam bekleme {sv['bekleme_toplam_s']} s"
                  + (f" | uçtan uca gecikme (ölçüm -> karar SUMO'da) ort {g['ort']:.3f} s, p95 {g['p95']:.3f} s, "
                     f"maks {g['maks']:.3f} s" if g else ""))
    elif canli_dosya:
        # sabit zamanlı: SUMO TraCI ile çalışır, sinyal programına dokunulmaz; yalnızca canlı veri okunur
        from canli_veri import traci_kos
        canli_ozet = traci_kos(komut, ay, kosu, canli_dosya)
    else:
        r = subprocess.run(komut, capture_output=not gui, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print((r.stderr or "")[-3000:])
            sys.exit(f"SUMO hata ile bitti ({senaryo}, {kontrol}, tohum {tohum})")
    if canli_ozet:
        print(f"    canlı veri: {canli_ozet['kayit_sayisi']} kayıt ({canli_ozet['detektor_sayisi']} detektör, "
              f"{canli_ozet['kayit_araligi_s']} s aralık) -> {canli_ozet['dosya']}")
        kf = canli_ozet.get("kafka")
        if kf and kf["etkin"]:
            print(f"    kafka: {kf['teslim_edilen']}/{kf['gonderilen']} mesaj teslim edildi -> {kf['topic']} "
                  f"(kosu_id {kf['kosu_id']}; hata {kf['teslim_hatasi']}, düşen {kf['kuyruk_dolu_dusen']}, "
                  f"bekleyen {kf['teslim_bekleyen']})")
        elif kf:
            print(f"    kafka: kullanılmadı ({kf['hata']})")
    kosu_bilgisi_yaz(dizin, senaryo, kontrol, tohum, rota, adaptif_ozet, canli_ozet)
    return dizin


def kosu_bilgisi_yaz(dizin, senaryo, kontrol, tohum, rota, adaptif_ozet, canli_ozet=None):
    """Koşunun kimliği: hangi senaryo, kontrol, tohum ve rota dosyasıyla çalıştığı (karşılaştırmanın denetimi için)."""
    with open(rota, "rb") as f:
        rota_md5 = hashlib.md5(f.read()).hexdigest()
    bilgi = {
        "senaryo": senaryo, "senaryo_adi": ay["senaryolar"][senaryo]["ad"], "kontrol": kontrol, "tohum": tohum,
        "sumo_seed": tohum, "rota_dosyasi": os.path.relpath(rota, KOK).replace("\\", "/"), "rota_md5": rota_md5,
        "rota_arac_sayisi": sum(1 for _ in ET.parse(rota).getroot().iter("vehicle")),
        "beklenen_arac_sayisi": round(beklenen_arac_sayisi(ay, senaryo, talep_olcegi(ay, senaryo)), 1),
        "toplam_arac_ayari": ay["senaryolar"][senaryo].get("toplam_arac"),
        "bitis_s": ay["simulasyon"]["bitis"],
        "zaman": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    if adaptif_ozet is not None:
        bilgi["adaptif"] = adaptif_ozet
    if canli_ozet is not None:
        bilgi["canli_veri"] = canli_ozet
    with open(os.path.join(dizin, "kosu_bilgisi.json"), "w", encoding="utf-8") as f:
        json.dump(bilgi, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    from ana import main
    main(varsayilan_kontrol="sabit")
