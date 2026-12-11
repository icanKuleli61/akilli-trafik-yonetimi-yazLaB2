# Gerçek Zamanlı Büyük Veri Tabanlı Adaptif Trafik Sinyal Kontrol Sistemi — 1. Aşama: SUMO Simülasyon Ortamı

Gerçek bir şehir yol ağı (OpenStreetMap) üzerinde **birbirine bağlı 3 sinyalize kavşak** (K1, K2, K3),
çalışan sabit zamanlı trafik ışıkları, üç araç tipi ve üç trafik senaryosu (S1, S2, S3) içeren SUMO ortamı.

> Bu aşamada Kafka, Spark, ClickHouse, Grafana, eşik tabanlı adaptif kontrol ve MADQN / QMIX / MAPPO
> **geliştirilmemiştir**; sonraki aşamalarda bu ortamın üzerine kurulacaktır.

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
├── yapilandirma/ayarlar.yaml       TÜM parametreler (harita, kavşaklar, sinyal planları, talep, senaryolar, görünüm)
├── haritalar/secilen_bolge/        OSM ham verisi, kırpılmış OSM, tam ağ (adapazari_uc_kavsak.net.xml),
│                                   simülasyon ağı (adapazari_uc_kavsak_sade.net.xml), binalar (.poly.xml),
│                                   yol tipleri (.typ.xml), harita_bilgisi.md
├── simulasyon/
│   ├── araclar/                    arac_tipleri.add.xml (binek, hafif_ticari, agir_vasita)
│   ├── trafik_isiklari/            sabit_zamanli.add.xml (K1–K3 faz planları)
│   ├── rotalar/<senaryo>/          tohum başına rota dosyaları (*_t42/43/44.rou.xml)
│   ├── gorunum/                    gui_ayarlari.xml (üç kavşak), gui_ayarlari_K1/K2/K3_yakin.xml, kavsak_etiketleri.add.xml (metin etiketleri)
│   └── senaryolar/<senaryo>/       <senaryo>.sumocfg, senaryo_etiketi.add.xml (+ S3: serit_kapatma.add.xml)
├── betikler/                       Python betikleri (aşağıda)
├── sonuclar/                       raporlar (*.md), metrik_ozeti.csv, grafikler/; koşu çıktıları <senaryo>/ altına yazılır (depoda değil)
├── ekran_goruntuleri/              sumo-gui anlık görüntüleri
└── hocanin_isterleri/              proje belgeleri (aşağıda)
```

## Depoyu klonladıktan sonra (başka bilgisayarda çalıştırma)

Depo, simülasyonun bütün bağımlılıklarını içerir: ham OSM verisi, ağ dosyaları, sinyal planları, araç tipleri,
9 rota dosyası, senaryo yapılandırmaları ve GUI görünümleri. Hiçbir dosyada bilgisayara özgü mutlak yol yoktur;
bütün yollar proje köküne göredir, internet bağlantısı gerekmez.

1. [SUMO 1.28](https://sumo.dlr.de/docs/Downloads.php) kurun ve `SUMO_HOME` ortam değişkenini tanımlayın
   (Windows kurucusu bunu kendisi yapar). `sumo-gui` komutunun PATH'te olduğunu `sumo-gui --version` ile kontrol edin.
2. Python 3.10+ ile: `pip install -r requirements.txt`
3. Simülasyonu açın: Windows'ta `S1_GUI_ac.bat`, `S2_GUI_ac.bat`, `S3_GUI_ac.bat`; Linux/macOS'ta
   `sumo-gui -c simulasyon/senaryolar/S1_normal/S1_normal.sumocfg` (S2, S3 için tablodaki komutlar).
4. Metrikleri ve doğrulamayı üretmek için (koşu çıktıları depoda değildir, ~40 MB):
   `python betikler/senaryo_calistir.py --senaryo hepsi --tum-tohumlar`, ardından `python betikler/dogrula.py`
   ve `python betikler/sinyal_dogrula.py`.

Not: Rota dosyaları depodadır; sabit zamanlı ve adaptif kontrol **aynı** rota dosyalarıyla karşılaştırılacaktır.
Klonlamada dosya tarihleri değiştiği için betikler rotaları aynı tohumla yeniden üretebilir; aynı SUMO sürümüyle
üretilen dosya depodakiyle bayt bayt aynıdır (denendi).

Depoda olmayanlar (`.gitignore`): ara çıktılar, ham koşu çıktıları ve Python önbelleği. Hepsi betiklerle
yeniden üretilir. Ayrıntı: [`sonuclar/proje_temizlik_raporu.md`](sonuclar/proje_temizlik_raporu.md).

## Kurulum ve yeniden üretim

Gereksinimler: SUMO 1.28 (`SUMO_HOME` tanımlı), Python 3.10+, `pip install -r requirements.txt`.
Ham OSM verisi depoda olduğu için `kurulum.py` internetten indirme yapmaz.

```bash
python betikler/kurulum.py                                    # OSM -> ağ -> sinyal planları -> senaryolar -> harita bilgisi
python betikler/senaryo_calistir.py --senaryo hepsi --tum-tohumlar   # 3 senaryo x 3 tohum, metrik tablosu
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
| `sinyal_planlari_olustur.py` | Faz planlarını yazar; **çakışan hareketlere aynı anda yeşil verilmediğini** ağın çakışma matrisinden doğrular |
| `ag_sadelestir.py` | Tam ağdan simülasyon ağı (K1–K3 koridoru ve kolları) + geometri / bağlantı / linkIndex doğrulaması |
| `talep_olustur.py` | Tohumlu Poisson talebi + yan yol akışı + randomTrips arka plan (tam ağda üretilip sade ağa izdüşürülür) → duarouter |
| `senaryo_hazirla.py` | .sumocfg, detektörler, S3 kapatma, GUI görünümü, başlatıcılar |
| `senaryo_calistir.py` | Senaryoları komut satırından (`sumo`) ya da `--gui` ile çalıştırır, metrikleri özetler |
| `dogrula.py` | Doğrulama raporu ve grafik |
| `sinyal_dogrula.py` | K1–K3 sinyal testi: faz başına yeşil hareketler, çalışma anında çakışan yeşil, kırmızıda geçiş, kavşak içi çarpışma (S1–S3) |
| `osm_dogrula.py` | Gerçek konum / OSM doğrulama raporu (`sonuclar/osm_dogrulama_raporu.md`) |

