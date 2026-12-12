# Proje Öğrenme ve Değişkenler Raporu

**Tarih:** 12 Aralık 2026 · **Sürüm:** `adf5d53` · **Ortam:** SUMO 1.28.0, Python 3.13.3

**Kapsam.** Bu rapor için proje dosyalarına dokunulmadı. Projede oluşturulan tek dosya bu rapordur. Bütün denemeler
projenin geçici bir kopyasında yapıldı. Ayrıntılı denetim (testler, metrik eksikleri, riskler) için:
[`simulasyon_asamasi_denetim_raporu.md`](simulasyon_asamasi_denetim_raporu.md).

Rapordaki üç değer etiketi:
- **SABİT:** bilerek dokunulmaz.
- **DEĞİŞTİRİLEBİLİR:** YAML'dan kolayca değiştirilir.
- **ADAPTİF (ileride):** çalışma anında hesaplanacak.

---

## 1. Hocanın proje gereksinimleri

Kaynaklar: `hocanin_isterleri/26_27Guz_YazLab_I_Proje_II_Dokuman.pdf` (aşağıda "PDF §n"), `proje2-1.jpeg` (Görsel 1:
mimari), `proje2-2.jpeg` (Görsel 2: senaryolar ve algoritmalar).

| # | Hocanın istediği | Kaynak | Bizde | Durum |
|---|---|---|---|---|
| 1 | Gerçek bir konumdan yol ağı (tercihen OSM) | PDF §3 | Adapazarı, Milli Egemenlik Cd. (OSM) | Var |
| 2 | Birbirini etkileyen en az 3 bağlantılı sinyalize kavşak | PDF §3 | K1, K2, K3 (aynı caddede, 290–340 m arayla) | Var |
| 3 | Sentetik, kontrollü ve tekrarlanabilir talep (gerçek sayım zorunlu değil) | PDF §3 | Tohumlu talep üretimi | Var |
| 4 | En az 1 normal + 2 yoğunluk/bozulma senaryosu | PDF §3, Görsel 2 | S1, S2, S3 | Var |
| 5 | Senaryolar aynı ağda, hem sabit hem adaptif kontrolle | PDF §3 | Aynı ağ var; yalnızca sabit kontrol var | Yarım |
| 6 | Sabit zamanlı kontrol | PDF §7 | `sabit_zamanli.add.xml` | Var |
| 7 | Eşik tabanlı adaptif kontrol: düşük/orta/yüksek yoğunluk; yüksek yoğunluk ardışık pencerelerde sürerse **önceden tanımlı planlardan** uygun olanın seçilmesi; hysteresis ve minimum kontrol aralığı (isteğe bağlı) | PDF §2, §5 | Yok | Eksik |
| 8 | ML veya pekiştirmeli öğrenme **kullanılmaması** | PDF §2 | Kullanılmıyor | Uygun |
| 9 | Aynı ağ, rota dosyası, süre ve başlangıç koşullarında karşılaştırma | PDF §7 | Altyapı hazır | Hazır (adaptif yok) |
| 10 | Her senaryo **en az 3 farklı tohumla**, ortalama ile raporlama | PDF §7 | 42, 43, 44 (yalnızca sabit) | Yarım |
| 11 | Metrikler: bekleme, kuyruk, seyahat süresi, throughput, hız, duruş sayısı | PDF §8 | Hepsi hesaplanıyor (giriş gecikmesi hariç; bkz. denetim raporu) | Var |
| 12 | Sistem metrikleri: uçtan uca gecikme, kayıt/s, akışın sürekliliği | PDF §8 | Yok | Eksik |
| 13 | TraCI → Python üretici → Kafka → Spark (pencereli analiz) → ayrı karar servisi → SUMO | PDF §4, §5 | Yok | Eksik |
| 14 | ClickHouse ve Grafana: 3 kavşağın anlık durumu, seçili plan, kuyruk/bekleme, karar zaman çizelgesi | PDF §6, §7 | Yok | Eksik |
| 15 | Docker Compose ile tek komutla başlatma; parametreler kod dışında; topic ve servis adları açık | PDF §4, §9 | YAML var; Docker yok | Yarım |
| 16 | README, başka bilgisayarda çalışma; README'de ad ve numara olmaması | PDF §9, §11 | README var, ad/numara yok; başka makinede denenmedi | Yarım |
| 17 | Düzenli ve ekip üyelerine orantılı GitHub commit'i | PDF §11 | 1 commit | Risk |
| 18 | Akademik final raporu, mimari çizim, sabit ve adaptif karşılaştırma tablo/grafikleri | PDF §9 | Yok | Eksik |

