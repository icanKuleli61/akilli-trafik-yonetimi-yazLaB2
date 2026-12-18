# Gerçek Zamanlı Büyük Veri Tabanlı Adaptif Trafik Sinyal Kontrol Sistemi — SUMO Simülasyon Ortamı

Gerçek bir şehir yol ağı (OpenStreetMap) üzerinde **birbirine bağlı 3 sinyalize kavşak** (K1, K2, K3),
sabit zamanlı ve **eşik tabanlı adaptif** trafik ışığı kontrolü, üç araç tipi ve üç trafik senaryosu (S1, S2, S3)
içeren SUMO ortamı. Bütün ayarlar `ayarlar/` klasöründeki **Python dosyalarındadır**.

> Adaptif kontrol kapalı çevrimdir: SUMO → Kafka → Spark (pencere göstergeleri) → **karar servisi** (eşik kuralı) →
> Kafka → SUMO (TraCI). Bütün ölçüm, gösterge ve kararlar **ClickHouse**'ta saklanır ve **Grafana** panosunda canlı
> izlenir (http://localhost:3000). SUMO dahil bütün servisler Docker Compose ile **tek komutla** başlar.
> MADQN / QMIX / MAPPO kapsam dışıdır
> (PDF §2: makine öğrenmesi kullanılmayacak).

## En hızlı yol: tek komut

Bilgisayarda yalnızca [Docker Desktop](https://www.docker.com/products/docker-desktop/) (ya da Docker Engine +
Compose v2) gerekir; SUMO, Python ve kütüphaneler container'ların içindedir. Proje klasöründe:

```bash
docker compose up -d --build
```

Bu komut altı servisi sırayla başlatır ve sistem hazır olunca bir **tanıtım koşusu** yapar:

| Servis | Container | Görevi |
|---|---|---|
| `kafka` | trafik-kafka | veri akışı (topic'ler: `trafik.olcumler`, `trafik.gostergeler`, `trafik.kararlar`, `trafik.kosular`) |
| `spark-gostergeler` | trafik-spark | pencere göstergeleri (10 / 60 / 100 s) |
| `karar-servisi` | trafik-karar | eşik kuralı → plan kararı |
| `clickhouse` | trafik-clickhouse | bütün ölçüm, gösterge ve kararların saklanması |
| `grafana` | trafik-grafana | canlı pano: http://localhost:3000 (giriş gerekmez) |
| `simulasyon` | trafik-simulasyon | SUMO 1.28 + TraCI: S2 adaptif, tohum 42 (~3 dk), sonra durur |

`simulasyon` servisi Kafka, ClickHouse, Spark ve karar servisi **hazır** (`healthy`) olmadan başlamaz: Spark ilk
mikro-partisini bitirmeden ve karar servisi topic'i dinlemeye başlamadan gönderilen ölçümler kaybolmasın diye.
İlk çalıştırmada imajlar indirilip derlenir (~5-10 dk, internet gerekir); sonraki başlatmalar ~40 s sürer.

```bash
docker compose ps -a                         # simulasyon dışındakiler "Up (healthy)"; simulasyon bitince "Exited (0)"
docker compose logs -f simulasyon            # tanıtım koşusunun çıktısı (sonunda: 132 karar alındı, 0 eksik)
docker compose run --rm simulasyon python betikler/ana.py --senaryo S1 --kontrol sabit   # başka bir koşu
docker compose run --rm simulasyon python betikler/ana.py --deney        # bütün deney: S1-S3 x sabit/adaptif x 3 tohum
docker compose run --rm simulasyon python betikler/performans.py kosu    # sistem performansı ölçümü
docker compose run --rm simulasyon python betikler/uctan_uca_test.py     # uçtan uca test (~4 dk): GEÇTİ / KALDI
docker compose down                          # durdur (down -v: Kafka, ClickHouse, Grafana verileri de silinir)
```

Koşu çıktıları bilgisayardaki `sonuclar/` klasörüne yazılır. Tanıtım koşusu `--ozet-yok` ile çalışır: depodaki
deney tabloları (`sonuclar/*.md`, `metrik_ozeti.csv`) tek bir koşuyla değişmez; `--deney` koşusu bunları yeniden
üretir. Tanıtım koşusunun senaryosu `TANITIM_SENARYO`, `TANITIM_KONTROL`, `TANITIM_TOHUM` ortam değişkenleriyle
değiştirilebilir (ör. `TANITIM_SENARYO=S3 docker compose up -d`).

**Docker'sız / sumo-gui ile** (SUMO 1.28 kurulu, `SUMO_HOME` tanımlı, `pip install -r requirements.txt`): aynı
komutlar bilgisayarda da çalışır; Docker servisleri açıksa Kafka'ya `localhost:9092`, ClickHouse'a `localhost:8123`
üzerinden bağlanır.

```bash
python betikler/ana.py --senaryo S1 --kontrol sabit      # S1, sabit zamanlı, tohum 42
python betikler/ana.py --senaryo S2 --kontrol adaptif    # S2, adaptif kontrol (kararlar karar servisinden, ~2.5 dk)
python betikler/ana.py --deney                           # bütün deney: S1-S3 x sabit/adaptif x 3 tohum (~25 dk)
python betikler/ana.py --senaryo S2 --kontrol adaptif --gui           # sumo-gui ile izle
python betikler/ana.py --senaryo S2 --kontrol adaptif --karar yerel   # Docker'sız: karar SUMO ile aynı süreçte
```

Canlı pano: http://localhost:3000 (giriş gerekmez; koşu sürerken 5 s'de bir yenilenir).

Sonuç tablosu: [`sonuclar/kontrol_karsilastirma.md`](sonuclar/kontrol_karsilastirma.md) (sabit ↔ adaptif, yüzde değişim).

Sistem performansı (gecikme, kayıt/s, süreklilik, yük testi): [`sonuclar/performans_raporu.md`](sonuclar/performans_raporu.md).

Uçtan uca test (bütün zincir, 24 denetim): [`sonuclar/uctan_uca_test_raporu.md`](sonuclar/uctan_uca_test_raporu.md).

## Ayarlar: neyi nereden değiştiririm?

Bütün ayarlar `ayarlar/` klasöründedir. Bir değeri değiştirip `python betikler/ana.py ...` çalıştırmak yeterlidir:
rota dosyaları ve sinyal XML'leri gerekirse **kendiliğinden** yeniden üretilir ve doğrulanır (çakışan yeşil, eksik sarı,
izin verilmeyen yeşil süresi varsa çalıştırma durur ve nedenini yazar). Ağ (yollar, kavşaklar, şeritler) değişmez.

| Ne değiştirmek istiyorum? | Dosya | Örnek |
|---|---|---|
| Simülasyon süresi, tohumlar (seed) | `ayarlar/genel_ayarlar.py` | `"tohumlar": [42, 43, 44]`, `"bitis": 4500` |
| Bir girişten saatte kaç araç gelir (geliş sıklığı) | `ayarlar/arac_ayarlari.py` → `AKISLAR` | `{"giris": "MEC_GB", "arac_saat": 650, ...}` → `800` |
| Araçların nereye gideceği | `ayarlar/arac_ayarlari.py` → `AKISLAR[...]["hedefler"]` | `{"MEC_KD": 0.55, "ERBAKAN": 0.10, ...}` (toplam 1) |
| Araç türü oranları | `ayarlar/arac_ayarlari.py` → `ARAC_KARISIMI` | `{"binek": 0.80, "hafif_ticari": 0.13, "agir_vasita": 0.07}` |
| Araç türlerinin boyu / azami hızı | `simulasyon/araclar/arac_tipleri.add.xml` (SUMO dosyası) | `maxSpeed`, `length`, `accel` |
| Bir senaryonun toplam araç sayısı | `ayarlar/senaryolar.py` → `"toplam_arac"` | S1: `None` → `2000` (bütün akışlar orantılı ölçeklenir) |
| S2'de hangi girişte ne kadar yoğunluk | `ayarlar/senaryolar.py` → `S2["giris_carpanlari"]` | `"MALIYE": [[600, 2700, 1.6]]` → `2.5` (K2'ye giren Maliye Cd., 10.–45. dk) |
| S2 yan yol (Gökçe Sk., K1) katılımı | `ayarlar/senaryolar.py` → `S2["yan_yol_carpani"]` | `3.0` |
| S3'te hangi şerit, ne zaman kapalı | `ayarlar/senaryolar.py` → `S3["serit_kapatma"]` | `"seritler": ["89795741#1_0", "89795741#2_0"]`, `"baslangic": 600`, `"bitis": 3600` |
| K1/K2/K3 sabit yeşil süreleri, ofset | `ayarlar/sinyal_ayarlari.py` → `PLANLAR` | K1 Gökçe `"sure": 23` → `33` (+ başka fazdan −10 s, döngü 100 s kalsın) |
| Sarı, tümü kırmızı, min/max yeşil | `ayarlar/sinyal_ayarlari.py` | `SARI_SURE = 3`, `TUM_KIRMIZI_SURE = 2`, `MIN_YESIL = 5`, `MAX_YESIL = 60` |
| Adaptif B/C planları | `ayarlar/adaptif_ayarlar.py` → `PLANLAR` | K3 `"B": [36, 12, 9, 7, 11]` (A ile aynı toplam) |
| Adaptif kuyruk eşikleri, pencere, hysteresis | `ayarlar/adaptif_ayarlar.py` | `ESIKLER["K3"] = {"orta": 20, "yuksek": 26}`, `PENCERE_S = 100` |
| Canlı veri (TraCI → JSON Lines) açık/kapalı, kayıt aralığı | `ayarlar/canli_veri_ayarlari.py` | `"etkin": True`, `"kayit_araligi_s": 5` |
| Kafka açık/kapalı, sunucu, topic adları | `ayarlar/kafka_ayarlari.py` | `"etkin": True`, `"sunucu": "localhost:9092"` |
| Spark pencereleri, tolerans, zaman aşımı | `ayarlar/spark_ayarlari.py` | `"pencereler_s": [10, 60, 100]`, `"gecikme_toleransi_s": 10` |
| Kararı kim verir (servis / yerel), senkron bekleme, zaman aşımı | `ayarlar/karar_ayarlari.py` | `"kaynak": "servis"`, `"senkron": True`, `"bekleme_zaman_asimi_s": 20` |
| ClickHouse bağlantısı (sorgu için) | `ayarlar/clickhouse_ayarlari.py` | `"url": "http://localhost:8123"`, kullanıcı / şifre `trafik` |
| Performans ölçümü, yük testi kademeleri | `ayarlar/performans_ayarlari.py` | `"yuk_hizlari": [500, 1000, 2000, 4000, 0]`, `"yetisme_siniri_s": 5.0` |
| Uçtan uca test: koşular, gecikme sınırı | `ayarlar/test_ayarlari.py` | `"kosular": [("S1", "sabit", 42), ("S2", "adaptif", 42)]`, `"gecikme_p95_siniri_s": 5.0` |
| Grafana panosu | `betikler/grafana_pano_uret.py` (eşik / pencere / kavşaklar `ayarlar/`'dan okunur) | `python betikler/grafana_pano_uret.py` → `docker/grafana/panolar/trafik_canli.json` |
| Harita / kavşak tanımı | `ayarlar/harita_ayarlari.py` | Değiştirmeyin: ağın yeniden üretilmesi gerekir (`kurulum.py`) |

Notlar:
- **S3'te kapatılabilecek şeritlerin listesi** `ayarlar/senaryolar.py` dosyasının başında yazılıdır (her kavşağın
  yaklaşım şeritleri). Tek şeritli bir yolun kapatılması (= yolun tamamen kapanması) reddedilir: sadeleştirilmiş
  ağda alternatif güzergâh yoktur.
