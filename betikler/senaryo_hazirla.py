"""Senaryo dosyalarını üretir: .sumocfg, kuyruk detektörleri, S3 şerit kapatma, GUI görünümü.

Her senaryo klasörü (simulasyon/senaryolar/<klasor>/) doğrudan sumo-gui ile açılabilir:
    sumo-gui -c simulasyon/senaryolar/S1_normal/S1_normal.sumocfg

Kullanım: python betikler/senaryo_hazirla.py [--rotalari-yenile]
"""
import os
import xml.etree.ElementTree as ET

from ortak import KOK, ayarlari_oku, tam_yol
import sumolib  # noqa: E402

ay = ayarlari_oku()
NET = tam_yol(ay["harita"]["ag"])
POLY = tam_yol(ay["harita"]["poligon"])
ARAC = tam_yol("simulasyon/araclar/arac_tipleri.add.xml")
SINYAL = tam_yol("simulasyon/trafik_isiklari/sabit_zamanli.add.xml")
ADAPTIF_SINYAL = tam_yol("simulasyon/trafik_isiklari/adaptif_planlar.add.xml")
GORUNUM = tam_yol("simulasyon/gorunum/gui_ayarlari.xml")
ETIKET = tam_yol("simulasyon/gorunum/kavsak_etiketleri.add.xml")
SADE_POLY = tam_yol("simulasyon/gorunum/arka_plan_sade.poly.xml")
CALISMA_KAVSAKLARI = [k for k in ay["kavsaklar"] if k.startswith("K")]


def _yaz(kok, yol):
    ET.indent(kok, space="    ")
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    ET.ElementTree(kok).write(yol, encoding="utf-8", xml_declaration=True)


def goreli(yol, baz):
    return os.path.relpath(yol, baz).replace("\\", "/")


def detektor_dosyasi(hedef, cikti_dosyasi):
    """K1..K4'ün tüm giriş şeritlerine durak çizgisinde biten E2 (alan) detektörleri."""
    net = sumolib.net.readNet(NET, withPrograms=True)
    kok = ET.Element("additional")
    kok.append(ET.Comment(" Kuyruk / doluluk / hız ölçümü için E2 detektörleri (senaryo_hazirla.py) "))
    uzunluk = ay["simulasyon"]["detektor_uzunlugu"]
    for k in CALISMA_KAVSAKLARI:
        seritler = sorted({c[0].getID() for c in net.getTLS(k).getConnections()})
        for s in seritler:
            L = net.getLane(s).getLength()
            # endPos durak çizgisinde; length şeritten uzunsa SUMO detektörü önceki şeritlere uzatır
            ET.SubElement(kok, "laneAreaDetector", id=f"E2_{k}_{s}", lane=s,
                          endPos=f"{L:.2f}", length=str(uzunluk), friendlyPos="true",
                          period=str(ay["simulasyon"]["detektor_periyodu"]),
                          file=goreli(cikti_dosyasi, os.path.dirname(hedef)))
    _yaz(kok, hedef)
    return hedef


def serit_kapatma_denetle(net, kapatma):
    """ayarlar/senaryolar.py -> serit_kapatma: şeritler ağda var mı; bir yolun bütün şeritleri kapatılıyor mu?
    Sadeleştirilmiş ağda alternatif güzergâh olmadığından bir yolun tamamen kapatılması araçları kilitler."""
    import sys
    hatalar = []
    for s in kapatma["seritler"]:
        if not net.hasEdge(s.rsplit("_", 1)[0]) or s not in {l.getID() for l in net.getEdge(s.rsplit("_", 1)[0]).getLanes()}:
            hatalar.append(f"şerit ağda yok: {s} (şerit kimliği <kenar>_<şerit no>; liste: ayarlar/senaryolar.py)")
    if not hatalar:
        for e in {net.getLane(s).getEdge() for s in kapatma["seritler"]}:
            if all(l.getID() in kapatma["seritler"] for l in e.getLanes()):
                hatalar.append(f"{e.getID()} ({e.getName()}) yolunun bütün şeritleri kapatılıyor: tam yol kapatma "
                               f"desteklenmiyor (ağda alternatif güzergâh yok); en az bir şerit açık kalmalı")
    if not kapatma["baslangic"] < kapatma["bitis"]:
        hatalar.append(f"kapatma başlangıcı ({kapatma['baslangic']}) bitişten ({kapatma['bitis']}) önce olmalı")
    if hatalar:
        sys.exit("Şerit kapatma ayarı geçersiz:\n  - " + "\n  - ".join(hatalar))