**Hocanın istemediği ama projede olanlar** (zararı yok, "istendi" diye sunulmamalı):
- üç araç türü,
- CO₂ ölçümü (yalnızca Görsel 2'de geçiyor),
- arka plan rastgele yolculukları,
- GUI etiketleri ve yakın çekim görünümleri.

**Belirsiz olanlar:**
- Görsel 2'de MADQN, QMIX ve MAPPO var, ama PDF §2 makine öğrenmesini yasaklıyor. Hocaya sorulmalı.
- Düşük/orta/yüksek eşiklerinin sayısal değerlerini ve pencere uzunluğunu hoca vermiyor; bunları biz belirleyeceğiz.

## 2. Mevcut projenin durumu (özet)

- **Hazır:** harita, 3 kavşak, sabit zamanlı ışıklar, S1–S3, 3 tohumlu koşular, metrikler, doğrulama testleri. Denetimde testlerin tamamı geçti.
- **Yok:** adaptif kontrol, alternatif sinyal planları, Kafka, Spark, ClickHouse, Grafana, Docker.

## 3. 42, 43, 44 tohumlarının gerçek işlevi

### Nerede tanımlanıyor ve nereye gidiyor?

Tanım: `yapilandirma/ayarlar.yaml`

```yaml
simulasyon:
  varsayilan_tohum: 42
  tohumlar: [42, 43, 44]
```

Tohumun yolu:

```
ayarlar.yaml (tohumlar)
   └─ betikler/senaryo_calistir.py  main(): --tum-tohumlar → her tohum için calistir(senaryo, tohum)
        ├─ talep_olustur.rota_yolu()   → dosya adı: S1_normal_t42.rou.xml
        ├─ talep_olustur.talep_uret(senaryo, tohum)   (yalnızca rota dosyası eskiyse)
        │     ├─ random.Random(tohum)        → Poisson geliş zamanları, hedef seçimi, araç türü
        │     ├─ randomTrips.py --seed tohum → arka plan yolculuklarının başlangıç/bitiş kenarı ve zamanı
        │     └─ duarouter --seed tohum      → rota hesabı (en kısa süre; pratikte tohumdan etkilenmiyor)
        └─ senaryo_hazirla.sumocfg_yaz(..., tohum) → .sumocfg içinde <random_number><seed value="42"/>
              └─ SUMO --seed → sürücü davranışı (speedFactor örneklemesi, sigma "dalgınlık", şerit değiştirme)
```

GUI başlatıcıları (`S1_GUI_ac.bat` vb.) yalnızca `varsayilan_tohum: 42` ile hazırlanan `.sumocfg` dosyasını açar.

Yani **tek bir sayı iki ayrı yerde kullanılıyor**:
- **(a)** Rota dosyası üretilirken: kaç araç, ne zaman, nereye, hangi tür.
- **(b)** SUMO çalışırken: sürücülerin rastgele davranışı.

### Deney (geçici kopyada, S1)

**A) Rota dosyaları: tohum 42 ile tohum 43 karşılaştırması**

| | t42 | t43 |
|---|---|---|
| Toplam araç | 2175 | 2261 |
| İlk 5 kalkış (s) | 2.5, 4.8, 5.7, 6.5, 7.4 | 0.2, 1.1, 2.5, 2.5, 4.3 |
| Ortalama ardışık kalkış aralığı | 1.65 s | 1.61 s |
| Tür (binek / hafif ticari / ağır vasıta) | 1766 / 262 / 147 | 1799 / 314 / 148 |
| MEC_GB / MEC_KD / Maliye / Gökçe girişleri | 654 / 628 / 255 / 109 | 617 / 696 / 244 / 141 |
| Farklı rota sayısı (= farklı kaynak-hedef çifti) | 79 | 80 |

