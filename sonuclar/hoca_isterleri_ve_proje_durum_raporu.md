# Hoca İsterleri ve Proje Durum Raporu

**Tarih:** 12.12.2026 · **Kaynak belgeler:** `hocanin_isterleri/26_27Guz_YazLab_I_Proje_II_Dokuman.pdf` (2 sayfa), `proje2-1.jpeg`, `proje2-2.jpeg`
**Son teslim:** 25 Aralık 2026, 17.00 (PDF §10). Bu rapordan sonra **13 gün** kalıyor.

Bu bir denetim raporudur. Proje kodunda, ağda ve ayarlarda hiçbir değişiklik yapılmadı; commit atılmadı. Testler
projenin geçici kopyalarında çalıştırıldı, projedeki `sonuclar/` klasörünün üzerine yazılmadı. Önceki raporlardaki
sonuçlar doğru kabul edilmedi; her bulgu aşağıda belirtilen bir test ya da dosya ile yeniden doğrulandı.

Durum etiketleri:

| Etiket | Anlamı |
|---|---|
| ✅ **Tamamlandı ve test edildi** | Kodu var ve bu denetimde çalıştırılarak doğrulandı |
| 🟡 **Kodlandı, yeterince test edilmedi** | Kodu var, ama bir kısmı ya da tamamı bu denetimde denenemedi |
| ❌ **Eksik** | Projede yok |
| 🔧 **Hatalı / düzeltilmeli** | Var, ama bu denetimde bir kusur bulundu |

---

## 0. Özet