def serit_kapatma_dosyasi(hedef, kapatma):
    """S3: şerit(ler)i belirli zaman aralığında tüm araçlara kapatan rerouter + görsel işaret."""
    net = sumolib.net.readNet(NET)
    serit_kapatma_denetle(net, kapatma)
    kok = ET.Element("additional")
    kok.append(ET.Comment(f" {kapatma['aciklama']} "))
    kenarlar = sorted({net.getLane(s).getEdge().getID() for s in kapatma["seritler"]})
    # rerouter, kapatılan kenarlara yaklaşan araçlara bilgi verir (kapalı kenarların bir öncesi dahil)
    tetik = set(kenarlar)
    for e in kenarlar:
        tetik.update(i.getID() for i in net.getEdge(e).getIncoming())
    r = ET.SubElement(kok, "rerouter", id="S3_serit_kapatma", edges="")
    aralik = ET.SubElement(r, "interval", begin=str(kapatma["baslangic"]), end=str(kapatma["bitis"]))
    for s in kapatma["seritler"]:
        ET.SubElement(aralik, "closingLaneReroute", id=s, disallow="all")
    # Kapatılan kenara yalnızca kapalı şerit(ler) üzerinden bağlanan besleyici sokaklar da kapanır
    # (ör. yan sokağın tek sağa dönüş bağlantısı kapalı şeride gidiyorsa); araçlar başka rotaya yönelir.
    kapali = set(kapatma["seritler"])
    for e in kenarlar:
        for gelen in net.getEdge(e).getIncoming():
            if gelen.getID() in kenarlar:
                continue
            hedefler = {c.getToLane().getID() for c in gelen.getConnections(net.getEdge(e))}
            if hedefler and hedefler <= kapali:
                ET.SubElement(aralik, "closingReroute", id=gelen.getID(), disallow="all")
                tetik.add(gelen.getID())
                tetik.update(i.getID() for i in gelen.getIncoming())
                print(f"  besleyici sokak da kapatıldı: {gelen.getID()} ({gelen.getName()})")
    r.set("edges", " ".join(sorted(tetik)))
    # Çalışma bölgesinde açık kalan şeritlere geçici hız sınırı (değişken hız levhası)
    if kapatma.get("hiz_siniri_kmh"):
        acik = [l.getID() for e in kenarlar for l in net.getEdge(e).getLanes() if l.getID() not in kapali]
        vss = ET.SubElement(kok, "variableSpeedSign", id="S3_calisma_bolgesi_hiz", lanes=" ".join(acik))
        ET.SubElement(vss, "step", time=str(kapatma["baslangic"]), speed=f"{kapatma['hiz_siniri_kmh'] / 3.6:.2f}")
        ET.SubElement(vss, "step", time=str(kapatma["bitis"]), speed="-1")   # -1: özgün hız sınırına dön
    # görsel: kapatılan şerit boyunca turuncu bant ve uyarı noktası
    for s in kapatma["seritler"]:
        sekil = net.getLane(s).getShape()
        ET.SubElement(kok, "poly", id=f"kapali_{s}", type="yol_calismasi", color="255,120,0,170",
                      layer="10", lineWidth="3.2", fill="0",
                      shape=" ".join(f"{x:.2f},{y:.2f}" for x, y in sekil))
    # uyarı etiketi kapalı kesimin kavşak ucunun altında (ekran yönüne göre), faz adıyla çakışmasın
    import math
    phi = math.radians(-gorunum_acisi()) if ay.get("gorunum", {}).get("koridoru_yatay_goster", True) else 0.0
    sag, ust = (math.cos(phi), math.sin(phi)), (-math.sin(phi), math.cos(phi))
    ux, uy = net.getLane(kapatma["seritler"][-1]).getShape()[-1]
    x, y = ux - ust[0] * 32 + sag[0] * 25, uy - ust[1] * 32 + sag[1] * 25   # genel görünümde ekran dışına taşmasın
    _metin_poi(kok, "YOL_CALISMASI_serit_kapali",
               f"YOL ÇALIŞMASI: turuncu şerit kapalı ({kapatma['baslangic'] // 60}.-{kapatma['bitis'] // 60}. dk)",
               x, y, "uyari")
    _yaz(kok, hedef)
    return hedef