- YAML'daki saatlik hacim **beklenen değerdir**. Gerçekleşen sayı Poisson rastgeleliği yüzünden tohuma göre değişir. Örneğin MEC_GB 650 araç/sa olarak tanımlı; t42'de 654, t43'te 617 araç geldi.
- Her aracın **hedefi** ve **türü** tohuma göre değişir. Örneğin MEC_GB'den giren ilk araç t42'de kuzeydoğu çıkışına, t43'te Erbakan Blv.'ye gidiyor.
- **Aynı kaynak-hedef çiftinin rotası iki tohumda da aynıdır.** İki tohumda ortak olan 48 çiftin hiçbirinde rota değişmedi. Rota kümelerindeki fark (t42'ye özgü 31, t43'e özgü 32 rota) yalnızca seçilen kaynak-hedef çiftlerinin farklı olmasından gelir.
  Sonuç: tohum **"hangi yoldan"** sorusunu değil, **"kim, ne zaman, nereye"** sorusunu değiştirir.

**B) SUMO koşuları (sabit zamanlı kontrol)**

| Koşu | Araç | Ort. bekleme | Ort. seyahat | tripinfo özeti (MD5) |
|---|---|---|---|---|
| Rota t42 + SUMO tohumu 42 (1. koşu) | 2175 | 51.54 s | 143.48 s | `f36a29a9f024` |
| Rota t42 + SUMO tohumu 42 (2. koşu) | 2175 | 51.54 s | 143.48 s | `f36a29a9f024` (**birebir aynı**) |
| Rota t42 + SUMO tohumu 43 | 2175 | 51.14 s | 143.04 s | farklı |
| Rota t43 + SUMO tohumu 43 | 2261 | 60.70 s | 154.26 s | farklı |

- **Aynı tohum aynı sonucu verir.** İki koşu bayt bayt aynı çıktı üretti. Önceki denetimde rota dosyaları da yeniden üretildi ve depodakilerle bayt bayt aynı çıktı.
- **Yalnızca SUMO tohumu değişince** araç sayısı, kalkış zamanları ve rotalar aynı kalır. Değişen sürücü davranışıdır: 2175 aracın 1963'ünün seyahat süresi birkaç saniye değişti (ör. `ana_MEC_GB_1`: 80 s → 84 s). Ortalamaya etkisi küçüktür (bekleme 51.5 s → 51.1 s).
- **Talep tohumu değişince** fark büyür (bekleme 51.5 s → 60.7 s). Yani tohumlar arası farkın büyük kısmı **trafik talebinin** rastgeleliğinden gelir.

### Üç tohum kimin isteği?

