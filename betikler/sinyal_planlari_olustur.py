"""Yapılandırmadaki sabit zamanlı sinyal planlarını SUMO tlLogic dosyasına yazar ve doğrular.

Fazlar iki biçimde tanımlanabilir:
  * `yesil: [bağlantı indeksleri]`  -> durum dizisi, sarı ve tüm-kırmızı güvenlik geçişleri otomatik üretilir
  * `durum: "GGrr..."`              -> elle yazılmış durum dizisi (eski biçim)

Doğrulamalar:
  * Her faz durum dizisinin uzunluğu = trafik ışığının kontrol ettiği bağlantı sayısı
  * Çakışan (foe: kesişen ya da aynı çıkışa birleşen) iki bağlantı aynı fazda yeşil değil (G ve g ayrımı yok)
  * Her bağlantı döngü içinde en az bir kez yeşil alıyor
  * Yeşilden kırmızıya geçişte arada sarı var
Çıktı: simulasyon/trafik_isiklari/sabit_zamanli.add.xml

Kullanım: python betikler/sinyal_planlari_olustur.py
"""
import sys
import xml.etree.ElementTree as ET

from ortak import ayarlari_oku, tam_yol
import sumolib  # noqa: E402  (ortak SUMO tools yolunu ekler)

ay = ayarlari_oku()
net_yolu = tam_yol(ay["harita"]["ag"])
cikti = tam_yol("simulasyon/trafik_isiklari/sabit_zamanli.add.xml")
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


def main():
    net = sumolib.net.readNet(net_yolu, withPrograms=True)
    foes_tum = catisma_matrisi(net_yolu)
    tum_hatalar = []
    kok = ET.Element("additional")
    kok.append(ET.Comment(" Otomatik üretildi: betikler/sinyal_planlari_olustur.py (kaynak: yapilandirma/ayarlar.yaml) "))
    for tls_id, plan in ay["sinyal"]["planlar"].items():
        tls = net.getTLS(tls_id)
        dugum = ay["kavsaklar"][tls_id]["dugum"]
        n = 1 + max(c[2] for c in tls.getConnections())
        fazlar = fazlari_genislet(tls_id, plan, n)
        tum_hatalar += dogrula(tls_id, tls, fazlar, foes_tum[dugum])
        el = ET.SubElement(kok, "tlLogic", id=tls_id, type="static", programID=program, offset=str(plan.get("ofset", 0)))
        for f in fazlar:
            ET.SubElement(el, "phase", duration=str(f["sure"]), state=f["durum"], name=f["ad"])
        dongu = sum(f["sure"] for f in fazlar)
        for f in fazlar:
            print(f"    {f['durum']}  {f['sure']:>3} s  {f['ad']}")
        print(f"{tls_id}: {len(fazlar)} faz, döngü {dongu} s, {len(tls.getConnections())} bağlantı — {ay['kavsaklar'][tls_id]['ad']}")
    if tum_hatalar:
        print("\nDOĞRULAMA HATALARI:")
        for h in tum_hatalar:
            print("  -", h)
        sys.exit(1)
    ET.indent(kok, space="    ")
    ET.ElementTree(kok).write(cikti, encoding="utf-8", xml_declaration=True)
    print(f"\nTüm planlar doğrulandı (çakışan yeşil yok, sarı ve güvenlik geçişleri var). -> {cikti}")


if __name__ == "__main__":
    main()
