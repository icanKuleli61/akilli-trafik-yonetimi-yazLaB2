"""Grafana panosunu (docker/grafana/panolar/trafik_canli.json) proje ayarlarından üretir.

    python betikler/grafana_pano_uret.py

Pano JSON'u elle de düzenlenebilir, ama eşikler / pencereler / kavşaklar değişince bu betikle yeniden üretmek
daha güvenlidir (değerler ayarlar/ klasöründen okunur). Grafana dosyayı 30 s içinde kendiliğinden yeniden yükler.
SUMO gerekmez.

Pano (PDF §7: en az üç kavşağın anlık durumu, seçili sinyal planı, kuyruk/bekleme göstergeleri, kontrol
değişikliklerinin zaman çizelgesi, uçtan uca gecikme):
  * Üst sıra     koşu bilgisi | K1-K3 yoğunluk düzeyi | K1-K3 aktif sinyal planı | karar özeti ve gecikme
  * İkinci sıra  kavşakların anlık durumu (son 10 s pencere) | veri akışı (kayıt/s, ClickHouse gecikmesi, süreklilik)
  * Grafikler    kuyruk, bekleme, hız, aktif plan ve karar gecikmesi — x ekseni SİMÜLASYON zamanıdır (s)
  * Tablo        plan değişiklikleri (karar servisi)

"Koşu" seçimi: "son" = en son başlayan koşu (pano 5 s'de bir yenilenir; yeni koşu başlayınca kendiliğinden ona geçer).
Grafikler simülasyon zamanıyla çizildiği için Grafana'nın saat aralığı seçicisi bu panoyu etkilemez.
"""
import json
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import ayarlar  # noqa: E402

AY = ayarlar.sozluk()
AD = AY["adaptif"]
KAVSAKLAR = list(AD["kollar"])                    # K1, K2, K3
PENCERELER = AY["spark"]["pencereler_s"]           # 10, 60, 100
KARAR_PENCERE = AD["pencere_s"]
SABIT_PROGRAM = AY["sinyal"]["program_kimligi"]    # sabit_zamanli
ON_EK = AD["program_on_eki"]                       # adaptif_
CIKTI = os.path.join(KOK, "docker", "grafana", "panolar", "trafik_canli.json")

DS = {"type": "grafana-clickhouse-datasource", "uid": "clickhouse"}
KID = "'${kid}'"                                   # seçili koşunun kimliği (gizli değişken)
RENK = {"K1": "#3274D9", "K2": "#FF9830", "K3": "#73BF69"}


def ms(a, b):
    """İki DateTime64 sütunu arasındaki fark (s)."""
    return f"(toUnixTimestamp64Milli({b}) - toUnixTimestamp64Milli({a})) / 1000"


def hedef(sql, ref="A"):
    return {"refId": ref, "datasource": DS, "editorType": "sql", "format": 1, "queryType": "table",
            "rawSql": " ".join(sql.split())}


def kavsak_sutunlari(ifade_k):
    """K1, K2, K3 için ayrı sütunlar: ifade_k('K1') -> 'argMaxIf(..., kavsak = ''K1'') AS K1'."""
    return ", ".join(f"{ifade_k(k)} AS {k}" for k in KAVSAKLAR)


def kavsak_renkleri():
    return [{"matcher": {"id": "byName", "options": k},
             "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": RENK[k]}}]} for k in KAVSAKLAR]


def panel(pid, tip, baslik, x, y, w, h, sql, aciklama="", alan=None, secenek=None, ust=None):
    p = {"id": pid, "type": tip, "title": baslik, "description": aciklama, "datasource": DS,
         "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": [hedef(sql)],
         "fieldConfig": {"defaults": alan or {}, "overrides": ust or []}, "options": secenek or {}}
    return p


