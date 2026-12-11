# Ağ Sadeleştirme Raporu

Kaynak (tam ağ, değiştirilmedi): `haritalar/secilen_bolge/adapazari_uc_kavsak.net.xml`  
Sadeleştirilmiş ağ (simülasyonda kullanılan): `haritalar/secilen_bolge/adapazari_uc_kavsak_sade.net.xml`  
Üreten: `python betikler/ag_sadelestir.py`

## 1. Ölçüler

| Ölçü | Tam ağ | Sade ağ | Fark |
|---|---|---|---|
| Yol kenarı (edge) | 170 | 44 | -126 (-74%) |
| Toplam yol uzunluğu (m) | 10,436 | 4,100 | -6,337 (-61%) |
| Toplam şerit uzunluğu (m) | 13,396 | 7,224 | -6,172 (-46%) |
| Düğüm | 86 | 37 | -49 (-57%) |
| Sinyalli kavşak | 3 | 3 | +0 (+0%) |
| Öncelikli (sinyalsiz) kavşak | 38 | 18 | -20 (-53%) |
| Sağdan gelene yol ver kavşağı | 31 | 4 | -27 (-87%) |
| Ağ ucu / çıkmaz | 14 | 12 | -2 (-14%) |
| Şerit bağlantısı (connection) | 444 | 88 | -356 (-80%) |

## 2. Korunan ve çıkarılan yollar

| Cadde | OSM tipi | Tam ağ (kenar / m) | Korunan (kenar / m) | Durum | Gerekçe |
|---|---|---|---|---|---|
| Milli Egemenlik Caddesi | secondary | 17 / 2313 | 17 / 2313 | korundu | korunan yol tipi |
| Harmanlık Sokak | residential | 6 / 351 | 6 / 351 | korundu | K2 Harmanlık Sk. kolu (giriş ve çıkış, ~175 m) |
| Prof. Dr. Necmettin Erbakan Bulvarı | secondary | 2 / 344 | 2 / 344 | korundu | korunan yol tipi |
| Zübeyde Hanım Caddesi | secondary | 6 / 295 | 6 / 295 | korundu | korunan yol tipi |
| Maliye Caddesi | secondary | 3 / 283 | 3 / 283 | korundu | korunan yol tipi |
| (adsız) | secondary_link | 2 / 112 | 2 / 112 | korundu | korunan yol tipi |
| (adsız) | residential | 23 / 1850 | 3 / 75 | kısmen | K1 kuzey çıkışı (adsız tek yönlü sokak, Güz Sk. yönü) |
| Gökçe Sokak | residential | 4 / 69 | 4 / 69 | korundu | K1 Gökçe Sk. yaklaşımı (Kudüs Cd. girişiyle) |
| Kudüs Caddesi | residential | 1 / 55 | 1 / 55 | korundu | K1 Gökçe Sk. yaklaşımı (Kudüs Cd. girişiyle) |
| Güz Sokak | residential | 4 / 683 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Geçit Sokak | residential | 8 / 425 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Güngör Sokak | residential | 8 / 284 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| İbrahim Kangal Caddesi | residential | 2 / 280 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Konuk Sokak | residential | 6 / 252 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Kartal Sokak | residential | 6 / 244 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Zinde Sokak | residential | 8 / 238 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| 616 Nolu Sokak | residential | 10 / 236 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Hazan Sokak | residential | 4 / 202 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Kaplan Sokak | residential | 2 / 188 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Mercan Sokak | residential | 4 / 186 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Balık Sokak | residential | 2 / 184 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Güzel Sokak | residential | 4 / 179 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Gülen Sokak | residential | 4 / 178 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Canan Sokak | residential | 2 / 170 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Özen Sokak | residential | 2 / 152 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Caner Sokak | residential | 2 / 132 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Ana Sokak | residential | 10 / 125 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Yer Sokak | residential | 2 / 104 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Dispanser Sokak | residential | 4 / 98 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| 1521 Nolu Sokak | residential | 4 / 74 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| (adsız) | unclassified | 2 / 53 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| Kar Sokak | residential | 2 / 51 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |
| 614 Nolu Sokak | residential | 4 / 48 | 0 / 0 | çıkarıldı | K1-K3'ün kolu değil (mahalle sokağı); kullanım ölçümü bölüm 4'te |

