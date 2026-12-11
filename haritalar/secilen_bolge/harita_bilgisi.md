# Harita Bilgisi — Sakarya / Adapazarı - Milli Egemenlik Caddesi (Gökçe Sk. - Maliye Cd. - Zübeyde Hanım Cd.)

> Bu belge `python betikler/harita_bilgisi_uret.py` ile ağdan otomatik üretilmiştir.

## Kaynak ve kapsam

| Özellik | Değer |
|---|---|
| Veri kaynağı | OpenStreetMap (Overpass API, © OpenStreetMap katkıcıları, ODbL) |
| İndirilen alan (batı,güney,doğu,kuzey) | `30.3830,40.7640,30.3960,40.7750` |
| OSM veri tarihi (osm_base) | 2026-12-11T12:46:36Z |
| Simülasyon alanı | K3–K1 ekseni boyunca koridor: uçlardan 170 m, eksenin iki yanında 120 m (derin mahalle ızgarası dışarıda) |
| Kırpma payı | 60 m (giriş yolları için) |
| OSM'deki `highway=traffic_signals` düğümü (indirilen alanda) | 21 |
| SUMO ağı | 44 kenar, 37 düğüm, 3 trafik ışığı |
| Ağ boyutu (SUMO koordinatı) | 921 m × 1080 m |
| Alınan yol tipleri | primary, secondary, tertiary (+link), residential, unclassified, living_street |
| Hız sınırları | OSM `maxspeed` etiketi; yoksa şehir içi varsayılan: ana yollar 50, bağlantılar 40, konut sokakları 30 km/sa |

## Trafik ışıkları

Ağdaki üç trafik ışığının üçü de OSM'de `highway=traffic_signals` olarak işaretli gerçek sinyallere dayanır; **yapay / deneysel sinyal eklenmemiştir.**