def ascii_metin(metin):
    """Windows .bat dosyaları için Türkçe harfleri ASCII karşılıklarına çevirir."""
    return metin.translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")).encode("ascii", "replace").decode()


def ascii_ad(metin):
    tablo = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    temiz = metin.translate(tablo).replace(" x ", "-").replace(".", "").replace("(", "").replace(")", "")
    return "_".join(temiz.split())


def _metin_poi(kok, kimlik, metin, x, y, tip):
    """Yalnızca metin gösteren işaret: nokta saydamdır, simülasyonu etkilemez ve sinyal gibi görünmez."""
    poi = ET.SubElement(kok, "poi", id=kimlik, name=metin, type=tip, color="0,0,0,0", layer="12",
                        x=f"{x:.2f}", y=f"{y:.2f}", width="0.1", height="0.1")
    ET.SubElement(poi, "param", key="etiket", value=metin)


def kavsak_etiketleri():
    """Kavşak adları (K1-K3) ve araç rengi lejantı: yalnızca metin, renkli şekil yok."""
    import math
    net = sumolib.net.readNet(NET)
    kok = ET.Element("additional")
    kok.append(ET.Comment(" Görsel metin etiketleri (senaryo_hazirla.py): simülasyonu etkilemez "))
    phi = math.radians(-gorunum_acisi()) if ay.get("gorunum", {}).get("koridoru_yatay_goster", True) else 0.0
    sag, ust = (math.cos(phi), math.sin(phi)), (-math.sin(phi), math.cos(phi))   # ekran yönleri (dünya koord.)
    xs, ys = [], []
    for k, b in ay["kavsaklar"].items():
        dugum = net.getNode(b["dugum"])
        x, y = dugum.getCoord()
        xs.append(x)
        ys.append(y)
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    for k, b in ay["kavsaklar"].items():
        dugum = net.getNode(b["dugum"])
        x, y = dugum.getCoord()
        r = max(math.hypot(px - x, py - y) for px, py in dugum.getShape())
        # kısa etiket kavşağın tam üstünde (tam adlar harita_bilgisi.md'de)
        _metin_poi(kok, f"{k}_etiket", f"{k}  ·  {b.get('kisa_ad', b['ad'])}",
                   x + ust[0] * (r + 35), y + ust[1] * (r + 35), "kavsak")
    tx, ty = mx + ust[0] * 190, my + ust[1] * 190
    _metin_poi(kok, "baslik", f"{ay['harita'].get('gorunen_ad', ay['harita']['bolge_adi'])}  —  gerçek yol ağı (OpenStreetMap)",
               tx, ty, "baslik")
    lx, ly = mx + ust[0] * -190, my + ust[1] * -190
    _metin_poi(kok, "lejant", "Araçlar:  beyaz = otomobil  |  mavi = hafif ticari  |  turuncu = ağır vasıta",
               lx, ly, "lejant")
    _yaz(kok, ETIKET)


