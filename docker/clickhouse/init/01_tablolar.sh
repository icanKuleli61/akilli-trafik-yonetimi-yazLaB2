#!/bin/bash
# ClickHouse şeması: Kafka topic'lerini doğrudan okuyan tablolar (Kafka motoru + materialized view).
# Bu betik ClickHouse ilk kez (boş veri klasörüyle) başlarken bir kez çalışır (docker-entrypoint-initdb.d).
# Şema değişirse: docker compose rm -sf clickhouse && docker volume rm <proje>_clickhouse-veri && docker compose up -d
#
# Her topic için üç nesne:
#   kafka_<ad>   Kafka motoru: topic'i okur (kendi tüketici grubuyla), veri saklamaz
#   <ad>         asıl tablo (MergeTree): veriler burada kalıcıdır, Grafana buradan okur
#   mv_<ad>      materialized view: kafka_<ad> -> <ad> (her okunan mesaj partisi otomatik aktarılır)
# Çözülemeyen mesajlar atılmaz, `hatalar` tablosuna yazılır (kafka_handle_error_mode = 'stream').
#
# Bağlantı ve topic adları docker-compose.yml'den ortam değişkeni olarak gelir (ayarlar/kafka_ayarlari.py ile aynı).
set -euo pipefail

DB="${CLICKHOUSE_DB:-trafik}"
KAFKA="${KAFKA_SUNUCU:-kafka:29092}"
T_OLCUM="${TOPIC_OLCUMLER:-trafik.olcumler}"
T_GOSTERGE="${TOPIC_GOSTERGELER:-trafik.gostergeler}"
T_KARAR="${TOPIC_KARARLAR:-trafik.kararlar}"
T_KOSU="${TOPIC_KOSULAR:-trafik.kosular}"
FLUSH_MS="${KAFKA_FLUSH_MS:-1000}"

# Ortak Kafka motoru ayarları: JSON satırları, bilinmeyen alan atlanır, bozuk mesaj hatalar tablosuna
kafka_ayar() {   # $1 = topic, $2 = tüketici grubu
    echo "kafka_broker_list = '${KAFKA}', kafka_topic_list = '$1', kafka_group_name = '$2',
          kafka_format = 'JSONEachRow', kafka_num_consumers = 1, kafka_flush_interval_ms = ${FLUSH_MS},
          kafka_handle_error_mode = 'stream', input_format_skip_unknown_fields = 1"
}

clickhouse client --user "${CLICKHOUSE_USER}" --password "${CLICKHOUSE_PASSWORD}" --database "${DB}" --multiquery <<SQL

-- =====================================================================================================
-- Hatalı mesajlar (her topic'ten)
-- =====================================================================================================
CREATE TABLE IF NOT EXISTS hatalar (
    kaynak       LowCardinality(String),
    topic        String,
    hata         String,
    ham_mesaj    String,
    eklenme      DateTime64(3) DEFAULT now64(3)
) ENGINE = MergeTree ORDER BY (kaynak, eklenme);

-- =====================================================================================================
-- 1) trafik.olcumler: şerit bazında canlı E2 ölçümleri (betikler/canli_veri.py, her 5 simülasyon saniyesi)
-- =====================================================================================================
CREATE TABLE IF NOT EXISTS kafka_olcumler (
    sema UInt8, kosu_id String, zaman_s Float64, duvar_saati Float64,
    senaryo String, kontrol String, tohum UInt32,
    kavsak String, serit String, kenar String, kol Nullable(String), detektor String,
    program String, faz UInt16,
    arac_sayisi UInt32, duran_arac UInt32, kuyruk_arac UInt32, kuyruk_m Float64,
    ort_hiz_ms Nullable(Float64), doluluk_yuzde Float64, ort_bekleme_s Nullable(Float64)
) ENGINE = Kafka SETTINGS $(kafka_ayar "${T_OLCUM}" clickhouse-olcumler);

