"""Sinyal planlarını (ayarlar/sinyal_ayarlari.py ve ayarlar/adaptif_ayarlar.py) SUMO tlLogic dosyalarına yazar
ve doğrular.

Fazlar iki biçimde tanımlanabilir:
  * `yesil: [bağlantı indeksleri]`  -> durum dizisi, sarı ve tüm-kırmızı güvenlik geçişleri otomatik üretilir
  * `durum: "GGrr..."`              -> elle yazılmış durum dizisi (eski biçim)

Doğrulamalar (sabit plan ve adaptif A/B/C planlarının her biri için):
  * Her faz durum dizisinin uzunluğu = trafik ışığının kontrol ettiği bağlantı sayısı
  * Çakışan (foe: kesişen ya da aynı çıkışa birleşen) iki bağlantı aynı fazda yeşil değil (G ve g ayrımı yok)
  * Her bağlantı döngü içinde en az bir kez yeşil alıyor
  * Yeşilden kırmızıya geçişte arada sarı var
  * Her ana fazın yeşili min_yesil..max_yesil aralığında
  * Adaptif B/C planları: faz sayısı sabit planla aynı, döngü süresi sabit planla aynı
Çıktılar:
  simulasyon/trafik_isiklari/sabit_zamanli.add.xml    sabit zamanlı kontrol (programID: sabit_zamanli)
  simulasyon/trafik_isiklari/adaptif_planlar.add.xml  adaptif kontrolün seçeceği planlar (adaptif_A/B/C)

Kullanım: python betikler/sinyal_planlari_olustur.py
(betikler/ana.py, ayar dosyaları değiştiyse bunu kendiliğinden çalıştırır)
"""
import os
import sys
import xml.etree.ElementTree as ET

from ortak import SINYAL_AYAR_DOSYALARI, ayarlari_oku, tam_yol
import sumolib  # noqa: E402  (ortak SUMO tools yolunu ekler)

ay = ayarlari_oku()
net_yolu = tam_yol(ay["harita"]["ag"])
cikti = tam_yol("simulasyon/trafik_isiklari/sabit_zamanli.add.xml")
ADAPTIF_CIKTI = tam_yol("simulasyon/trafik_isiklari/adaptif_planlar.add.xml")
program = ay["sinyal"]["program_kimligi"]


def catisma_matrisi(net_yolu):
    """kavşak kimliği -> {bağlantı indeksi: foes kümesi} (net.xml <request> elemanlarından)."""
    sonuc = {}
    for _, el in ET.iterparse(net_yolu):
        if el.tag == "junction" and el.get("type") == "traffic_light":
            m = {}
            for r in el.findall("request"):
                foes = r.get("foes")[::-1]          # en sağdaki bit 0. bağlantı
                m[int(r.get("index"))] = {i for i, b in enumerate(foes) if b == "1"}
            sonuc[el.get("id")] = m
    return sonuc


def fazlari_genislet(tls_id, plan, n):
    """`yesil` kümeleriyle verilen ana fazlardan, aralarına sarı ve tüm-kırmızı geçişleri ekleyerek tam faz listesi."""
    if all("durum" in f for f in plan["fazlar"]):
        return plan["fazlar"]
    sari = ay["sinyal"].get("sari_sure", 3)
    kirmizi = ay["sinyal"].get("tum_kirmizi_sure", 2)
    ana = plan["fazlar"]
    sonuc = []
    for k, f in enumerate(ana):
        g = set(f["yesil"])
        sonraki = set(ana[(k + 1) % len(ana)]["yesil"])
        sonuc.append({"ad": f["ad"], "sure": f["sure"], "durum": "".join("G" if i in g else "r" for i in range(n))})
        biten = g - sonraki
        if biten:
            kalan = g & sonraki
            sonuc.append({"ad": f"{f['ad']} - sarı", "sure": sari,
                          "durum": "".join("G" if i in kalan else "y" if i in biten else "r" for i in range(n))})
            if kirmizi:
                sonuc.append({"ad": "Güvenlik geçişi (biten yönler kırmızı)", "sure": kirmizi,
                              "durum": "".join("G" if i in kalan else "r" for i in range(n))})
    return sonuc


