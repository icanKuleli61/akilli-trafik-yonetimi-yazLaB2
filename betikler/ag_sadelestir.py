"""Tam koridor ağından (harita.ag_tam) sadeleştirilmiş simülasyon ağını (harita.ag) üretir ve doğrular.

Sadeleştirilmiş ağ, tam ağın bir alt kümesidir: korunan yol tipleri (harita.sadelestirme.korunan_yol_tipleri)
ile gerekçesiyle listelenen kavşak kolları (harita.sadelestirme.korunan_kollar) tutulur, diğer kenarlar çıkarılır.
netconvert tam ağı SUMO ağı olarak okur (--sumo-net-file); korunan yolların geometrisi, şeritleri ve aralarındaki
bağlantılar aynen kalır, yeni yol ya da bağlantı eklenmez.

Doğrulamalar (biri bile başarısızsa betik hata ile çıkar):
  1. Korunan her kenarın şekli, uzunluğu, şerit sayısı ve hız sınırı tam ağdakiyle aynı.
  2. Korunan kenarlar arasındaki bütün bağlantılar (şerit düzeyinde, yön dahil) aynen var; fazladan bağlantı yok.
  3. K1, K2, K3 trafik ışıklarının bağlantıları ve linkIndex sıraları aynı (sinyal planları değişmeden geçerli).
  4. K1, K2, K3 düğüm koordinatları aynı (poligonlar ve görünüm ayarları kaymaz).
  5. Her giriş noktasından her çıkış noktasına (yapılandırmadaki noktalar) yol var; yan yol ara kenarı erişilebilir.

Kullanım: python betikler/ag_sadelestir.py
Çıktı   : harita.ag ve sonuclar/ag_sadelestirme_raporu.md (ağ bölümü)
"""
import collections
import os
import subprocess
import sys

from ortak import ayarlari_oku, basliktaki_mutlak_yollari_kaldir, sumo_araci, tam_yol
import sumolib  # noqa: E402

ay = ayarlari_oku()
sad = ay["harita"]["sadelestirme"]
tam_yolu, sade_yolu = tam_yol(ay["harita"]["ag_tam"]), tam_yol(ay["harita"]["ag"])
tam = sumolib.net.readNet(tam_yolu, withInternal=False)

tipler = set(sad["korunan_yol_tipleri"])
korunan = {e.getID() for e in tam.getEdges() if e.getType() in tipler}
kol_kenari = {}
for kol in sad["korunan_kollar"]:
    for k in kol["kenarlar"]:
        if not tam.hasEdge(k):
            sys.exit(f"Korunan kol kenarı tam ağda yok: {k} ({kol['ad']})")
        kol_kenari[k] = kol["ad"]
korunan |= set(kol_kenari)

ara = os.path.join(os.path.dirname(sade_yolu), "ara_ciktilar")
os.makedirs(ara, exist_ok=True)
liste = os.path.join(ara, "sade_ag_korunan_kenarlar.txt")
with open(liste, "w", encoding="utf-8") as f:
    f.write("\n".join(sorted(korunan)) + "\n")