def stat_secenek(renk_modu="background", yon="horizontal", metin="auto"):
    return {"reduceOptions": {"values": False, "calcs": ["lastNotNull"], "fields": "/.*/"},
            "orientation": yon, "colorMode": renk_modu, "graphMode": "none", "justifyMode": "center",
            "textMode": metin, "wideLayout": True, "showPercentChange": False}


ORTAK_CIZGI = {"drawStyle": "line", "lineWidth": 2, "fillOpacity": 8, "showPoints": "never", "spanNulls": True,
               "axisPlacement": "auto"}
SANIYE = "suffix: s"   # Grafana'nın "s" birimi 90 s'yi "1.5 mins" yapar; düz saniye göstermek için


def trend(pid, baslik, x, y, w, h, sql, birim="", aciklama="", adim=False, ust=None, min_=None, alan_ek=None):
    alan = {"unit": birim, "color": {"mode": "palette-classic"},
            "custom": {**ORTAK_CIZGI, "lineInterpolation": "stepAfter" if adim else "smooth"}}
    alan.update(alan_ek or {})
    y_ust = [{"matcher": {"id": "byRegexp", "options": "^(?!zaman_s$).*"},
              "properties": [{"id": "min", "value": min_}]}] if min_ is not None else []
    return panel(pid, "trend", baslik, x, y, w, h, sql, aciklama, alan,
                 {"xField": "zaman_s", "legend": {"showLegend": True, "displayMode": "list", "placement": "bottom"},
                  "tooltip": {"mode": "multi", "sort": "none"}},
                 y_ust + (ust or []) + kavsak_renkleri() + [{"matcher": {"id": "byName", "options": "zaman_s"},
                                                    "properties": [{"id": "displayName",
                                                                    "value": "Simülasyon zamanı (s)"},
                                                                   {"id": "unit", "value": "none"},
                                                                   {"id": "decimals", "value": 0}]}])