def dogrula(tls_id, tls, fazlar, foes):
    hatalar = []
    baglantilar = tls.getConnections()
    n = 1 + max(c[2] for c in baglantilar)
    # tl linkIndex -> kavşak içi bağlantı indeksi (çatışma matrisi bu indeksle tutulur)
    jidx = {}
    for gelen, giden, li in baglantilar:
        for c in gelen.getOutgoing():
            if c.getToLane() == giden and c.getTLLinkIndex() == li:
                jidx[li] = c.getJunctionIndex()
    yesil_alan = set()
    for k, f in enumerate(fazlar):
        d = f["durum"]
        if len(d) != n:
            hatalar.append(f"{tls_id} faz {k}: durum uzunluğu {len(d)} != bağlantı sayısı {n}")
            continue
        G = [i for i, c in enumerate(d) if c in "Gg"]     # izinli (g) yeşil de yeşildir
        yesil_alan.update(G)
        for a in G:
            for b in G:
                if a < b and (jidx[b] in foes.get(jidx[a], set()) or jidx[a] in foes.get(jidx[b], set())):
                    hatalar.append(f"{tls_id} faz {k} ({f['ad']}): çakışan bağlantılar {a}{d[a]} ve {b}{d[b]} aynı anda yeşil")
        # sarı yanan bağlantı, aynı anda yeşil olan bir bağlantıyla çakışmamalı
        for a in [i for i, c in enumerate(d) if c == "y"]:
            for b in G:
                if jidx[b] in foes.get(jidx[a], set()) or jidx[a] in foes.get(jidx[b], set()):
                    hatalar.append(f"{tls_id} faz {k} ({f['ad']}): sarıdaki {a} ile yeşildeki {b} çakışıyor")
        sonraki = fazlar[(k + 1) % len(fazlar)]["durum"]
        for i, c in enumerate(d):
            if c in "Gg" and sonraki[i] == "r":
                hatalar.append(f"{tls_id} faz {k}: bağlantı {i} sarı olmadan yeşilden kırmızıya geçiyor")
    for i in range(n):
        if i not in yesil_alan:
            hatalar.append(f"{tls_id}: bağlantı {i} döngüde hiç yeşil almıyor")
    return hatalar


def yesil_sinirlari(tls_id, plan_adi, plan):
    """Her ana fazın yeşili sinyal_ayarlari.MIN_YESIL..MAX_YESIL aralığında mı?"""
    en_az, en_cok = ay["sinyal"]["min_yesil"], ay["sinyal"]["max_yesil"]
    return [f"{tls_id} {plan_adi}: '{f['ad']}' yeşili {f['sure']} s, izin verilen {en_az}-{en_cok} s"
            for f in plan["fazlar"] if not en_az <= f["sure"] <= en_cok]


def adaptif_planlari(tls_id):
    """Adaptif kontrolün planları: A = sabit plan, B/C = sabit planın fazları, adaptif_ayarlar.py'deki yeşil sürelerle.
    Döndürür: (plan adı -> plan) ve yapısal hatalar."""
    baz = ay["sinyal"]["planlar"][tls_id]
    planlar, hatalar = {"A": baz}, []
    baz_dongu = sum(f["sure"] for f in baz["fazlar"])
    for ad, sureler in ay["adaptif"]["planlar"].get(tls_id, {}).items():
        if len(sureler) != len(baz["fazlar"]):
            hatalar.append(f"{tls_id} {ad}: {len(sureler)} süre verilmiş, sabit planda {len(baz['fazlar'])} faz var")
            continue
        if sum(sureler) != baz_dongu:
            hatalar.append(f"{tls_id} {ad}: yeşil toplamı {sum(sureler)} s, A planında {baz_dongu} s "
                           f"(döngü aynı kalmalı, yoksa kavşaklar arası ofset uyumu bozulur)")
        planlar[ad] = {"ofset": baz.get("ofset", 0),
                       "fazlar": [{**f, "sure": s} for f, s in zip(baz["fazlar"], sureler)]}
    return planlar, hatalar