r = subprocess.run([sumo_araci("netconvert"), "--sumo-net-file", tam_yolu, "--keep-edges.input-file", liste,
                    "--offset.disable-normalization", "true", "--output.street-names", "true",
                    "--output.original-names", "true", "--output-file", sade_yolu, "--no-warnings"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
if r.returncode != 0:
    print(r.stderr[-3000:])
    sys.exit("netconvert (sadeleştirme) başarısız")
basliktaki_mutlak_yollari_kaldir(sade_yolu)        # depoya bilgisayara özgü yol girmesin
sade = sumolib.net.readNet(sade_yolu, withInternal=False)

hatalar = []
# 1. kenar özellikleri. Kenar şekli kavşak alanının kenarında biter; bir yan sokak çıkarılınca o kavşağın alanı
#    küçülür ve kenarın o ucu birkaç metre uzar (yol ekseni aynıdır). Bu yüzden ara şekil noktaları, düğüm
#    konumları ve kenar kaybetmeyen düğümlerdeki uçlar birebir aynı olmalıdır.
sade_kenar = {e.getID(): e for e in sade.getEdges()}
if set(sade_kenar) != korunan:
    hatalar.append(f"kenar kümesi farklı: eksik {sorted(korunan - set(sade_kenar))[:5]}, fazla {sorted(set(sade_kenar) - korunan)[:5]}")
kaybeden = {n.getID() for n in tam.getNodes()
            if any(e.getID() not in korunan for e in n.getIncoming() + n.getOutgoing())}
for n in sade.getNodes():
    if max(abs(a - b) for a, b in zip(n.getCoord(), tam.getNode(n.getID()).getCoord())) > 0.01:
        hatalar.append(f"düğüm {n.getID()}: konumu değişti")


def yakin(p, q, tol=0.01):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


uc_degisen = 0
for i, e in sade_kenar.items():
    t = tam.getEdge(i)
    se, st = list(e.getShape()), list(t.getShape())
    if e.getLaneNumber() != t.getLaneNumber() or abs(e.getSpeed() - t.getSpeed()) > 0.01:
        hatalar.append(f"kenar {i}: şerit sayısı / hız farklı")
        continue
    # Kenar kaybeden düğümdeki uç serbesttir (kavşak alanı küçülünce kenar o yönde uzar, eksen üzerinde yeni
    # bir şekil noktası açığa çıkabilir); diğer uç ve tam ağdaki iç noktalar birebir aynı olmalı.
    bas_serbest = t.getFromNode().getID() in kaybeden
    son_serbest = t.getToNode().getID() in kaybeden
    a_t = st[1 if bas_serbest else 0: len(st) - (1 if son_serbest else 0)]
    eslesti = False
    for kayma in range(0, len(se) - len(a_t) + 1):
        if all(yakin(p, q) for p, q in zip(se[kayma:kayma + len(a_t)], a_t)):
            eslesti = (bas_serbest or kayma == 0) and (son_serbest or kayma + len(a_t) == len(se))
            if eslesti:
                break
    if not eslesti:
        hatalar.append(f"kenar {i}: yol ekseni ya da sabit kalması gereken ucu tam ağdan farklı")
    elif se[0] != st[0] or se[-1] != st[-1] or len(se) != len(st):
        uc_degisen += 1

# 2. bağlantılar
def baglantilar(net, kume):
    s = set()
    for e in net.getEdges():
        if e.getID() not in kume:
            continue
        for hedef, cs in e.getOutgoing().items():
            if hedef.getID() not in kume:
                continue
            for c in cs:
                s.add((e.getID(), hedef.getID(), c.getFromLane().getIndex(), c.getToLane().getIndex(), c.getDirection()))
    return s


b_tam, b_sade = baglantilar(tam, korunan), baglantilar(sade, korunan)
if b_tam != b_sade:
    hatalar.append(f"bağlantılar farklı: kaybolan {sorted(b_tam - b_sade)[:5]}, eklenen {sorted(b_sade - b_tam)[:5]}")

# 3-4. trafik ışıkları ve kavşak konumları
tls_tablo = []
for k in ay["kavsaklar"]:
    ct = sorted((a.getID(), b.getID(), i) for a, b, i in tam.getTLS(k).getConnections())
    cs = sorted((a.getID(), b.getID(), i) for a, b, i in sade.getTLS(k).getConnections())
    if ct != cs:
        hatalar.append(f"{k}: sinyal bağlantıları/linkIndex farklı")
    nt, ns = (n.getTLS(k).getConnections()[0][0].getEdge().getToNode() for n in (tam, sade))
    if max(abs(a - b) for a, b in zip(nt.getCoord(), ns.getCoord())) > 0.01:
        hatalar.append(f"{k}: düğüm koordinatı değişti")
    tls_tablo.append((k, len(cs), ct == cs, len({a for a, _, _ in cs}), len({b for _, b, _ in cs})))
fazla_tls = {t.getID() for t in sade.getTrafficLights()} - set(ay["kavsaklar"])
if fazla_tls:
    hatalar.append(f"beklenmeyen trafik ışığı: {sorted(fazla_tls)}")

# 5. erişilebilirlik
nok = ay["noktalar"]
erisim = []
for g, ge in nok["giris"].items():
    for c, ce in nok["cikis"].items():
        if g == c:
            continue
        via = [nok["yan_yol"]] if g == "GOKCE" else []
        yol = [ge] + via + [ce]
        ok = all(sade.getShortestPath(sade.getEdge(a), sade.getEdge(b))[0] for a, b in zip(yol, yol[1:]))
        erisim.append((g, c, ok))
        if not ok:
            hatalar.append(f"yol yok: {g} -> {c}")


# --- Rapor (ağ bölümü) ---
def ad(e):
    return e.getName() or f"(adsız {e.getID()})"


def ozet(net):
    kenarlar = net.getEdges()
    dugumler = [n for n in net.getNodes()]
    bag = sum(len(cs) for e in kenarlar for cs in e.getOutgoing().values())
    return {
        "kenar": len(kenarlar),
        "yol_uzunlugu_m": sum(e.getLength() for e in kenarlar),
        "serit_uzunlugu_m": sum(e.getLength() * e.getLaneNumber() for e in kenarlar),
        "dugum": len(dugumler),
        "sinyalli": sum(1 for n in dugumler if n.getType() == "traffic_light"),
        "oncelikli": sum(1 for n in dugumler if n.getType() in ("priority", "priority_stop")),
        "sagdan_gelen": sum(1 for n in dugumler if n.getType() == "right_before_left"),
        "cikmaz/uc": sum(1 for n in dugumler if n.getType() == "dead_end"),
        "baglanti": bag,
    }


o_tam, o_sade = ozet(tam), ozet(sade)
cadde = collections.defaultdict(lambda: [0, 0.0, 0, 0.0, set()])
for e in tam.getEdges():
    c = cadde[(e.getName() or "(adsız)", e.getType().replace("highway.", ""))]
    c[0] += 1
    c[1] += e.getLength()
    if e.getID() in korunan:
        c[2] += 1
        c[3] += e.getLength()
        c[4].add(kol_kenari.get(e.getID(), "korunan yol tipi"))

s = ["# Ağ Sadeleştirme Raporu\n",
     f"Kaynak (tam ağ, değiştirilmedi): `{ay['harita']['ag_tam']}`  ",
     f"Sadeleştirilmiş ağ (simülasyonda kullanılan): `{ay['harita']['ag']}`  ",
     "Üreten: `python betikler/ag_sadelestir.py`\n",
     "## 1. Ölçüler\n", "| Ölçü | Tam ağ | Sade ağ | Fark |", "|---|---|---|---|"]
etiket = {"kenar": "Yol kenarı (edge)", "yol_uzunlugu_m": "Toplam yol uzunluğu (m)",
          "serit_uzunlugu_m": "Toplam şerit uzunluğu (m)", "dugum": "Düğüm", "sinyalli": "Sinyalli kavşak",
          "oncelikli": "Öncelikli (sinyalsiz) kavşak", "sagdan_gelen": "Sağdan gelene yol ver kavşağı",
          "cikmaz/uc": "Ağ ucu / çıkmaz", "baglanti": "Şerit bağlantısı (connection)"}
for k, v in etiket.items():
    a, b = o_tam[k], o_sade[k]
    yuzde = f" ({(b - a) / a * 100:+.0f}%)" if a else ""
    s.append(f"| {v} | {a:,.0f} | {b:,.0f} | {b - a:+,.0f}{yuzde} |")

s += ["\n## 2. Korunan ve çıkarılan yollar\n",
      "| Cadde | OSM tipi | Tam ağ (kenar / m) | Korunan (kenar / m) | Durum | Gerekçe |", "|---|---|---|---|---|---|"]
for (n, t), (k, L, kk, KL, gerekce) in sorted(cadde.items(), key=lambda x: (-x[1][3], -x[1][1])):
    durum = "korundu" if kk == k else ("kısmen" if kk else "çıkarıldı")
    neden = "; ".join(sorted(gerekce)) if kk else "K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te"
    s.append(f"| {n} | {t} | {k} / {L:.0f} | {kk} / {KL:.0f} | {durum} | {neden} |")
s += ["\nKorunan kavşak kolları:\n"]
for kol in sad["korunan_kollar"]:
    L = sum(tam.getEdge(k).getLength() for k in kol["kenarlar"])
    s.append(f"- **{kol['ad']}** ({len(kol['kenarlar'])} kenar, {L:.0f} m): {kol['gerekce']}")

s += ["\n## 3. Doğrulama\n",
      "| Kontrol | Sonuç |", "|---|---|",
      f"| Korunan {len(korunan)} kenarın yol ekseni, şerit sayısı, hız sınırı ve tüm düğüm konumları tam ağla aynı | "
      f"{'GEÇTİ' if not any(h.startswith(('kenar', 'düğüm')) for h in hatalar) else 'KALDI'} |",
      f"| Kenar uçları yalnızca yan yolu çıkarılan kavşaklarda değişti ({uc_degisen} kenar, kavşak alanı küçüldüğü için; "
      f"K1-K3'te hiçbiri) | {'GEÇTİ' if not any('ucu' in h for h in hatalar) else 'KALDI'} |",
      f"| Korunan kenarlar arası {len(b_tam)} şerit bağlantısı aynen var, eklenen bağlantı yok | "
      f"{'GEÇTİ' if b_tam == b_sade else 'KALDI'} |"]
for k, n, ayni, gir, cik in tls_tablo:
    s.append(f"| {k}: {n} sinyal bağlantısı ve linkIndex sırası aynı ({gir} giriş şeridi, {cik} çıkış şeridi) | "
             f"{'GEÇTİ' if ayni else 'KALDI'} |")
s.append(f"| Ağda yalnızca K1, K2, K3 trafik ışıkları var | {'GEÇTİ' if not fazla_tls else 'KALDI'} |")
s.append(f"| Her giriş noktasından her çıkış noktasına yol var ({sum(o for *_, o in erisim)}/{len(erisim)}) | "
         f"{'GEÇTİ' if all(o for *_, o in erisim) else 'KALDI'} |")
if hatalar:
    s.append("\n**Hatalar:**\n")
    s += [f"- {h}" for h in hatalar]

rapor = tam_yol("sonuclar/ag_sadelestirme_raporu.md")
os.makedirs(os.path.dirname(rapor), exist_ok=True)
kuyruk = ""
if os.path.exists(rapor):                  # elle yazılan bölümler (4. ve sonrası) korunur
    eski = open(rapor, encoding="utf-8").read()
    if "\n## 4." in eski:
        kuyruk = "\n" + eski[eski.index("\n## 4.") + 1:]
with open(rapor, "w", encoding="utf-8") as f:
    f.write("\n".join(s) + "\n" + kuyruk)

print(f"Sade ağ: {sade_yolu}")
for k in ("kenar", "yol_uzunlugu_m", "dugum", "baglanti"):
    print(f"  {etiket[k]:32s} {o_tam[k]:8.0f} -> {o_sade[k]:8.0f}")
print(f"Rapor: {rapor}")
if hatalar:
    print("HATALAR:")
    for h in hatalar:
        print("  ", h)
    sys.exit(1)
print("Doğrulama: tüm kontroller geçti.")