- **SUMO simülasyon aşaması (PDF §3 ve §7'nin simülasyon tarafı) neredeyse kapandı.**
  - Ağ, 3 kavşak, S1/S2/S3, sabit ve adaptif kontrol, 3 tohumla 18 koşu ve karşılaştırma tablosu çalışıyor ve
    bağımsız olarak doğrulandı.
  - Proje OSM'den baştan kuruldu; tarih satırları dışında bütün dosyalar aynı üretildi. 18 koşu ikinci kez
    çalıştırıldı; araç kayıtları bayt bayt aynı çıktı.
- **Bu denetimde bulunan tek gerçek kod hatası:** adaptif plan değişiminde sinyal döngüsü her seferinde **1 s
  kayıyor** (bkz. §4.3). Güvenliği etkilemiyor, ama kavşaklar arası koordinasyonu (ofsetleri) bozuyor ve adaptif
  sonuçları hafifçe olumsuz etkiliyor. Küçük bir düzeltme.
- **Hocanın asıl istediği sistemin büyük kısmı henüz yok:**
  - Kafka, Spark Structured Streaming, ClickHouse, Grafana ve Docker Compose (PDF §4–§6).
  - Ayrı karar servisi (PDF §4).
  - Uçtan uca gecikme ölçümü (PDF §7–§8).
  - Karşılaştırma grafikleri ve final raporu (PDF §9).

  Bunlar PDF'de **zorunlu**dur.
- **Sıradaki tek adım:** döngü kayması hatasını düzelt ve 18 koşuyu yeniden üret. Ardından simülasyon aşamasını
  kapatıp Docker Compose + Kafka + TraCI üreticisine geç. Gerekçe §7'de.

---

## 1. Hocanın isterleri ve karşılanma durumu

PDF bölüm numaraları köşeli parantez içinde verilmiştir. "Test" sütunu, bu denetimde neyin çalıştırıldığını gösterir.

### 1.1 Veri seti, harita ve senaryolar (PDF §3)

| # | Hocanın istediği | Projedeki karşılığı | Test (bu denetim) | Durum |
|---|---|---|---|---|
| 1 | Gerçek bir konumdan seçilmiş ağ; tercihen OSM [§3] | Adapazarı, Milli Egemenlik Cd. — `haritalar/secilen_bolge/adapazari_uc_kavsak.osm.xml` → `ag_olustur.py`, `ag_sadelestir.py` → `adapazari_uc_kavsak_sade.net.xml` | `kurulum.py` temiz kopyada çalıştı: OSM → kırpma → netconvert → sadeleştirme → sinyal → rotalar. Üretilen ağ ve poligon dosyaları projedekiyle aynı (tarih satırı hariç). `osm_dogrula.py`: GEÇTİ | ✅ |
| 2 | Birbirini etkileyen en az 3 bağlantılı sinyalize kavşak [§3] | K1, K2, K3 (`ayarlar/harita_ayarlari.py` → `KAVSAKLAR`) | `dogrula.py` kontrol 1–3: ağda 3 ışık (K1 9, K2 15, K3 15 bağlantı). Aralarında başka sinyal yok; MEC üzerinden K1→K2 304 m, K2→K3 339 m, K3→K2 323 m, K2→K1 287 m | ✅ |
| 3 | En az 1 normal senaryo [§3] | S1 (`ayarlar/senaryolar.py`) | 3 tohum, 2 kontrol: ışınlanma 0, tamamlanma %100, giremeyen araç 0 | ✅ |
| 4 | En az 2 yoğunluk/bozulma senaryosu; örnekler: belirli yönde ani talep artışı, yan yoldan yüksek katılım, tek şerit kapasite azalması, belirli kavşakta biriken kuyruk [§3] | S2: ani talep artışı + yan yoldan yüksek katılım. S3: tek şerit kapasite azalması | Rota dosyalarından giriş başına araç/saat ölçüldü (§3.2). S3'te kapalı şeride TraCI ile bakıldı (§3.3) | ✅ |
| 5 | Talep kontrollü ve tekrarlanabilir biçimde sentetik olabilir [§3] | Tohumlu Poisson talebi (`talep_olustur.py`) + randomTrips arka plan | Rota dosyaları temiz kopyada yeniden üretildi, bayt bayt aynı | ✅ |
| 6 | Senaryolar aynı ağda hem sabit hem adaptif çalıştırılacak [§3] | `python betikler/ana.py --deney` | 18 koşu (3 senaryo × 2 kontrol × 3 tohum) çalıştı, exit 0 (217 s) | ✅ |

### 1.2 Yazılım mimarisi (PDF §4, §5, §6)

| # | Hocanın istediği | Projedeki karşılığı | Test | Durum |
|---|---|---|---|---|
| 7 | Servis tabanlı tasarım [§1, §4] | Tek Python süreci (SUMO + TraCI + kontrolcü) | — | ❌ |
| 8 | TraCI verisini bir **Python üreticisi Kafka'ya** aktarır [§4] | TraCI okuma var (`adaptif_kontrol.py`, E2 detektörleri). Kafka ve üretici yok | TraCI okuma çalışıyor (§4) | ❌ (Kafka kısmı) |
| 9 | **Spark Structured Streaming** pencere tabanlı göstergeler üretir: kuyruk, ortalama bekleme, ortalama hız, doluluk [§4, §5] | Pencere hesabı şu an `adaptif_kontrol.py` içinde ve yalnızca kuyruk (duran araç) kullanıyor. Spark yok | — | ❌ |
| 10 | **Karar servisi** eşik kurallarını uygular ve SUMO'daki aktif planı değiştirir [§4] | Karar mantığı `AdaptifKontrolcu` sınıfında, ama SUMO ile aynı süreçte | Karar kuralları 9 koşuda yeniden oynatıldı, 0 ihlal (§4.2) | 🟡 Mantık hazır, servis değil |
| 11 | Kontrol kararları Spark içinde uygulanmamalı; analiz ve kontrol ayrı katmanlar [§4] | Henüz Spark yok. Kontrol mantığı ayrı bir modülde, taşınmaya uygun | — | ❌ (mimari yok) |
| 12 | Düşük/orta/yüksek düzey; yüksek düzey ardışık pencerelerde sürerse önceden tanımlı plana geç; hysteresis ve minimum kontrol aralığı [§5] | `ayarlar/adaptif_ayarlar.py`: `ESIKLER`, `ARDISIK_PENCERE=2`, `PENCERE_S=100`, `MIN_KONTROL_ARALIGI_S=200`, "orta" bandı + `PLAN_SECIM_PAYI=1.25` | Bağımsız denetim (§4) | 🔧 Mantık doğru; döngü kayması hatası var |
| 13 | Bütün servisler Docker Compose ile başlatılabilmeli [§4, §9] | Yok. Bilgisayarda Docker 29.7.2 istemcisi ve Compose v5.4.0 kurulu, ama Docker motoru çalışmıyordu | `docker version`: istemci var, sunucuya bağlanamadı | ❌ |
| 14 | Yapılandırma parametreleri kod içine gömülmemeli [§4] | Bütün simülasyon parametreleri `ayarlar/*.py` dosyalarında, betiklerde sabit değer yok | `grep`: betiklerde YAML ya da gömülü parametre kalmadı | ✅ Simülasyon tarafında. Servisler için (topic, adres) henüz yok |
| 15 | Topic ve servis adları açıkça tanımlanmalı [§4] | Kafka olmadığı için topic yok | — | ❌ |
| 16 | Başka bir trafik ağıyla tekrar kullanılabilir modüler yapı [§4] | Ağa özgü bilgiler `harita_ayarlari.py`, `arac_ayarlari.py` (kenar kimlikleri), `adaptif_ayarlar.py` → `KOLLAR` içinde toplandı | Başka bir ağla denenmedi | 🟡 |
| 17 | ClickHouse: analitik/zaman serisi saklama [§6] | Yok. Sonuçlar XML/CSV dosyalarında | — | ❌ |
| 18 | Grafana: gerçek zamanlı dashboard [§6] | Yok | — | ❌ |
| 19 | Git ile sürüm kontrolü [§6, §11] | Depoda **1 commit** var (`adf5d53`, 11.12.2026). Bu çalışmanın değişiklikleri commit edilmedi | `git log`, `git status` | 🔧 **Risk:** PDF §11'e göre "düzenli ve ekip üyesi sayısına göre orantılı commit yapmayanlar" **0 puan** alır |

### 1.3 Deneysel tasarım, dashboard ve metrikler (PDF §7, §8)

| # | Hocanın istediği | Projedeki karşılığı | Test | Durum |
|---|---|---|---|---|
| 20 | Aynı ağ ve aynı talep altında sabit ve adaptif kontrol [§7] | `ana.py --kontrol sabit|adaptif` | 9 eşleşmenin hepsinde rota MD5, SUMO tohumu ve bitiş süresi aynı (§4.4) | ✅ |
| 21 | Rota dosyaları, süre ve başlangıç koşulları aynı [§7] | Aynı rota dosyası, aynı `.sumocfg` seçenekleri. Adaptif koşu `sabit_zamanli` programıyla başlar | Plan değiştirmeyen adaptif koşunun çıktısı sabitle bayt bayt aynı (önceki oturum, S1 t42). Bu denetimde MD5'ler yeniden doğrulandı | ✅ |
| 22 | Her senaryo **en az 3 farklı tohumla**; sonuçlar ortalama üzerinden [§7] | Tohumlar 42/43/44 (`genel_ayarlar.py`); tablolar ortalama ± std | 18 koşu çalıştı; `kontrol_karsilastirma.md` ortalamaları içeriyor | ✅ Asgari şart karşılanıyor. Değişkenlik yüksek (§5.3) |
| 23 | Dashboard: en az 3 kavşağın anlık durumu, seçili plan, kuyruk/bekleme, kontrol değişikliklerinin zaman çizelgesi [§7] | Veri kaynağı hazır: `pencere_olcumleri.csv`, `sinyal_kararlari.csv`. Dashboard yok | — | ❌ |
| 24 | SUMO'da verinin üretilmesinden kararın uygulanmasına kadar **gecikme kayıt altına alınmalı** [§7] | Yok. Bu denetimde yalnızca bilgi amaçlı, kontrolcünün adım başına süresi ölçüldü (~2.8 ms) | — | ❌ |
| 25 | Trafik metrikleri: bekleme süresi, kuyruk uzunluğu, seyahat süresi, throughput, ortalama hız, duruş sayısı [§8] | `sonuclari_ozetle.py` → `metrik_ozeti.csv`, `kontrol_karsilastirma.md` | Metrik tabloları bağımsız ikinci koşuda bire bir aynı üretildi | ✅ Ölçüm sınırlamaları §5'te |
| 26 | Sistem metrikleri: uçtan uca gecikme, işlenen kayıt/saniye, veri akışının sürekliliği [§8] | Yok (akış sistemi yok) | — | ❌ |
| 27 | Karşılaştırma: sabit ve adaptif arasında yüzde değişim [§8] | `kontrol_karsilastirma.md` → "Değişim" sütunu | ✅ | ✅ |

### 1.4 Raporlama ve teslim (PDF §9, §11)

| # | Hocanın istediği | Projedeki karşılığı | Durum |
|---|---|---|---|
| 28 | Akademik final raporu: problem, konum, veri/senaryo hazırlama, mimari, threshold mantığı, deneysel tasarım, sonuçlar, tartışma [§9] | Teknik raporlar ve README var. Akademik final raporu yok | ❌ |
| 29 | Ekibin kendi çizdiği mimari ve veri akışı diyagramı [§9] | Yok (mimari henüz kurulmadı) | ❌ |
| 30 | Kullanılan harita, veri kaynağı ve üçüncü taraf kütüphaneler belirtilmeli [§9] | README ve `osm_dogrulama_raporu.md` içinde OSM, SUMO, sumolib/traci, matplotlib var | 🟡 Final raporda toplanmalı |
| 31 | Sabit ve adaptif karşılaştırması **tablo ve grafiklerle** [§9] | Tablo var (`kontrol_karsilastirma.md`). `sonuclar/grafikler/` içinde yalnızca S1–S3 kuyruk grafiği var; sabit ve adaptif karşılaştırma grafiği yok | 🟡 Grafik eksik |
| 32 | README'de çalıştırma adımları; sistem mümkünse tek Docker Compose komutuyla [§9] | README güncel (`ana.py` komutları, ayar tablosu). Docker Compose yok | 🟡 |
| 33 | Başka bir bilgisayarda yeniden çalıştırılabilir [§9] | `kurulum.py` + `requirements.txt` | 🟡 Aynı bilgisayarda temiz kopyada çalıştı; başka bilgisayarda ve OSM indirme adımıyla denenmedi |
| 34 | README'de öğrenci adı veya numarası olmamalı [§11] | README'de kişi adı ya da öğrenci numarası bulunamadı (`grep`) | ✅ |

### 1.5 İsterlerde olmayanlar ya da belirsiz olanlar

- **MADQN / QMIX / MAPPO.** `proje2-2.jpeg` bunları "Kullanılacak Kontrol Algoritmaları" arasında gösteriyor. PDF §2
  ise açıkça "makine öğrenmesi veya pekiştirmeli öğrenme kullanmadan" diyor. PDF esas alındığında **zorunlu
  değiller**. Bu çelişki hocaya sorulmalı.
- **CO₂ emisyonu.** Yalnızca `proje2-2.jpeg` değerlendirme kutusunda geçiyor, PDF §8'de yok. Projede zaten ölçülüyor
  (`co2_arac_basi_g`); ek iş gerektirmez.
- **Ağa girmeden önceki bekleme (`ort_giris_gecikmesi_s`) ve giremeyen araç sayısı.** PDF'de yok; projenin kendi
  eklediği, ölçümün dürüstlüğü için gerekli metrikler (§5.2).
- **Gerçek sinyal süreleri.** PDF istemiyor. Sinyal planları tasarımdır, sahadaki gerçek programlar değildir
  (`osm_dogrulama_raporu.md` §7).

---

## 2. Simülasyon ortamının teknik durumu

### 2.1 Çalıştırılan testler

Ortam: Windows 11, SUMO 1.28.0, Python 3.13.3. Testlerin hepsi geçici kopyada çalıştı.

| # | Komut | Sonuç | Süre |
|---|---|---|---|
| T1 | `python betikler/kurulum.py` (temiz kopya) | exit 0. OSM indirme atlandı (dosya mevcut). Kırpma, netconvert (24 uyarı), sadeleştirme, sinyal planları, rotalar, `.sumocfg` ve harita bilgisi üretildi | 11 s |
| T2 | T1 çıktılarının projedekilerle karşılaştırılması (24 dosya: ağlar, poligon, kırpılmış OSM, 2 sinyal dosyası, 9 rota, senaryo dosyaları) | Tarih/açıklama satırları dışında **24/24 aynı** | — |
| T3 | `python betikler/ana.py --deney` | exit 0, 18 koşu | 217 s |
| T4 | T3'ün tripinfo gövdeleri ile projedeki 18 koşu | **18/18 bayt bayt aynı**. `metrik_ozeti.csv` ve `kontrol_karsilastirma.md` bire bir aynı | — |
| T5 | `python betikler/dogrula.py` | **10/10 kontrol GEÇTİ** | 26 s |
| T6 | `python betikler/sinyal_dogrula.py` (S1–S3, sabit kontrol) | **Toplam sorun 0**: çalışma anında çakışan yeşil 0, kırmızıda kavşağa giren 0, K1–K3 içinde ve diğer kavşaklarda çarpışma 0 | 62 s |
| T7 | `python betikler/osm_dogrula.py` | GEÇTİ | 1 s |
| T8 | Bağımsız adaptif denetim (9 adaptif koşu; ayrıntı §4) | Güvenlik ihlali 0. **Döngü kayması bulundu.** SUMO kavşak çarpışma denetimi S2 t44'te 1 olay buldu (§2.3) | ~3.5 dk |
| T9 | Projedeki 18 koşunun `istatistik.xml`, `kosu_bilgisi.json` ve rota dosyalarının analizi | §2.3, §3, §4.4 | — |

**Denenmeyenler (açıkça):**
- **sumo-gui hiç açılmadı.** `S1/S2/S3_GUI_ac.bat` ve `ana.py --gui` çalıştırılmadı. GUI başlatıcıları yalnızca sabit
  kontrolü açar; adaptif kontrol GUI'de yalnızca `ana.py --kontrol adaptif --gui` ile çalışır, o da denenmedi.
- Başka bir bilgisayarda kurulum ve OSM'nin internetten yeniden indirilmesi denenmedi.

### 2.2 Ağ, kavşaklar, bağlantılar (kanıt: T1, T2, T5, T7)

| Soru | Cevap | Kanıt |
|---|---|---|
| K1, K2, K3 mevcut mu? | Evet. Ağda tam 3 trafik ışığı var, üçü de OSM'deki sinyal düğümlerinden geliyor (60 m içinde) | `dogrula.py` kontrol 2 |
| Birbirine bağlı mı? | Evet, Milli Egemenlik Cd. üzerinden; aralarında başka sinyal yok | `dogrula.py` kontrol 3, `osm_dogrulama_raporu.md` §6 |
| Ağ boyutu | 44 kenar, 37 düğüm | `dogrula.py` kontrol 1 |
| Araçlar kavşaklar arasında hareket edebiliyor mu? | Evet. S1'de 2175 aracın %100'ü rotasını tamamladı; 27 farklı başlangıç kenarı var. K1–K3'te yeşilde 5075 geçiş ve kırmızıda duran 1025 araç sayıldı | `dogrula.py` kontrol 5, 6b |
| Girişler ve çıkışlar doğru mu? | Evet. S1 ve S2'nin 3 tohumunda ana ve yan yol araçlarının hepsi `arac_ayarlari.GIRISLER` kenarlarından çıkıyor ve `CIKISLAR` kenarlarında bitiyor (tanımsız giriş/çıkış 0). Yan yol araçlarının hepsi (109/109) `1475093417#0` ara kenarından geçiyor | T9 |
| Varış dağılımı (S1 sabit t42) | MEC_KD 757, MEC_GB 562, MALIYE 298, ERBAKAN 253, K1_DOGU 153, HARMANLIK 105, arka plan 47 | `tripinfo.xml` |
| Yeniden üretilebilir mi? | Evet, aynı makinede temiz kopyada | T1, T2 |
| Geometrinin sahaya uygunluğu | Doğrulanmadı. OSM'nin sahadaki güncel durumla (şerit sayısı, sinyal yeri) karşılaştırması yapılmadı | `osm_dogrulama_raporu.md` §7 |
| Harita dosyalarında git farkı | `adapazari_uc_kavsak.net.xml`, `.poly.xml`, `_sade.net.xml` git'te değişmiş görünüyor. Fark yalnızca birer "generated on" tarih satırı (`git diff --stat`: dosya başına 1 satır) | `git diff` |

### 2.3 Kilitlenme, araç kaybı, hata (T9: projedeki 18 koşunun `istatistik.xml` dosyaları)

| Senaryo | Işınlanma (kilitlenme) | Çarpışma / acil fren | Simülasyon sonunda ağda kalan | Hiç giremeyen |
|---|---|---|---|---|
| S1 (6 koşu) | 0 | 0 / 0 | 0 | 0 |
| S2 sabit (t42/43/44) | 1 / 2 / 0 | 0 / 0 | 34 / 44 / 43 | 0 / 43 / 101 |
| S2 adaptif | 0 / 0 / 1 | 0 / 0 | 17 / 24 / 44 | 0 / 0 / 57 |
| S3 sabit | 0 / 0 / 0 | 0 / 0 | 18 / 44 / 35 | 0 / 9 / 33 |
| S3 adaptif | 0 / 0 / 0 | 0 / 0 | 0 / 4 / 38 | 0 / 0 / 14 |

Yorum:
- **Araç kaybı yok.** Rota dosyasındaki her araç SUMO'ya yüklendi (`loaded` = rota sayısı).
- **Ağa giremeyen araçlar** girişte, ağın dışında bekliyor. Kaybolmuyorlar; senaryonun yoğunluğunun sonucu. Bunlar
  raporlanıyor (`giremeyen_arac`), ama bekleme ortalamalarına katılmıyor (§5.2).
- **Işınlanma** 18 koşunun yalnızca 4'ünde, 1–2 araç. Kilitlenme yok.
- **Çarpışma olayı (yalnızca T8'de, ek denetimle).** T8'de SUMO'nun kavşak içi çarpışma denetimini
  (`--collision.check-junctions`) açtım. S2 t44 adaptif koşusunda 3543. saniyede **1 kavşak çarpışması** bildirildi.
  - Yer: K1–K3 değil. Gökçe Sk. girişindeki sinyalsiz düğüm `13532672483`; burada tek şeritli `138222575#3` iki
    şeride ayrılıyor.
  - Araçlar: iki yan yol aracı. Arkadaki 3.9 m/s, öndeki 0.1 m/s hızda.
  - Neden: S2'de yan yol talebi 3 katına çıkınca kuyruk bu ayrılma noktasına kadar uzanıyor. Olay, SUMO'nun aynı
    şeritten çıkan iki iç bağlantısının geometrisinden kaynaklanıyor.
  - Etki: normal koşularda bu denetim kapalı olduğu için sonuçlar etkilenmiyor. Sinyal güvenliğiyle ilgisi yok.
  - Önem: düşük. Final raporda "bilinen sınırlama" olarak yazılabilir.

### 2.4 Trafik ışıkları ve fazlar (sabit plan)

| Kavşak | Program | Faz sayısı | Döngü | Ofset | Yeşil süreleri (s) | Kaynak |
|---|---|---|---|---|---|---|
| K1 | `sabit_zamanli` | 9 | 100 s | 12 s | 23 / 12 / 50 | `ayarlar/sinyal_ayarlari.py` → `PLANLAR["K1"]` |
| K2 | `sabit_zamanli` | 15 | 100 s | 18 s | 7 / 27 / 18 / 7 / 16 | `PLANLAR["K2"]` |
| K3 | `sabit_zamanli` | 15 | 100 s | 0 s | 28 / 10 / 12 / 9 / 16 | `PLANLAR["K3"]` |

- Sarı süresi 3 s, tümü kırmızı 2 s; en kısa yeşil 5 s, en uzun yeşil 60 s (`SARI_SURE`, `TUM_KIRMIZI_SURE`,
  `MIN_YESIL`, `MAX_YESIL`).
- Çakışan yeşil, sarısız kırmızıya geçiş ve hiç yeşil almayan bağlantı yok: statik denetim `sinyal_planlari_olustur.py`
  ve `sinyal_dogrula.py` ile, çalışma anı denetimi T6 ile yapıldı.
- Tümü-kırmızı boşluğu da sağlanıyor. T8'de, yeşile dönen her bağlantı için çakışan bağlantıların en az 2 s kırmızı
  olduğu doğrulandı: 9 koşuda 0 ihlal. Adaptif koşular `sabit_zamanli` programıyla başladığı ve plan değişikliği
  yapılmayan süreler sabit plandır; bu yüzden denetim sabit planı da kapsıyor.

---

## 3. S1 / S2 / S3 kontrol sonuçları

### 3.1 Ayarlar (gerçek değerler, `ayarlar/senaryolar.py`)

| Ayar | S1 | S2 | S3 |
|---|---|---|---|
| `genel_carpan` | 1.0 | 1.05 | 1.0 |
| `giris_carpanlari` | — | 600–2700 s: MEC_GB ×1.6, MEC_KD ×1.4, MALIYE ×1.6, ZUBEYDE_D ×1.4. 2700–3600 s: ×1.3 / 1.2 / 1.2 / 1.1 | — |
| `yan_yol_carpani` (Gökçe Sk. → K1) | 1.0 (120 araç/sa) | 3.0 (360 araç/sa) | 1.0 |
| `serit_kapatma` | — | — | `89795741#1_0`, `89795741#2_0` (MEC güneybatıdan K3'e yaklaşan sağ şerit, ~188 m), 600–3600 s, açık şeritte 30 km/sa |
| `toplam_arac` | None (ölçek 1.0) | None | None |
| Taban hacimler | `ayarlar/arac_ayarlari.py` → `AKISLAR`: MEC_KD 650, MEC_GB 650, ZUBEYDE_D 200, ZUBEYDE_B 130, ERBAKAN 150, MALIYE 240 araç/sa; yan yol 120; arka plan 120 | | |
| Araç türleri | binek 0.80 / hafif ticari 0.13 / ağır vasıta 0.07 (arka plan 0.88 / 0.12) | aynı | aynı |

### 3.2 S2'de yoğunluk gerçekten istenen girişlerde mi artıyor? (T9, rota dosyaları, 3 tohum ortalaması, araç/sa)

| Giriş | 0–600 s S1 → S2 | 600–2700 s S1 → S2 | 2700–3600 s S1 → S2 | Ayarın beklediği (600–2700) |
|---|---|---|---|---|
| MEC_GB (K3) | 658 → 670 | 650 → **1074 (×1.65)** | 596 → 867 (×1.45) | ×1.68 (1.05 × 1.6) |
| MEC_KD (K1) | 658 → 716 | 666 → **985 (×1.48)** | 659 → 825 (×1.25) | ×1.47 |
| MALIYE (K2) | 234 → 218 | 238 → **397 (×1.66)** | 241 → 300 (×1.24) | ×1.68 |
| ZUBEYDE_D (K3) | 206 → 208 | 193 → **283 (×1.47)** | 180 → 199 (×1.10) | ×1.47 |
| GOKCE yan yol (K1) | 122 → **358** | 119 → **353** | 120 → **339** | ×3.0 (bütün süre) |
| ZUBEYDE_B, ERBAKAN | ×0.9–1.2 | | | ×1.05 (çarpan yok; az araç olduğu için Poisson oynaması) |

**Sonuç:** Artış tam olarak ayarlanan girişlerde ve zaman aralıklarında oluşuyor. Hem PDF'deki "belirli bir yönde ani
talep artışı" (MEC iki ucu, 10.–45. dk) hem "yan yoldan yüksek katılım" (Gökçe Sk. ×3) karşılanıyor. ✅

### 3.3 S3'te doğru şerit kapanıyor mu? (T8, TraCI ile her adımda şeritteki araç sayısı)

| Şerit | Kapatma öncesi ort. araç | Kapalıyken (660–3600 s) ort. / en çok |
|---|---|---|
| `89795741#1_0` | 0.74–0.91 | 0.0 / 0 (3 tohum) |
| `89795741#2_0` | 2.4–3.1 | 0.0 / 0 (t42, t44); 0.05 / 1 (t43) |

- Kapatma `serit_kapatma.add.xml` dosyasında `closingLaneReroute disallow="all"` ile yapılıyor.
- t43'te bir süre görülen tek araç büyük olasılıkla kapanmadan önce şeride girmiş bir araç; ayrıntılı incelenmedi.
- **Etkisi** (`dogrula.py` kontrol 8, t42): K3'te ortalama kuyruk 16.1 → 23.6 araç; ağ ortalama beklemesi
  51.0 → 69.7 s.
- **S3'ün rota dosyaları S1 ile bayt bayt aynı** (3 tohumda gövde MD5 aynı). Fark yalnızca kapasiteden geliyor;
  doğru deney tasarımı. ✅
- Not: `89795741#1` aynı zamanda MEC_GB'nin **giriş kenarı**. Bu yüzden S3'te kuyruğun bir kısmı ağın dışında
  birikiyor (giriş gecikmesi 0.5 → 194 s).

### 3.4 Senaryolar birbirinden farklı mı? Tekrarlanabilir mi?

| Metrik (sabit kontrol, 3 tohum ort. ± std) | S1 | S2 | S3 |
|---|---|---|---|
| Rota araç sayısı | 2175 / 2261 / 2245 | 3151 / 3217 / 3162 | S1 ile aynı |
| Ort. bekleme (s) | 59.4 ± 7.7 | 196.6 ± 16.8 | 78.5 ± 7.8 |
| Ağa giriş gecikmesi (s) | 0.5 | 98.7 | 194.1 |
| Ort. seyahat süresi (s) | 152.8 | 337.8 | 181.3 |
| K3 ort. kuyruk (araç) | 19.2 | 56.4 | 26.9 |

- Üç senaryo belirgin biçimde farklı. ✅
- **Tekrarlanabilirlik:** aynı tohumla bağımsız ikinci çalıştırma (T3–T4) 18/18 koşuda aynı araç kayıtlarını
  verdi. ✅

---

## 4. Sabit ve adaptif kontrol değerlendirmesi

### 4.1 A/B/C planları gerçekten tanımlı mı? (`simulasyon/trafik_isiklari/adaptif_planlar.add.xml`, ayar: `ayarlar/adaptif_ayarlar.py`)

| Kavşak | A (= sabit) | B (ana cadde ağırlıklı) | C (yan kol ağırlıklı) | Döngü / ofset | Faz durumları sabitle aynı |
|---|---|---|---|---|---|
| K1 | 23 / 12 / 50 | 15 / 12 / 58 | 33 / 12 / 40 | 100 / 12 | ✅ |
| K2 | 7 / 27 / 18 / 7 / 16 | 7 / 33 / 20 / 5 / 10 | 5 / 21 / 14 / 10 / 25 | 100 / 18 | ✅ |
| K3 | 28 / 10 / 12 / 9 / 16 | 36 / 12 / 9 / 7 / 11 | 20 / 8 / 16 / 12 / 19 | 100 / 0 | ✅ |

9 program (`adaptif_A/B/C` × 3 kavşak) dosyada var. Her koşunun başında `AdaptifKontrolcu.baslat()` bunların SUMO'ya
yüklendiğini denetliyor.

### 4.2 Kuyruk ölçülüyor ve eşikler doğru uygulanıyor mu? (T9: 9 adaptif koşunun `pencere_olcumleri.csv` ve `sinyal_kararlari.csv` dosyaları yeniden oynatıldı)

- **Ölçüm:** Her adımda `traci.lanearea.getLastStepHaltingNumber` çağrılıyor; bu, her giriş şeridindeki 150 m'lik E2
  detektöründe duran araç sayısı. Değerler `KOLLAR` ile ana/yan olarak toplanıyor ve 100 s'lik pencerede
  ortalanıyor. Bir kavşağın giriş kenarı gruplanmamışsa koşu başlamıyor (`baslat()`).
- **Eşikler** (`ESIKLER`): K1 orta 5 / yüksek 7; K2 17 / 25; K3 20 / 26 araç.
- **Yeniden oynatma.** Her pencere için düzeyi eşiklerden yeniden hesapladım. Ayrıca şunları denetledim:
  - ardışık pencere kuralı (2),
  - en kısa kontrol aralığı (200 s),
  - eski planın bir önceki kararın yeni planı olması,
  - geçişte ışık durumunun değişmemesi.

  **9 koşuda 0 ihlal.**

| Koşu | Plan değişikliği | Geçişler | Karar → uygulama gecikmesi (en çok) |
|---|---|---|---|
| S1 t42/43/44 | 2 / 3 / 4 | çoğunlukla A↔B, A↔C | 3–20 s |
| S2 t42/43/44 | 14 / 13 / 17 | A→B/C, B↔C (4–6 kez), dönüşte A | 19–20 s |
| S3 t42/43/44 | 2 / 6 / 10 | A→B, B↔C, B→A | 2–20 s |

- Karar → uygulama gecikmesi tasarım gereği: plan yalnızca döngü başında (faz 0) değişiyor; döngü 100 s.
- **Gözlem:** S2'de B ↔ C arasında sık gidip gelme var (tek koşuda en çok 6 + 6). Bu, hysteresis payı (1.25) ve
  200 s kuralına rağmen oluyor. Kuralları ihlal etmiyor, ama final raporda tartışılmalı.

### 4.3 Plan değişimleri güvenli mi? (T8: bağımsız denetim, 9 adaptif koşu)

Proje kodu değiştirilmeden, kontrolcünün `adim()` fonksiyonu dışarıdan sarmalandı. Her adımda her kavşağın program
adı, faz numarası ve ışık durumu kaydedildi. Betik:
`C:\Users\ilyas\AppData\Local\Temp\claude\s\461416671561\scratchpad\bagimsiz_adaptif_denetim.py`.

| Denetim | 9 koşu × 3 kavşak sonucu |
|---|---|
| Çakışan iki bağlantı aynı anda yeşil (her adım) | **0** |
| Yeşilden sarısız kırmızıya geçiş | **0** |
| Sarıdan yeşile dönüş | **0** |
| Yeşile dönen bağlantıya çakışan bağlantının 2 s'den kısa kırmızısı (tümü-kırmızı boşluğu) | **0** |
| Bir bağlantının kesintisiz yeşilinin 5 s'den kısa olması | **0** |
| SUMO program geçişi sayısı = `sinyal_kararlari.csv` karar sayısı | ✅ 9/9 koşuda eşit |
| Kavşak içi çarpışma (`--collision.check-junctions`) | K1–K3'te 0. Sinyalsiz Gökçe düğümünde 1 (§2.3) |
| **Faz 0'ın döngü içindeki başlangıç saniyesi (ofset)** | 🔧 **Her plan değişikliğinde 1 s kayıyor** |

> **Güncelleme (12.12.2026): bu hata düzeltildi.** `betikler/adaptif_kontrol.py` → `_uygula()`, faz 0'ın geçen
> süresini yeni planın faz 0 süresinden düşüyor (`setPhaseDuration`). Bağımsız denetim yeniden çalıştırıldı: 9 adaptif
> koşunun hepsinde her kavşağın faz 0'ı simülasyon boyunca tek bir saniyede başlıyor (K1 13, K2 19, K3 1); güvenlik
> ihlali 0. 18 koşu yeniden üretildi: sabit koşular bayt bayt aynı kaldı. Bu raporun §4.5 ve §0'daki adaptif
> sayıları düzeltme öncesine aittir; güncel değerler `sonuclar/kontrol_karsilastirma.md` dosyasındadır.

**Bulunan hata: döngü/ofset kayması.**

Plan değişikliği yapılmayan kavşaklarda faz 0 her döngüde aynı saniyede başlıyor (K1 → 13, K2 → 19, K3 → 1, mod
100). Plan değişikliği yapılan kavşakta başlangıç her değişiklikte **1 s ileri kayıyor**. Örnekler:
- S1 t43, K3: 3 değişiklik, başlangıç saniyeleri {1, 2, 3, 4}.
- S2 t44, K3: 8 değişiklik, {1 … 9}, yani **8 s kayma**.
- S2 t44, K1: 7 değişiklik, 13 → 20.

**Neden** (`betikler/adaptif_kontrol.py:76-78`, `:125-126`): Kontrolcü faz 0'ın başladığını `simulationStep()`
sonrasında görüyor; bu noktada faz 0 zaten 1 adım çalışmış. Ardından `setPhase(k, 0)` fazı tam süresiyle yeniden
başlatıyor. Böylece o döngü 101 s oluyor.

**Etkisi:**
- **Güvenliği etkilemiyor:** ışık durumu aynı kalıyor ve bütün denetimler 0.
- Plan değiştiren kavşak öteki kavşaklarla olan **ofset ilişkisini (yeşil dalga) kaybediyor.** Bu, adaptif sonuçları
  hafifçe kötüleştiriyor. S3'teki karışık sonucun bir kısmı bundan kaynaklanıyor olabilir; ölçülmedi.
- Karar servisi ileride ayrı bir sürece taşındığında aynı mantık kopyalanacağı için **önce burada düzeltilmeli**.

**Düzeltme önerisi** (bu denetimde uygulanmadı): `setPhase` sonrasında
`traci.trafficlight.setPhaseDuration(k, yeni_sure - 1)` çağırmak, ya da geçişi faz 0'dan bir adım önce yapmak. Bu
hem döngüyü 100 s'de tutar hem ofseti korur. Düzeltmeden sonra 18 koşu yeniden üretilmeli.

### 4.4 Karşılaştırma adil mi?

| Koşul (PDF §7) | Kanıt | Sonuç |
|---|---|---|
| Aynı rota dosyası | 9 eşleşmede `kosu_bilgisi.json` → `rota_md5` sabit = adaptif = diskteki dosyanın MD5'i | ✅ |
| Aynı tohum (talep ve SUMO) | `sumo_seed` 9/9 eşit | ✅ |
| Aynı süre | `bitis_s` = 4500, 9/9 | ✅ |
| Aynı başlangıç koşulu | Adaptif koşu da `sabit_zamanli` programıyla başlıyor (T8: ilk program `sabit_zamanli`). Plan değiştirmeyen adaptif koşu sabitle bayt bayt aynı (önceki oturum, S1 t42) | ✅ |
| Aynı ölçüm | Aynı E2 detektörleri ve aynı ek dosyalar; tek fark adaptif plan dosyasının yüklenmesi | ✅ |

### 4.5 Sonuçlar (3 tohum ortalaması; kaynak: `sonuclar/kontrol_karsilastirma.md`, T4'te yeniden üretildi)

| Metrik | S1 sabit → adaptif | S2 sabit → adaptif | S3 sabit → adaptif |
|---|---|---|---|
| Ort. bekleme (s) | 59.4 → 58.6 (−1.4%) | 196.6 → 163.8 (**−16.7%**) | 78.5 → 87.4 (+11.4%) |
| Ağa giriş gecikmesi (s) | 0.5 → 0.5 | 98.7 → 64.7 (−34.4%) | 194.1 → 174.1 (−10.3%) |
| Ort. seyahat süresi (s) | 152.8 → 152.1 | 337.8 → 293.6 (−13.1%) | 181.3 → 191.5 (+5.7%) |
| Throughput (araç/sa) | 2223 → 2223 | 2778 → 2910 (+4.8%) | 1976 → 1981 |
| Giremeyen araç | 0 → 0 | 48.0 → 19.0 | 14.0 → 4.7 |

**Tohum bazında eşleştirilmiş fark (adaptif − sabit; t42 / t43 / t44):**
- **S2 bekleme:** −18.0 / −58.9 / −21.7 s. Üç tohumda da iyileşme. Seyahat süresi −22 / −78 / −32 s.
- **S3 bekleme:** +6.5 / +10.2 / +10.1 s (üçünde de kötüleşme). Giriş gecikmesi −15.5 / −34.1 / −10.2 s (üçünde de
  iyileşme). Bekleme ile giriş gecikmesinin toplamı −8.9 / −23.9 / −0.1 s.
- **S1:** −0.0 / +1.3 / −3.7 s. Gürültü düzeyinde; normal trafikte beklenen davranış bu.

**Değerlendirme:**
- Adaptif kontrol çalışıyor ve S2'de üç tohumda da tutarlı iyileşme sağlıyor.
- S3'te ağ içi bekleme artıyor. Kuyruk ağın dışından içine taşınıyor; toplam gecikme ise az da olsa azalıyor.
- Bu S3 sonucu final raporda dürüstçe tartışılmalı. Ölçüm, döngü kayması hatası düzeltildikten sonra
  tekrarlanmalı.

---

## 5. Deney ve ölçüm sistemi

### 5.1 Metriklerin hesaplanması (`betikler/sonuclari_ozetle.py`)

| Metrik (PDF §8) | Hesaplama | Kaynak dosya | Durum |
|---|---|---|---|
| Bekleme süresi | `tripinfo.waitingTime` ortalaması (hız < 0.1 m/s olan süre). Yalnızca 300 s'den sonra kalkıp **varışı tamamlanan** araçlar | `tripinfo.xml` | ✅ Sınırlama 5.2 |
| Kuyruk uzunluğu | Kavşağın bütün giriş şeritlerinde E2 `jamLengthInVehiclesSum / periyot` toplamı, 60 s periyotların ortalaması | `e2_kuyruk.xml` | ✅ Sınırlama 5.2 |
| Seyahat süresi | `tripinfo.duration` ortalaması (aynı süzgeç) | `tripinfo.xml` | ✅ |
| Throughput | 300–3600 s arasında varan araç × 3600 / 3300 | `tripinfo.xml` | ✅ |
| Ortalama hız | Araç başına `routeLength / duration` (duruşlar dahil yolculuk hızı); kavşak bazında E2 `meanSpeed` | tripinfo, E2 | ✅ Tanım raporda yazılmalı |
| Duruş sayısı | `tripinfo.waitingCount` ortalaması | `tripinfo.xml` | ✅ |
| Doluluk | E2 `meanOccupancy` (kavşak başına; `metrik_ozeti.csv` → `Kx_ort_doluluk_%`) | `e2_kuyruk.xml` | ✅ Karşılaştırma tablosunda yok, CSV'de var |
| Araç başına gecikme | Ayrı bir metrik yok. En yakın karşılık bekleme + giriş gecikmesi | — | 🟡 |
| Ağa girmeden önceki bekleme | `departDelay` ortalaması (planlanan kalkışı 300 s'den sonra olanlar) | `tripinfo.xml` | ✅ |
| Uçtan uca gecikme, kayıt/s, akış sürekliliği | Yok | — | ❌ |
| Simülasyon/kontrol gecikmesi | Kaydedilmiyor. T8'de bilgi amaçlı ölçüldü: kontrolcü adım başına ort. 2.5–2.8 ms (p99 ≈ 5 ms, en çok 13.9 ms); bir koşu 18–26 s | — | ❌ (PDF bunu akış sistemi için istiyor) |
| Yüzde değişim | (adaptif − sabit) / sabit | `kontrol_karsilastirma.md` | ✅ |

### 5.2 Ölçüm riskleri (yanlış karşılaştırma ihtimali)

1. **Ağa giremeyen araçlar gecikme ortalamalarına katılmıyor.** S2 sabit t44'te 101 araç 900 s'den uzun bekleyip ağa
   hiç giremedi. Bunların gecikmesi `ort_giris_gecikmesi_s` içinde de yok (tripinfo'ya yazılmıyorlar).
   - Bu, **daha çok aracı dışarıda bırakan kontrolü kayırır.** Burada bu sabit kontroldür; dolayısıyla adaptifin
     S2/S3 kazancı olduğundan biraz **az** görünüyor.
   - Final raporda `giremeyen_arac` ile birlikte okunmalı. İstenirse "bitişe kadar bekleme" ile cezalandırılmış toplam
     gecikme eklenebilir.
2. **Bitmemiş araçlar bekleme ve seyahat ortalamalarına katılmıyor.** S2/S3'te simülasyon sonunda ağda 17–44 araç
   kalıyor. Tamamlanma oranı ayrıca raporlanıyor.
3. **E2 detektörleri (150 m) S2'de doluyor.** S2 t42'de detektör periyotlarının %27–30'unda kuyruk ≥140 m. En çok
   `E2_K3_89795741#2_1`, `E2_K2_491330753#1_1`, `E2_K2_140007532#5_1`; S1'de %0, S3'te %4.
   - Bu durumda hem `Kx_ort_kuyruk` metriği hem adaptif kontrolcünün ölçtüğü kuyruk **gerçeğin altında** kalıyor
     (doyma).
   - Final raporda belirtilmeli; Spark aşamasında hız ve doluluk göstergeleri bu açığı kısmen kapatır.
4. **Bekleme ile seyahat süresi ters yönde hareket edebilir** (S3'te olduğu gibi). Tek metrikle sonuç çıkarılmamalı.
5. **3 tohum yeterli mi?**
   - PDF §7 "en az üç kez" diyor; şart karşılanıyor.
   - Ancak değişkenlik yüksek: S2 `giremeyen_arac` 48.0 ± 50.7, S3 giriş gecikmesi 194 ± 40 s. S3'teki +11%
     bekleme farkı yaklaşık 1 standart sapma düzeyinde.
   - Zorunlu değil, ama **öneri:** final rapor için 5 tohum ve eşleştirilmiş farklar (yukarıdaki gibi) güveni
     artırır. Bir koşu ~20 s sürdüğü için maliyeti düşük.

---

## 6. Proje durumu: dört kategori

### ✅ Tamamlandı ve test edildi
- Gerçek OSM ağı, 3 bağlantılı sinyalize kavşak, temiz kopyada yeniden kurulum (T1–T2, T5, T7)
- Sabit zamanlı sinyal planları: çakışma, sarı, tümü-kırmızı ve en kısa yeşil denetimleri (T6, T8)
- S1 / S2 / S3 ve bunların ayar dosyalarından yönetimi (`ayarlar/*.py`) (§3)
- Tohumla tekrarlanabilirlik: 18/18 bayt bayt aynı (T4)
- Sabit ve adaptif için 3 tohumla 18 koşu, adil karşılaştırma ve yüzde değişim tablosu (§4.4–4.5)
- Eşik tabanlı karar mantığı: düzey, ardışık pencere, hysteresis, en kısa aralık, A/B/C seçimi (§4.2)
- Plan değişiminin güvenliği (§4.3)
- PDF §8'in trafik metrikleri (§5.1)
- README'de kişisel bilgi olmaması

### 🟡 Kodlandı, ancak yeterince test edilmedi
- **sumo-gui:** GUI başlatıcıları ve `ana.py --gui`, özellikle adaptif kontrolle GUI (hiç açılmadı)
- **Başka bir bilgisayarda kurulum** ve OSM'nin internetten indirilmesi
- **Başka bir ağla** kullanım (modülerlik iddiası)
- `toplam_arac` ölçeklemesi ve S3'te başka kavşak/şerit seçimi: önceki oturumda geçici kopyada denendi, bu
  denetimde yeniden çalıştırılmadı
- `sinyal_dogrula.py` çalışma anı denetimi yalnızca sabit kontrolü kapsıyor; adaptif kontrolün bağımsız güvenlik
  denetimi bu rapordaki geçici betikle (T8) yapıldı, projede kalıcı bir test yok

### ❌ Eksik (PDF'de zorunlu)
- **Docker Compose** ile servislerin birlikte başlatılması [§4, §9]
- **Apache Kafka** ve TraCI → Kafka **Python üreticisi**; açık topic ve servis adları [§4, §6]
- **Spark Structured Streaming** ile pencere tabanlı göstergeler: kuyruk, bekleme, hız, doluluk [§4, §5]
- **Ayrı karar servisi:** analiz ve kontrol katmanlarının ayrılması; kararın SUMO'ya geri beslenmesi [§4]
- **ClickHouse** zaman serisi deposu [§6]
- **Grafana** dashboard: 3 kavşak, seçili plan, kuyruk/bekleme, karar zaman çizelgesi [§7]
- **Uçtan uca gecikme, işlenen kayıt/s, akış sürekliliği** ölçümü [§7, §8]
- **Sabit ve adaptif karşılaştırma grafikleri** [§9]
- **Akademik final raporu** ve ekibin çizdiği mimari diyagramı [§9]

### 🔧 Hatalı ya da düzeltilmesi gereken
1. **Adaptif plan değişiminde 1 s döngü/ofset kayması** (`betikler/adaptif_kontrol.py:76-78`, `:125-126`). Öncelik:
   **yüksek**, ama küçük bir düzeltme (§4.3).
2. **Git geçmişi:** depoda 1 commit var ve bu çalışmanın bütün değişiklikleri commit edilmemiş. PDF §11'e göre
   0 puan riski. Öncelik: **yüksek**; teknik değil, süreç sorunu.
3. **Ölçüm yorumu:** giremeyen ve bitmemiş araçlar ortalamalara katılmıyor; S2'de detektörler doyuyor (§5.2).
   Öncelik: orta. Kod değişikliği şart değil; final raporda açıklanmalı.
4. **Gökçe Sk. girişindeki sinyalsiz düğümde SUMO geometrisinden kaynaklanan tek çarpışma olayı** (yalnızca ek
   denetimle görüldü). Öncelik: düşük.
5. **Temizlik (isteğe bağlı):** eski düzenden kalan `sonuclar/<senaryo>/t42|t43|t44/` koşu klasörleri hâlâ diskte
   duruyor (git'e girmiyor). `yapilandirma/ayarlar.yaml` kullanılmıyor (dosyada belirtilmiş). Silinmedi.

---

## 7. Riskler

| Risk | Olasılık / etki | Not |
|---|---|---|
| Süre: 13 günde 6 yeni bileşen (Kafka, Spark, karar servisi, ClickHouse, Grafana, Compose) + rapor | Yüksek / yüksek | En büyük risk. Simülasyon tarafına yeni özellik eklenmemeli |
| Düzensiz commit → 0 puan (PDF §11) | Orta / çok yüksek | Bugünden itibaren küçük ve sık commit; ekip üyeleri arasında dağıtılmalı |
| TraCI'nin senkron (adım adım) yapısı ile Kafka/Spark'ın asenkron gecikmesi | Yüksek / orta | SUMO gerçek zamandan hızlı çalışır. Spark'ın pencere çıktısı geldiğinde simülasyon çok ilerlemiş olabilir. Simülasyon hızı sınırlanmalı ya da karar beklenmeli; yapılan seçim ve gecikme raporda yazılmalı |
| Docker motorunun çalışmaması / Windows'ta kaynak sınırı (Spark + Kafka + ClickHouse + Grafana) | Orta / yüksek | Docker Desktop şu an kapalıydı. Belleğin yetip yetmediği denenmedi |
| SUMO'nun Docker içinde mi, makinede mi çalışacağı | Orta / orta | "Başka bilgisayarda çalıştırılabilirlik" için SUMO'nun da imajda olması daha güvenli |
| S3 sonucunun olumsuz görünmesi | Orta / düşük | Hata değil; tartışma bölümünde açıklanabilir. Döngü kayması düzeltildikten sonra yeniden bakılmalı |
| PDF ile görseldeki ML algoritmaları çelişkisi | Düşük / orta | Hocaya sorulmalı; PDF §2 esas alınmalı |

---

## 8. Bundan sonraki geliştirme sırası

Sıra, PDF'deki veri akışına (§4–§5: SUMO → üretici → Kafka → Spark → karar → SUMO; yanında ClickHouse → Grafana) ve
bağımlılıklara göre belirlendi:

0. **Simülasyonu kapat:**
   - Döngü kayması düzeltmesi, `ana.py --deney` ile 18 koşunun yeniden üretilmesi, sonuçların gözden geçirilmesi.
   - **Commit.**
1. **Docker Compose iskeleti + Kafka** (tek broker) ve açık topic adları. Örnek: `trafik.olcumler`,
   `trafik.gostergeler`, `trafik.kararlar`.
2. **TraCI → Kafka üreticisi:**
   - Mevcut `adaptif_kontrol.py` ölçüm kısmı, kavşak başına her adımda ya da her saniyede bir mesaj üretir.
   - Her mesajda simülasyon zamanı ve **duvar saati zaman damgası** olur; gecikme ölçümünün temeli budur.
   - SUMO bu aşamada sabit kontrolle çalışır.
3. **Spark Structured Streaming:**
   - Pencere tabanlı göstergeler (kuyruk, bekleme, hız, doluluk) → `trafik.gostergeler`.
   - Mevcut 100 s pencere ve eşik değerleri başlangıç olarak kullanılabilir.
4. **Karar servisi:**
   - `AdaptifKontrolcu` karar mantığı ayrı bir servise taşınır; `trafik.gostergeler` okunur, `trafik.kararlar`
     yazılır.
   - SUMO tarafındaki istemci kararı TraCI ile uygular ve uygulama zamanını kaydeder.
   - Sonuçlar mevcut tek süreçli adaptif sonuçlarla karşılaştırılarak doğrulanır.
5. **ClickHouse** (Kafka'dan tüketim) → **Grafana** dashboard.
6. **Uçtan uca gecikme**, kayıt/s ve akış sürekliliği ölçümü; deneylerin akış mimarisiyle tekrarı.
7. **Karşılaştırma grafikleri, final raporu, mimari diyagramı.** README'ye `docker compose up` adımları eklenir.

---

## 9. Önerilen ilk adım

**Önce adaptif kontrolcüdeki 1 saniyelik döngü/ofset kaymasını düzelt, 18 koşuyu yeniden üret ve commit et. Ardından
simülasyon aşamasını kapatıp Docker Compose + Kafka + TraCI üreticisine geç.**

Neden bu sıra:
- Kayma, sabit ve adaptif karşılaştırmasının adilliğini doğrudan etkileyen tek kod hatası. Adaptif kavşak
  koordinasyonu kaybediyor; S3'teki olumsuz sonucun bir kısmı bundan olabilir.
- Karar mantığı bir sonraki aşamada ayrı servise kopyalanacak. Hata şimdi düzeltilmezse servise de taşınır.
- Düzeltme birkaç satır, deney 4 dakika. 13 günlük takvimde en ucuz ve en çok güven kazandıran iş bu.
- Sonraki aşama: PDF §4'teki zincirin ilk halkası Kafka ve üretici. Spark, karar servisi, ClickHouse ve Grafana bu
  akış olmadan başlayamaz; gecikme ölçümü de üreticinin koyduğu zaman damgasına bağlı.