def _program_yaz(kok, tls_id, program_id, plan, n):
    fazlar = fazlari_genislet(tls_id, plan, n)
    el = ET.SubElement(kok, "tlLogic", id=tls_id, type="static", programID=program_id, offset=str(plan.get("ofset", 0)))
    for f in fazlar:
        ET.SubElement(el, "phase", duration=str(f["sure"]), state=f["durum"], name=f["ad"])
    return fazlar


def guncel_mi():
    """Sinyal XML dosyaları var ve sinyal ayarlarından ve ağdan daha yeni mi?"""
    if not all(os.path.exists(d) for d in (cikti, ADAPTIF_CIKTI)):
        return False
    kaynak = max(os.path.getmtime(d) for d in list(SINYAL_AYAR_DOSYALARI) + [net_yolu])
    return min(os.path.getmtime(cikti), os.path.getmtime(ADAPTIF_CIKTI)) >= kaynak


def main():
    net = sumolib.net.readNet(net_yolu, withPrograms=True)
    foes_tum = catisma_matrisi(net_yolu)
    tum_hatalar = []
    kok = ET.Element("additional")
    kok.append(ET.Comment(" Otomatik üretildi: betikler/sinyal_planlari_olustur.py (kaynak: ayarlar/sinyal_ayarlari.py) "))
    akok = ET.Element("additional")
    akok.append(ET.Comment(" Otomatik üretildi: betikler/sinyal_planlari_olustur.py (kaynak: ayarlar/sinyal_ayarlari.py "
                           "+ ayarlar/adaptif_ayarlar.py). Adaptif kontrolün seçtiği planlar; yalnızca adaptif koşularda, "
                           "sabit_zamanli.add.xml'den ÖNCE yüklenir (başlangıçta etkin program sabit_zamanli kalır). "))
    on_ek = ay["adaptif"]["program_on_eki"]
    for tls_id, plan in ay["sinyal"]["planlar"].items():
        tls = net.getTLS(tls_id)
        dugum = ay["kavsaklar"][tls_id]["dugum"]
        n = 1 + max(c[2] for c in tls.getConnections())
        fazlar = _program_yaz(kok, tls_id, program, plan, n)
        tum_hatalar += dogrula(tls_id, tls, fazlar, foes_tum[dugum]) + yesil_sinirlari(tls_id, program, plan)
        dongu = sum(f["sure"] for f in fazlar)
        for f in fazlar:
            print(f"    {f['durum']}  {f['sure']:>3} s  {f['ad']}")
        print(f"{tls_id}: {len(fazlar)} faz, döngü {dongu} s, {len(tls.getConnections())} bağlantı — {ay['kavsaklar'][tls_id]['ad']}")
        planlar, hatalar = adaptif_planlari(tls_id)
        tum_hatalar += hatalar
        for ad, p in planlar.items():
            af = _program_yaz(akok, tls_id, on_ek + ad, p, n)
            tum_hatalar += dogrula(tls_id, tls, af, foes_tum[dugum]) + yesil_sinirlari(tls_id, on_ek + ad, p)
        print(f"    adaptif planlar: " + "; ".join(f"{ad}=" + "/".join(str(f["sure"]) for f in p["fazlar"])
                                                    for ad, p in planlar.items()))
    if tum_hatalar:
        print("\nDOĞRULAMA HATALARI (dosyalar yazılmadı):")
        for h in tum_hatalar:
            print("  -", h)
        sys.exit(1)
    for k, yol in ((kok, cikti), (akok, ADAPTIF_CIKTI)):
        ET.indent(k, space="    ")
        ET.ElementTree(k).write(yol, encoding="utf-8", xml_declaration=True)
    print(f"\nTüm planlar doğrulandı (çakışan yeşil yok, sarı ve güvenlik geçişleri var, yeşiller "
          f"{ay['sinyal']['min_yesil']}-{ay['sinyal']['max_yesil']} s). -> {cikti}, {ADAPTIF_CIKTI}")


if __name__ == "__main__":
    main()