Parametreler kod içine gömülü değildir; başka bir ağ için `yapilandirma/ayarlar.yaml` uyarlanır.

## Trafik ışıkları (sabit zamanlı, çakışmasız, döngü 100 s)

Kural: **aynı anda yeşil yanan iki hareket ne kesişir ne de aynı çıkış şeridine birleşir.** İzinli (karşı akışa yol
vererek) sola dönüş yoktur; sola dönüşler korumalı fazda geçer. Her yeşilin ardından 3 s sarı ve 2 s güvenlik geçişi
(biten yönler kırmızı) gelir. Fazlar `yapilandirma/ayarlar.yaml` içinde "yeşil bağlantı kümeleri" olarak yazılır;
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

## Senaryolar (aynı ağ, aynı sinyal planı)

| Senaryo | Tanım |
|---|---|
| **S1** Normal | Baz talep, dengeli akış, olağan kuyruklar. |
| **S2** Yüksek yoğunluk | 10.–45. dk arasında MEC iki ucunda ×1.6 / ×1.4, Maliye ×1.6, Zübeyde ×1.4; Gökçe Sk. yan yol katılımı ×3; genel ×1.05. |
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

Hocanın isterlerine göre madde madde durum, OSM doğrulaması ve görsel değerlendirme: [`sonuclar/degerlendirme_raporu.md`](sonuclar/degerlendirme_raporu.md) ve [`sonuclar/osm_dogrulama_raporu.md`](sonuclar/osm_dogrulama_raporu.md).

## Bilinen sınırlamalar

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