CREATE TABLE IF NOT EXISTS olcumler (
    kosu_id      String,
    senaryo      LowCardinality(String),
    kontrol      LowCardinality(String),
    tohum        UInt32,
    zaman_s      Float64                    COMMENT 'simülasyon zamanı (s)',
    duvar_zamani DateTime64(3)              COMMENT 'kaydın SUMO tarafında yazıldığı an',
    kavsak       LowCardinality(String),
    serit        String,
    kenar        String,
    kol          LowCardinality(Nullable(String)),
    detektor     String,
    program      LowCardinality(String),
    faz          UInt16,
    arac_sayisi  UInt32,
    duran_arac   UInt32,
    kuyruk_arac  UInt32,
    kuyruk_m     Float64,
    ort_hiz_ms   Nullable(Float64),
    doluluk_yuzde Float64,
    ort_bekleme_s Nullable(Float64),
    kafka_zamani Nullable(DateTime64(3))    COMMENT 'mesajın Kafka zaman damgası',
    eklenme      DateTime64(3) DEFAULT now64(3) COMMENT 'ClickHouse''a yazıldığı an'
) ENGINE = MergeTree
ORDER BY (kosu_id, kavsak, zaman_s, detektor);

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_olcumler TO olcumler AS
SELECT kosu_id, senaryo, kontrol, tohum, zaman_s, toDateTime64(duvar_saati, 3) AS duvar_zamani,
       kavsak, serit, kenar, kol, detektor, program, faz, arac_sayisi, duran_arac, kuyruk_arac, kuyruk_m,
       ort_hiz_ms, doluluk_yuzde, ort_bekleme_s, _timestamp_ms AS kafka_zamani
FROM kafka_olcumler WHERE length(_error) = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_olcumler_hata TO hatalar AS
SELECT 'olcumler' AS kaynak, _topic AS topic, _error AS hata, _raw_message AS ham_mesaj
FROM kafka_olcumler WHERE length(_error) > 0;

-- =====================================================================================================
-- 2) trafik.gostergeler: Spark'ın kavşak bazında 10 / 60 / 100 s pencere göstergeleri
--    ReplacingMergeTree: Spark en az bir kez yazar; aynı pencere iki kez gelirse birleştirmede tek satır kalır
--    (sorgularda kesin tekillik için FINAL kullanılabilir)
-- =====================================================================================================
CREATE TABLE IF NOT EXISTS kafka_gostergeler (
    sema UInt8, kosu_id String, senaryo String, kontrol String, tohum UInt32, kavsak String,
    pencere_s UInt32, pencere_baslangic_s Float64, pencere_bitis_s Float64,
    ornek_sayisi UInt32, beklenen_ornek UInt32, kayit_sayisi UInt32, detektor_sayisi UInt32,
    kapsam Nullable(Float64),
    ort_arac Nullable(Float64), maks_arac Nullable(Float64),
    ort_kuyruk_arac Nullable(Float64), maks_kuyruk_arac Nullable(Float64),
    ana_ort_kuyruk_arac Nullable(Float64), yan_ort_kuyruk_arac Nullable(Float64), maks_kuyruk_m Nullable(Float64),
    ort_hiz_ms Nullable(Float64), ort_doluluk_yuzde Nullable(Float64), maks_doluluk_yuzde Nullable(Float64),
    ort_bekleme_s Nullable(Float64), program Nullable(String), program_sayisi Nullable(UInt32),
    kapanis String, gec_veya_tekrar_toplam UInt64,
    son_kayit_duvar_saati Nullable(Float64), son_kafka_zamani Nullable(Float64),
    gosterge_duvar_saati Nullable(Float64), gecikme_s Nullable(Float64)
) ENGINE = Kafka SETTINGS $(kafka_ayar "${T_GOSTERGE}" clickhouse-gostergeler);