def pano():
    esik_metni = ", ".join(f"{k}: orta ≥ {AD['esikler'][k]['orta']}, yüksek ≥ {AD['esikler'][k]['yuksek']}"
                           for k in KAVSAKLAR)
    plan_ifadesi = (f"multiIf(program = '{ON_EK}B', 'B', program = '{ON_EK}C', 'C', "
                    f"program IN ('{ON_EK}A', '{SABIT_PROGRAM}') AND kontrol = 'adaptif', 'A', "
                    f"program = '{SABIT_PROGRAM}', 'Sabit', program)")
    paneller = []

    # ---------------------------------------------------------------- 1. sıra: özet kutuları
    paneller.append(panel(
        1, "stat", "Koşu", 0, 0, 6, 5,
        f"SELECT any(senaryo) AS Senaryo, any(kontrol) AS Kontrol, any(tohum) AS Tohum, "
        f"max(zaman_s) AS `Sim. zamanı (s)` FROM olcumler WHERE kosu_id = {KID}",
        "Seçili koşu (üstteki 'Koşu' seçimi; 'son' = en son başlayan koşu). Simülasyon 4500 s sürer.",
        {"color": {"mode": "fixed", "fixedColor": "text"}, "decimals": 0},
        stat_secenek("none")))

    duzey_kodu = "multiIf(duzey = 'dusuk', 1, duzey = 'orta', 2, 3)"
    paneller.append(panel(
        2, "stat", "Yoğunluk düzeyi (son karar)", 6, 0, 6, 5,
        f"SELECT {kavsak_sutunlari(lambda k: f'argMaxIf({duzey_kodu}, pencere_baslangic_s, kavsak = {chr(39)}{k}{chr(39)})')} "
        f"FROM kararlar FINAL WHERE kosu_id = {KID}",
        f"Karar servisinin son {KARAR_PENCERE} s penceresindeki düzey (toplam duran araç ortalaması). "
        f"Eşikler (araç) — {esik_metni}. Sabit zamanlı koşularda karar verilmez.",
        {"mappings": [{"type": "value", "options": {
            "0": {"text": "—", "color": "#8e8e8e", "index": 0},
            "1": {"text": "DÜŞÜK", "color": "green", "index": 1},
            "2": {"text": "ORTA", "color": "#FADE2A", "index": 2},
            "3": {"text": "YÜKSEK", "color": "red", "index": 3}}}],
         "color": {"mode": "thresholds"},
         "thresholds": {"mode": "absolute", "steps": [{"color": "#8e8e8e", "value": None}]}},
        stat_secenek()))

    paneller.append(panel(
        3, "stat", "Aktif sinyal planı", 12, 0, 6, 5,
        f"SELECT {kavsak_sutunlari(lambda k: f'argMaxIf(p, zaman_s, kavsak = {chr(39)}{k}{chr(39)})')} "
        f"FROM (SELECT kavsak, zaman_s, {plan_ifadesi} AS p FROM olcumler WHERE kosu_id = {KID})",
        "SUMO'daki anlık sinyal programı. A = baz plan (sabit zamanlı ile aynı süreler), "
        "B = ana cadde (Milli Egemenlik Cd.) ağırlıklı, C = yan kollar ağırlıklı. Sabit = sabit zamanlı koşu.",
        {"mappings": [{"type": "value", "options": {
            "A": {"text": "A", "color": "#5794F2", "index": 0},
            "B": {"text": "B", "color": "#B877D9", "index": 1},
            "C": {"text": "C", "color": "#FF9830", "index": 2},
            "Sabit": {"text": "Sabit", "color": "#8e8e8e", "index": 3}}}],
         "color": {"mode": "thresholds"},
         "thresholds": {"mode": "absolute", "steps": [{"color": "#8e8e8e", "value": None}]}},
        stat_secenek()))

    paneller.append(panel(
        4, "stat", "Karar zinciri", 18, 0, 6, 5,
        f"SELECT countIf(plan_degisimi) AS `Plan değişikliği`, count() AS Karar, "
        f"round(avg({ms('son_kayit_zamani', 'karar_zamani')}), 2) AS `Ölçüm → karar ort.`, "
        f"round(quantile(0.95)({ms('son_kayit_zamani', 'karar_zamani')}), 2) AS `p95` "
        f"FROM kararlar FINAL WHERE kosu_id = {KID}",
        "Karar servisinin bu koşudaki karar sayısı ve plan değişiklikleri. Gecikme: penceredeki en yeni ölçümün "
        "SUMO'da yazılmasından kararın verilmesine kadar geçen gerçek süre (s).",
        {"color": {"mode": "fixed", "fixedColor": "text"}, "decimals": 2},
        stat_secenek("none"),
        [{"matcher": {"id": "byRegexp", "options": ".*(ort|p95).*"},
          "properties": [{"id": "unit", "value": "s"}]},
         {"matcher": {"id": "byRegexp", "options": "Plan değişikliği|Karar"},
          "properties": [{"id": "decimals", "value": 0}]}]))

    # ---------------------------------------------------------------- 2. sıra: anlık durum + veri akışı
    son = "argMax({a}, pencere_baslangic_s)"
    paneller.append(panel(
        5, "table", f"Kavşakların anlık durumu (son {PENCERELER[0]} s pencere, Spark)", 0, 5, 12, 6,
        f"SELECT kavsak AS `Kavşak`, {son.format(a='ort_kuyruk_arac')} AS `Kuyruk (araç)`, "
        f"{son.format(a='maks_kuyruk_m')} AS `Maks. kuyruk (m)`, {son.format(a='ort_bekleme_s')} AS `Bekleme (s)`, "
        f"{son.format(a='ort_hiz_ms * 3.6')} AS `Hız (km/sa)` "
        f"FROM gostergeler FINAL WHERE kosu_id = {KID} AND pencere_s = {PENCERELER[0]} GROUP BY kavsak ORDER BY kavsak",
        "Spark Structured Streaming'in kavşak bazında son pencere göstergeleri (giriş şeritlerindeki 150 m E2 "
        "detektörleri). Kuyruk = duran araç sayısı.",
        {"decimals": 1, "custom": {"align": "center", "minWidth": 50, "cellOptions": {"type": "auto"}}},
        {"showHeader": True, "cellHeight": "md"},
        [{"matcher": {"id": "byName", "options": "Kuyruk (araç)"},
          "properties": [{"id": "custom.cellOptions", "value": {"type": "color-background", "mode": "gradient"}},
                         {"id": "color", "value": {"mode": "continuous-GrYlRd"}},
                         {"id": "min", "value": 0}, {"id": "max", "value": 60}]},
         {"matcher": {"id": "byName", "options": "Bekleme (s)"},
          "properties": [{"id": "custom.cellOptions", "value": {"type": "color-background", "mode": "gradient"}},
                         {"id": "color", "value": {"mode": "continuous-GrYlRd"}},
                         {"id": "min", "value": 0}, {"id": "max", "value": 90}]}]))

    paneller.append(panel(
        6, "stat", "Veri akışı", 12, 5, 12, 6,
        f"SELECT count() AS `Ölçüm kaydı`, "
        f"round(count() / greatest(dateDiff('millisecond', min(duvar_zamani), max(duvar_zamani)) / 1000, 0.001)) "
        f"AS `İşlenen kayıt/s`, round(avg({ms('duvar_zamani', 'eklenme')}), 2) AS `SUMO → ClickHouse ort.`, "
        f"round((toUnixTimestamp64Milli(now64(3)) - toUnixTimestamp64Milli(max(eklenme))) / 1000) "
        f"AS `Son kayıttan beri`, (SELECT count() FROM hatalar) AS `Hatalı mesaj` "
        f"FROM olcumler WHERE kosu_id = {KID}",
        "SUMO'nun ürettiği ölçüm kayıtları (Kafka → ClickHouse). İşlenen kayıt/s: koşu boyunca saniyede kaydedilen "
        "ölçüm. SUMO → ClickHouse: bir ölçümün SUMO'da yazılmasından tabloya girmesine kadar geçen süre. "
        "Son kayıttan beri: koşu sürerken birkaç saniyeyi geçmemeli (veri akışının sürekliliği). "
        "Hatalı mesaj: çözülemeyip hatalar tablosuna yazılan mesajlar (bütün koşular).",
        {"color": {"mode": "fixed", "fixedColor": "text"}, "decimals": 0},
        stat_secenek("none"),
        [{"matcher": {"id": "byName", "options": "SUMO → ClickHouse ort."},
          "properties": [{"id": "unit", "value": "s"}, {"id": "decimals", "value": 2}]},
         {"matcher": {"id": "byName", "options": "Son kayıttan beri"},
          "properties": [{"id": "unit", "value": "s"}]},
         {"matcher": {"id": "byName", "options": "Hatalı mesaj"},
          "properties": [{"id": "color", "value": {"mode": "thresholds"}},
                         {"id": "thresholds", "value": {"mode": "absolute", "steps": [
                             {"color": "green", "value": None}, {"color": "red", "value": 1}]}}]}]))

    # ---------------------------------------------------------------- grafikler (x = simülasyon zamanı)
    def gosterge_sorgu(ifade):
        return (f"SELECT pencere_bitis_s AS zaman_s, "
                f"{kavsak_sutunlari(lambda k: f'maxIf({ifade}, kavsak = {chr(39)}{k}{chr(39)})')} "
                f"FROM gostergeler FINAL WHERE kosu_id = {KID} AND pencere_s = ${{pencere}} "
                f"GROUP BY zaman_s ORDER BY zaman_s")

    paneller.append(trend(7, "Kuyruk — duran araç (ortalama)", 0, 11, 12, 9, gosterge_sorgu("ort_kuyruk_arac"),
                          "none", "Kavşağın bütün giriş şeritlerinde duran araç sayısı, seçili pencere "
                          "uzunluğunda ortalama (Spark).", min_=0))
    paneller.append(trend(8, "Ortalama bekleme süresi (s)", 12, 11, 12, 9, gosterge_sorgu("ort_bekleme_s"), SANIYE,
                          "Detektör alanındaki araçların kesintisiz bekleme süresi, araç sayısıyla ağırlıklı "
                          "ortalama (Spark).", min_=0))

    kod = (f"multiIf(program = '{ON_EK}B', 1, program = '{ON_EK}C', 2, 0)")
    kaydir = {k: i * 0.06 for i, k in enumerate(KAVSAKLAR)}
    paneller.append(trend(
        9, "Aktif sinyal planı (zaman çizelgesi)", 0, 20, 12, 9,
        f"SELECT zaman_s, "
        f"{kavsak_sutunlari(lambda k: f'anyIf({kod} + {kaydir[k]}, kavsak = {chr(39)}{k}{chr(39)})')} "
        f"FROM olcumler WHERE kosu_id = {KID} GROUP BY zaman_s ORDER BY zaman_s",
        "none", "Her kavşağın SUMO'daki sinyal planı (kontrol değişikliklerinin zaman çizelgesi). Çizgiler üst üste "
        "binmesin diye K2 ve K3 biraz yukarı kaydırıldı. Sabit zamanlı koşuda hepsi A'dır.", adim=True,
        alan_ek={"custom": {**ORTAK_CIZGI, "lineInterpolation": "stepAfter",
                                                       "fillOpacity": 0}},
        ust=[{"matcher": {"id": "byName", "options": k}, "properties": [
            {"id": "min", "value": -0.3}, {"id": "max", "value": 2.4}, {"id": "decimals", "value": 0},
            {"id": "mappings", "value": [
            {"type": "range", "options": {"from": -0.5, "to": 0.5, "result": {"text": "A"}}},
            {"type": "range", "options": {"from": 0.5, "to": 1.5, "result": {"text": "B"}}},
            {"type": "range", "options": {"from": 1.5, "to": 2.5, "result": {"text": "C"}}}]}]}
             for k in KAVSAKLAR]))
    paneller.append(trend(10, "Ortalama hız (km/sa)", 12, 20, 12, 9, gosterge_sorgu("ort_hiz_ms * 3.6"),
                          "velocitykmh", "Detektör alanındaki araçların ortalama hızı (Spark).", min_=0))

    paneller.append(panel(
        11, "table", "Plan değişiklikleri (karar servisi)", 0, 29, 12, 9,
        f"SELECT pencere_bitis_s AS `Karar (sim. s)`, kavsak AS `Kavşak`, "
        f"concat(etkin_plan, ' → ', hedef_plan) AS `Plan`, duzey AS `Düzey`, ana_kuyruk AS `Ana kuyruk`, "
        f"yan_kuyruk AS `Yan kuyruk`, round({ms('son_kayit_zamani', 'karar_zamani')}, 2) AS `Gecikme (s)` "
        f"FROM kararlar FINAL WHERE kosu_id = {KID} AND plan_degisimi ORDER BY pencere_bitis_s DESC, kavsak",
        f"Karar servisinin plan değiştirdiği pencereler (en yeni üstte). Yeni plan SUMO'da bir sonraki döngü "
        f"başında uygulanır. Kural: '{'yüksek'}' {AD['ardisik_pencere']} pencere üst üste → B (ana kol kuyruğu "
        f"fazla) ya da C (yan kol fazla); 'düşük' {AD['ardisik_pencere']} pencere → A; iki değişiklik arası en az "
        f"{AD['min_kontrol_araligi_s']} s.",
        {"decimals": 1, "custom": {"align": "center", "minWidth": 50}},
        {"showHeader": True, "cellHeight": "sm"},
        [{"matcher": {"id": "byName", "options": "Karar (sim. s)"},
          "properties": [{"id": "decimals", "value": 0}]},
         {"matcher": {"id": "byName", "options": "Gecikme (s)"},
          "properties": [{"id": "decimals", "value": 2}]}]))

    paneller.append(trend(
        12, "Karar zinciri gecikmesi (s, gerçek zaman)", 12, 29, 12, 9,
        f"SELECT pencere_bitis_s AS zaman_s, "
        f"avg({ms('son_kayit_zamani', 'gosterge_zamani')}) AS `SUMO → Spark`, "
        f"avg({ms('gosterge_zamani', 'karar_zamani')}) AS `Spark → karar`, "
        f"avg({ms('son_kayit_zamani', 'karar_zamani')}) AS `Uçtan uca (ölçüm → karar)` "
        f"FROM kararlar FINAL WHERE kosu_id = {KID} GROUP BY zaman_s ORDER BY zaman_s",
        SANIYE, "Her karar penceresinde (üç kavşağın ortalaması) gecikmenin parçaları: ölçümün SUMO'da yazılması → "
        "Spark göstergesi → karar servisinin kararı. Kararın SUMO'ya ulaşması ~0.01 s ekler.", min_=0))

    # ---------------------------------------------------------------- değişkenler
    kosu_listesi = ("SELECT k FROM (SELECT 'son' AS k, toDateTime64('2100-01-01 00:00:00', 3) AS z UNION ALL "
                    "SELECT kosu_id, max(zaman) FROM kosular GROUP BY kosu_id) ORDER BY z DESC LIMIT 101")
    secilen = ("SELECT if('${kosu}' = 'son', (SELECT kosu_id FROM kosular WHERE olay = 'kosu_basladi' "
               "ORDER BY zaman DESC LIMIT 1), '${kosu}')")

    def degisken(ad, etiket, sql, gizli=False, varsayilan=None):
        d = {"name": ad, "label": etiket, "type": "query", "datasource": DS, "refresh": 2, "sort": 0,
             "query": {"editorType": "sql", "rawSql": sql, "format": 1, "queryType": "table"},
             "definition": sql, "hide": 2 if gizli else 0, "includeAll": False, "multi": False}
        if varsayilan:
            d["current"] = {"text": varsayilan, "value": varsayilan}
        return d

    pencere_var = {"name": "pencere", "label": "Grafik penceresi (s)", "type": "custom",
                   "query": ",".join(str(p) for p in PENCERELER),
                   "current": {"text": str(PENCERELER[1]), "value": str(PENCERELER[1])},
                   "options": [{"text": str(p), "value": str(p), "selected": p == PENCERELER[1]} for p in PENCERELER],
                   "hide": 0, "includeAll": False, "multi": False}

    return {
        "uid": "trafik-canli", "title": "Adaptif Trafik Sinyal Kontrolü — Canlı İzleme",
        "description": "SUMO → Kafka → Spark → karar servisi → ClickHouse. betikler/grafana_pano_uret.py ile üretilir.",
        "tags": ["trafik", "sumo", "kafka", "spark", "clickhouse"],
        "editable": True, "graphTooltip": 1, "refresh": "5s", "schemaVersion": 41, "version": 1,
        "time": {"from": "now-15m", "to": "now"}, "timepicker": {"refresh_intervals": ["2s", "5s", "10s", "30s"]},
        "timezone": "browser",
        "templating": {"list": [degisken("kosu", "Koşu", kosu_listesi, varsayilan="son"),
                                degisken("kid", "Seçili koşu", secilen, gizli=True),
                                pencere_var]},
        "annotations": {"list": []},
        "panels": paneller,
    }


def main():
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pano(), f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"Pano yazıldı: {os.path.relpath(CIKTI, KOK)} ({len(pano()['panels'])} panel)")


if __name__ == "__main__":
    main()