GUI_SEMASI = """
    <scheme name="trafik_projesi">
        <background backgroundColor="246,246,242" showGrid="0" gridXSize="100.00" gridYSize="100.00"/>
        <edges laneEdgeMode="3" scaleMode="0" laneShowBorders="1" showBikeMarkings="1" showLinkDecals="1"
               showLinkRules="1" showRails="1" hideConnectors="0" widthExaggeration="{serit_genisletme}" minSize="0.00"
               showDirection="0" showSublanes="0" spreadSuperposed="0" edgeName_show="0" streetName_show="0"
               internalEdgeName_show="0" cwaEdgeName_show="0" edgeValue_show="0">
            <colorScheme name="by allowed speed (lanewise)" interpolated="0">
                <entry color="208,208,204" threshold="0.00"/>
                <entry color="60,60,60" threshold="11.00"/>
            </colorScheme>
        </edges>
        <junctions junctionMode="2" drawShape="1" drawCrossingsAndWalkingareas="1" junctionSize_minSize="0.00"
                   junctionSize_exaggeration="1.00" junctionID_show="0" junctionName_show="0" internalJunctionName_show="0"
                   tlsPhaseIndex_show="0" tlsPhaseName_show="1" tlsPhaseName_size="52.00" tlsPhaseName_color="0,40,110"
                   tlsPhaseName_bgColor="255,255,255,215" tlsPhaseName_constantSize="1" tlsPhaseName_onlySelected="0"
                   drawLinkTLIndex_show="{tl_indeks}" drawLinkTLIndex_size="{tl_boyut}" drawLinkTLIndex_color="150,0,150"
                   drawLinkTLIndex_bgColor="255,255,255,220" drawLinkTLIndex_constantSize="1" drawLinkTLIndex_onlySelected="0">
            <colorScheme name="by type"><entry color="60,60,60" name="traffic_light"/><entry color="60,60,60" name="traffic_light_unregulated"/><entry color="60,60,60" name="traffic_light_right_on_red"/><entry color="208,208,204" name="priority"/><entry color="208,208,204" name="priority_stop"/><entry color="208,208,204" name="right_before_left"/><entry color="208,208,204" name="left_before_right"/><entry color="208,208,204" name="allway_stop"/><entry color="208,208,204" name="zipper"/><entry color="208,208,204" name="dead_end"/><entry color="208,208,204" name="unregulated"/><entry color="208,208,204" name="rail_signal"/><entry color="208,208,204" name="rail_crossing"/><entry color="208,208,204" name="district"/></colorScheme>
        </junctions>
        <vehicles vehicleMode="0" vehicleQuality="2" vehicle_minSize="1.00" vehicle_exaggeration="1.20"
                  vehicle_constantSize="0" showBlinker="1" drawMinGap="0" drawBrakeGap="0" vehicleName_show="0">
            <colorScheme name="given vehicle/type/route color"><entry color="yellow"/></colorScheme>
        </vehicles>
        <pois poiTextParam="etiket" poi_exaggeration="1.00" poi_minSize="0.00" poi_constantSize="0" poiDetail="16"
              poiName_show="0" poiType_show="0" poiText_show="1" poiText_size="56.00" poiText_color="0,0,0"
              poiText_bgColor="255,255,255,230" poiText_constantSize="1" poiText_onlySelected="0">
            <colorScheme name="given POI color"><entry color="red"/></colorScheme>
        </pois>
    </scheme>
"""


def gorunum_acisi(kavsaklar=None):
    """Koridor eksenini (ilk -> son kavşak) ekranda yatay gösterecek görünüm açısı (derece)."""
    import math
    net = sumolib.net.readNet(NET)
    kav = kavsaklar or CALISMA_KAVSAKLARI
    (x1, y1), (x2, y2) = [net.getNode(ay["kavsaklar"][k]["dugum"]).getCoord() for k in (kav[0], kav[-1])]
    aci = math.degrees(math.atan2(y2 - y1, x2 - x1))
    aci = aci - 180 if aci > 90 else aci + 180 if aci < -90 else aci
    return -aci      # sumo-gui görünümü verilen açı kadar saat yönü tersine döndürür