- **K1, K2:** netconvert `--tls.guess-signals` ile kavşak çevresindeki OSM sinyal düğümlerinden otomatik kuruldu.
- **K3:** ayrık taşıt yollu kavşak; OSM'de kavşak 4 düğümden (aralarında 6–9 m) oluşur ve sinyaller 4 yaklaşımın durma çizgisindedir (`traffic_signals:direction=forward`). netconvert bu düğümleri kendiliğinden birleştiremediği için (Zübeyde Hanım Cd.'nin iki taşıt yolu da OSM'de kavşağa doğru tek yön ve birinde sinyal düğümü yok) düğümler açıkça tek kavşak yapıldı ve kavşak bu 4 gerçek sinyale dayanarak sinyalize edildi. Yol geometrisi değiştirilmedi.
- Simülasyon alanı, komşu sinyalli kavşaklar (Saraybosna Cd., Kudüs Cd., Adnan Menderes Cd.) dışarıda kalacak şekilde seçildi; bu yüzden ağda tam 3 trafik ışığı vardır.
- Sinyalli kavşaklarda U dönüşü bağlantıları kaldırıldı (netconvert `--no-turnarounds.tls` kuralı; K3'e birleştirme sonrası ayrıca uygulandı). OSM'de U dönüşü yasağı kayıtlı değildir; bu bir modelleme varsayımıdır.
- Sinyal planları çakışmasızdır: aynı fazda yeşil olan iki bağlantı ne kesişir ne de aynı çıkış şeridine birleşir (izinli sol dönüş yok). Gerçek kavşakların faz düzeni ve süreleri OSM'de bulunmadığı için tasarım değerleridir.

| Kimlik | Kavşak | SUMO düğümü | OSM düğümleri | Bağlantı | Döngü (s) | Ofset (s) |
|---|---|---|---|---|---|---|
| **K1** | Milli Egemenlik Cd. x Gökçe Sk. | `cluster_1040766687_618274137` | 618274137, 1040766687 | 9 | 100 | 12 |
| **K2** | Milli Egemenlik Cd. x Maliye Cd. x Harmanlık Sk. | `cluster_1040766432_4834255427_4834550056_4834550057` | 1040766432, 4834255427, 4834550056, 4834550057 | 15 | 100 | 18 |
| **K3** | Milli Egemenlik Cd. x Zübeyde Hanım Cd. x Prof. Dr. Necmettin Erbakan Blv. | `cluster_1534154620_1534154728_3328521258_3328521278` | 4834255431, 6432734044, 6432734045, 6432734046 | 14 | 100 | 0 |

## Kavşaklar arası bağlantılar

```
            Gökçe Sk. (yan yol)                Maliye Cd.
                   |                            |  Harmanlık Sk.
                   v                            v  |
 MEC (KD girişi) ==> K1 ==== ~300 m ====> K2 ==== ~340 m ====> K3 ==> MEC (GB çıkışı)
 MEC (KD çıkışı) <== K1 <=== ~285 m ===== K2 <=== ~270 m ===== K3 <== MEC (GB girişi)
                                                                ^  ^
                                         Erbakan Blv. (KB) -----+  +---- Zübeyde Hanım Cd. (GD, 2 taşıt yolu)
```

Milli Egemenlik Caddesi (MEC) bu kesimde ayrık taşıt yollu ve her yönde 2 şeritlidir; üç kavşak aynı cadde üzerinde ardışıktır ve aralarında başka sinyal yoktur. K2 merkez kavşaktır: K1 ve K3'ten gelen akışların ikisi de K2'den geçer, K2 kuyruğu K1/K3 çıkışlarını, K1/K3 sinyal zamanlaması da K2'ye varışları etkiler (ofsetler yeşil dalga için birlikte ayarlanmıştır). MEC'in iki yanındaki paralel sokaklar (ör. Harmanlık Sk. ızgarası, Gökçe Sk.) alternatif güzergâh sağlar.

## K1 — Milli Egemenlik Cd. x Gökçe Sk.

- SUMO kavşak kimliği: `cluster_1040766687_618274137`  
- Trafik ışığı kimliği: `K1` (program `sabit_zamanli`)

**Giriş yolları**

| Kenar | Cadde | Şerit | Uzunluk (m) | Hız (km/sa) |
|---|---|---|---|---|
| `1475093417#3` | Gökçe Sokak | 2 | 16 | 30 |
| `491330753#0` | Milli Egemenlik Caddesi | 2 | 223 | 50 |
| `491330757#2` | Milli Egemenlik Caddesi | 2 | 10 | 50 |

**Çıkış yolları**

| Kenar | Cadde | Şerit |
|---|---|---|
| `140817759#1` | (adsız bağlantı yolu) | 1 |
| `491292367#0` | Milli Egemenlik Caddesi | 2 |
| `491330753#1` | Milli Egemenlik Caddesi | 2 |

**Sinyal bağlantıları (linkIndex → durum dizisindeki karakter sırası)**

| # | Giriş şeridi | Yön | Çıkış |
|---|---|---|---|
| 0 | `491330753#0_0` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 1 | `491330753#0_1` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 2 | `491330753#0_1` (Milli Egemenlik Caddesi) | sol | (adsız bağlantı yolu) |
| 3 | `491330757#2_0` (Milli Egemenlik Caddesi) | sağ | (adsız bağlantı yolu) |
| 4 | `491330757#2_0` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 5 | `491330757#2_1` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 6 | `1475093417#3_0` (Gökçe Sokak) | sağ | Milli Egemenlik Caddesi |
| 7 | `1475093417#3_0` (Gökçe Sokak) | düz | (adsız bağlantı yolu) |
| 8 | `1475093417#3_1` (Gökçe Sokak) | sol | Milli Egemenlik Caddesi |

**Sabit zamanlı plan**

| Faz | Süre (s) | Durum | Açıklama |
|---|---|---|---|
| 0 | 23 | `rrrrrrGGG` | K1 Gökçe Sk. (tüm hareketler) |
| 1 | 3 | `rrrrrryyy` | K1 Gökçe Sk. (tüm hareketler) - sarı |
| 2 | 2 | `rrrrrrrrr` | Güvenlik geçişi (biten yönler kırmızı) |
| 3 | 12 | `GGGrrrrrr` | K1 MEC kuzeydoğu kolu: düz + korumalı sol |
| 4 | 3 | `GGyrrrrrr` | K1 MEC kuzeydoğu kolu: düz + korumalı sol - sarı |
| 5 | 2 | `GGrrrrrrr` | Güvenlik geçişi (biten yönler kırmızı) |
| 6 | 50 | `GGrGGGrrr` | K1 MEC iki yön düz (+ K2'den gelen sağ) |
| 7 | 3 | `yyryyyrrr` | K1 MEC iki yön düz (+ K2'den gelen sağ) - sarı |
| 8 | 2 | `rrrrrrrrr` | Güvenlik geçişi (biten yönler kırmızı) |

## K2 — Milli Egemenlik Cd. x Maliye Cd. x Harmanlık Sk.

- SUMO kavşak kimliği: `cluster_1040766432_4834255427_4834550056_4834550057`  
- Trafik ışığı kimliği: `K2` (program `sabit_zamanli`)

**Giriş yolları**

| Kenar | Cadde | Şerit | Uzunluk (m) | Hız (km/sa) |
|---|---|---|---|---|
| `140007532#5` | Milli Egemenlik Caddesi | 2 | 56 | 50 |
| `491330753#1` | Milli Egemenlik Caddesi | 2 | 304 | 50 |
| `672324862#2` | Maliye Caddesi | 2 | 153 | 50 |
| `677773132` | Harmanlık Sokak | 1 | 29 | 30 |

**Çıkış yolları**

| Kenar | Cadde | Şerit |
|---|---|---|
| `140007548#0` | Milli Egemenlik Caddesi | 2 |
| `140119082#0` | Maliye Caddesi | 2 |
| `491330757#0` | Milli Egemenlik Caddesi | 2 |
| `491330758` | Harmanlık Sokak | 1 |

**Sinyal bağlantıları (linkIndex → durum dizisindeki karakter sırası)**

| # | Giriş şeridi | Yön | Çıkış |
|---|---|---|---|
| 0 | `491330753#1_0` (Milli Egemenlik Caddesi) | sağ | Maliye Caddesi |
| 1 | `491330753#1_0` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 2 | `491330753#1_1` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 3 | `491330753#1_1` (Milli Egemenlik Caddesi) | sol | Harmanlık Sokak |
| 4 | `677773132_0` (Harmanlık Sokak) | sağ | Milli Egemenlik Caddesi |
| 5 | `677773132_0` (Harmanlık Sokak) | düz | Maliye Caddesi |
| 6 | `677773132_0` (Harmanlık Sokak) | düz | Maliye Caddesi |
| 7 | `677773132_0` (Harmanlık Sokak) | sol | Milli Egemenlik Caddesi |
| 8 | `140007532#5_0` (Milli Egemenlik Caddesi) | sağ | Harmanlık Sokak |
| 9 | `140007532#5_0` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 10 | `140007532#5_1` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 11 | `140007532#5_1` (Milli Egemenlik Caddesi) | sol | Maliye Caddesi |
| 12 | `672324862#2_0` (Maliye Caddesi) | sağ | Milli Egemenlik Caddesi |
| 13 | `672324862#2_0` (Maliye Caddesi) | düz | Harmanlık Sokak |
| 14 | `672324862#2_1` (Maliye Caddesi) | sol | Milli Egemenlik Caddesi |

**Sabit zamanlı plan**

| Faz | Süre (s) | Durum | Açıklama |
|---|---|---|---|
| 0 | 7 | `GGGGGrrrrrrrrrr` | K2 MEC K1'den gelen kol: düz + korumalı sol |
| 1 | 3 | `GGGyyrrrrrrrrrr` | K2 MEC K1'den gelen kol: düz + korumalı sol - sarı |
| 2 | 2 | `GGGrrrrrrrrrrrr` | Güvenlik geçişi (biten yönler kırmızı) |
| 3 | 27 | `GGGrrrrrGGGrrrr` | K2 MEC iki yön düz + sağlar |
| 4 | 3 | `yyyrrrrrGGGrrrr` | K2 MEC iki yön düz + sağlar - sarı |
| 5 | 2 | `rrrrrrrrGGGrrrr` | Güvenlik geçişi (biten yönler kırmızı) |
| 6 | 18 | `rrrrrrrrGGGGGrr` | K2 MEC K3'ten gelen kol: düz + korumalı sol |
| 7 | 3 | `rrrrrrrryyyyGrr` | K2 MEC K3'ten gelen kol: düz + korumalı sol - sarı |
| 8 | 2 | `rrrrrrrrrrrrGrr` | Güvenlik geçişi (biten yönler kırmızı) |
| 9 | 7 | `rrrrGGGGrrrrGrr` | K2 Harmanlık Sk. (tüm hareketler) |
| 10 | 3 | `rrrryyyyrrrrGrr` | K2 Harmanlık Sk. (tüm hareketler) - sarı |
| 11 | 2 | `rrrrrrrrrrrrGrr` | Güvenlik geçişi (biten yönler kırmızı) |
| 12 | 16 | `GrrrrrrrrrrrGGG` | K2 Maliye Cd. (tüm hareketler) |
| 13 | 3 | `Grrrrrrrrrrryyy` | K2 Maliye Cd. (tüm hareketler) - sarı |
| 14 | 2 | `Grrrrrrrrrrrrrr` | Güvenlik geçişi (biten yönler kırmızı) |

## K3 — Milli Egemenlik Cd. x Zübeyde Hanım Cd. x Prof. Dr. Necmettin Erbakan Blv.

- SUMO kavşak kimliği: `cluster_1534154620_1534154728_3328521258_3328521278`  
- Trafik ışığı kimliği: `K3` (program `sabit_zamanli`)

**Giriş yolları**

| Kenar | Cadde | Şerit | Uzunluk (m) | Hız (km/sa) |
|---|---|---|---|---|
| `140007524#3` | Zübeyde Hanım Caddesi | 2 | 22 | 50 |
| `140007545#3` | Zübeyde Hanım Caddesi | 2 | 84 | 50 |
| `140007548#0` | Milli Egemenlik Caddesi | 2 | 339 | 50 |
| `326231525#0` | Prof. Dr. Necmettin Erbakan Bulvarı | 1 | 171 | 50 |
| `89795741#2` | Milli Egemenlik Caddesi | 2 | 74 | 50 |

**Çıkış yolları**

| Kenar | Cadde | Şerit |
|---|---|---|
| `140007532#0` | Milli Egemenlik Caddesi | 2 |
| `140007548#3` | Milli Egemenlik Caddesi | 2 |
| `326231520#0` | Prof. Dr. Necmettin Erbakan Bulvarı | 1 |

**Sinyal bağlantıları (linkIndex → durum dizisindeki karakter sırası)**

| # | Giriş şeridi | Yön | Çıkış |
|---|---|---|---|
| 0 | `140007548#0_0` (Milli Egemenlik Caddesi) | sağ | Prof. Dr. Necmettin Erbakan Bulvarı |
| 1 | `140007548#0_0` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 2 | `140007548#0_1` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 3 | `140007524#3_0` (Zübeyde Hanım Caddesi) | sağ | Milli Egemenlik Caddesi |
| 4 | `140007524#3_0` (Zübeyde Hanım Caddesi) | düz | Prof. Dr. Necmettin Erbakan Bulvarı |
| 5 | `140007524#3_1` (Zübeyde Hanım Caddesi) | sol | Milli Egemenlik Caddesi |
| 6 | `140007545#3_0` (Zübeyde Hanım Caddesi) | sağ | Milli Egemenlik Caddesi |
| 7 | `140007545#3_0` (Zübeyde Hanım Caddesi) | düz | Prof. Dr. Necmettin Erbakan Bulvarı |
| 8 | `140007545#3_1` (Zübeyde Hanım Caddesi) | sol | Milli Egemenlik Caddesi |
| 9 | `89795741#2_0` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 10 | `89795741#2_1` (Milli Egemenlik Caddesi) | düz | Milli Egemenlik Caddesi |
| 11 | `89795741#2_1` (Milli Egemenlik Caddesi) | sol | Prof. Dr. Necmettin Erbakan Bulvarı |
| 12 | `326231525#0_0` (Prof. Dr. Necmettin Erbakan Bulvarı) | sağ | Milli Egemenlik Caddesi |
| 13 | `326231525#0_0` (Prof. Dr. Necmettin Erbakan Bulvarı) | sol | Milli Egemenlik Caddesi |

**Sabit zamanlı plan**

| Faz | Süre (s) | Durum | Açıklama |
|---|---|---|---|
| 0 | 28 | `GGGrrrrrrGGrrr` | K3 MEC iki yön düz (+ K2'den gelen sağ) |
| 1 | 3 | `yyyrrrrrrGGrrr` | K3 MEC iki yön düz (+ K2'den gelen sağ) - sarı |
| 2 | 2 | `rrrrrrrrrGGrrr` | Güvenlik geçişi (biten yönler kırmızı) |
| 3 | 10 | `rrrrrrrrrGGGGr` | K3 MEC güneybatı kolu: düz + korumalı sol |
| 4 | 3 | `rrrrrrrrryyyGr` | K3 MEC güneybatı kolu: düz + korumalı sol - sarı |
| 5 | 2 | `rrrrrrrrrrrrGr` | Güvenlik geçişi (biten yönler kırmızı) |
| 6 | 12 | `rrrGGGrrrrrrGr` | K3 Zübeyde Hanım doğu taşıt yolu |
| 7 | 3 | `rrryyyrrrrrrGr` | K3 Zübeyde Hanım doğu taşıt yolu - sarı |
| 8 | 2 | `rrrrrrrrrrrrGr` | Güvenlik geçişi (biten yönler kırmızı) |
| 9 | 9 | `rrrrrrGGGrrrGr` | K3 Zübeyde Hanım batı taşıt yolu |
| 10 | 3 | `rrrrrryyyrrrGr` | K3 Zübeyde Hanım batı taşıt yolu - sarı |
| 11 | 2 | `rrrrrrrrrrrrGr` | Güvenlik geçişi (biten yönler kırmızı) |
| 12 | 16 | `GrrGrrrrrrrrGG` | K3 Erbakan Blv. (+ uyumlu sağlar) |
| 13 | 3 | `Grryrrrrrrrryy` | K3 Erbakan Blv. (+ uyumlu sağlar) - sarı |
| 14 | 2 | `Grrrrrrrrrrrrr` | Güvenlik geçişi (biten yönler kırmızı) |