- **`toplam_arac`** beklenen değerdir: gerçekleşen sayı tohuma göre ~%2 oynar (Poisson gelişler). Örnek: S1 için 2000
  istendiğinde 3 tohumda 1933 / 1983 / 2028 araç; S2 için 3000 istendiğinde 3021 / 3010 / 2893 araç üretildi.
- **Sinyal XML'lerini elle düzenlemeyin** (`simulasyon/trafik_isiklari/*.add.xml`): Python ayarlarından üretilir,
  bir sonraki çalıştırmada üzerine yazılır.
- `yapilandirma/ayarlar.yaml` **artık kullanılmıyor** (yalnızca geçişin denetimi için saklandı; Python ayarları bu
  dosyadaki değerlerin birebir aynısıdır).

## Çalıştırma: `betikler/ana.py`

| Seçenek | Anlamı |
|---|---|
| `--senaryo S1\|S2\|S3\|hepsi` | çalıştırılacak senaryo (varsayılan: hepsi) |
| `--kontrol sabit\|adaptif\|hepsi` | kontrol yöntemi (varsayılan: sabit) |
| `--tohum 43` | tek tohum (varsayılan: `varsayilan_tohum` = 42) |
| `--tum-tohumlar` | `genel_ayarlar.py`'deki bütün tohumlar (42, 43, 44) |
| `--deney` | bütün senaryolar × iki kontrol × bütün tohumlar |
| `--gui` | sumo-gui ile aç (adaptif kontrol GUI'de de çalışır) |
| `--karar servis\|yerel` | adaptif kontrolde kararı kim verir (varsayılan: `karar_ayarlari.py` → `servis`; aşağıya bakın) |

Sonuçlar birbirinin üzerine yazılmaz:

```
sonuclar/<senaryo_klasoru>/<sabit|adaptif>/t<tohum>/
    tripinfo.xml, ozet.xml, istatistik.xml, e2_kuyruk.xml   SUMO çıktıları
    kosu_bilgisi.json        senaryo, kontrol, tohum, rota dosyası + MD5, rota/beklenen araç sayısı, adaptif özet
    sinyal_kararlari.csv     (adaptif) her plan değişikliği: zaman, kavşak, eski/yeni plan, düzey, kuyruklar
    pencere_olcumleri.csv    (adaptif) her pencerede kavşak kuyruğu, düzey, etkin ve hedef plan
    canli_veri.jsonl         (sabit + adaptif) TraCI ile canlı E2 ölçümleri, aşağıya bakın
```

Örnek: `sonuclar/S1_normal/sabit/t42/`, `sonuclar/S1_normal/adaptif/t42/`, `sonuclar/S2_yuksek_yogunluk/adaptif/t43/`.
Her çalıştırmanın sonunda diskteki bütün koşulardan şu tablolar yeniden üretilir:
`sonuclar/metrik_ozeti.csv` (her koşu bir satır: senaryo, kontrol, tohum), `sonuclar/senaryo_karsilastirma.md`
(sabit kontrolde S1/S2/S3) ve `sonuclar/kontrol_karsilastirma.md` (sabit ↔ adaptif).

**Adil karşılaştırma:** Aynı senaryo ve tohumda sabit ve adaptif koşu aynı rota dosyasını (MD5 kaydedilir ve
karşılaştırmada denetlenir), aynı SUMO tohumunu, aynı süreyi, aynı detektörleri ve aynı başlangıç planını kullanır.
Adaptif kontrolcü hiç plan değiştirmezse iki koşunun çıktısı **bayt bayt aynıdır** (denendi).

## Canlı veri toplama (TraCI → JSON Lines)

`betikler/canli_veri.py`, ayarlar `ayarlar/canli_veri_ayarlari.py`. Sabit ve adaptif koşuların **ikisi de** aynı TraCI
döngüsüyle çalışır. Her 5 simülasyon saniyesinde K1–K3'ün 22 E2 detektörünün (her giriş şeridi, durma çizgisinden
geriye 150 m) anlık ölçümü `canli_veri.jsonl` dosyasına yazılır; her satır bir şerit (gerçek kayıt: S2 adaptif t42, K3, t = 2000 s):

```json
{"zaman_s": 2000.0, "duvar_saati": 1797077562.487533, "senaryo": "S2", "kontrol": "adaptif", "tohum": 42,
 "kavsak": "K3", "serit": "89795741#2_1", "kenar": "89795741#2", "kol": "ana", "detektor": "E2_K3_89795741#2_1",
 "program": "adaptif_B", "faz": 14, "arac_sayisi": 17, "duran_arac": 17, "kuyruk_arac": 17, "kuyruk_m": 149.0, "ort_hiz_ms": 0.0, "doluluk_yuzde": 71.321, "ort_bekleme_s": 27.35}
```

| Alan | TraCI kaynağı |
|---|---|
| `arac_sayisi`, `duran_arac` | `lanearea.getLastStepVehicleNumber`, `getLastStepHaltingNumber` |
| `kuyruk_arac`, `kuyruk_m` | `lanearea.getJamLengthVehicle`, `getJamLengthMeters` |
| `ort_hiz_ms` (araç yoksa `null`), `doluluk_yuzde` | `lanearea.getLastStepMeanSpeed`, `getLastStepOccupancy` |
| `ort_bekleme_s` (araç yoksa `null`) | alandaki araçların `vehicle.getWaitingTime` ortalaması (o anki kesintisiz duruş süresi) |
| `program`, `faz` | `trafficlight.getProgram`, `getPhase` |
| `duvar_saati` | kaydın yazıldığı an (Unix zamanı; uçtan uca gecikme ölçümü için) |

- Değerler o adımın **anlık** değeridir; pencereleme sonraki aşamada (Spark) yapılacak.
- SUMO'nun tanımı gereği hız, doluluk, duran araç ve kuyruk adım **boyunca**, araç sayısı ve bekleme adım
  **sonunda** alandaki araçlardan hesaplanır. Bu yüzden kayıtların ~%1'inde örneğin `arac_sayisi = 0` iken hız dolu
  olabilir; değerler düzeltilmeden yazılır.