CREATE TABLE IF NOT EXISTS gostergeler (
    kosu_id      String,
    senaryo      LowCardinality(String),
    kontrol      LowCardinality(String),
    tohum        UInt32,
    kavsak       LowCardinality(String),
    pencere_s    UInt32,
    pencere_baslangic_s Float64,
    pencere_bitis_s     Float64,
    ornek_sayisi UInt32, beklenen_ornek UInt32, kayit_sayisi UInt32, detektor_sayisi UInt32,
    kapsam Nullable(Float64),
    ort_arac Nullable(Float64), maks_arac Nullable(Float64),
    ort_kuyruk_arac Nullable(Float64), maks_kuyruk_arac Nullable(Float64),
    ana_ort_kuyruk_arac Nullable(Float64), yan_ort_kuyruk_arac Nullable(Float64), maks_kuyruk_m Nullable(Float64),
    ort_hiz_ms Nullable(Float64), ort_doluluk_yuzde Nullable(Float64), maks_doluluk_yuzde Nullable(Float64),
    ort_bekleme_s Nullable(Float64),
    program LowCardinality(Nullable(String)), program_sayisi Nullable(UInt32),
    kapanis LowCardinality(String), gec_veya_tekrar_toplam UInt64,
    son_kayit_zamani  Nullable(DateTime64(3)) COMMENT 'penceredeki en yeni ölçümün SUMO tarafında yazıldığı an',
    gosterge_zamani   Nullable(DateTime64(3)) COMMENT 'göstergenin Spark tarafında üretildiği an',
    gecikme_s         Nullable(Float64)       COMMENT 'gosterge_zamani - son_kayit_zamani',
    eklenme           DateTime64(3) DEFAULT now64(3)
) ENGINE = ReplacingMergeTree(eklenme)
ORDER BY (kosu_id, kavsak, pencere_s, pencere_baslangic_s);

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_gostergeler TO gostergeler AS
SELECT kosu_id, senaryo, kontrol, tohum, kavsak, pencere_s, pencere_baslangic_s, pencere_bitis_s,
       ornek_sayisi, beklenen_ornek, kayit_sayisi, detektor_sayisi, kapsam, ort_arac, maks_arac,
       ort_kuyruk_arac, maks_kuyruk_arac, ana_ort_kuyruk_arac, yan_ort_kuyruk_arac, maks_kuyruk_m, ort_hiz_ms,
       ort_doluluk_yuzde, maks_doluluk_yuzde, ort_bekleme_s, program, program_sayisi, kapanis,
       gec_veya_tekrar_toplam,
       toDateTime64(son_kayit_duvar_saati, 3) AS son_kayit_zamani,
       toDateTime64(gosterge_duvar_saati, 3) AS gosterge_zamani, gecikme_s
FROM kafka_gostergeler WHERE length(_error) = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_gostergeler_hata TO hatalar AS
SELECT 'gostergeler' AS kaynak, _topic AS topic, _error AS hata, _raw_message AS ham_mesaj
FROM kafka_gostergeler WHERE length(_error) > 0;

-- =====================================================================================================
-- 3) trafik.kararlar: karar servisinin her 100 s pencere ve kavşak için kararı (betikler/karar_servisi.py)
-- =====================================================================================================
CREATE TABLE IF NOT EXISTS kafka_kararlar (
    sema UInt8, kosu_id String, senaryo String, kontrol String, tohum UInt32, kavsak String,
    pencere_s UInt32, pencere_baslangic_s Float64, pencere_bitis_s Float64,
    ana_kuyruk Float64, yan_kuyruk Float64, toplam_kuyruk Float64, esik_orta Float64, esik_yuksek Float64,
    duzey String, yuksek_sayac UInt32, dusuk_sayac UInt32, etkin_plan String, hedef_plan String, sonuc String,
    plan_degisimi Bool, yeni_plan Nullable(String), kapsam Nullable(Float64),
    son_kayit_duvar_saati Nullable(Float64), gosterge_duvar_saati Nullable(Float64), karar_duvar_saati Float64
) ENGINE = Kafka SETTINGS $(kafka_ayar "${T_KARAR}" clickhouse-kararlar);