"En az 3 farklı tohum" **hocanın isteğidir** (PDF §7: "Her senaryo farklı rastgele tohumlarla en az üç kez
çalıştırılmalı ve sonuçlar ortalama değerler üzerinden raporlanmalıdır"). **42, 43 ve 44 değerleri ise bizim
seçimimizdir**; başka sayılar da olabilirdi.

Adaptif karşılaştırmada her tohum için sabit ve adaptif koşu **aynı rota dosyası ve aynı SUMO tohumuyla**
yapılmalıdır. Ancak o zaman iki koşu arasındaki fark kontrol yönteminden gelir.

**Bilinmesi gereken bir ayrıntı:** Bütün akışlar aynı rastgele sayı dizisini sırayla kullanır. Bu yüzden S2'de bir
akışın hacmi değişince sonraki akışların araçları da yeniden örneklenir. S2, "S1 + fazladan araçlar" değildir. S3 ise
S1 ile aynı rota dosyasını kullanır.

## 4. Araç sayısı ve araç üretiminin yönetimi

Araçları `betikler/talep_olustur.py` dosyasındaki `talep_uret()` fonksiyonu üretir. Parametrelerin **tamamı**
`yapilandirma/ayarlar.yaml` dosyasından okunur. Çıktı: `simulasyon/rotalar/<senaryo>/<senaryo>_t<tohum>.rou.xml`.

Üç talep bileşeni vardır:

| Bileşen | Ne yapar | YAML anahtarı |
|---|---|---|
| Ana akışlar | 6 girişten Poisson gelişler; her aracın hedefi olasılık tablosundan seçilir | `talep.akislar` |
| Yan yol | Gökçe Sk.'tan K1'e katılan araçlar | `talep.yan_yol_akisi` |
| Arka plan | randomTrips ile tam ağda rastgele yolculuk üretilir, sadeleştirilmiş ağa kırpılır (~90 araç/sa) | `talep.arka_plan` |

| Soru | Cevap | Nereden |
|---|---|---|
| Araç sayısı | Saatlik hacim (araç/sa) × süre. Gerçekleşen sayı Poisson nedeniyle ±%5 civarında oynar. | `talep.akislar[].arac_saat`, `talep.yan_yol_akisi.arac_saat`, `talep.arka_plan.arac_saat`, senaryo bazında `genel_carpan` |
| Hangi yoldan gidecek | Giriş ve çıkış noktası YAML'da tanımlı; aradaki yolu duarouter en kısa süreye göre bulur (ağda çoğu zaman tek yol var) | `noktalar.giris`, `noktalar.cikis`, `talep.akislar[].hedefler` (olasılıklar) |
| Giriş zamanı | Poisson süreci: ortalama aralık = 3600 / araç_saat. Örneğin 650 araç/sa için ~5.5 s. Zaman pencereli çarpanlar uygulanabilir. | `arac_saat`, `simulasyon.talep_suresi` (3600 s), `senaryolar.Sx.giris_carpanlari` |
| Araç türü oranı | Her araç için ağırlıklı rastgele seçim | `arac_karisimi` (0.80 / 0.13 / 0.07), `arka_plan_karisimi` |
| Araç hızı ve boyu | Türün azami hızı, ivmesi ve boyu | `simulasyon/araclar/arac_tipleri.add.xml` (XML; YAML'da değil) |
| Yol hız sınırı | OSM `maxspeed`, yoksa yol tipi varsayılanı (50 / 40 / 30 km/sa) | Ağ dosyası; `haritalar/secilen_bolge/sehir_ici_yol_tipleri.typ.xml` |
| Giriş şeridi ve hızı | `departLane="best"`, `departSpeed="max"` | **Kodda sabit** (`talep_olustur.py`) |

**YAML'da araç sayısını değiştirme örneği.** MEC güneybatı girişini 650'den 800 araç/sa'e çıkarmak için:

```yaml
talep:
  akislar:
    - {giris: MEC_GB, arac_saat: 800, hedefler: {...}}   # 650 → 800
```

Ardından `python betikler/senaryo_calistir.py --senaryo S1` çalıştırılır; rota dosyaları kendiliğinden yeniden
üretilir. GUI'de görmek için ayrıca `python betikler/senaryo_hazirla.py` çalıştırılmalıdır.

**Sadelik değerlendirmesi.**
- **Kullanım açısından:** araç sayısı, geliş sıklığı, rota talebi ve tür oranı zaten tek bir YAML dosyasından yönetiliyor. Günlük kullanımda yalnızca `talep` ve `senaryolar` bölümlerine dokunmak yeterli. Bu açıdan yapı uygun.
- **Kod açısından:** iki bölüm gereğinden karmaşık:
  - Arka plan trafiğinin tam ağda üretilip sade ağa kırpılması. Toplam trafiğin yalnızca ~%4'ü.
  - S3 için kapatmalı ağ kopyasıyla rota hesabı. Sade ağda alternatif yol olmadığından S3 rotaları S1 ile aynı çıkıyor; yani şu an etkisiz.

  İkisi de sonuçları büyük ölçüde etkilemiyor. İleride sadeleştirmek istenirse ilk adaylar bunlardır.

## 5. S1, S2 ve S3 senaryolarının farkları

| Değer | S1 Normal | S2 Yüksek yoğunluk | S3 Kapasite azalması |
|---|---|---|---|
| Ağ, ışıklar, süre, tohumlar | aynı | aynı | aynı |
| `genel_carpan` | 1.0 | 1.05 | 1.0 |
| `giris_carpanlari` (600–2700 s arası) | yok | MEC_GB ×1.6, MEC_KD ×1.4, Maliye ×1.6, Zübeyde D ×1.4 | yok |
| `yan_yol_carpani` (Gökçe Sk.) | 1.0 | 3.0 | 1.0 |
| `serit_kapatma` | yok | yok | K3'ün MEC güneybatı yaklaşımında sağ şerit kapalı (600–3600 s), açık şeritte 30 km/sa |
| Araç (t42 / t43 / t44) | 2175 / 2261 / 2245 | 3151 / 3217 / 3162 | S1 ile aynı rota dosyası |
| Ort. bekleme (3 tohum) | 59.4 s | 196.6 s | 78.5 s (ağa girmeden önceki bekleme hariç) |

Araç türü oranları, hızlar ve sinyal süreleri **üç senaryoda da aynıdır**.

## 6. Trafik ışıklarının sürelerinin yönetimi

**Sürelerin yönetildiği yer: YAML. XML dosyası Python tarafından üretilir.**

```
yapilandirma/ayarlar.yaml → sinyal.planlar.K1/K2/K3 (yeşil süreler, ofset)
                          → sinyal.sari_sure: 3, sinyal.tum_kirmizi_sure: 2 (üç kavşak için ortak)
        │  python betikler/sinyal_planlari_olustur.py   (sarı ve tümü kırmızı geçişlerini ekler, çakışma denetler)
        ▼
simulasyon/trafik_isiklari/sabit_zamanli.add.xml   (ÜRETİLEN dosya; elle düzenlenmez)
        │  her .sumocfg içinde additional-files ile yüklenir
        ▼
SUMO (programID = "sabit_zamanli")
```

| Soru | Cevap |
|---|---|
| Dosya | Kaynak `ayarlar.yaml` (`sinyal.planlar`); üretilen dosya `sabit_zamanli.add.xml` |
| Yeşil | Her ana faz için `sure` alanı |
| Sarı | `sinyal.sari_sure` = 3 s (bütün kavşaklar için ortak) |
| Kırmızı | Kırmızının ayrı bir süresi yok: bir yön, başka bir faz yeşilken kırmızıdır. Faz geçişlerinde ayrıca `tum_kirmizi_sure` = 2 s güvenlik geçişi var. |
| Kavşaklar ayrı mı? | Evet. K1, K2 ve K3'ün faz listeleri ve ofsetleri ayrı. Sarı ve güvenlik süreleri ortak. |
| Döngü | Üçünde de **100 s**. Ofsetler K1 12 s, K2 18 s, K3 0 s (yeşil dalga). |
| Senaryolarda sabit mi? | Evet, S1–S3 aynı planı kullanır |
| Python mu, XML mi? | Değerleri YAML belirler; Python XML'i üretir ve doğrular; SUMO XML'i okur |

Yeşil süreler:
- **K1:** Gökçe Sk. 23 s · MEC kuzeydoğu düz + korumalı sol 12 s · MEC iki yön düz 50 s
- **K2:** 7 / 27 / 18 / 7 / 16 s
- **K3:** 28 / 10 / 12 / 9 / 16 s

Her ana fazdan sonra 3 s sarı ve 2 s tümü kırmızı gelir.

**Örnek: K1'de bir yeşili 10 s uzatmak.** K1'de 30 s'lik bir yeşil yok. Örnek olarak Gökçe Sk. fazını 23 s'den 33 s'ye
çıkaralım.

1. `yapilandirma/ayarlar.yaml` dosyasında `sinyal.planlar.K1.fazlar` altında
   `- {ad: "K1 Gökçe Sk. (tüm hareketler)", sure: 23, yesil: [6, 7, 8]}` satırındaki `sure: 23` değeri `sure: 33` yapılır.
2. Döngüyü 100 s'de tutmak için başka bir fazdan 10 s düşülür (ör. "K1 MEC iki yön düz" fazında `sure: 50` → `40`).
   Düşülmezse K1'in döngüsü 110 s olur. K2 ve K3 100 s'de kaldığı için kavşaklar arasındaki yeşil dalga (ofset uyumu)
   bozulur.
3. `python betikler/sinyal_planlari_olustur.py` çalıştırılır. Bu komut `sabit_zamanli.add.xml` dosyasını yeniden yazar
   ve çakışma kontrolü yapar.
4. Senaryo yeniden çalıştırılır. YAML değiştiği için rota dosyaları da yeniden üretilir; talep değişmediğinden içerikleri
   aynı kalır.

`sabit_zamanli.add.xml` **elle düzenlenmemelidir.** Bir sonraki üretimde üzerine yazılır. Ayrıca `dogrula.py` planı
YAML'dan okuduğu için XML ile YAML birbirinden ayrışır.

## 7. Sabit zamanlı ve adaptif kontrol farkı

| | Sabit zamanlı (şu an) | Adaptif (ileride, PDF §5) |
|---|---|---|
| Plan | Tek plan, döngü boyunca aynı | Her kavşak için önceden tanımlı birkaç plan (ör. A: baz, B: ana cadde ağırlıklı, C: yan kol ağırlıklı) |
| Karar | Yok | Kısa pencerelerde ölçülen kuyruk, bekleme, hız ve doluluğa göre düşük/orta/yüksek düzey belirlenir. Yüksek düzey ardışık N pencere sürerse plan değişir. |
| Uygulama | SUMO dosyayı okur, kendi başına döngüyü çalıştırır | Python, TraCI üzerinden `traci.trafficlight.setProgram("K2", "B")` çağrısını yapar |
| Mevcut kod | Var | Yok. Denetimdeki TraCI sondası `setProgram` ve `setPhaseDuration` çağrılarının çalıştığını gösterdi. |

### Adaptif kontrol soruları

- **Kuyruk ve araç sayısını nasıl ölçeceğiz?** Her kavşağın giriş şeritleri için ölçüm altyapısı **zaten var**:
  `senaryo_hazirla.detektor_dosyasi()` her koşuda bütün giriş şeritlerine 150 m'lik E2 detektörleri koyar. Şu an bu
  detektörler yalnızca koşu sonunda dosyaya yazıyor.
- **SUMO bu bilgiyi nasıl verir? Python nasıl okur?** Python, TraCI ile her adımda (veya her N saniyede) okur:
  - `traci.lanearea.getJamLengthVehicle(det)`: kuyruk (araç)
  - `traci.lane.getLastStepHaltingNumber(serit)`: duran araç sayısı
  - `traci.lane.getWaitingTime(serit)`: bekleme
  - `traci.lane.getLastStepMeanSpeed(serit)`: hız
  - `traci.lane.getLastStepOccupancy(serit)`: doluluk

  Denetimde bu değerler K1–K3 için okundu. Örneğin S1'de t = 900 s'de K3'te 34 duran araç ve %19.8 doluluk ölçüldü.
- **Yoğun yöne yeşili nasıl artıracağız?** Hocanın tarifi **plan seçmektir** (PDF §5: "önceden tanımlı sinyal
  planlarından uygun olanı devreye alınacak"). Örneğin K1'in B planında MEC fazı 50 s yerine 60 s olur, Gökçe fazı 10 s
  kısalır. Yeşil uzatma yönteminin (`setPhaseDuration`) teknik olarak mümkün olduğu doğrulandı, ama hocanın tarifine
  daha uygun olan plan seçimidir.
- **Minimum ve maksimum yeşil nasıl belirlenir?** Planlar önceden tanımlandığı için sınırlar plan tasarımında konur ve
  `sinyal_planlari_olustur.py` tarafından denetlenir.
  - Döngü 100 s'de sabit kalır; bu, en uzun yeşil süresini zaten sınırlar.
  - Bugün en kısa yeşil 7 s'dir (K2).
  - YAML'a `min_yesil` ve `max_yesil` gibi açık sınırlar eklenebilir.
  - Kararsız geçişleri önlemek için `hysteresis` ve `min_kontrol_araligi_s` parametreleri de YAML'da tutulmalıdır.

**Hazırlık durumu:**

| Gereken | Durum |
|---|---|
| Ölçüm noktaları (E2 detektörleri) | Hazır |
| TraCI ile okuma ve program değiştirme | Mümkün (doğrulandı) |
| Aynı rota ve tohum ile adil karşılaştırma | Hazır |
| Alternatif planlar | **Yok** |
| Eşik ve karar mantığı | **Yok** |
| Sabit ve adaptif koşuyu ayıran parametre ve çıktı klasörü | **Yok** (adaptif koşu, sabit koşu çıktılarının üzerine yazar) |

## 8. Akış: yapılandırmadan sonuç raporuna

| # | Aşama | Dosya | Görevi |
|---|---|---|---|
| 1 | Yapılandırma | `yapilandirma/ayarlar.yaml` | Harita, kavşaklar, sinyal planları, talep, senaryolar, tohumlar, süreler. **Tek kaynak.** |
| | | `simulasyon/araclar/arac_tipleri.add.xml` | Araç türlerinin fiziksel özellikleri (boy, hız, ivme, sürücü davranışı) |
| 2 | Ağ (bir kez) | `betikler/osm_indir.py` → `osm_kirp.py` → `ag_olustur.py` → `ag_sadelestir.py` | OSM'den `adapazari_uc_kavsak.net.xml` (tam ağ) ve `adapazari_uc_kavsak_sade.net.xml` (simülasyon ağı). Kavşak kimlikleri K1, K2, K3. |
| 3 | Trafik ışıkları | `betikler/sinyal_planlari_olustur.py` → `simulasyon/trafik_isiklari/sabit_zamanli.add.xml` | YAML'daki fazlardan durum dizileri üretir, sarı ve tümü kırmızı geçişlerini ekler, çakışma denetler |
| 4 | Araç ve rota | `betikler/talep_olustur.py` → `simulasyon/rotalar/<S>/<S>_t<tohum>.rou.xml` | Poisson gelişler, hedef ve tür seçimi, arka plan, duarouter rotaları |
| 5 | Senaryo dosyaları | `betikler/senaryo_hazirla.py` → `simulasyon/senaryolar/<S>/<S>.sumocfg`, `serit_kapatma.add.xml`, GUI dosyaları, `.bat` başlatıcıları | Ağ, rota ve ek dosyaları bir araya getirir; S3 kapatmasını yazar |
| 6 | Çalıştırma | `betikler/senaryo_calistir.py` → `sonuclar/<S>/t<tohum>/kosu.sumocfg` ve `sumo` | Koşu başına yapılandırma, E2 detektörleri, tohum; SUMO'yu arayüzsüz çalıştırır (`--gui` ile arayüzlü) |
| 7 | Veri toplama | SUMO çıktıları: `tripinfo.xml` (araç başına süre, bekleme, duruş, CO₂), `e2_kuyruk.xml` (60 s'de bir kavşak kuyruğu, doluluk, hız), `istatistik.xml` (ışınlanma), `ozet.xml` | Koşu bitince dosyaya yazılır (gerçek zamanlı değil) |
| 8 | Analiz | `betikler/sonuclari_ozetle.py` → `sonuclar/metrik_ozeti.csv`, `sonuclar/senaryo_karsilastirma.md` | İlk 300 s'yi dışlar; ortalama ve standart sapma |
| 9 | Doğrulama | `betikler/dogrula.py`, `sinyal_dogrula.py`, `osm_dogrula.py` → `sonuclar/*_raporu.md`, `sonuclar/grafikler/` | Ağ, sinyal güvenliği, senaryo etkisi kontrolleri ve kuyruk grafiği |

`betikler/kurulum.py` 2–5. adımları sırayla çalıştırır. `betikler/ortak.py` ortak yardımcı fonksiyonları içerir
(YAML okuma, SUMO yolları).

## 9. Hangi değer sabit, hangisi değiştirilebilir, hangisi ileride adaptif?

| Değer | Yer | Etiket |
|---|---|---|
| Yol ağı, kavşaklar, şerit sayıları | `harita`, `kavsaklar`, ağ dosyaları | **SABİT** (OSM'den; değiştirmek ağı yeniden üretmek demek) |
| Araç türlerinin fiziksel özellikleri | `arac_tipleri.add.xml` | **SABİT** (gerekirse XML) |
| Tohumlar | `simulasyon.tohumlar` | **SABİT** (karşılaştırma boyunca değiştirilmemeli) |
| Simülasyon süresi, ısınma süresi | `simulasyon.talep_suresi`, `bitis`, `isinma_suresi` | **SABİT** (değişirse S2/S3 zaman pencereleri de elle uyarlanmalı) |
| Sarı ve tümü kırmızı süreleri | `sinyal.sari_sure`, `tum_kirmizi_sure` | **SABİT** (güvenlik) |
| Giriş başına araç/sa (sayı ve geliş sıklığı) | `talep.akislar[].arac_saat` | **DEĞİŞTİRİLEBİLİR** |
| Hedef olasılıkları (rota talebi) | `talep.akislar[].hedefler` | **DEĞİŞTİRİLEBİLİR** |
| Araç türü oranları | `arac_karisimi` | **DEĞİŞTİRİLEBİLİR** |
| Yan yol ve arka plan hacmi | `talep.yan_yol_akisi`, `talep.arka_plan` | **DEĞİŞTİRİLEBİLİR** |
| Senaryo çarpanları ve zaman pencereleri | `senaryolar.Sx.genel_carpan`, `giris_carpanlari`, `yan_yol_carpani` | **DEĞİŞTİRİLEBİLİR** |
| Şerit kapatma (şerit, zaman, hız) | `senaryolar.Sx.serit_kapatma` | **DEĞİŞTİRİLEBİLİR** |
| Sabit plan yeşil süreleri ve ofsetler | `sinyal.planlar.Kx` | **DEĞİŞTİRİLEBİLİR** (çevrimdışı; ardından `sinyal_planlari_olustur.py`) |
| Etkin sinyal planı (A/B/C) | (henüz yok) | **ADAPTİF (ileride)**: karar servisi seçecek |
| Kavşak yoğunluk düzeyi (düşük/orta/yüksek) | (henüz yok) | **ADAPTİF (ileride)**: ölçümden hesaplanacak |
| Eşik değerleri, pencere uzunluğu, ardışık pencere sayısı, hysteresis, minimum kontrol aralığı | (henüz yok; YAML'a eklenecek) | **DEĞİŞTİRİLEBİLİR** parametre; kararı **ADAPTİF** olarak etkiler |

## 10. Eksikler ve önerilen geliştirme sırası

Sıralama, sistemi karmaşıklaştırmadan her adımın test edilebilmesi için seçildi:

1. **Metrikler:** ağa girmeden önceki bekleme (`departDelay`) ve ağa giremeyen araç sayısı eklenmeli (denetim raporu §4). Yoksa S2/S3'te adaptif kontrolün katkısı yanlış ölçülür.
2. **Alternatif planlar:** YAML'da her kavşak için `planlar.K1.A/B/C` yapısı. Hepsi 100 s döngüde ve aynı ofsette olmalı, mevcut çakışma doğrulamasından geçmeli.
3. **Kontrol seçimi:** `senaryo_calistir.py --kontrol sabit|adaptif` ve `sonuclar/<S>/<kontrol>/t<tohum>` klasör yapısı.
4. **Basit TraCI kontrolcüsü:** Kafka olmadan, tek bir Python dosyasında. Akış: oku → pencere ortalaması → düşük/orta/yüksek → plan seç. Eşikler YAML'dan okunur. S1–S3 × 3 tohumda sabit ve adaptif yüzde karşılaştırması yapılır.
5. Bu çalıştıktan sonra aynı mantık parçalara ayrılır: TraCI köprüsü (Kafka üreticisi) → Spark pencereleri → ayrı karar servisi.
6. ClickHouse ve Grafana panelleri, uçtan uca gecikme ölçümü.
7. Docker Compose, README, temiz makinede deneme, final raporu.
8. **Her adımda** ekip üyelerinin düzenli commit yapması (PDF §11).

Belirsiz olanlar hocaya sorulmalı: MADQN/QMIX/MAPPO kapsamda mı; eşiklerin ve pencere uzunluğunun bir beklentisi var mı?
