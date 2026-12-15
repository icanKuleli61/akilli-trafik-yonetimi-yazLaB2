"""ClickHouse'a yazılan verilerin özeti (izleme ve test aracı). Ayarlar: ayarlar/clickhouse_ayarlari.py

Örnekler:
  python betikler/clickhouse_ozet.py                   # tablolar, son 5 koşu, gecikme, hatalar
  python betikler/clickhouse_ozet.py --son 10          # son 10 koşu
  python betikler/clickhouse_ozet.py --kosu-id S2_adaptif_t42_20261213T211002
  python betikler/clickhouse_ozet.py --sorgu "SELECT kavsak, count() FROM olcumler GROUP BY kavsak"

ClickHouse, Kafka topic'lerini kendisi okur (docker/clickhouse/init/01_tablolar.sh); bu betik yalnızca sorgular
(HTTP, ek kütüphane gerekmez). SUMO gerekmez.
"""
import argparse
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # proje kökü (ayarlar)
for _akis in (sys.stdout, sys.stderr):
    try:
        _akis.reconfigure(encoding="utf-8")
    except Exception:
        pass

import ayarlar  # noqa: E402

AY = ayarlar.sozluk()
CH = AY["clickhouse"]


def sorgu(sql, bicim="PrettyCompactMonoBlock"):
    """SQL'i ClickHouse HTTP arayüzüne gönderir, metin sonucu döndürür."""
    parametre = urllib.parse.urlencode({"database": CH["veritabani"], "default_format": bicim})
    istek = urllib.request.Request(f"{CH['url']}/?{parametre}", data=sql.encode("utf-8"), method="POST",
                                   headers={"X-ClickHouse-User": CH["kullanici"], "X-ClickHouse-Key": CH["sifre"]})
    try:
        with urllib.request.urlopen(istek, timeout=CH["zaman_asimi_s"]) as y:
            return y.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"ClickHouse sorgu hatası: {e.read().decode('utf-8', 'replace')[:800]}")
    except (urllib.error.URLError, OSError) as e:
        raise SystemExit(f"ClickHouse'a ulaşılamadı ({CH['url']}): {e}\n"
                         "Servis çalışıyor mu? docker compose ps  (clickhouse 'healthy' olmalı)")


def bolum(baslik, sql):
    print(f"\n== {baslik}")
    print(sorgu(sql).rstrip() or "  (kayıt yok)")