CREATE TABLE IF NOT EXISTS kararlar (
    kosu_id      String,
    senaryo      LowCardinality(String),
    kontrol      LowCardinality(String),
    tohum        UInt32,
    kavsak       LowCardinality(String),
    pencere_s    UInt32,
    pencere_baslangic_s Float64,
    pencere_bitis_s     Float64 COMMENT 'karar anı (simülasyon zamanı)',
    ana_kuyruk Float64, yan_kuyruk Float64, toplam_kuyruk Float64, esik_orta Float64, esik_yuksek Float64,
    duzey        LowCardinality(String) COMMENT 'dusuk | orta | yuksek',
    yuksek_sayac UInt32, dusuk_sayac UInt32,
    etkin_plan   LowCardinality(String),
    hedef_plan   LowCardinality(String),
    sonuc        LowCardinality(String) COMMENT 'ayni | degistir | bekle',
    plan_degisimi Bool,
    yeni_plan    LowCardinality(Nullable(String)),
    kapsam       Nullable(Float64),
    son_kayit_zamani Nullable(DateTime64(3)) COMMENT 'penceredeki en yeni ölçümün SUMO tarafında yazıldığı an',
    gosterge_zamani  Nullable(DateTime64(3)) COMMENT 'Spark göstergesinin üretildiği an',
    karar_zamani     DateTime64(3)           COMMENT 'kararın karar servisinde verildiği an',
    eklenme      DateTime64(3) DEFAULT now64(3)
) ENGINE = ReplacingMergeTree(eklenme)
ORDER BY (kosu_id, kavsak, pencere_baslangic_s);

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_kararlar TO kararlar AS
SELECT kosu_id, senaryo, kontrol, tohum, kavsak, pencere_s, pencere_baslangic_s, pencere_bitis_s,
       ana_kuyruk, yan_kuyruk, toplam_kuyruk, esik_orta, esik_yuksek, duzey, yuksek_sayac, dusuk_sayac,
       etkin_plan, hedef_plan, sonuc, plan_degisimi, yeni_plan, kapsam,
       toDateTime64(son_kayit_duvar_saati, 3) AS son_kayit_zamani,
       toDateTime64(gosterge_duvar_saati, 3) AS gosterge_zamani,
       toDateTime64(karar_duvar_saati, 3) AS karar_zamani
FROM kafka_kararlar WHERE length(_error) = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_kararlar_hata TO hatalar AS
SELECT 'kararlar' AS kaynak, _topic AS topic, _error AS hata, _raw_message AS ham_mesaj
FROM kafka_kararlar WHERE length(_error) > 0;

-- =====================================================================================================
-- 4) trafik.kosular: koşu başladı / bitti olayları (betikler/kafka_yayinci.py)
-- =====================================================================================================
CREATE TABLE IF NOT EXISTS kafka_kosular (
    sema UInt8, olay String, kosu_id String, senaryo String, kontrol String, tohum UInt32,
    duvar_saati Float64, gonderilen Nullable(UInt64), kayit_sayisi Nullable(UInt64)
) ENGINE = Kafka SETTINGS $(kafka_ayar "${T_KOSU}" clickhouse-kosular);

CREATE TABLE IF NOT EXISTS kosular (
    kosu_id      String,
    olay         LowCardinality(String) COMMENT 'kosu_basladi | kosu_bitti',
    senaryo      LowCardinality(String),
    kontrol      LowCardinality(String),
    tohum        UInt32,
    zaman        DateTime64(3),
    gonderilen   Nullable(UInt64) COMMENT 'kosu_bitti: Kafka''ya gönderilen ölçüm sayısı',
    kayit_sayisi Nullable(UInt64),
    eklenme      DateTime64(3) DEFAULT now64(3)
) ENGINE = ReplacingMergeTree(eklenme)
ORDER BY (kosu_id, olay);

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_kosular TO kosular AS
SELECT kosu_id, olay, senaryo, kontrol, tohum, toDateTime64(duvar_saati, 3) AS zaman, gonderilen, kayit_sayisi
FROM kafka_kosular WHERE length(_error) = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_kosular_hata TO hatalar AS
SELECT 'kosular' AS kaynak, _topic AS topic, _error AS hata, _raw_message AS ham_mesaj
FROM kafka_kosular WHERE length(_error) > 0;
SQL

echo "[clickhouse] şema hazır: ${DB} (olcumler, gostergeler, kararlar, kosular, hatalar) <- Kafka ${KAFKA}"