Korunan kavşak kolları:

- **K1 Gökçe Sk. yaklaşımı (Kudüs Cd. girişiyle)** (5 kenar, 124 m): K1'in sinyalli kolu; S2'deki 'yan yoldan yüksek katılım' bu yoldan gelir
- **K1 kuzey çıkışı (adsız tek yönlü sokak, Güz Sk. yönü)** (3 kenar, 75 m): K1'in çıkış kolu (sol dönüş 2, düz 7, sağ 3); K1'in 30 m güneybatısında MEC'ten bu sokağa sağa dönüş (140817776) de K1 yaklaşımını etkiler
- **K2 Harmanlık Sk. kolu (giriş ve çıkış, ~175 m)** (6 kenar, 351 m): K2'nin sinyalli kolu (giriş: bağlantı 4-7; çıkış: 3, 8, 13); kuyruk için ~175 m yaklaşım

## 3. Doğrulama

| Kontrol | Sonuç |
|---|---|
| Korunan 44 kenarın yol ekseni, şerit sayısı, hız sınırı ve tüm düğüm konumları tam ağla aynı | GEÇTİ |
| Kenar uçları yalnızca yan yolu çıkarılan kavşaklarda değişti (25 kenar, kavşak alanı küçüldüğü için; K1-K3'te hiçbiri) | GEÇTİ |
| Korunan kenarlar arası 88 şerit bağlantısı aynen var, eklenen bağlantı yok | GEÇTİ |
| K1: 9 sinyal bağlantısı ve linkIndex sırası aynı (6 giriş şeridi, 5 çıkış şeridi) | GEÇTİ |
| K2: 15 sinyal bağlantısı ve linkIndex sırası aynı (7 giriş şeridi, 7 çıkış şeridi) | GEÇTİ |
| K3: 14 sinyal bağlantısı ve linkIndex sırası aynı (9 giriş şeridi, 5 çıkış şeridi) | GEÇTİ |
| Ağda yalnızca K1, K2, K3 trafik ışıkları var | GEÇTİ |
| Her giriş noktasından her çıkış noktasına yol var (38/38) | GEÇTİ |

## 4. Rotalar: tam ağ ile sadeleştirilmiş ağ karşılaştırması

Eski rota dosyaları: `arsiv\v5_tam_ag_surumu_20261211_1827/simulasyon/rotalar/` (tam ağ). Ana akış ve yan yol araçları aynı tohumla aynı sırada üretildiği için kaynak ve kalkış zamanıyla eşleştirildi.

### 4.1 Çıkarılan sokakları eski rotalarında kullanan araçlar (S1, tohum 42)

| Çıkarılan cadde/sokak | Ana akış | Yan yol | Arka plan |
|---|---|---|---|
| Güz Sokak | 138 | 0 | 26 |
| Konuk Sokak | 138 | 0 | 24 |
| Ana Sokak | 0 | 0 | 48 |
| Dispanser Sokak | 0 | 0 | 45 |
| Mercan Sokak | 0 | 0 | 43 |
| Zinde Sokak | 0 | 0 | 39 |
| Güngör Sokak | 0 | 0 | 36 |
| Hazan Sokak | 0 | 0 | 36 |
| Geçit Sokak | 0 | 0 | 35 |
| Gülen Sokak | 0 | 0 | 35 |
| 616 Nolu Sokak | 0 | 0 | 35 |
| Kartal Sokak | 0 | 0 | 33 |
| 1521 Nolu Sokak | 0 | 0 | 23 |
| (adsız) | 0 | 0 | 20 |
| Caner Sokak | 0 | 0 | 16 |
| 614 Nolu Sokak | 0 | 0 | 14 |
| Güzel Sokak | 0 | 0 | 14 |
| Balık Sokak | 0 | 0 | 9 |
| Yer Sokak | 0 | 0 | 9 |
| Canan Sokak | 0 | 0 | 9 |
| Kar Sokak | 0 | 0 | 9 |
| Özen Sokak | 0 | 0 | 7 |
| Kaplan Sokak | 0 | 0 | 4 |
| İbrahim Kangal Caddesi | 0 | 0 | 3 |

Ana akış araçlarının çıkarılan sokakları kullanma nedeni: tam ağda K1_DOGU hedefi mahalle içindeki Güz Sk. idi; bu araçlar K1'den sola dönerek ya da K1'in 30 m önünde MEC'ten sağa sapıp adsız sokak, Konuk Sk. ve Güz Sk. üzerinden hedefe gidiyordu. Diğer bütün ana akış ve yan yol rotaları zaten yalnızca korunan yolları kullanıyordu.

### 4.2 Rotası bozulan araçlar ve yeni rotaları

| Senaryo | Tohum | Ana akış (eşleşen) | Rotası aynı | Rotası bozulan | ...yeni rota eski rotanın başı | ...hedef kenarı değişti | Yan yol | Yan yol bozulan | Arka plan (tam ağ → sade ağ) |
|---|---|---|---|---|---|---|---|---|---|
| S1 | 42 | 1974 | 1836 | 138 | 138 | 138 | 109 | 0 | 120 → 86 (aynen 5, kısaltılan 81, çıkarılan 34) |
| S1 | 43 | 2029 | 1886 | 143 | 143 | 143 | 141 | 0 | 120 → 91 (aynen 7, kısaltılan 84, çıkarılan 29) |
| S1 | 44 | 2046 | 1895 | 151 | 151 | 151 | 109 | 0 | 120 → 89 (aynen 9, kısaltılan 80, çıkarılan 31) |
| S2 | 42 | 2751 | 2559 | 192 | 192 | 192 | 303 | 0 | 127 → 95 (aynen 8, kısaltılan 87, çıkarılan 32) |
| S2 | 43 | 2766 | 2532 | 234 | 234 | 234 | 357 | 0 | 127 → 93 (aynen 7, kısaltılan 86, çıkarılan 34) |
| S2 | 44 | 2672 | 2484 | 188 | 188 | 188 | 391 | 0 | 127 → 98 (aynen 13, kısaltılan 85, çıkarılan 29) |
| S3 | 42 | 1974 | 1836 | 138 | 138 | 138 | 109 | 0 | 120 → 86 (aynen 5, kısaltılan 81, çıkarılan 34) |
| S3 | 43 | 2029 | 1886 | 143 | 143 | 143 | 141 | 0 | 120 → 91 (aynen 7, kısaltılan 84, çıkarılan 29) |
| S3 | 44 | 2046 | 1895 | 151 | 151 | 151 | 109 | 0 | 120 → 89 (aynen 9, kısaltılan 80, çıkarılan 31) |

Eşleşmeyen ana akış / yan yol aracı: 0. Çıkarılan yolu kullanmadığı hâlde rotası değişen: 0.

Rotası bozulan araçlar şöyle düzenlendi:

- **Ana akış:** rotası bozulan araçların hepsi K1_DOGU hedefliydi. Hedef, aynı güzergâhın korunan son kenarına (140817816#0, K1'in kuzeyindeki adsız sokak) alındı. Yeni rota eski rotanın birebir baş kısmıdır: araç K1-K3 ve MEC üzerinde aynı yolu izler, yalnızca çıkarılan Konuk Sk. / Güz Sk. kesiminden önce ağdan çıkar. Giriş noktaları, kalkış zamanları ve araç tipleri değişmedi.
- **Arka plan:** tam ağda rotalanıp korunan yollardaki en uzun kesintisiz parçasına izdüşürüldü; kalkış zamanı çıkarılan ön kısmın serbest akış süresi kadar ötelendi. Koridora hiç girmeyen araçlar çıkarıldı.
- Bütün senaryolarda dinamik yeniden rotalama kapalı: simülasyonda araçlar rota dosyasındaki rotayı izler, sabit zamanlı ve adaptif kontrol aynı rota dosyalarıyla çalıştırılabilir (PDF bölüm 7).


## 5. Hocanın PDF'ine uygunluk (bölüm 3 ve 7)

| PDF maddesi | Sade ağda durum |
|---|---|
| Gerçek bir konumdan seçilmiş ağ | Karşılanıyor: Adapazarı, Milli Egemenlik Cd.; bütün yollar OSM'den, tam ağın alt kümesi |
| Birbirini etkileyen en az üç bağlantılı sinyalize kavşak | Karşılanıyor: K1, K2, K3 aynı caddede ardışık (K1–K2 ~300 m, K2–K3 ~340 m), aralarında başka sinyal yok; kuyruk ve ofsetler komşu kavşağı doğrudan etkiliyor |
| Yol geometrisi ve kavşak bağlantıları OSM'den | Karşılanıyor: yol ekseni, şeritler, korunan yollar arası 88 bağlantı ve K1–K3 linkIndex sırası tam ağla aynı (bölüm 3) |
| Sentetik, kontrollü ve tekrarlanabilir talep | Karşılanıyor: aynı tohum aynı rota dosyasını üretir; ana akış talebi tam ağ sürümüyle birebir aynı |
| En az bir normal + iki yoğunluk/bozulma senaryosu | Karşılanıyor: S1 normal; S2 ani talep artışı + yan yoldan (Gökçe Sk.) yüksek katılım; S3 tek şerit kapasite azalması |
| Senaryolar aynı ağ üzerinde | Karşılanıyor: üçü de `adapazari_uc_kavsak_sade.net.xml` |
| Sabit zamanlı ve adaptif kontrolde aynı rota dosyaları | Karşılanıyor: dinamik yeniden rotalama kapalı, araçlar rota dosyasındaki rotayı izler |
| Her senaryo en az 3 tohumla | Karşılanıyor: 42, 43, 44 |

## 6. Tam ağ ile sade ağın sonuç karşılaştırması (3 tohum ortalaması)

| Metrik | S1 tam | S1 sade | S2 tam | S2 sade | S3 tam | S3 sade |
|---|---|---|---|---|---|---|
| Araç sayısı | 2258 | 2227 | 3207 | 3129 | 2258 | 2213 |
| Ort. bekleme (s) | 58.6 | 59.4 | 158.1 | 196.6 | 77.0 | 78.5 |
| Ort. seyahat süresi (s) | 155.1 | 152.8 | 288.6 | 337.8 | 183.0 | 181.3 |
| K1 / K2 / K3 ort. kuyruk | 3.7 / 15.6 / 19.4 | 4.0 / 15.9 / 19.2 | 21.2 / 41.1 / 52.8 | 31.9 / 45.7 / 56.4 | 4.0 / 13.2 / 26.4 | 3.9 / 14.2 / 26.9 |
| Sinyalsiz kavşakta çarpışma (S2, tohum 42) | — | — | 53 çift | 0 | — | — |

- **S1 ve S3 neredeyse aynı:** yan sokaklar bu senaryolarda kavşakların davranışını belirlemiyordu.
- **S2 ağırlaştı:** tam ağda S2'de yeniden rotalanan ~250 araç mahalle sokaklarından K2'yi atlayarak kuyruktan
  kaçıyordu. Sade ağda bu kaçış yolu yok ve yeniden rotalama kapalı. Tam ağda yeniden rotalama kapatılınca da
  bekleme 148 → 178 s oluyor (tohum 42, `--duration-log.statistics`); sade ağda 190 s. Yani farkın yaklaşık üçte
  ikisi kaçış yolunun kapanmasından, kalanı ağ farkından gelir.
- **Çarpışmalar kayboldu:** S2'deki çarpışma uyarıları K2'nin 74 m güneybatısındaki sinyalsiz Güngör/Hazan Sk.
  kavşağındaydı; bu kavşağın yan sokakları yalnızca arka plan trafiği taşıdığı için çıkarıldı.
- **K3→K2 mesafesi 268 → 323 m görünür,** ama yol aynı 6 kenardır ve kavşak içleriyle birlikte iki ağda da 339 m'dir:
  yan sokak kalkınca ara kavşak alanı küçülür, eskiden kavşak içinde sayılan kısım kenar uzunluğuna geçer.
