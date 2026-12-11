"""Seçilen ağ ve K1-K3 kavşakları için teknik bilgi belgesi üretir (ağdan otomatik çıkarılır).

Kullanım: python betikler/harita_bilgisi_uret.py
Çıktı   : haritalar/secilen_bolge/harita_bilgisi.md
"""
import os
import xml.etree.ElementTree as ET

from ortak import ayarlari_oku, tam_yol
import sumolib  # noqa: E402
from sinyal_planlari_olustur import fazlari_genislet  # noqa: E402

ay = ayarlari_oku()
net = sumolib.net.readNet(tam_yol(ay["harita"]["ag"]), withPrograms=True)
YON = {"s": "düz", "r": "sağ", "l": "sol", "t": "U dönüşü", "R": "sağ (keskin)", "L": "sol (keskin)"}


def kenar_ad(e):
    return e.getName() or "(adsız bağlantı yolu)"


osm = ET.parse(tam_yol(ay["harita"]["osm"])).getroot()
_meta = osm.find("meta")
osm_tarihi = _meta.get("osm_base", "?") if _meta is not None else "?"
osm_sinyal = sum(1 for n in osm.iter("node") for t in n.findall("tag")
                 if t.get("k") == "highway" and t.get("v") == "traffic_signals")
kenarlar = [e for e in net.getEdges() if not e.isSpecial()]
xmin, ymin, xmax, ymax = net.getBoundary()

s = []
s.append(f"# Harita Bilgisi — {ay['harita']['bolge_adi']}\n")
s.append("> Bu belge `python betikler/harita_bilgisi_uret.py` ile ağdan otomatik üretilmiştir.\n")
s.append("## Kaynak ve kapsam\n")
s.append("| Özellik | Değer |\n|---|---|")
s.append("| Veri kaynağı | OpenStreetMap (Overpass API, © OpenStreetMap katkıcıları, ODbL) |")
s.append(f"| İndirilen alan (batı,güney,doğu,kuzey) | `{ay['harita']['indirme_kutusu']}` |")
s.append(f"| OSM veri tarihi (osm_base) | {osm_tarihi} |")
kor = ay['harita'].get('koridor')
if kor:
    s.append(f"| Simülasyon alanı | {kor['eksen'][0]}–{kor['eksen'][-1]} ekseni boyunca koridor: uçlardan {kor['uc_uzatma_m']} m, "
             f"eksenin iki yanında {kor['tampon_m']} m (derin mahalle ızgarası dışarıda) |")
s.append(f"| Kırpma payı | {ay['harita']['kirpma_payi_m']} m (giriş yolları için) |")
s.append(f"| OSM'deki `highway=traffic_signals` düğümü (indirilen alanda) | {osm_sinyal} |")
s.append(f"| SUMO ağı | {len(kenarlar)} kenar, {len(net.getNodes())} düğüm, {len(net.getTrafficLights())} trafik ışığı |")
s.append(f"| Ağ boyutu (SUMO koordinatı) | {xmax - xmin:.0f} m × {ymax - ymin:.0f} m |")
s.append("| Alınan yol tipleri | primary, secondary, tertiary (+link), residential, unclassified, living_street |")
s.append("| Hız sınırları | OSM `maxspeed` etiketi; yoksa şehir içi varsayılan: ana yollar 50, bağlantılar 40, konut sokakları 30 km/sa |")
s.append("")
s.append("## Trafik ışıkları\n")
s.append("Ağdaki üç trafik ışığının üçü de OSM'de `highway=traffic_signals` olarak işaretli gerçek sinyallere "
         "dayanır; **yapay / deneysel sinyal eklenmemiştir.**\n")
s.append("- **K1, K2:** netconvert `--tls.guess-signals` ile kavşak çevresindeki OSM sinyal düğümlerinden otomatik kuruldu.")
s.append("- **K3:** ayrık taşıt yollu kavşak; OSM'de kavşak 4 düğümden (aralarında 6–9 m) oluşur ve sinyaller 4 yaklaşımın "
         "durma çizgisindedir (`traffic_signals:direction=forward`). netconvert bu düğümleri kendiliğinden birleştiremediği "
         "için (Zübeyde Hanım Cd.'nin iki taşıt yolu da OSM'de kavşağa doğru tek yön ve birinde sinyal düğümü yok) "
         "düğümler açıkça tek kavşak yapıldı ve kavşak bu 4 gerçek sinyale dayanarak sinyalize edildi. Yol geometrisi "
         "değiştirilmedi.")
s.append("- Simülasyon alanı, komşu sinyalli kavşaklar (Saraybosna Cd., Kudüs Cd., Adnan Menderes Cd.) dışarıda "
         "kalacak şekilde seçildi; bu yüzden ağda tam 3 trafik ışığı vardır.")
s.append("- Sinyalli kavşaklarda U dönüşü bağlantıları kaldırıldı (netconvert `--no-turnarounds.tls` kuralı; K3'e "
         "birleştirme sonrası ayrıca uygulandı). OSM'de U dönüşü yasağı kayıtlı değildir; bu bir modelleme varsayımıdır.")