- Toplayıcı yalnızca okuma yapar: canlı veri açıkken sabit ve adaptif koşuların sonuçları TraCI'sız koşularla
  bayt bayt aynıdır (denendi). `"etkin": False` yapılırsa sabit kontrol eski yolla (TraCI'sız) çalışır.
- Maliyet: bir koşu ~10–15 s uzar. 18 koşuluk deney ~6–7 dk sürer (önceden ~3.5 dk); dosyalar toplam ~130 MB'tır,
  git'e girmez.

## Gerçek zamanlı veri akışı: Kafka

Canlı veri toplayıcısı her kaydı JSONL dosyasına yazdıktan sonra **aynı kaydı** Kafka'ya da gönderir
(`betikler/kafka_yayinci.py`, ayarlar `ayarlar/kafka_ayarlari.py`). Kafka, Docker Compose ile çalışır:

```bash
docker compose up -d                                   # servisleri başlat, Kafka dahil (Docker Desktop açık olmalı)
docker compose ps                                      # trafik-kafka "healthy" olmalı
python betikler/ana.py --senaryo S2 --kontrol adaptif  # koşu: kayıtlar JSONL + Kafka
python betikler/kafka_tuket.py --ozet                  # Kafka'daki mesajlar: koşu / kavşak başına sayılar
python betikler/kafka_tuket.py --topic kosular         # koşu başladı / bitti olayları
python betikler/kafka_tuket.py --sayi 3                # ilk 3 ölçüm mesajı (JSON)
docker compose down                                    # durdur (mesajlar container silinince gider)
```

```
SUMO ──TraCI──► canli_veri.py ──┬──► canli_veri.jsonl            (her koşunun klasöründe, eskisi gibi)
 (sabit / adaptif)  (22 E2, 5 s)└──► kafka_yayinci.py ──► Kafka (localhost:9092, docker-compose.yml)
                                                            ├─ trafik.olcumler  3 bölüm, anahtar = kavşak
                                                            └─ trafik.kosular   1 bölüm, anahtar = kosu_id
```

| Topic | Anahtar | İçerik |
|---|---|---|
| `trafik.olcumler` | `K1` / `K2` / `K3` | JSONL satırının aynısı + `"sema": 1`, `"kosu_id"` (ör. `S2_adaptif_t42_20261212T153322`). Bir kavşağın bütün mesajları aynı bölüme gider, sırası korunur |
| `trafik.kosular` | `kosu_id` | `kosu_basladi` / `kosu_bitti` olayı: senaryo, kontrol, tohum, duvar saati, gönderilen kayıt sayısı |

Sabit ve adaptif koşular aynı mesaj biçimini kullanır; ayırt etmek için `kontrol` ve `kosu_id` alanları vardır.
Spark göstergeleri `trafik.gostergeler`'e, karar servisinin kararları `trafik.kararlar`'a yazılır (aşağıda).

**Kafka'ya ulaşılamazsa simülasyon bozulmaz** (hepsi denendi):

| Durum | Ne olur |
|---|---|
| Kafka kapalıyken koşu başlar | 3 s içinde uyarı yazılır, koşu Kafka'sız sürer; JSONL ve sonuçlar tam |
| Koşu sırasında Kafka kısa süre kapanıp açılır | Mesajlar istemcide bekler, Kafka gelince teslim edilir (denemede 19 800/19 800, çift mesaj yok) |
| Koşu sırasında Kafka kapanır, geri gelmez | Koşu biter; kapanışta en çok 15 s beklenir, teslim edilemeyen mesaj sayısı yazılır |
| `"etkin": False` | Kafka'ya hiç bağlanılmaz |

Her durumda Kafka sayıları (`gonderilen`, `teslim_edilen`, `teslim_hatasi`, `teslim_bekleyen`, `hata`)
`kosu_bilgisi.json` → `canli_veri.kafka` alanına yazılır. Üretici idempotenttir: yeniden gönderilen mesaj çift
yazılmaz. Kafka hiçbir durumda simülasyon sonuçlarını değiştirmez (18 koşu Kafka açıkken bayt bayt aynı, denendi).

Not: Adaptif koşularda sinyal kararları karar servisinde verilir ve Kafka üzerinden SUMO'ya döner (aşağıda).

## Pencere tabanlı analiz: Spark Structured Streaming

`betikler/spark_gostergeler.py` (Docker'da, servis `spark-gostergeler`), pencere hesabı `betikler/pencere_gostergeleri.py`,
ayarlar `ayarlar/spark_ayarlari.py`. Spark, `trafik.olcumler`'i okur; K1, K2, K3 için **simülasyon zamanına göre**
10 s, 60 s ve 100 s'lik örtüşmeyen pencerelerde gösterge üretir (100 s = karar penceresi), terminale yazar ve `trafik.gostergeler` topic'ine gönderir.
Kararlar Spark'ta verilmez (PDF §4: analiz ve kontrol katmanları ayrı).

```bash
docker compose up -d --build                     # bütün servisler (ilk derleme birkaç dakika)
python betikler/ana.py --senaryo S2 --kontrol adaptif
docker compose logs -f spark-gostergeler         # kavşak göstergeleri (aşağıdaki gibi)
python betikler/kafka_tuket.py --topic gostergeler --sayi 3
SPARK_BASLANGIC=earliest docker compose up -d    # checkpoint yoksa topic'in başından işle (varsayılan: latest)
```

```
[spark] parti 90: 99 pencere kapandı (her koşu-kavşak için son pencere gösteriliyor)
  koşu                            kvş  pnc    sim. zaman   araç  kuyruk    ana/yan maxKuy m hız m/s dol. % bekl. s kapsam  program    gecikme s
  S2_adaptif_t42_20261212T161239  K2    10   1120-1130     74.0    67.0   63.0/4.0      142    0.70   36.9    22.6   1.00  adaptif_B       0.55
  S2_adaptif_t42_20261212T161239  K3    60   1020-1080     54.2    33.2  13.3/19.9       84    2.68   20.8    17.8   1.00  adaptif_B       0.85
[spark] partiler 88-94: 6138 kayıt işlendi, işleme hızı 1288 kayıt/s (parti süresi toplam 4.8 s)
```

Göstergeler (yalnızca mesajlarda gerçekten bulunan alanlardan; tanımlar `pencere_gostergeleri.py` başında):

| Gösterge | Hesap |
|---|---|
| `ort_arac`, `maks_arac` | Her örnek anında kavşağın şeritlerindeki araç toplamı → pencere ortalaması / en büyüğü |
| `ort_kuyruk_arac`, `maks_kuyruk_arac`, `ana_/yan_ort_kuyruk_arac` | Aynısı, duran araç (adaptif kontrolcünün kuyruk tanımı); ana / yan kol ayrı |
| `maks_kuyruk_m` | Tek şeritte görülen en uzun kuyruk (m). ~150 m = detektör doldu |
| `ort_hiz_ms` | Araç sayısıyla ağırlıklı ortalama hız |
| `ort_doluluk_yuzde`, `maks_doluluk_yuzde` | Şerit doluluklarının ortalaması / en büyüğü |
| `ort_bekleme_s` | Araç sayısıyla ağırlıklı ortalama anlık bekleme |
| `program`, `program_sayisi` | Penceredeki son sinyal programı; pencerede görülen program sayısı |
| `kapsam`, `ornek_sayisi`, `kayit_sayisi` | Veri tamlığı: kayıt ÷ (beklenen örnek × detektör sayısı); 1 = eksiksiz |
| `gecikme_s` | Gösterge üretildiği an − penceredeki en yeni kaydın SUMO'da yazıldığı an |

**Neden simülasyon zamanı ve koşu-kavşak başına durum?** Simülasyon gerçek zamandan ~200 kat hızlı akar; duvar
saatiyle 10 s'lik bir pencere trafikte ~2000 s olurdu. Spark'ın `withWatermark`'ı ise bütün akış için tektir: art arda
gelen koşularda simülasyon zamanı 0'dan yeniden başladığından ikinci koşunun bütün kayıtları "geç" sayılıp atılırdı.
Bu yüzden `groupBy(kosu_id, kavsak).applyInPandasWithState(...)` ile her koşu-kavşak kendi filigranını tutar: en yeni
`zaman_s` − 10 s'yi geçen pencere kapanır ve **bir kez** yayımlanır. 30 s veri gelmezse (koşu bitti) son pencereler
`kapanis: "zaman_asimi"` ile kapatılır.

Veri sorunları:

| Durum | Davranış |
|---|---|
| Aynı ölçüm iki kez gelir | Durum içinde atılır, `gec_veya_tekrar_toplam` artar |
| Pencere kapandıktan sonra gelen kayıt | Atılır ve sayılır (pencere ikinci kez yayımlanmaz) |
| Eksik detektör / boş aralık | Pencere yine yayımlanır; `kapsam` < 1 (tam boşsa ölçümler `null`) |
| Bozuk JSON, `sema` ≠ 1, kimlik alanı boş | Atılır; terminalde sayısı yazılır |
| Spark yeniden başlar | Checkpoint'ten (offset'ler + durumlar, `spark-veri` volume'u) kaldığı yerden devam eder |
| Kafka'ya yazma | En az bir kez: arızada bir gösterge iki kez yazılabilir; tüketici `(kosu_id, kavsak, pencere_s, pencere_baslangic_s)` ile tekilleştirmeli |

## Karar servisi (kapalı çevrim)

`betikler/karar_servisi.py` (Docker'da, servis `karar-servisi`), kural `betikler/esik_karari.py`, SUMO tarafı
`betikler/adaptif_kontrol.py` → `ServisKontrolcu`. Ayarlar: `ayarlar/karar_ayarlari.py`, `ayarlar/adaptif_ayarlar.py`.
PDF §4 gereği analiz (Spark) ve kontrol (karar servisi) ayrıdır; Spark yalnızca gösterge üretir, karar servisi
TraCI/SUMO bilmez, yalnızca Kafka ile konuşur.

```
SUMO ─TraCI─► canli_veri.py ─► trafik.olcumler ─► Spark (100 s pencere: ana/yan kol ort. kuyruk) ─► trafik.gostergeler
  ▲                                                                                                       │
  └─TraCI setProgram── ServisKontrolcu ◄── trafik.kararlar ◄── karar_servisi.py (eşik kuralı, kavşak başına durum) ◄┘
```

```bash
docker compose up -d --build                      # bütün servisler (kafka + spark-gostergeler + karar-servisi ...)
python betikler/ana.py --senaryo S2 --kontrol adaptif
docker compose logs -f karar-servisi              # plan değişiklikleri: "K3 500 s: A -> C (düzey yuksek, ...)"
python betikler/kafka_tuket.py --topic kararlar --ozet
```

- Karar servisi her 100 s pencerenin her kavşağı için **bir karar mesajı** yazar (plan değişmese de): düzey,
  ardışık pencere sayaçları, etkin ve hedef plan, `plan_degisimi`, zaman damgaları. Alanlar `karar_servisi.py` başında.
- **Senkron mod (varsayılan):** Simülasyon gerçek zamandan ~300 kat hızlı akar; 2–3 s'de dönen bir karar trafikte
  ~15 dakika geç kalırdı. Bu yüzden SUMO, her pencere sonunda (Spark'ın pencereyi kapatması için +10 s sonra) o
  pencerenin üç kavşak kararını bekler, sonra devam eder. Böylece koşular **tekrarlanabilir** (aynı tohumla iki koşu
  bayt bayt aynı, denendi) ve her pencerede gerçek gecikme ölçülür. `"senkron": False` ile simülasyon beklemez,
  `hiz_carpani` kadar yavaşlatılır (canlı izleme / gösterim için).
- Karar, yerel kontrolde olduğu gibi bir sonraki döngü başında (faz 0) uygulanır.
- **Gecikme ölçümü** (`karar_gecikmeleri.csv` ve `kosu_bilgisi.json` → `adaptif.servis.gecikme`): her karar için
  ölçümün SUMO'da yazıldığı an → Spark göstergesi → karar → kararın SUMO'ya ulaşması → uygulanması. S2, tohum 42:

  | Parça | Ortalama | p95 |
  |---|---|---|
  | SUMO → Spark göstergesi | 2.27 s | 2.84 s |
  | Spark → karar servisi | 0.23 s | 0.32 s |
  | karar servisi → SUMO | 0.01 s | 0.003 s |
  | **Uçtan uca (ölçüm → karar SUMO'da)** | **2.51 s** | **2.99 s** |

  Gecikmenin çoğu Spark'ın mikro-parti aralığından (`tetik_araligi` = 1 s) gelir. Koşu ~140 s sürer (yerelde ~20 s).
- **Hata durumları:** Kafka'ya ulaşılamazsa adaptif koşu başlamaz (karar servisi Kafka'sız çalışamaz). Bir pencerenin
  kararı 20 s'de gelmezse o kavşakta plan değişmez ve `eksik_karar` sayılır; 2 pencere üst üste hiç karar gelmezse
  koşu hata ile durur (anlamsız bir "adaptif" sonuç üretilmez). Aynı gösterge iki kez gelirse karar servisi ikincisini atar.
- **Servis ↔ yerel farkı:** Kural aynıdır (`esik_karari.py`), ölçüm biraz farklıdır: yerel kontrol kuyruğu her 1 s'de,
  Spark canlı verinin 5 s'lik örneklerinden ortalar; servis kararı pencere kapandıktan sonra (+10 s) gelir.
  S2 tohum 42: yerel 13, servis 16 plan değişikliği; ort. seyahat süresi 304.2 → 310.9 s.
  `--karar yerel` ile önceki yöntem (Docker'sız) aynen çalışır; çıktıları değişiklikten önceki koşularla bayt bayt aynıdır.

## Veri saklama: ClickHouse

ClickHouse (Docker'da, servis `clickhouse`) Kafka topic'lerini **kendisi** okur (Kafka tablo motoru + materialized
view); araya ayrı bir yazma servisi girmez. Şema: `docker/clickhouse/init/01_tablolar.sh` (ilk başlangıçta bir kez
çalışır). Bağlantı: `http://localhost:8123`, veritabanı / kullanıcı / şifre `trafik` (`ayarlar/clickhouse_ayarlari.py`).

| Tablo | Kaynak topic | İçerik | Sıralama anahtarı |
|---|---|---|---|
| `olcumler` | `trafik.olcumler` | şerit bazında canlı E2 ölçümleri | `(kosu_id, kavsak, zaman_s, detektor)` |
| `gostergeler` | `trafik.gostergeler` | Spark pencere göstergeleri (10 / 60 / 100 s) | `(kosu_id, kavsak, pencere_s, pencere_baslangic_s)` |
| `kararlar` | `trafik.kararlar` | karar servisinin her pencere kararı | `(kosu_id, kavsak, pencere_baslangic_s)` |
| `kosular` | `trafik.kosular` | koşu başladı / bitti olayları | `(kosu_id, olay)` |
| `hatalar` | hepsi | çözülemeyen mesajlar (ham hâliyle, atılmaz) | `(kaynak, eklenme)` |

```bash
python betikler/clickhouse_ozet.py                     # satır sayıları, son 5 koşu, gecikmeler, hatalar
python betikler/clickhouse_ozet.py --sorgu "SELECT kavsak, avg(kuyruk_m) FROM olcumler GROUP BY kavsak"
```

- Her tabloda zaman damgaları vardır: ölçümün SUMO'da yazıldığı an (`duvar_zamani` / `son_kayit_zamani`), Spark
  göstergesi (`gosterge_zamani`), karar (`karar_zamani`) ve ClickHouse'a yazılma (`eklenme`). Uçtan uca gecikme ve
  işlenen kayıt/saniye bu sütunlardan sorgulanır (PDF §7–8).
- `gostergeler`, `kararlar`, `kosular` ReplacingMergeTree'dir: Spark / Kafka en az bir kez yazdığı için aynı satır iki
  kez gelirse birleştirmede tek kalır (kesin sonuç için sorguda `FINAL`).
- Okuma kaldığı yerden devam eder (her tablonun kendi Kafka tüketici grubu): ClickHouse kapalıyken yapılan koşular, o
  sırada Kafka'da duruyorsa açıldığında içe aktarılır (Kafka mesajları 7 gün saklar).
- Ölçüm S2 adaptif, tohum 42: 19 800 ölçüm, 1 719 gösterge, 132 kararın hepsi yazıldı, hatalı mesaj 0; ölçümün
  SUMO'da yazılmasından ClickHouse tablosuna ort. 0.69 s (p95 1.36 s).
- Şema değişirse veri klasörü silinip yeniden kurulmalıdır (init betiği yalnızca boş veriyle çalışır):
  `docker compose rm -sf clickhouse`, `docker volume rm akilli-trafik-yonetimi-yazlab2_clickhouse-veri`, `docker compose up -d`.

## Canlı izleme: Grafana

Grafana (Docker'da, servis `grafana`) ClickHouse tablolarını okur. Pano ve veri kaynağı Grafana başlarken dosyalardan
kurulur; elle ayar gerekmez. Adres **http://localhost:3000**: izlemek için giriş gerekmez, panoyu düzenlemek için
sağ üstten giriş `admin` / `trafik`. İlk başlangıçta ClickHouse eklentisi indirilir (internet gerekir, ~10 s).

| Panel | Ne gösterir | Kaynak tablo |
|---|---|---|
| Koşu | senaryo, kontrol, tohum, simülasyon saniyesi | `olcumler` |
| Yoğunluk düzeyi | K1–K3 için son karar penceresinin düzeyi: DÜŞÜK / ORTA / YÜKSEK (renkli) | `kararlar` |
| Aktif sinyal planı | K1–K3'te SUMO'da çalışan plan: A / B / C (sabit zamanlı koşuda "Sabit") | `olcumler` |
| Karar zinciri | karar sayısı, plan değişikliği, ölçüm → karar gecikmesi (ort. ve p95) | `kararlar` |
| Kavşakların anlık durumu | son 10 s penceresi: kuyruk, maks. kuyruk, bekleme, hız | `gostergeler` |
| Veri akışı | ölçüm kaydı, işlenen kayıt/s, SUMO → ClickHouse gecikmesi, son kayıttan beri geçen süre, hatalı mesaj | `olcumler`, `hatalar` |
| Kuyruk, bekleme, hız | K1–K3 zaman serisi (Spark, seçilen pencere: 10 / 60 / 100 s) | `gostergeler` |
| Aktif sinyal planı (zaman çizelgesi) | kontrol değişikliklerinin zaman içindeki seyri | `olcumler` |
| Plan değişiklikleri | karar servisinin plan değiştirdiği pencereler (en yeni üstte) | `kararlar` |
| Karar zinciri gecikmesi | her pencerede SUMO → Spark, Spark → karar, uçtan uca | `kararlar` |

- **Koşu seçimi:** üstteki "Koşu" kutusunda `son` seçiliyse pano en son başlayan koşuyu gösterir ve yeni koşu
  başlayınca kendiliğinden ona geçer. Eski koşular listeden seçilebilir.
- Grafiklerin x ekseni **simülasyon zamanıdır** (0–4500 s); bu yüzden Grafana'nın sağ üstteki saat aralığı seçicisi
  panoyu etkilemez. Koşu sürerken grafikler sağa doğru uzar.
- Pano JSON'u `betikler/grafana_pano_uret.py` ile üretilir; eşik, pencere ya da kavşak ayarı değişirse betiği yeniden
  çalıştırın, Grafana dosyayı 30 s içinde yeniden yükler. Arayüzde yapılan değişiklikler kalıcı değildir.
- Denendi (S2 adaptif, tohum 42): koşu boyunca bütün paneller dolu, plan değişiklikleri karar servisiyle aynı (16),
  "son kayıttan beri" 0–2 s (veri akışı kesintisiz).

## Sistem performansı: gecikme, kayıt/saniye, süreklilik

PDF §8'in sistem metrikleri `betikler/performans.py` ile ölçülür (Docker servisleri açık olmalı). Sonuçlar
[`sonuclar/performans_raporu.md`](sonuclar/performans_raporu.md) dosyasına tablo ve grafik olarak yazılır.

```bash
python betikler/performans.py kosu            # en son tamamlanan koşu (ClickHouse'taki zaman damgalarından)
python betikler/performans.py kosu --son 6    # en son 6 koşu
python betikler/performans.py yuk             # yük testi, ~10 dk (önce S2 adaptif t42 koşusu yapılmış olmalı)
python betikler/performans.py rapor           # yalnızca raporu ve grafikleri yeniden üret
python betikler/performans.py temizle         # yük testi kayıtlarını ClickHouse'tan sil (gerçek koşular kalır)
```

- **Koşu ölçümü:** her gerçek koşu için ölçüm → karar gecikmesi ve parçaları (SUMO → Spark → karar servisi →
  SUMO), SUMO → ClickHouse gecikmesi, işlenen kayıt/s, beklenen/gelen kayıt, gösterge ve karar sayısı, eksik
  simülasyon adımı ve iki ölçüm adımı arasındaki en uzun boşluk (veri akışının sürekliliği).
- **Yük testi:** gerçek bir koşunun ölçümleri kopyalanıp ayrı koşu kimlikleriyle 500, 1 000, 2 000, 4 000 kayıt/s ve
  sınırsız hızda Kafka'ya gönderilir. Her kademede kayıp, Spark ve ClickHouse gecikmesi ve uçtan uca işlenen
  kayıt/s ölçülür. Bu kayıtların kontrol alanı `yuk_testi` olduğu için karar servisi bunlara karar vermez ve
  Grafana'nın "son koşu" seçimi değişmez.

Ölçülen değerler (S2 adaptif tohum 42, 3 koşu ve S1 sabit tohum 42; yük testi aynı bilgisayarda, Docker Desktop):

| Metrik | Sonuç |
|---|---|
| Ölçüm → karar gecikmesi | ort. 2,44 s, p95 ≤ 3,0 s (çoğu Spark penceresinin kapanmasını beklerken; karar servisi ~0,2–0,3 s, karar → SUMO ~0,001 s) |
| SUMO → ClickHouse | ort. 0,7 s, p95 1,4 s |
| Süreklilik | 19 800 / 19 800 kayıt, 1 719 / 1 719 gösterge, 132 / 132 karar; eksik adım 0, kayıp 0 |
| Sabit zamanlı koşu (S1) | karar beklemediği için ~1 500 kayıt/s üretir; SUMO → Spark ort. 5,1 s (Spark'ın sınırına yakın, yük testiyle tutarlı); kayıp 0 |
| Yük testi: Spark | 1 000 kayıt/s'ye kadar gecikme p95 ≤ 5 s ile yetişiyor (karar servisli bir adaptif koşunun ~7 katı); üst sınır ~2 000 kayıt/s |
| Yük testi: Kafka / ClickHouse | ~250 000 kayıt/s kayıpsız (ClickHouse gecikmesi p95 2,5 s) |

Darboğaz Spark'tır: pencere hesabı her koşu-kavşak için Python'da (pandas) yapılır. Yük testi SUMO koşusu yokken
çalıştırılmalıdır (betik her kademeden önce Spark'ın boşalmasını bekler).

## Uçtan uca test

`betikler/uctan_uca_test.py`, bütün sistemi gerçek servislerle çalıştırır ve her halkayı ayrı ayrı denetler. Sonuç
ekrana ve [`sonuclar/uctan_uca_test_raporu.md`](sonuclar/uctan_uca_test_raporu.md) dosyasına yazılır; çıkış kodu
0 = geçti, 1 = kaldı.

```bash
docker compose run --rm simulasyon python betikler/uctan_uca_test.py                     # S1 sabit + S2 adaptif, ~4 dk
docker compose run --rm simulasyon python betikler/uctan_uca_test.py --kosu S3 adaptif 43 # başka bir koşu
python betikler/uctan_uca_test.py                                                       # bilgisayarda (SUMO kurulu)
```

| # | Denetim | Nasıl |
|---|---|---|
| 0 | Ön koşul | Kafka'da 4 topic, Spark'ta 2 akış sorgusu, karar servisi ve ClickHouse'un Kafka tüketicileri etkin; ClickHouse tabloları ve Grafana panosu var. Biri eksikse koşu başlamaz ve test ~2 s'de hangi servisin kapalı olduğunu yazar |
| 1 | SUMO → Kafka | gönderilen = teslim edilen = üretilen ölçüm, teslim hatası 0 |
| 2 | Kafka → ClickHouse | ölçümlerin hepsi tam bir kez saklandı (kayıp 0, çift 0); koşu başladı / bitti olayları var |
| 3 | Süreklilik | her 5 s'lik simülasyon adımı ve her detektör kaydı var |
| 4 | Kafka → Spark | beklenen her pencere göstergesi (10 / 60 / 100 s, her kavşak) üretildi |
| 5 | Spark → karar servisi | (adaptif) her 100 s pencere ve her kavşak için bir karar |
| 6 | Karar servisi → SUMO | (adaptif) SUMO kararların hepsini aldı; uygulanan plan değişikliği = istenen |
| 7 | Gecikme | (adaptif) ölçüm → karar p95 ≤ 5 s |
| 8 | Tekrarlanabilirlik | (adaptif) kararların hepsi ClickHouse'taki, karar servisiyle yapılmış önceki tamamlanmış aynı koşularla aynı; trafik metrikleri `metrik_ozeti.csv` ile aynı |
| 9 | Grafana | pano, koşunun verisini ClickHouse veri kaynağından okuyor |
| 10 | Hata tablosu | test boyunca ClickHouse'a çözülemeyen Kafka mesajı gelmedi |

Son sonuç (Docker): **24 denetim geçti, 0 kaldı, 0 uyarı**. S1 sabit ve S2 adaptif koşularının 24 trafik metriği
deney tablosuyla birebir aynı; S2 adaptif t42'nin 132 kararı, karar servisiyle yapılmış önceki 13 tamamlanmış
koşunun (bilgisayardaki Windows SUMO'su ve Docker'daki Linux SUMO'su) hepsiyle aynı. Deney tablosu karar mantığından
eski kalırsa (plan değişikliği sayısı farklı) fark KALDI değil UYARI olarak açıklamasıyla yazılır.

Karar servisi ya da Spark kapalıyken test ön koşulda durur (denendi):
`[✗] Karar servisi ve ClickHouse Kafka'yı dinliyor: üyesi olmayan tüketici grubu: ['karar-servisi']`.

## Adaptif kontrol nasıl çalışır?

Kural `betikler/esik_karari.py`, ayarlar `ayarlar/adaptif_ayarlar.py` (PDF §5). Karar servisinde ve yerel kontrolde aynıdır:

1. **Ölçüm:** Her kavşağın giriş şeritlerindeki 150 m'lik E2 detektörlerinden duran araç sayısı; kollar `KOLLAR` ile
   "ana" (Milli Egemenlik Cd.) ve "yan" olarak toplanır (servis: Spark'ın `ana_/yan_ort_kuyruk_arac` göstergesi).
2. **Pencere:** Her `PENCERE_S` = 100 s'de (bir sinyal döngüsü) ortalama alınır → kavşak düzeyi düşük / orta / yüksek
   (`ESIKLER`: "orta" ≈ S1'deki ortalama kuyruk, "yüksek" ≈ S1'deki pencerelerin %90'lık dilimi).
3. **Karar:** "yüksek" `ARDISIK_PENCERE` = 2 kez üst üste → kuyruk ana caddede fazlaysa **B** (ana cadde ağırlıklı),
   yan kollarda fazlaysa **C** (yan kol ağırlıklı). "düşük" 2 kez üst üste → **A** (baz = sabit plan). "orta" → plan
   korunur (hysteresis). B ↔ C geçişi için `PLAN_SECIM_PAYI` = 1.25 kat fark gerekir. Bir kavşakta iki değişiklik
   arasında en az `MIN_KONTROL_ARALIGI_S` = 200 s.
4. **Uygulama:** Yeni plan döngü başında `traci.trafficlight.setProgram()` ile devreye girer. Faz 0'ın o ana kadar
   geçen süresi yeni planın faz 0'ından düşülür: döngü 100 s kalır, kavşaklar arası ofset (koordinasyon) kaymaz.

**Güvenlik:** A/B/C planları aynı faz durumlarını aynı sırayla kullanır, yalnızca yeşil süreleri farklıdır; döngüleri
eşittir (100 s, ofset uyumu korunur). `sinyal_planlari_olustur.py` her planı çakışma matrisi, sarı geçişi ve
min/max yeşil açısından doğrular. Çalışma sırasında her adımda çakışan yeşil sayılır (`kosu_bilgisi.json` →
`calisma_aninda_cakisan_yesil`) ve plan geçişinde ışık durumunun değişmediği denetlenir.

## Hızlı başlangıç — SUMO-GUI'de açmak

Proje kökündeki başlatıcıya çift tıklayın:

| Senaryo | Başlatıcı | Elle komut |
|---|---|---|
| S1 – Normal trafik | `S1_GUI_ac.bat` | `sumo-gui -c simulasyon/senaryolar/S1_normal/S1_normal.sumocfg` |
| S2 – Yüksek yoğunluk | `S2_GUI_ac.bat` | `sumo-gui -c simulasyon/senaryolar/S2_yuksek_yogunluk/S2_yuksek_yogunluk.sumocfg` |
| S3 – Kapasite azalması | `S3_GUI_ac.bat` | `sumo-gui -c simulasyon/senaryolar/S3_kapasite_azalmasi/S3_kapasite_azalmasi.sumocfg` |

Simülasyon kendiliğinden başlar. Başlangıç görünümünde **üç kavşak aynı ekrandadır**. Görünüm, Milli Egemenlik
Caddesi yatay duracak şekilde döndürülmüştür; ekranın üstünde bölge adı ve çalışan senaryonun adı yazar.

**Tek bir kavşağı yakından incelemek için** `GUI_gorunum_secerek_ac.bat` dosyasını açın. Önce senaryoyu (1–3),
sonra görünümü seçin: üç kavşak birlikte, K1, K2 ya da K3 yakın çekim. Görünüm dosyaları
`simulasyon/gorunum/gui_ayarlari*.xml` altındadır. Bunlar sumo-gui'de *View → Edit Visualisation* ile de yüklenebilir.

Ekranda gördükleriniz:

| Öğe | Anlamı |
|---|---|
| Koyu gri yollar | Ana cadde ve kavşak kolları (Milli Egemenlik, Maliye, Zübeyde Hanım, Erbakan, Gökçe). |
| Açık gri yollar | Kavşak kollarındaki dar sokaklar (Gökçe Sk., Kudüs Cd., Harmanlık Sk., K1 kuzey çıkışı). |
| Soluk renkli alanlar | OSM'deki bina, park ve arazi kullanımı alanları. Yollar öne çıksın diye yalnızca GUI'de soluk renkle çizilir (`simulasyon/gorunum/arka_plan_sade.poly.xml`); ham poligon dosyası değişmedi. |
| Durma çizgisindeki kırmızı / sarı / yeşil çubuklar | **Gerçek sinyal durumu.** SUMO her şerit bağlantısının o anki ışığını çizer. |
| Kavşak üzerindeki mavi yazı | K1–K3 trafik ışığının **o an çalışan fazının adı**, ör. "K2 MEC iki yön düz + sağlar" ya da "Güvenlik geçişi (biten yönler kırmızı)". |
| Durma çizgisindeki mor numaralar (yalnızca yakın çekim) | O şerit bağlantısının sinyal numarası (linkIndex); faz tablolarındaki numaralarla aynı. |
| "K1 · Gökçe Sk." gibi siyah yazılar | Yalnızca kavşak adı etiketi. Sinyal değildir. |
| Araç renkleri | Beyaz otomobil, mavi hafif ticari (panelvan), turuncu ağır vasıta (kamyon). Lejant ekranın altında. |
| Turuncu bant (yalnızca S3) | 10.–60. dakikalarda kapalı olan şerit ve "YOL ÇALIŞMASI" yazısı. |

Notlar:

- Araçlar gerçek ölçüleriyle simüle edilir: otomobil 4.5 m, hafif ticari 5.8 m, kamyon 12 m. Görünürlük için GUI'de **1.2 kat** çizilirler. Bu oran, duran araçlar arasındaki güvenlik boşluğu nedeniyle kuyrukta üst üste binme yaratmaz (otomobil en fazla 1.55, kamyon en fazla 1.25 kata kadar çakışmasız çizilebilir).
- Simülasyon hızı araç çubuğundaki *Delay* ile ayarlanır (varsayılan 80 ms/adım). Fare tekerleğiyle yakınlaştırılabilir.
- Örnek görüntüler `ekran_goruntuleri/` klasöründedir: her senaryo için `*_koridor_*.png` ve `*_K1/K2/K3_yakin_*.png`.

## Seçilen bölge

**Sakarya / Adapazarı merkez — Milli Egemenlik Caddesi** (OSM verisi: 11.12.2026, Overpass API)

| Kavşak | Ad | Konum | OSM sinyal düğümü |
|---|---|---|---|
| K1 | Milli Egemenlik Cd. x Gökçe Sk. | 40.77207, 30.39235 | 2 |
| **K2 (merkez)** | Milli Egemenlik Cd. x Maliye Cd. x Harmanlık Sk. | 40.76974, 30.39003 | 4 |
| K3 | Milli Egemenlik Cd. x Zübeyde Hanım Cd. x Prof. Dr. Necmettin Erbakan Blv. | 40.76702, 30.38759 | 4 |

- Üç kavşak aynı ana cadde üzerinde ardışıktır (K1–K2 ~300 m, K2–K3 ~340 m), aralarında başka sinyal yoktur.
- Ana cadde ayrık taşıt yollu, yön başına 2 şeritlidir.
- Simülasyon ağı **sadeleştirilmiş koridordur**: Milli Egemenlik Cd. ve K1–K3'ün bütün kolları (44 kenar, 4.1 km yol).
  OSM'den alınan tam koridor ağının (170 kenar, 10.4 km) alt kümesidir; kavşaklara bağlanmayan mahalle sokakları
  çıkarıldı, yeni yol ya da bağlantı eklenmedi. Komşu sinyalli kavşaklar alan dışında olduğu için ağda **tam 3
  trafik ışığı** vardır. Ayrıntı: [`sonuclar/ag_sadelestirme_raporu.md`](sonuclar/ag_sadelestirme_raporu.md).
- Tam koridor ağı (`adapazari_uc_kavsak.net.xml`) depodadır: sade ağ ondan türetilir ve arka plan talebi onun
  üzerinde üretilir.
- **Tüm sinyaller OSM'deki gerçek `highway=traffic_signals` düğümlerine dayanır; yapay sinyal eklenmemiştir.**

Ayrıntılar: [`haritalar/secilen_bolge/harita_bilgisi.md`](haritalar/secilen_bolge/harita_bilgisi.md) (giriş/çıkış
yolları, şerit sayıları, her sinyal bağlantısı, faz tabloları) ve
[`sonuclar/osm_dogrulama_raporu.md`](sonuclar/osm_dogrulama_raporu.md) (SUMO ağı ↔ ham OSM karşılaştırması).

### Neden bu bölge?

Gebze, İzmit, Darıca/Çayırova, Adapazarı ve Pendik/Kartal, OpenStreetMap verisi (Overpass API) üzerinden
"aynı cadde üzerinde 150–450 m aralıklı, çevresinde başka sinyal olmayan 3 sinyalize kavşak" ölçütüyle tarandı:

- Darıca/Çayırova'da bu ölçütü sağlayan bir üçlü yoktu.
- İzmit ve Pendik'te öne çıkan üçlülerin iki ucu aslında aynı kavşağın iki taşıt yoluydu (30–45 m arayla).
- Gebze'deki üçlünün bir ucu tek kollu, blok ortası bir yaya sinyaliydi.
- Adapazarı'ndaki üçlü bütün ölçütleri sağlayan tek temiz seçenekti:
  - üç kavşak da OSM'de `highway=traffic_signals` olarak işaretli;
  - aynı ana cadde üzerinde ardışık ve K2 merkezde;
  - yön başına 2 şeritli, ayrık taşıt yollu ana cadde;
  - farklı yönlerden 3–4 kollu girişler.

Yalnızca bu bölge için harita üretildi. Tarama, bölge seçildikten sonra kullanılmadığı için tarama betikleri ve
diğer bölgelerin verileri depoda tutulmuyor.

## Proje belgeleri (`hocanin_isterleri/`)

| Dosya | İçerik |
|---|---|
| [`26_27Guz_YazLab_I_Proje_II_Dokuman.pdf`](hocanin_isterleri/26_27Guz_YazLab_I_Proje_II_Dokuman.pdf) | Proje tanımı: gereksinimler, senaryolar, kontrol algoritmaları, deneysel tasarım, değerlendirme ölçütleri, teslim kuralları |
| [`proje2-1.jpeg`](hocanin_isterleri/proje2-1.jpeg) | Sistem mimarisi: OSM → SUMO/TraCI → Kafka → Spark → eşik tabanlı karar servisi → ClickHouse / Grafana; sabit zamanlı ve adaptif kontrolün deneysel karşılaştırması |
| [`proje2-2.jpeg`](hocanin_isterleri/proje2-2.jpeg) | Trafik senaryoları (S1 normal, S2 yüksek yoğunluk, S3 kapasite azalması), kontrol algoritmaları (sabit zamanlı, eşik tabanlı, MADQN, QMIX, MAPPO) ve değerlendirme akışı |

Bu depo, mimarideki **"Gerçek Yol Ağı ve Senaryo"** ile **"SUMO / TraCI"** kutularını gerçekler (1. aşama).

## Klasör yapısı

```
TrafficProject/
├── S1_GUI_ac.bat, S2_GUI_ac.bat, S3_GUI_ac.bat    sumo-gui başlatıcıları (üç kavşak görünümü)
├── GUI_gorunum_secerek_ac.bat      senaryo + görünüm (üç kavşak / K1 / K2 / K3 yakın) seçmeli başlatıcı
├── docker-compose.yml              servisler: Kafka, Spark, karar servisi, ClickHouse, Grafana, simülasyon (SUMO)
├── docker/simulasyon/Dockerfile    simülasyon imajı (python 3.12-slim + SUMO 1.28.0 (eclipse-sumo) + confluent-kafka)
├── docker/spark/Dockerfile         Spark imajı (apache/spark 3.5.6 + Kafka bağlayıcısı + pandas/pyarrow)
├── docker/karar/Dockerfile         karar servisi imajı (python 3.12-slim + confluent-kafka)
├── docker/clickhouse/init/         ClickHouse şeması: Kafka'dan okuyan tablolar (01_tablolar.sh)
├── docker/grafana/                 Grafana: veri kaynağı ve pano tanımı (provisioning/), pano JSON'u (panolar/)
├── ayarlar/                        TÜM ayarlar (Python): genel, araç, senaryo, sinyal, adaptif, harita, canlı veri, Kafka, Spark, karar
├── yapilandirma/ayarlar.yaml       ARTIK KULLANILMIYOR (geçiş denetimi için saklandı)
├── haritalar/secilen_bolge/        OSM ham verisi, kırpılmış OSM, tam ağ (adapazari_uc_kavsak.net.xml),
│                                   simülasyon ağı (adapazari_uc_kavsak_sade.net.xml), binalar (.poly.xml),
│                                   yol tipleri (.typ.xml), harita_bilgisi.md
├── simulasyon/
│   ├── araclar/                    arac_tipleri.add.xml (binek, hafif_ticari, agir_vasita)
│   ├── trafik_isiklari/            sabit_zamanli.add.xml (K1–K3 sabit plan), adaptif_planlar.add.xml (A/B/C) — üretilir
│   ├── rotalar/<senaryo>/          tohum başına rota dosyaları (*_t42/43/44.rou.xml)
│   ├── gorunum/                    gui_ayarlari.xml (üç kavşak), gui_ayarlari_K1/K2/K3_yakin.xml, kavsak_etiketleri.add.xml (metin etiketleri)
│   └── senaryolar/<senaryo>/       <senaryo>.sumocfg, senaryo_etiketi.add.xml (+ S3: serit_kapatma.add.xml)
├── betikler/                       Python betikleri (aşağıda)
├── sonuclar/                       raporlar (*.md), metrik_ozeti.csv, grafikler/; koşu çıktıları <senaryo>/<kontrol>/t<tohum>/ (depoda değil)
├── ekran_goruntuleri/              sumo-gui anlık görüntüleri
└── hocanin_isterleri/              proje belgeleri (aşağıda)
```

## Depoyu klonladıktan sonra (başka bilgisayarda çalıştırma)

Depo, simülasyonun bütün bağımlılıklarını içerir: ham OSM verisi, ağ dosyaları, sinyal planları, araç tipleri,
9 rota dosyası, senaryo yapılandırmaları ve GUI görünümleri. Hiçbir dosyada bilgisayara özgü mutlak yol yoktur;
bütün yollar proje köküne göredir, internet bağlantısı gerekmez.

**Yalnızca Docker ile (önerilen):** `docker compose up -d --build` yeter (yukarıda, "En hızlı yol"). SUMO
container'da Eclipse SUMO'nun resmî Python paketiyle (`eclipse-sumo==1.28.0`) çalışır. Bu yol, depo temiz bir
klasöre klonlanıp boş Kafka / ClickHouse / Grafana ile denendi. Tanıtım koşusu Windows'taki SUMO 1.28.0 ile aynı
sonucu verdi: 3151 araç, ort. bekleme 170.75 s, aynı 16 plan değişikliği, 132 / 132 karar.

**Bilgisayarda (sumo-gui ile izlemek ya da Docker'sız çalıştırmak için):**

1. [SUMO 1.28](https://sumo.dlr.de/docs/Downloads.php) kurun ve `SUMO_HOME` ortam değişkenini tanımlayın
   (Windows kurucusu bunu kendisi yapar). `sumo-gui` komutunun PATH'te olduğunu `sumo-gui --version` ile kontrol edin.
2. Python 3.10+ ile: `pip install -r requirements.txt`
   Kafka, Spark, ClickHouse ve Grafana için ayrıca `docker compose up -d --build`
   (Kafka çalışmıyorsa sabit koşular yine çalışır, yalnızca uyarı yazar; adaptif koşular karar servisi için
   Kafka ister, Docker'sız denemek için `--karar yerel`).
3. Simülasyonu açın: Windows'ta `S1_GUI_ac.bat`, `S2_GUI_ac.bat`, `S3_GUI_ac.bat`; Linux/macOS'ta
   `sumo-gui -c simulasyon/senaryolar/S1_normal/S1_normal.sumocfg` (S2, S3 için tablodaki komutlar).
4. Metrikleri ve doğrulamayı üretmek için (koşu çıktıları depoda değildir, ~40 MB):
   `python betikler/ana.py --deney`, ardından `python betikler/dogrula.py` ve `python betikler/sinyal_dogrula.py`
   (Docker ile: her komutun başına `docker compose run --rm simulasyon` eklenir).

Not: Rota dosyaları depodadır; sabit zamanlı ve adaptif kontrol **aynı** rota dosyalarıyla karşılaştırılacaktır.
Klonlamada dosya tarihleri değiştiği için betikler rotaları aynı tohumla yeniden üretebilir; aynı SUMO sürümüyle
üretilen dosya depodakiyle bayt bayt aynıdır (denendi).

Depoda olmayanlar (`.gitignore`): ara çıktılar, ham koşu çıktıları ve Python önbelleği. Hepsi betiklerle
yeniden üretilir. Ayrıntı: [`sonuclar/proje_temizlik_raporu.md`](sonuclar/proje_temizlik_raporu.md).

## Kurulum ve yeniden üretim

Gereksinimler: SUMO 1.28 (`SUMO_HOME` tanımlı), Python 3.10+, `pip install -r requirements.txt` (matplotlib, confluent-kafka).
Ham OSM verisi depoda olduğu için `kurulum.py` internetten indirme yapmaz.

```bash
python betikler/kurulum.py                                    # OSM -> ağ -> sinyal planları -> senaryolar -> harita bilgisi
python betikler/ana.py --deney                                # 3 senaryo x sabit/adaptif x 3 tohum, tablolar
python betikler/dogrula.py                                    # 10 maddelik doğrulama + kuyruk grafiği
python betikler/osm_dogrula.py                                # SUMO ağı ↔ ham OSM verisi karşılaştırması
python betikler/sinyal_dogrula.py                             # K1–K3 sinyal ve çakışma testi (S1, S2, S3)
python betikler/ekran_goruntusu_al.py                         # sumo-gui ekran görüntüleri
```

| Betik | Görev |
|---|---|
| `osm_indir.py` | Overpass'tan OSM verisi (dosya varsa indirmez) |
| `osm_kirp.py` | OSM'yi alan kutusuna kırpar (ham veri değişmez) |
| `ag_olustur.py` | netconvert (koridor çokgeni, OSM sinyalleri), K3 düğüm birleştirme, U dönüşü kaldırma, K1–K3 adlandırma, polyconvert |
| `ana.py` | **Ana çalıştırma betiği**: senaryo × kontrol × tohum, sinyal/rota güncelliği, sonuç tabloları |
| `adaptif_kontrol.py` | Adaptif kontrolün SUMO tarafı (TraCI): karar servisinden kararı alır ya da yerel karar verir; döngü başında uygulama, güvenlik denetimi, gecikme kaydı |
| `esik_karari.py` | Eşik kuralı (saf Python): düzey, ardışık pencere, hysteresis, minimum kontrol aralığı, A/B/C seçimi |
| `karar_servisi.py` | Karar servisi (Docker): `trafik.gostergeler` → eşik kuralı → `trafik.kararlar` |
| `clickhouse_ozet.py` | ClickHouse izleme/test aracı: satır sayıları, koşular, gecikmeler, hatalar, serbest sorgu |
| `performans.py` | Sistem performansı: koşu gecikme / kayıt/s / süreklilik ölçümü, yük testi, rapor ve grafikler |
| `uctan_uca_test.py` | Uçtan uca test: bütün zinciri gerçek servislerle çalıştırıp 24 denetim yapar (GEÇTİ / KALDI) |
| `grafana_pano_uret.py` | Grafana panosunu (`docker/grafana/panolar/trafik_canli.json`) ayarlardan üretir |
| `canli_veri.py` | Sabit ve adaptif için ortak TraCI döngüsü; 22 E2 detektöründen canlı ölçüm → JSONL (+ Kafka) |
| `kafka_yayinci.py` | Canlı kayıtları Kafka'ya gönderen üretici (topic oluşturma, hata yönetimi, teslim sayıları) |
| `kafka_tuket.py` | Kafka topic'lerini okuyan izleme/test aracı (`--ozet`, `--topic kosular`, `--sayi N`) |
| `spark_gostergeler.py` | Spark Structured Streaming servisi: `trafik.olcumler` → kavşak göstergeleri → `trafik.gostergeler` + terminal |
| `pencere_gostergeleri.py` | Pencere hesabı (saf pandas, Spark'sız test edilebilir): filigran, tekrar/geç kayıt, kapsam |
| `sinyal_planlari_olustur.py` | Sabit planı ve adaptif A/B/C planlarını yazar; **çakışan hareketlere aynı anda yeşil verilmediğini**, sarı geçişlerini ve min/max yeşili doğrular |
| `ag_sadelestir.py` | Tam ağdan simülasyon ağı (K1–K3 koridoru ve kolları) + geometri / bağlantı / linkIndex doğrulaması |
| `talep_olustur.py` | Tohumlu Poisson talebi + yan yol akışı + randomTrips arka plan (tam ağda üretilip sade ağa izdüşürülür) → duarouter; `toplam_arac` ölçeği |
| `senaryo_hazirla.py` | .sumocfg, detektörler, S3 kapatma, GUI görünümü, başlatıcılar |
| `senaryo_calistir.py` | Tek koşuyu çalıştırır (`ana.py` kullanır); eski komutlar da çalışır (sabit kontrol) |
| `sonuclari_ozetle.py` | Diskteki bütün koşulardan metrik tablosu ve sabit ↔ adaptif karşılaştırması |
| `dogrula.py` | Doğrulama raporu ve grafik |
| `sinyal_dogrula.py` | K1–K3 sinyal testi: faz başına yeşil hareketler, çalışma anında çakışan yeşil, kırmızıda geçiş, kavşak içi çarpışma (S1–S3) |
| `osm_dogrula.py` | Gerçek konum / OSM doğrulama raporu (`sonuclar/osm_dogrulama_raporu.md`) |

Parametreler kod içine gömülü değildir; hepsi `ayarlar/` klasöründeki Python dosyalarındadır (yukarıdaki tablo).

## Trafik ışıkları (sabit zamanlı, çakışmasız, döngü 100 s)

Kural: **aynı anda yeşil yanan iki hareket ne kesişir ne de aynı çıkış şeridine birleşir.** İzinli (karşı akışa yol
vererek) sola dönüş yoktur; sola dönüşler korumalı fazda geçer. Her yeşilin ardından 3 s sarı ve 2 s güvenlik geçişi
(biten yönler kırmızı) gelir. Fazlar `ayarlar/sinyal_ayarlari.py` içinde "yeşil bağlantı kümeleri" olarak yazılır;
`sinyal_planlari_olustur.py` sarı/güvenlik geçişlerini ekler ve planı ağın çakışma matrisiyle doğrular.

| Kavşak | Ana fazlar (yeşil süre) | Ofset |
|---|---|---|
| K1 | Gökçe Sk. 23 s → MEC kuzeydoğu kolu düz + korumalı sol 12 s → MEC iki yön düz (+ K2'den gelen sağ) 50 s | 12 s |
| K2 | MEC K1'den gelen kol düz + korumalı sol 7 s → MEC iki yön düz + sağlar 27 s → MEC K3'ten gelen kol düz + korumalı sol 18 s → Harmanlık Sk. 7 s → Maliye Cd. 16 s | 18 s |
| K3 | MEC iki yön düz 28 s → MEC güneybatı kolu düz + korumalı sol 10 s → Zübeyde Hanım doğu taşıt yolu 12 s → Zübeyde Hanım batı taşıt yolu 9 s → Erbakan Blv. 16 s | 0 s |

Ofsetler Milli Egemenlik Cd. kuzeydoğu yönü için yeşil dalga oluşturur (K3 → K2 → K1). Her fazda hangi bağlantının
yeşil olduğu ve çalışma anı testleri: [`sonuclar/sinyal_dogrulama_raporu.md`](sonuclar/sinyal_dogrulama_raporu.md);
gerekçeler ve eski plandaki hatalar: [`sonuclar/sinyal_duzenleme_raporu.md`](sonuclar/sinyal_duzenleme_raporu.md).
Yakın çekim görünümlerinde her durma çizgisinde SUMO bağlantı numarası (linkIndex) yazar; tablolar bu numaraları kullanır.

## Araç tipleri ve talep

| Tip | SUMO sınıfı | Uzunluk | Azami hız | İvme / yavaşlama | Pay (ana akış) |
|---|---|---|---|---|---|
| `binek` | passenger | 4.5 m | 50 m/s (yol sınırı uygulanır) | 2.6 / 4.5 m/s² | %80 |
| `hafif_ticari` | delivery | 5.8 m | 38.9 m/s | 2.0 / 4.0 m/s² | %13 |
| `agir_vasita` | truck | 12 m | 25 m/s | 1.1 / 3.5 m/s² | %7 |

Talebin bileşenleri:

- **Ana akışlar:** 6 girişten Poisson gelişler ve hedef dağılımları. Örneğin MEC'in iki ucundan 650'şer, Maliye Cd.'den 240, Zübeyde Hanım Cd.'den 200 + 130, Erbakan Blv.'den 150 araç/sa.
- **Yan yol:** Gökçe Sk.'tan 120 araç/sa.
- **Arka plan:** 120 araç/sa rastgele yolculuk, tam ağda üretilir; rotasının koridordaki kesimi simüle edilir
  (ör. yan sokaktan MEC'e girip başka bir yan sokağa sapan araç, MEC'teki kesimi boyunca). Koridora hiç girmeyen
  ~30 araç/sa çıkarılır.

Toplam S1 talebi saatte ~2200 araçtır. Rotalar duarouter ile en kısa süreye göre hesaplanır. Dinamik yeniden
rotalama kapalıdır: araçlar rota dosyasındaki rotayı izler, böylece sabit zamanlı ve adaptif kontrol aynı rota
dosyalarıyla karşılaştırılabilir (PDF bölüm 7).
Aynı tohum aynı talebi üretir (S3 talebi S1 ile birebir aynıdır).

## Senaryolar (aynı ağ, aynı sinyal planları; ayarlar: `ayarlar/senaryolar.py`)

| Senaryo | Tanım |
|---|---|
| **S1** Normal | Baz talep, dengeli akış, olağan kuyruklar. |
| **S2** Yüksek yoğunluk | 10.–45. dk arasında MEC iki ucunda ×1.6 / ×1.4, Maliye ×1.6, Zübeyde ×1.4; Gökçe Sk. yan yol katılımı ×3 (120 → 360 araç/sa); genel ×1.05. |
| **S3** Kapasite azalması | S1 talebi + 10.–60. dk arasında K3'ün güneybatı yaklaşımında (MEC kuzeydoğu yönü, son ~188 m) **sağ şerit kapalı**, çalışma bölgesinde 30 km/sa sınırı. Kapatma önceden duyurulmuş kabul edilir (rerouter + kapatmayı bilen rota hesabı); sade ağda bu yaklaşımı atlatan bir yol olmadığı için araçlar açık şeride geçer. |

## Test ve doğrulama sonuçları

`python betikler/dogrula.py` → **10/10 kontrol geçti** ([`sonuclar/dogrulama_raporu.md`](sonuclar/dogrulama_raporu.md)):

1. Ağ sorunsuz yükleniyor: 44 kenar, 37 düğüm, 3 trafik ışığı.
2. Ağda tam 3 sinyalize kavşak var ve her birinin 60 m çevresinde OSM sinyal düğümü bulunuyor.
3. Kavşaklar birbirine bağlı: K1→K2 304 m, K2→K3 339 m, K3→K2 323 m, K2→K1 287 m. Arada başka sinyal yok.
   (Ölçü kenar uzunluklarının toplamıdır. Tam ağdaki 268 m / 283 m ile fark, ara kavşak alanlarının küçülmesinden
   gelir: K3→K2 yolu iki ağda da aynı 6 kenardır ve kavşak içleriyle birlikte 339 m'dir.)
4. Trafik ışıkları:
   - Hiçbir fazda çakışan (kesişen ya da aynı şeride birleşen) iki bağlantı yeşil değil; `G` ve `g` ayrımı yapılmadan,
     sarı yanan bağlantılar da dahil denetlenir. Her yeşil→kırmızı geçişinde sarı var.
   - Tüm fazlar simülasyonda görüldü (K1 9/9, K2 15/15, K3 15/15).
5. S1'de 2175 aracın tamamı rotasını bitirdi: 1766 binek, 262 hafif ticari, 147 ağır vasıta, 27 farklı başlangıç kenarı, %100 tamamlanma, 0 ışınlanma.
6. Kırmızı ışık davranışı:
   - Kırmızıda kavşağa giren araç: **0**.
   - Kırmızıda duran 1025 farklı araç var, yeşilde 5075 geçiş oldu.
7. S2, S1'e göre: bekleme 51.0 → 195.9 s, K1–K3 toplam kuyruk 32.9 → 133.0 araç, hız 25.2 → 13.9 km/sa.
8. S3, S1'e göre:
   - K3 ortalama kuyruğu 16.1 → 23.6 araç, en uzun kuyruk 123 → 150 m.
   - Bekleme 51.0 → 69.7 s, seyahat süresi 143 → 171 s.
   - 0 ışınlanma.

`python betikler/sinyal_dogrula.py` → S1, S2, S3'te her simülasyon adımında **çakışan yeşil 0**, **kırmızıda giren 0**,
**çarpışma 0** (K1–K3 içinde ve dışında) ([`sonuclar/sinyal_dogrulama_raporu.md`](sonuclar/sinyal_dogrulama_raporu.md)).

`python betikler/ag_sadelestir.py` → korunan yolların ekseni, şeritleri, aralarındaki 88 bağlantı ve K1–K3'ün
linkIndex sıraları tam ağla aynı ([`sonuclar/ag_sadelestirme_raporu.md`](sonuclar/ag_sadelestirme_raporu.md)).

**3 tohum ortalaması** (42, 43, 44; ilk 300 s ısınma dışlandı — [`sonuclar/senaryo_karsilastirma.md`](sonuclar/senaryo_karsilastirma.md)):

| Metrik | S1 | S2 | S3 |
|---|---|---|---|
| Araç sayısı | 2227 | 3129 | 2213 |
| Tamamlanma | %100 | %98.7 | %98.5 |
| Ort. seyahat süresi (s) | 152.8 ± 9.1 | 337.8 ± 22.6 | 181.3 ± 9.1 |
| Ort. bekleme (s) | 59.4 ± 7.7 | 196.6 ± 16.8 | 78.5 ± 7.8 |
| Ort. duruş sayısı | 1.9 | 5.2 | 2.5 |
| Ort. hız (km/sa) | 24.3 | 14.2 | 21.0 |
| Throughput (araç/sa) | 2223 | 2778 | 1976 |
| CO2 / araç (g) | 465 | 923 | 530 |
| Işınlanma | 0 | 1.0 | 0 |
| K1 / K2 / K3 ort. kuyruk (araç) | 4.0 / 15.9 / 19.2 | 31.9 / 45.7 / 56.4 | 3.9 / 14.2 / **26.9** |

Bu değerler çakışmasız sinyal planıyla ölçüldü. Önceki (izinli sol dönüşlü, çakışmalı) planla S1 bekleme 29.1 s idi;
fark ve nedeni [`sonuclar/sinyal_duzenleme_raporu.md`](sonuclar/sinyal_duzenleme_raporu.md) içinde.

Kuyruk zaman serileri: `sonuclar/grafikler/kavsak_kuyruklari_S1_S2_S3.png`.

### Sabit zamanlı ↔ adaptif kontrol (3 tohum ortalaması)

`python betikler/ana.py --deney` (16.12.2026, Docker'daki `simulasyon` servisiyle). Adaptif koşularda kararları
karar servisi verdi (kapalı çevrim: SUMO → Kafka → Spark → karar servisi → SUMO). Sabit ve adaptif koşular aynı rota
dosyalarını ve aynı tohumları kullandı. 18 koşunun hepsi tamamlandı: adaptif koşularda **eksik karar 0**, Kafka
teslimi tam, ölçüm → karar gecikmesi ort. 2.0–2.3 s (p95 ≤ 2.95 s). Tam tablo:
[`sonuclar/kontrol_karsilastirma.md`](sonuclar/kontrol_karsilastirma.md).

| Metrik | S1 sabit → adaptif | S2 sabit → adaptif | S3 sabit → adaptif |
|---|---|---|---|
| Ort. bekleme (s, ağ içinde) | 59.4 → 59.1 (−0.6%) | 196.6 → 162.6 (**−17.3%**) | 78.5 → 85.2 (+8.5%) |
| Ort. giriş gecikmesi (s, ağa girmeden önce) | 0.5 → 0.5 | 98.7 → 54.8 (**−44.4%**) | 194.1 → 171.3 (−11.7%) |
| Bekleme + giriş gecikmesi (s) | 60.0 → 59.6 | 295.3 → 217.4 (**−26.4%**) | 272.5 → 256.5 (−5.9%) |
| Ort. seyahat süresi (s) | 152.8 → 152.6 | 337.8 → 292.4 (**−13.4%**) | 181.3 → 189.3 (+4.4%) |
| Throughput (araç/sa) | 2223 → 2224 | 2778 → 2950 (+6.2%) | 1976 → 1986 (+0.5%) |
| Ağa hiç giremeyen araç | 0 → 0 | 48.0 → 1.0 | 14.0 → 0.3 |
| Plan değişikliği (koşu başına) | 2–4 | 13–16 | 2–10 |
| Çalışma anında çakışan yeşil | 0 | 0 | 0 |

- **S1:** adaptif kontrol çoğunlukla A (baz) planında kalır; fark ihmal edilebilir. Beklenen davranış budur.
- **S2:** belirgin iyileşme (bekleme, seyahat süresi, giriş gecikmesi, throughput; ağa giremeyen araç 48 → 1).
- **S3:** karışık. K3'e verilen ek yeşil (B planı) ağa giren araç sayısını artırır: giriş gecikmesi −12%, ağa
  giremeyen araç 14 → 0.3; ama bu araçlar ağ içinde K3 kuyruğuna eklendiği için ağ içi bekleme +8.5% artar. Araç
  başına toplam gecikme (bekleme + giriş gecikmesi) 272.5 → 256.5 s (−5.9%). Eşikler S3'e göre ayarlanmadı (bkz.
  `ayarlar/adaptif_ayarlar.py` → `ESIKLER` seçim kuralı).
- **Önceki deneyle fark:** 12.12.2026'daki ilk deneyde karar SUMO ile aynı süreçte, pencere bitişinde veriliyordu
  (`--karar yerel`; karar servisi henüz yoktu). Karar servisinin kararı ise Spark'ın pencereyi filigranla kapatması
  için pencere bitişinden 10 simülasyon saniyesi sonra gelir (`spark_ayarlari.py` → `gecikme_toleransi_s`). Plan bir
  sonraki döngü başında uygulandığından bu 10 s bazı değişiklikleri bir döngü kaydırır; sonraki pencerelerin
  ölçümleri ve kararları da buna göre değişir (S2 t42: 13 → 16 plan değişikliği). Sonuçların yönü aynı kaldı (S2
  bekleme −17.7% → −17.3%). Denendi: aynı koşu `--karar yerel` ile eski tablodaki değeri birebir verir (S2 t42
  bekleme 171.19 s, 13 değişiklik). Sabit zamanlı koşuların 9'u da öncekiyle bayt bayt aynı.
- **Tekrarlanabilirlik:** aynı koşu tekrarlandığında kararların hepsi aynıdır (S2 t42 karar servisiyle 14 kez; bilgisayardaki
  Windows SUMO'su ve Docker'daki Linux SUMO'su: [`sonuclar/uctan_uca_test_raporu.md`](sonuclar/uctan_uca_test_raporu.md)).


Hocanın isterlerine göre madde madde durum, OSM doğrulaması ve görsel değerlendirme: [`sonuclar/degerlendirme_raporu.md`](sonuclar/degerlendirme_raporu.md) ve [`sonuclar/osm_dogrulama_raporu.md`](sonuclar/osm_dogrulama_raporu.md).

## Bilinen sınırlamalar

- **Senkron kapalı çevrim.** Simülasyon her pencere sonunda kararı bekler (yukarıda); sonuçlar gerçek zamanlı bir
  sistemin "karar zamanında geldi" durumunu temsil eder. Ölçülen gecikme (~2.5 s) duvar saatidir; bekleme sırasında
  simülasyon zamanı ilerlemez.
- **Karar servisinin durumu bellektedir.** Servis bir koşunun ortasında yeniden başlarsa o koşunun ardışık pencere
  sayaçları sıfırlanır. Minimum kontrol aralığı karar anına (pencere bitişi) göre sayılır.
- **Saat farkı:** SUMO bilgisayarda çalıştığında gecikme Windows ve Docker (WSL2) saatleri arasındaki farkı içerir;
  ölçümde bu fark milisaniye düzeyindedir. `simulasyon` servisiyle bütün servisler aynı saati kullanır.
- **sumo-gui container'da yoktur.** Simülasyonu görsel izlemek için SUMO bilgisayara kurulmalıdır (`*_GUI_ac.bat`
  ya da `--gui`); Docker'daki koşular `sumo` (arayüzsüz) ile yapılır ve Grafana'dan izlenir.
- **Bekleme süresi ağa giriş gecikmesini içermez.** S2/S3'te araçların bir kısmı giriş şeridi dolu olduğu için ağın
  dışında bekler (S3'te kapatılan `89795741#1` aynı zamanda MEC güneybatı giriş kenarıdır). Bu yüzden tablolarda
  `ort_giris_gecikmesi_s` ve `giremeyen_arac` ayrıca raporlanır; karşılaştırmada ikisi birlikte okunmalıdır.

- **S3 etkisi belirgin ama yereldir.** Kapatılan yaklaşımda K3 ortalama kuyruğu S1'e göre +%36 (19.4 → 26.4 araç), tepe kuyruk detektör sınırına (150 m) ulaşıyor; ağ ortalamasında bekleme +%31, seyahat süresi +%18.
  - Denenip bırakılan kapatma yerleri: kavşaklar arası orta kesim etkisiz kaldı. K2 yaklaşımları ise yan sokakları veya dönüşleri kapattığı için uygun değildi.
- **Çakışmasız sinyal planı gecikmeyi artırır.** OSM'de ayrı sol dönüş şeridi yok; sola dönmek için bekleyen araç ortak şeritteki düz akımı da tutuyor.
- **S2 sade ağda tam ağdan daha ağır** (bekleme 158 → 197 s). Tam ağda S2'de araçların bir kısmı mahalle
  sokaklarından K2'yi atlayarak kuyruktan kaçıyordu. Sade ağda bu kaçış yolu yok ve dinamik yeniden rotalama kapalı;
  tam ağda da yeniden rotalama kapatılınca bekleme 148 → 178 s oluyor (tohum 42). Yani farkın çoğu bu kaçış yolunun
  kapanmasından gelir.
- **S2'de seyrek ışınlanma:** zirvede kilitlenmeyi çözmek için 3 tohumun ikisinde 1 ve 2 araç ışınlandı (300 s bekleme sonrası; ortalama 1.0).
- **E2 kuyruk ölçümü** giriş başına 150 m ile sınırlıdır; daha uzun kuyruklar 150 m olarak görünür. GUI yapılandırmasında detektörler görsel sadelik için yüklenmez; ölçümler `senaryo_calistir.py` koşularından alınır.
- **Görsel ayarlar trafik mantığını değiştirmez.** Görünüm dosyaları yalnızca sumo-gui'yi etkiler; metrikler `sumo` ile ölçülür.
- **OSM verisi kaynaklı noktalar:**
  - Zübeyde Hanım Cd.'nin iki taşıt yolu da OSM'de kavşağa doğru tek yöndür; olduğu gibi kullanıldı.
  - Erbakan Blv.'de şerit etiketi olmadığından tek şerit varsayıldı.
  - Dönüş şeridi (`turn:lanes`) bilgisi olmadığından şerit–yön atamalarını netconvert tahmin etti.
- **Kırpma hatası düzeltildi:** OSM kırpma betiğindeki bir hata, kesilen yolların dosyada ilişkilerden sonra yazılmasına ve netconvert'in bunları atlamasına yol açıyordu. Hata düzeltildi; arşivdeki v1 ağı bu hatayla üretilmişti.