def gui_ayarlari(hedef=GORUNUM, kavsaklar=None, zoom=None, gecikme=None, anlik_goruntuler=(), aci=None,
                baglanti_no=None):
    """sumo-gui görünüm ayarı: K1-K3 ortalanmış ve koridor yatay; araçlar büyütülmüş; kavşak adları,
    faz adları ve lejant görünür. Varsayılanlar yapılandırmadaki `gorunum` bölümünden okunur."""
    gor = ay.get("gorunum", {})
    zoom = gor.get("yakinlastirma", 230) if zoom is None else zoom
    gecikme = gor.get("gecikme_ms", 80) if gecikme is None else gecikme
    if aci is None:
        aci = gorunum_acisi(kavsaklar) if gor.get("koridoru_yatay_goster", True) else 0
    net = sumolib.net.readNet(NET)
    xs, ys = zip(*[net.getNode(ay["kavsaklar"][k]["dugum"]).getCoord() for k in (kavsaklar or CALISMA_KAVSAKLARI)])
    sema = GUI_SEMASI.replace("{serit_genisletme}", f'{gor.get("serit_cizim_genisletme", 1.0):.2f}')
    if baglanti_no is None:            # yakın çekimlerde (tek kavşak) sinyal bağlantı numaraları gösterilir
        baglanti_no = kavsaklar is not None and len(kavsaklar) == 1
    sema = sema.replace("{tl_indeks}", "1" if baglanti_no else "0").replace("{tl_boyut}", "60.00")
    satirlar = ["<viewsettings>", sema,
                f'    <delay value="{gecikme}"/>',
                f'    <viewport zoom="{zoom}" x="{(min(xs) + max(xs)) / 2:.1f}" y="{(min(ys) + max(ys)) / 2:.1f}" '
                f'angle="{aci:.1f}"/>']
    for zaman, dosya in anlik_goruntuler:
        satirlar.append(f'    <snapshot time="{zaman}" file="{dosya}"/>')
    satirlar.append("</viewsettings>")
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    with open(hedef, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")
    return hedef


def sumocfg_yaz(hedef, rota, ek_dosyalar, ciktilar, tohum, yeniden_rotalama, gui=True):
    baz = os.path.dirname(hedef)
    s = ay["simulasyon"]
    kok = ET.Element("configuration")
    g = ET.SubElement(kok, "input")
    ET.SubElement(g, "net-file", value=goreli(NET, baz))
    ET.SubElement(g, "route-files", value=goreli(rota, baz))
    ET.SubElement(g, "additional-files", value=",".join(goreli(d, baz) for d in ek_dosyalar))
    z = ET.SubElement(kok, "time")
    ET.SubElement(z, "begin", value="0")
    ET.SubElement(z, "end", value=str(s["bitis"]))
    ET.SubElement(z, "step-length", value=str(s["adim_uzunlugu"]))
    c = ET.SubElement(kok, "output")
    for anahtar, dosya in ciktilar.items():
        ET.SubElement(c, anahtar, value=goreli(dosya, baz))
    if "tripinfo-output" in ciktilar:
        ET.SubElement(c, "tripinfo-output.write-unfinished", value="true")
    p = ET.SubElement(kok, "processing")
    ET.SubElement(p, "time-to-teleport", value=str(s["isinlanma_suresi"]))
    ET.SubElement(p, "ignore-route-errors", value="true")
    r = ET.SubElement(kok, "routing")
    ET.SubElement(r, "device.rerouting.probability", value=str(yeniden_rotalama))
    ET.SubElement(r, "device.rerouting.period", value="60")
    d = ET.SubElement(kok, "emissions")
    ET.SubElement(d, "device.emissions.probability", value="1")
    rs = ET.SubElement(kok, "random_number")
    ET.SubElement(rs, "seed", value=str(tohum))
    rp = ET.SubElement(kok, "report")
    ET.SubElement(rp, "no-step-log", value="true")
    ET.SubElement(rp, "duration-log.statistics", value="true")
    if gui:
        gg = ET.SubElement(kok, "gui_only")
        ET.SubElement(gg, "gui-settings-file", value=goreli(GORUNUM, baz))
        ET.SubElement(gg, "start", value="true")
    _yaz(kok, hedef)
    return hedef


def sade_poligonlar():
    """Arka plan (OSM arazi kullanımı / bina) poligonlarının yalnızca GUI için soluk renkli kopyası.
    Geometri ve türler aynı kalır; ham poligon dosyası değiştirilmez. Simülasyonu etkilemez."""
    g = ay.get("gorunum", {})
    oran = g.get("arka_plan_soluklugu", 0.6)
    zemin = (246, 246, 242)
    kok = ET.parse(POLY).getroot()
    for el in kok:
        renk = el.get("color")
        if not renk or not renk.replace(",", "").replace(".", "").isdigit():
            continue
        p = [float(v) for v in renk.split(",")]
        if max(p[:3]) <= 1.0:
            p[:3] = [v * 255 for v in p[:3]]
        el.set("color", ",".join(str(round(c + (z - c) * oran)) for c, z in zip(p[:3], zemin)))
    kok.insert(0, ET.Comment(" OSM arka plan poligonlarının soluk renkli GUI kopyası (senaryo_hazirla.py) "))
    _yaz(kok, SADE_POLY)
    return SADE_POLY


def senaryo_etiketi(senaryo, sc):
    """Genel görünümde başlığın altında senaryo adı (yalnızca metin)."""
    import math
    net = sumolib.net.readNet(NET)
    phi = math.radians(-gorunum_acisi()) if ay.get("gorunum", {}).get("koridoru_yatay_goster", True) else 0.0
    ust = (-math.sin(phi), math.cos(phi))
    xy = [net.getNode(b["dugum"]).getCoord() for b in ay["kavsaklar"].values()]
    mx = (min(x for x, _ in xy) + max(x for x, _ in xy)) / 2
    my = (min(y for _, y in xy) + max(y for _, y in xy)) / 2
    kok = ET.Element("additional")
    _metin_poi(kok, "senaryo_adi", sc["ad"], mx + ust[0] * 168, my + ust[1] * 168, "senaryo")
    hedef = tam_yol(f"simulasyon/senaryolar/{sc['klasor']}/senaryo_etiketi.add.xml")
    _yaz(kok, hedef)
    return hedef


def senaryo_ek_dosyalari(senaryo, cikti_dizini, calisma_dizini, detektorler=True, kontrol="sabit"):
    """Bir koşu için gereken ek dosyaları hazırlar; listeyi döndürür.
    Sunum (GUI) yapılandırmasında detektörler çizimi kalabalıklaştırmasın diye çıkarılabilir.
    Adaptif koşuda A/B/C planları sabit plandan ÖNCE yüklenir: SUMO'da son yüklenen program etkin olduğundan
    başlangıçta etkin program sabit_zamanli kalır (A ile aynı) ve iki kontrol aynı koşullarla başlar."""
    sc = ay["senaryolar"][senaryo]
    ekler = [ARAC] + ([ADAPTIF_SINYAL] if kontrol == "adaptif" else []) + [SINYAL]
    if detektorler:
        ekler.append(detektor_dosyasi(os.path.join(calisma_dizini, "kuyruk_detektorleri.add.xml"),
                                      os.path.join(cikti_dizini, "e2_kuyruk.xml")))
    if sc.get("serit_kapatma"):
        ekler.append(serit_kapatma_dosyasi(os.path.join(KOK, "simulasyon", "senaryolar", sc["klasor"],
                                                        "serit_kapatma.add.xml"), sc["serit_kapatma"]))
    return ekler


def main(rotalari_yenile=False):
    from talep_olustur import rota_guncel, rota_yolu, talep_uret
    kavsak_etiketleri()
    gui_ayarlari()                                     # varsayılan: üç kavşak birlikte (koridor)
    yakin = ay.get("gorunum", {}).get("yakin_cekim_yakinlastirma", 900)
    aci = gorunum_acisi()
    for k in CALISMA_KAVSAKLARI:                        # her kavşak için yakın çekim görünümü
        gui_ayarlari(GORUNUM.replace("gui_ayarlari.xml", f"gui_ayarlari_{k}_yakin.xml"), [k], yakin, aci=aci)
    tohum = ay["simulasyon"]["varsayilan_tohum"]
    for senaryo, sc in ay["senaryolar"].items():
        klasor = tam_yol(f"simulasyon/senaryolar/{sc['klasor']}")
        rota = rota_yolu(ay, senaryo, tohum)
        if rotalari_yenile or not rota_guncel(ay, rota):
            talep_uret(senaryo, tohum)
        cikti = tam_yol(f"sonuclar/{sc['klasor']}/gui")
        os.makedirs(cikti, exist_ok=True)
        ekler = (senaryo_ek_dosyalari(senaryo, cikti, klasor, detektorler=False)
                 + [sade_poligonlar(), ETIKET, senaryo_etiketi(senaryo, sc)])
        cfg = sumocfg_yaz(os.path.join(klasor, f"{sc['klasor']}.sumocfg"), rota, ekler,
                          {"tripinfo-output": os.path.join(cikti, "tripinfo.xml"),
                           "summary-output": os.path.join(cikti, "ozet.xml")},
                          tohum, sc["yeniden_rotalama_orani"])
        print(f"{senaryo}: {cfg}")
    # Windows başlatıcıları (proje kökünde)
    for senaryo, sc in ay["senaryolar"].items():
        bat = os.path.join(KOK, f"{senaryo}_GUI_ac.bat")
        with open(bat, "w", encoding="ascii", errors="replace", newline="\r\n") as f:
            f.write("@echo off\n")
            f.write(f"rem {ascii_metin(sc['ad'])}\n")
            f.write('cd /d "%~dp0"\n')
            f.write(f'"%SUMO_HOME%\\bin\\sumo-gui.exe" -c "simulasyon\\senaryolar\\{sc["klasor"]}\\{sc["klasor"]}.sumocfg"\n')
        print("Başlatıcı:", bat)
    # Senaryo + görünüm seçmeli başlatıcı (yakın çekimler için)
    bat = os.path.join(KOK, "GUI_gorunum_secerek_ac.bat")
    satirlar = ["@echo off", "cd /d \"%~dp0\"", "echo.", "echo  SUMO-GUI - senaryo ve gorunum secimi", "echo."]
    sen = list(ay["senaryolar"].items())
    for i, (senaryo, sc) in enumerate(sen, 1):
        satirlar.append(f"echo   {i}) {ascii_metin(sc['ad'])}")
    satirlar += [f'choice /c {"".join(str(i) for i in range(1, len(sen) + 1))} /n /m "Senaryo [1-{len(sen)}]: "',
                 "set SEN=%errorlevel%", "echo.", "echo   1) Uc kavsak birlikte (koridor)"]
    for i, k in enumerate(CALISMA_KAVSAKLARI, 2):
        satirlar.append(f"echo   {i}) {k} yakin cekim")
    n = len(CALISMA_KAVSAKLARI) + 1
    satirlar += [f'choice /c {"".join(str(i) for i in range(1, n + 1))} /n /m "Gorunum [1-{n}]: "', "set GOR=%errorlevel%"]
    for i, (senaryo, sc) in enumerate(sen, 1):
        satirlar.append(f'if %SEN%=={i} set CFG=simulasyon\\senaryolar\\{sc["klasor"]}\\{sc["klasor"]}.sumocfg')
    satirlar.append('set GUI=simulasyon\\gorunum\\gui_ayarlari.xml')
    for i, k in enumerate(CALISMA_KAVSAKLARI, 2):
        satirlar.append(f'if %GOR%=={i} set GUI=simulasyon\\gorunum\\gui_ayarlari_{k}_yakin.xml')
    satirlar.append('"%SUMO_HOME%\\bin\\sumo-gui.exe" -c "%CFG%" --gui-settings-file "%GUI%"')
    with open(bat, "w", encoding="ascii", errors="replace", newline="\r\n") as f:
        f.write("\n".join(satirlar) + "\n")
    print("Başlatıcı:", bat)


if __name__ == "__main__":
    import sys
    main(rotalari_yenile="--rotalari-yenile" in sys.argv)