s.append("- Sinyal planları çakışmasızdır: aynı fazda yeşil olan iki bağlantı ne kesişir ne de aynı çıkış şeridine "
         "birleşir (izinli sol dönüş yok). Gerçek kavşakların faz düzeni ve süreleri OSM'de bulunmadığı için "
         "tasarım değerleridir.\n")
s.append("| Kimlik | Kavşak | SUMO düğümü | OSM düğümleri | Bağlantı | Döngü (s) | Ofset (s) |\n|---|---|---|---|---|---|---|")
for k, b in ay["kavsaklar"].items():
    plan = ay["sinyal"]["planlar"][k]
    n_bag = len(net.getTLS(k).getConnections())
    s.append(f"| **{k}** | {b['ad']} | `{b['dugum']}` | {', '.join(map(str, b.get('osm_dugumleri', []))) or '-'} | "
             f"{n_bag} | {sum(f['sure'] for f in fazlari_genislet(k, plan, n_bag))} | {plan.get('ofset', 0)} |")
s.append("")

s.append("## Kavşaklar arası bağlantılar\n")
s.append("```\n"
         "            Gökçe Sk. (yan yol)                Maliye Cd.\n"
         "                   |                            |  Harmanlık Sk.\n"
         "                   v                            v  |\n"
         " MEC (KD girişi) ==> K1 ==== ~300 m ====> K2 ==== ~340 m ====> K3 ==> MEC (GB çıkışı)\n"
         " MEC (KD çıkışı) <== K1 <=== ~285 m ===== K2 <=== ~270 m ===== K3 <== MEC (GB girişi)\n"
         "                                                                ^  ^\n"
         "                                         Erbakan Blv. (KB) -----+  +---- Zübeyde Hanım Cd. (GD, 2 taşıt yolu)\n"
         "```\n")
s.append("Milli Egemenlik Caddesi (MEC) bu kesimde ayrık taşıt yollu ve her yönde 2 şeritlidir; üç kavşak aynı "
         "cadde üzerinde ardışıktır ve aralarında başka sinyal yoktur. K2 merkez kavşaktır: K1 ve K3'ten gelen "
         "akışların ikisi de K2'den geçer, K2 kuyruğu K1/K3 çıkışlarını, K1/K3 sinyal zamanlaması da K2'ye varışları "
         "etkiler (ofsetler yeşil dalga için birlikte ayarlanmıştır). MEC'in iki yanındaki paralel sokaklar "
         "(ör. Harmanlık Sk. ızgarası, Gökçe Sk.) alternatif güzergâh sağlar.\n")

for k in [x for x in ay["kavsaklar"] if x.startswith("K")]:
    tls = net.getTLS(k)
    dugum = net.getNode(ay["kavsaklar"][k]["dugum"])
    s.append(f"## {k} — {ay['kavsaklar'][k]['ad']}\n")
    s.append(f"- SUMO kavşak kimliği: `{dugum.getID()}`  \n- Trafik ışığı kimliği: `{k}` (program `{ay['sinyal']['program_kimligi']}`)\n")
    s.append("**Giriş yolları**\n\n| Kenar | Cadde | Şerit | Uzunluk (m) | Hız (km/sa) |\n|---|---|---|---|---|")
    for e in sorted({c[0].getEdge() for c in tls.getConnections()}, key=lambda e: e.getID()):
        s.append(f"| `{e.getID()}` | {kenar_ad(e)} | {e.getLaneNumber()} | {e.getLength():.0f} | {e.getSpeed() * 3.6:.0f} |")
    s.append("\n**Çıkış yolları**\n\n| Kenar | Cadde | Şerit |\n|---|---|---|")
    for e in sorted({c[1].getEdge() for c in tls.getConnections()}, key=lambda e: e.getID()):
        s.append(f"| `{e.getID()}` | {kenar_ad(e)} | {e.getLaneNumber()} |")
    s.append("\n**Sinyal bağlantıları (linkIndex → durum dizisindeki karakter sırası)**\n\n"
             "| # | Giriş şeridi | Yön | Çıkış |\n|---|---|---|---|")
    for gelen, giden, li in sorted(tls.getConnections(), key=lambda c: c[2]):
        yon = next((c.getDirection() for c in gelen.getOutgoing() if c.getToLane() == giden), "?")
        s.append(f"| {li} | `{gelen.getID()}` ({kenar_ad(gelen.getEdge())}) | {YON.get(yon, yon)} | {kenar_ad(giden.getEdge())} |")
    s.append("\n**Sabit zamanlı plan**\n\n| Faz | Süre (s) | Durum | Açıklama |\n|---|---|---|---|")
    for i, f in enumerate(fazlari_genislet(k, ay["sinyal"]["planlar"][k], len(tls.getConnections()))):
        s.append(f"| {i} | {f['sure']} | `{f['durum']}` | {f['ad']} |")
    s.append("")

yol = tam_yol("haritalar/secilen_bolge/harita_bilgisi.md")
with open(yol, "w", encoding="utf-8") as f:
    f.write("\n".join(s) + "\n")
print("Yazıldı:", yol)