def topic_denetimi():
    """ClickHouse'un okuduğu topic'ler kafka_ayarlari.py'dekilerle aynı mı?"""
    satirlar = sorgu("SELECT name, engine_full FROM system.tables WHERE database = currentDatabase() "
                     "AND engine = 'Kafka' ORDER BY name", "TabSeparated").strip().splitlines()
    beklenen = {f"kafka_{k}": t["ad"] for k, t in AY["kafka_topicler"].items()}
    sorun = []
    for tablo, ad in beklenen.items():
        satir = next((s for s in satirlar if s.split("\t", 1)[0] == tablo), None)
        if satir is None:
            sorun.append(f"{tablo} tablosu yok")
        elif f"kafka_topic_list = '{ad}'" not in satir.replace("\\'", "'"):    # TSV tırnakları \' olarak kaçırır
            sorun.append(f"{tablo} '{ad}' topic'ini okumuyor (docker-compose.yml -> clickhouse TOPIC_* ayarları)")
    print("\n== Topic denetimi: " + ("ClickHouse'un okuduğu topic'ler kafka_ayarlari.py ile aynı ✓" if not sorun
                                    else "SORUN: " + "; ".join(sorun)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--son", type=int, default=5, help="en son kaç koşu gösterilsin (varsayılan 5)")
    p.add_argument("--kosu-id", help="yalnızca bu koşu")
    p.add_argument("--sorgu", help="serbest SQL sorgusu çalıştır ve çık")
    a = p.parse_args()
    if a.sorgu:
        print(sorgu(a.sorgu))
        return

    print(f"ClickHouse {CH['url']} / veritabanı {CH['veritabani']}: " + sorgu("SELECT version()", "TabSeparated").strip())
    topic_denetimi()
    bolum("Tablolardaki satır sayıları", """
        SELECT 'olcumler' AS tablo, count() AS satir, uniqExact(kosu_id) AS kosu FROM olcumler
        UNION ALL SELECT 'gostergeler', count(), uniqExact(kosu_id) FROM gostergeler FINAL
        UNION ALL SELECT 'kararlar', count(), uniqExact(kosu_id) FROM kararlar FINAL
        UNION ALL SELECT 'kosular', count(), uniqExact(kosu_id) FROM kosular FINAL
        UNION ALL SELECT 'hatalar', count(), 0 FROM hatalar""")

    kosular = (f"SELECT '{a.kosu_id}' AS kosu_id" if a.kosu_id else
               f"SELECT kosu_id FROM olcumler WHERE kontrol != 'yuk_testi' GROUP BY kosu_id "
               f"ORDER BY max(duvar_zamani) DESC LIMIT {a.son}")   # yük testi (performans.py yuk) hariç
    bolum(f"Koşular ({'seçilen' if a.kosu_id else f'en son {a.son}'}): ölçüm, gösterge, karar sayıları", f"""
        WITH secilen AS ({kosular}),
        o AS (SELECT kosu_id, any(senaryo) AS sen, any(kontrol) AS kontrol, any(tohum) AS tohum, count() AS olcum,
                     max(zaman_s) AS sim_son_s,
                     round(count() / greatest(dateDiff('millisecond', min(duvar_zamani), max(duvar_zamani)) / 1000, 0.001))
                         AS uretim_kayit_s,
                     max(duvar_zamani) AS son_olcum
              FROM olcumler WHERE kosu_id IN secilen GROUP BY kosu_id),
        g AS (SELECT kosu_id, count() AS gosterge FROM gostergeler FINAL WHERE kosu_id IN secilen GROUP BY kosu_id),
        k AS (SELECT kosu_id, count() AS karar, countIf(plan_degisimi) AS plan_degisimi
              FROM kararlar FINAL WHERE kosu_id IN secilen GROUP BY kosu_id)
        SELECT o.kosu_id, sen, kontrol, tohum, olcum, sim_son_s, uretim_kayit_s, gosterge, karar, plan_degisimi
        FROM o LEFT JOIN g USING kosu_id LEFT JOIN k USING kosu_id
        ORDER BY son_olcum DESC""")

    bolum("Karar zinciri gecikmesi (s, duvar saati): SUMO ölçümü -> Spark göstergesi -> karar", f"""
        WITH secilen AS ({kosular})
        SELECT kosu_id, count() AS karar,
               round(avg(toUnixTimestamp64Milli(gosterge_zamani) - toUnixTimestamp64Milli(son_kayit_zamani)) / 1000, 3)
                   AS sumo_spark_ort,
               round(avg(toUnixTimestamp64Milli(karar_zamani) - toUnixTimestamp64Milli(gosterge_zamani)) / 1000, 3)
                   AS spark_karar_ort,
               round(avg(toUnixTimestamp64Milli(karar_zamani) - toUnixTimestamp64Milli(son_kayit_zamani)) / 1000, 3)
                   AS uctan_uca_ort,
               round(quantile(0.95)(toUnixTimestamp64Milli(karar_zamani) - toUnixTimestamp64Milli(son_kayit_zamani))
                     / 1000, 3) AS uctan_uca_p95
        FROM kararlar FINAL WHERE kosu_id IN secilen GROUP BY kosu_id ORDER BY max(karar_zamani) DESC""")

    bolum("ClickHouse'a yazılma gecikmesi (s): ölçümün SUMO'da yazılması -> ClickHouse tablosu", f"""
        WITH secilen AS ({kosular})
        SELECT kosu_id,
               round(avg(toUnixTimestamp64Milli(eklenme) - toUnixTimestamp64Milli(duvar_zamani)) / 1000, 3) AS ort,
               round(quantile(0.95)(toUnixTimestamp64Milli(eklenme) - toUnixTimestamp64Milli(duvar_zamani)) / 1000, 3)
                   AS p95,
               round(max(toUnixTimestamp64Milli(eklenme) - toUnixTimestamp64Milli(duvar_zamani)) / 1000, 3) AS maks
        FROM olcumler WHERE kosu_id IN secilen GROUP BY kosu_id ORDER BY max(duvar_zamani) DESC""")
    print("   (Not: ClickHouse çalışmıyorken yapılan koşular sonradan içe aktarılır; onların gecikmesi büyük görünür.)")

    bolum("Hatalı mesajlar (son 5)", "SELECT kaynak, eklenme, substring(hata, 1, 80) AS hata FROM hatalar "
                                     "ORDER BY eklenme DESC LIMIT 5")


if __name__ == "__main__":
    main()
