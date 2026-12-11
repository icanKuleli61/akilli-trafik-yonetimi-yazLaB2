# Trafik Işığı Doğrulama Raporu (K1, K2, K3)

> `python betikler/sinyal_dogrula.py` ile üretildi. Çakışma = ağdaki SUMO çatışma matrisine göre birbirini kesen ya da aynı çıkış şeridine birleşen iki bağlantı. İzinli (yol vererek geçilen, `g`) yeşil de yeşil sayılır.

## 1. Statik kontrol: bağlantılar ve fazlar

### K1 — Milli Egemenlik Cd. x Gökçe Sk.

| linkIndex | Hareket (yaklaşım [şerit] -> çıkış) |
|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) |
| 1 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> adsız sokak (140817759#1) (sol) |
| 3 | Milli Egemenlik Caddesi [şerit 0] -> adsız sokak (140817759#1) (sağ) |
| 4 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) |
| 5 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) |
| 6 | Gökçe Sokak [şerit 0] -> Milli Egemenlik Caddesi (sağ) |
| 7 | Gökçe Sokak [şerit 0] -> adsız sokak (140817759#1) (düz) |
| 8 | Gökçe Sokak [şerit 1] -> Milli Egemenlik Caddesi (sol) |

Çatışma matrisi (ağdan): 16 çakışan bağlantı çifti (11 kesişme, 5 aynı çıkış şeridine birleşme).

| # | Durum | Süre (s) | Faz | Yeşil hareketler | Çakışan yeşil çifti |
|---|---|---|---|---|---|
| 0 | `rrrrrrGGG` | 23 | K1 Gökçe Sk. (tüm hareketler) | 6, 7, 8 | yok |
| 1 | `rrrrrryyy` | 3 | K1 Gökçe Sk. (tüm hareketler) - sarı | sarı: 6, 7, 8 | yok |
| 2 | `rrrrrrrrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | — (tümü kırmızı) | yok |
| 3 | `GGGrrrrrr` | 12 | K1 MEC kuzeydoğu kolu: düz + korumalı sol | 0, 1, 2 | yok |
| 4 | `GGyrrrrrr` | 3 | K1 MEC kuzeydoğu kolu: düz + korumalı sol - sarı | 0, 1 | yok |
| 5 | `GGrrrrrrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 0, 1 | yok |
| 6 | `GGrGGGrrr` | 50 | K1 MEC iki yön düz (+ K2'den gelen sağ) | 0, 1, 3, 4, 5 | yok |
| 7 | `yyryyyrrr` | 3 | K1 MEC iki yön düz (+ K2'den gelen sağ) - sarı | sarı: 0, 1, 3, 4, 5 | yok |
| 8 | `rrrrrrrrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | — (tümü kırmızı) | yok |

Sarı/güvenlik geçişleri ve sürekli kırmızı kontrolü: sorun yok.

### K2 — Milli Egemenlik Cd. x Maliye Cd. x Harmanlık Sk.

| linkIndex | Hareket (yaklaşım [şerit] -> çıkış) |
|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Maliye Caddesi (sağ) |
| 1 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) |
| 3 | Milli Egemenlik Caddesi [şerit 1] -> Harmanlık Sokak (sol) |
| 4 | Harmanlık Sokak [şerit 0] -> Milli Egemenlik Caddesi (sağ) |
| 5 | Harmanlık Sokak [şerit 0] -> Maliye Caddesi (düz) |
| 6 | Harmanlık Sokak [şerit 0] -> Maliye Caddesi (düz) |
| 7 | Harmanlık Sokak [şerit 0] -> Milli Egemenlik Caddesi (sol) |
| 8 | Milli Egemenlik Caddesi [şerit 0] -> Harmanlık Sokak (sağ) |
| 9 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) |
| 10 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) |
| 11 | Milli Egemenlik Caddesi [şerit 1] -> Maliye Caddesi (sol) |
| 12 | Maliye Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) |
| 13 | Maliye Caddesi [şerit 0] -> Harmanlık Sokak (düz) |
| 14 | Maliye Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) |

Çatışma matrisi (ağdan): 45 çakışan bağlantı çifti (36 kesişme, 9 aynı çıkış şeridine birleşme).

| # | Durum | Süre (s) | Faz | Yeşil hareketler | Çakışan yeşil çifti |
|---|---|---|---|---|---|
| 0 | `GGGGGrrrrrrrrrr` | 7 | K2 MEC K1'den gelen kol: düz + korumalı sol | 0, 1, 2, 3, 4 | yok |
| 1 | `GGGyyrrrrrrrrrr` | 3 | K2 MEC K1'den gelen kol: düz + korumalı sol - sarı | 0, 1, 2 | yok |
| 2 | `GGGrrrrrrrrrrrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 0, 1, 2 | yok |
| 3 | `GGGrrrrrGGGrrrr` | 27 | K2 MEC iki yön düz + sağlar | 0, 1, 2, 8, 9, 10 | yok |
| 4 | `yyyrrrrrGGGrrrr` | 3 | K2 MEC iki yön düz + sağlar - sarı | 8, 9, 10 | yok |
| 5 | `rrrrrrrrGGGrrrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 8, 9, 10 | yok |
| 6 | `rrrrrrrrGGGGGrr` | 18 | K2 MEC K3'ten gelen kol: düz + korumalı sol | 8, 9, 10, 11, 12 | yok |
| 7 | `rrrrrrrryyyyGrr` | 3 | K2 MEC K3'ten gelen kol: düz + korumalı sol - sarı | 12 | yok |
| 8 | `rrrrrrrrrrrrGrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 12 | yok |
| 9 | `rrrrGGGGrrrrGrr` | 7 | K2 Harmanlık Sk. (tüm hareketler) | 4, 5, 6, 7, 12 | yok |
| 10 | `rrrryyyyrrrrGrr` | 3 | K2 Harmanlık Sk. (tüm hareketler) - sarı | 12 | yok |
| 11 | `rrrrrrrrrrrrGrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 12 | yok |
| 12 | `GrrrrrrrrrrrGGG` | 16 | K2 Maliye Cd. (tüm hareketler) | 0, 12, 13, 14 | yok |
| 13 | `Grrrrrrrrrrryyy` | 3 | K2 Maliye Cd. (tüm hareketler) - sarı | 0 | yok |
| 14 | `Grrrrrrrrrrrrrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 0 | yok |

Sarı/güvenlik geçişleri ve sürekli kırmızı kontrolü: sorun yok.

### K3 — Milli Egemenlik Cd. x Zübeyde Hanım Cd. x Prof. Dr. Necmettin Erbakan Blv.

| linkIndex | Hareket (yaklaşım [şerit] -> çıkış) |
|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (sağ) |
| 1 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) |
| 3 | Zübeyde Hanım Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) |
| 4 | Zübeyde Hanım Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (düz) |
| 5 | Zübeyde Hanım Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) |
| 6 | Zübeyde Hanım Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) |
| 7 | Zübeyde Hanım Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (düz) |
| 8 | Zübeyde Hanım Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) |
| 9 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) |
| 10 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) |
| 11 | Milli Egemenlik Caddesi [şerit 1] -> Prof. Dr. Necmettin Erbakan Bulvarı (sol) |
| 12 | Prof. Dr. Necmettin Erbakan Bulvarı [şerit 0] -> Milli Egemenlik Caddesi (sağ) |
| 13 | Prof. Dr. Necmettin Erbakan Bulvarı [şerit 0] -> Milli Egemenlik Caddesi (sol) |

Çatışma matrisi (ağdan): 45 çakışan bağlantı çifti (31 kesişme, 14 aynı çıkış şeridine birleşme).

| # | Durum | Süre (s) | Faz | Yeşil hareketler | Çakışan yeşil çifti |
|---|---|---|---|---|---|
| 0 | `GGGrrrrrrGGrrr` | 28 | K3 MEC iki yön düz (+ K2'den gelen sağ) | 0, 1, 2, 9, 10 | yok |
| 1 | `yyyrrrrrrGGrrr` | 3 | K3 MEC iki yön düz (+ K2'den gelen sağ) - sarı | 9, 10 | yok |
| 2 | `rrrrrrrrrGGrrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 9, 10 | yok |
| 3 | `rrrrrrrrrGGGGr` | 10 | K3 MEC güneybatı kolu: düz + korumalı sol | 9, 10, 11, 12 | yok |
| 4 | `rrrrrrrrryyyGr` | 3 | K3 MEC güneybatı kolu: düz + korumalı sol - sarı | 12 | yok |
| 5 | `rrrrrrrrrrrrGr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 12 | yok |
| 6 | `rrrGGGrrrrrrGr` | 12 | K3 Zübeyde Hanım doğu taşıt yolu | 3, 4, 5, 12 | yok |
| 7 | `rrryyyrrrrrrGr` | 3 | K3 Zübeyde Hanım doğu taşıt yolu - sarı | 12 | yok |
| 8 | `rrrrrrrrrrrrGr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 12 | yok |
| 9 | `rrrrrrGGGrrrGr` | 9 | K3 Zübeyde Hanım batı taşıt yolu | 6, 7, 8, 12 | yok |
| 10 | `rrrrrryyyrrrGr` | 3 | K3 Zübeyde Hanım batı taşıt yolu - sarı | 12 | yok |
| 11 | `rrrrrrrrrrrrGr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 12 | yok |
| 12 | `GrrGrrrrrrrrGG` | 16 | K3 Erbakan Blv. (+ uyumlu sağlar) | 0, 3, 12, 13 | yok |
| 13 | `Grryrrrrrrrryy` | 3 | K3 Erbakan Blv. (+ uyumlu sağlar) - sarı | 0 | yok |
| 14 | `Grrrrrrrrrrrrr` | 2 | Güvenlik geçişi (biten yönler kırmızı) | 0 | yok |

Sarı/güvenlik geçişleri ve sürekli kırmızı kontrolü: sorun yok.

## 2. Çalışma anında kontrol (TraCI)

### S1 — S1 - Normal trafik (baz senaryo) (tohum 42, 4500 s)

**K1** — çalışma anında çakışan yeşil: 0 adım; kırmızıda giren araç: 0

| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |
|---|---|---|---|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 2592 | 419 | 4 | 0 |
| 1 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 2592 | 146 | 0 | 0 |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> adsız sokak (140817759#1) (sol) | 468 | 66 | 0 | 0 |
| 3 | Milli Egemenlik Caddesi [şerit 0] -> adsız sokak (140817759#1) (sağ) | 1929 | 2 | 0 | 0 |
| 4 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1929 | 390 | 3 | 0 |
| 5 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1929 | 323 | 1 | 0 |
| 6 | Gökçe Sokak [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 897 | 76 | 2 | 0 |
| 7 | Gökçe Sokak [şerit 0] -> adsız sokak (140817759#1) (düz) | 897 | 1 | 0 | 0 |
| 8 | Gökçe Sokak [şerit 1] -> Milli Egemenlik Caddesi (sol) | 897 | 36 | 0 | 0 |

**K2** — çalışma anında çakışan yeşil: 0 adım; kırmızıda giren araç: 0

| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |
|---|---|---|---|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Maliye Caddesi (sağ) | 2337 | 111 | 2 | 0 |
| 1 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1521 | 299 | 1 | 0 |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1521 | 201 | 0 | 0 |
| 3 | Milli Egemenlik Caddesi [şerit 1] -> Harmanlık Sokak (sol) | 273 | 48 | 1 | 0 |
| 4 | Harmanlık Sokak [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 539 | 0 | 0 | 0 |
| 5 | Harmanlık Sokak [şerit 0] -> Maliye Caddesi (düz) | 266 | 4 | 0 | 0 |
| 6 | Harmanlık Sokak [şerit 0] -> Maliye Caddesi (düz) | 266 | 0 | 0 | 0 |
| 7 | Harmanlık Sokak [şerit 0] -> Milli Egemenlik Caddesi (sol) | 266 | 8 | 0 | 0 |
| 8 | Milli Egemenlik Caddesi [şerit 0] -> Harmanlık Sokak (sağ) | 1949 | 40 | 0 | 0 |
| 9 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1949 | 603 | 9 | 0 |
| 10 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1949 | 119 | 1 | 0 |
| 11 | Milli Egemenlik Caddesi [şerit 1] -> Maliye Caddesi (sol) | 701 | 178 | 2 | 0 |
| 12 | Maliye Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 1968 | 105 | 1 | 0 |
| 13 | Maliye Caddesi [şerit 0] -> Harmanlık Sokak (düz) | 621 | 28 | 1 | 0 |
| 14 | Maliye Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) | 621 | 122 | 2 | 0 |

**K3** — çalışma anında çakışan yeşil: 0 adım; kırmızıda giren araç: 0

| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |
|---|---|---|---|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (sağ) | 1890 | 118 | 0 | 0 |
| 1 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1092 | 193 | 1 | 0 |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1092 | 295 | 2 | 0 |
| 3 | Zübeyde Hanım Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 1076 | 112 | 1 | 0 |
| 4 | Zübeyde Hanım Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (düz) | 468 | 41 | 1 | 0 |
| 5 | Zübeyde Hanım Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) | 468 | 32 | 1 | 0 |
| 6 | Zübeyde Hanım Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 351 | 85 | 7 | 0 |
| 7 | Zübeyde Hanım Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (düz) | 351 | 27 | 0 | 0 |
| 8 | Zübeyde Hanım Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) | 351 | 18 | 0 | 0 |
| 9 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1677 | 437 | 6 | 0 |
| 10 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1677 | 195 | 5 | 0 |
| 11 | Milli Egemenlik Caddesi [şerit 1] -> Prof. Dr. Necmettin Erbakan Bulvarı (sol) | 390 | 64 | 2 | 0 |
| 12 | Prof. Dr. Necmettin Erbakan Bulvarı [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 2402 | 33 | 1 | 0 |
| 13 | Prof. Dr. Necmettin Erbakan Bulvarı [şerit 0] -> Milli Egemenlik Caddesi (sol) | 608 | 100 | 0 | 0 |

Kavşak içi çarpışma denetimi (K1-K3): **0** araç çifti.
K1-K3 dışındaki (sinyalsiz) kavşaklarda: 0 araç çifti.

### S2 — S2 - Yüksek yoğunluk (ana yönde ani talep artışı + yan yoldan yüksek katılım) (tohum 42, 4500 s)

**K1** — çalışma anında çakışan yeşil: 0 adım; kırmızıda giren araç: 0

| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |
|---|---|---|---|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 3015 | 645 | 4 | 0 |
| 1 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 3015 | 166 | 3 | 0 |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> adsız sokak (140817759#1) (sol) | 540 | 79 | 0 | 0 |
| 3 | Milli Egemenlik Caddesi [şerit 0] -> adsız sokak (140817759#1) (sağ) | 2250 | 3 | 0 | 0 |
| 4 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 2250 | 496 | 5 | 0 |
| 5 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 2250 | 484 | 2 | 0 |
| 6 | Gökçe Sokak [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 1035 | 220 | 0 | 0 |
| 7 | Gökçe Sokak [şerit 0] -> adsız sokak (140817759#1) (düz) | 1035 | 2 | 0 | 0 |
| 8 | Gökçe Sokak [şerit 1] -> Milli Egemenlik Caddesi (sol) | 1035 | 91 | 1 | 0 |

**K2** — çalışma anında çakışan yeşil: 0 adım; kırmızıda giren araç: 0

| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |
|---|---|---|---|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Maliye Caddesi (sağ) | 2700 | 169 | 3 | 0 |
| 1 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1755 | 535 | 12 | 0 |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1755 | 232 | 2 | 0 |
| 3 | Milli Egemenlik Caddesi [şerit 1] -> Harmanlık Sokak (sol) | 315 | 73 | 0 | 0 |
| 4 | Harmanlık Sokak [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 630 | 0 | 0 | 0 |
| 5 | Harmanlık Sokak [şerit 0] -> Maliye Caddesi (düz) | 315 | 3 | 0 | 0 |
| 6 | Harmanlık Sokak [şerit 0] -> Maliye Caddesi (düz) | 315 | 0 | 0 | 0 |
| 7 | Harmanlık Sokak [şerit 0] -> Milli Egemenlik Caddesi (sol) | 315 | 8 | 0 | 0 |
| 8 | Milli Egemenlik Caddesi [şerit 0] -> Harmanlık Sokak (sağ) | 2250 | 82 | 1 | 0 |
| 9 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 2250 | 802 | 12 | 0 |
| 10 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 2250 | 177 | 10 | 0 |
| 11 | Milli Egemenlik Caddesi [şerit 1] -> Maliye Caddesi (sol) | 810 | 235 | 7 | 0 |
| 12 | Maliye Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 2295 | 155 | 2 | 0 |
| 13 | Maliye Caddesi [şerit 0] -> Harmanlık Sokak (düz) | 720 | 29 | 1 | 0 |
| 14 | Maliye Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) | 720 | 185 | 1 | 0 |

**K3** — çalışma anında çakışan yeşil: 0 adım; kırmızıda giren araç: 0

| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |
|---|---|---|---|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (sağ) | 2205 | 142 | 3 | 0 |
| 1 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1260 | 306 | 3 | 0 |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1260 | 448 | 11 | 0 |
| 3 | Zübeyde Hanım Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 1260 | 160 | 3 | 0 |
| 4 | Zübeyde Hanım Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (düz) | 540 | 49 | 0 | 0 |
| 5 | Zübeyde Hanım Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) | 540 | 44 | 0 | 0 |
| 6 | Zübeyde Hanım Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 405 | 79 | 1 | 0 |
| 7 | Zübeyde Hanım Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (düz) | 405 | 30 | 1 | 0 |
| 8 | Zübeyde Hanım Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) | 405 | 17 | 0 | 0 |
| 9 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1935 | 747 | 16 | 0 |
| 10 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1935 | 250 | 1 | 0 |
| 11 | Milli Egemenlik Caddesi [şerit 1] -> Prof. Dr. Necmettin Erbakan Bulvarı (sol) | 450 | 102 | 3 | 0 |
| 12 | Prof. Dr. Necmettin Erbakan Bulvarı [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 2790 | 45 | 0 | 0 |
| 13 | Prof. Dr. Necmettin Erbakan Bulvarı [şerit 0] -> Milli Egemenlik Caddesi (sol) | 720 | 120 | 0 | 0 |

Kavşak içi çarpışma denetimi (K1-K3): **0** araç çifti.
K1-K3 dışındaki (sinyalsiz) kavşaklarda: 0 araç çifti.

### S3 — S3 - Kapasite azalması (K3 güneybatı yaklaşımı, Milli Egemenlik Cd. sağ şerit kapalı) (tohum 42, 4500 s)

**K1** — çalışma anında çakışan yeşil: 0 adım; kırmızıda giren araç: 0

| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |
|---|---|---|---|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 3015 | 407 | 5 | 0 |
| 1 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 3015 | 156 | 0 | 0 |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> adsız sokak (140817759#1) (sol) | 540 | 66 | 0 | 0 |
| 3 | Milli Egemenlik Caddesi [şerit 0] -> adsız sokak (140817759#1) (sağ) | 2250 | 2 | 0 | 0 |
| 4 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 2250 | 398 | 3 | 0 |
| 5 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 2250 | 311 | 0 | 0 |
| 6 | Gökçe Sokak [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 1035 | 75 | 3 | 0 |
| 7 | Gökçe Sokak [şerit 0] -> adsız sokak (140817759#1) (düz) | 1035 | 1 | 0 | 0 |
| 8 | Gökçe Sokak [şerit 1] -> Milli Egemenlik Caddesi (sol) | 1035 | 36 | 0 | 0 |

**K2** — çalışma anında çakışan yeşil: 0 adım; kırmızıda giren araç: 0

| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |
|---|---|---|---|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Maliye Caddesi (sağ) | 2700 | 112 | 1 | 0 |
| 1 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1755 | 293 | 2 | 0 |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1755 | 200 | 0 | 0 |
| 3 | Milli Egemenlik Caddesi [şerit 1] -> Harmanlık Sokak (sol) | 315 | 49 | 0 | 0 |
| 4 | Harmanlık Sokak [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 630 | 0 | 0 | 0 |
| 5 | Harmanlık Sokak [şerit 0] -> Maliye Caddesi (düz) | 315 | 4 | 0 | 0 |
| 6 | Harmanlık Sokak [şerit 0] -> Maliye Caddesi (düz) | 315 | 0 | 0 | 0 |
| 7 | Harmanlık Sokak [şerit 0] -> Milli Egemenlik Caddesi (sol) | 315 | 8 | 0 | 0 |
| 8 | Milli Egemenlik Caddesi [şerit 0] -> Harmanlık Sokak (sağ) | 2250 | 40 | 0 | 0 |
| 9 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 2250 | 588 | 9 | 0 |
| 10 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 2250 | 122 | 3 | 0 |
| 11 | Milli Egemenlik Caddesi [şerit 1] -> Maliye Caddesi (sol) | 810 | 177 | 2 | 0 |
| 12 | Maliye Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 2295 | 105 | 1 | 0 |
| 13 | Maliye Caddesi [şerit 0] -> Harmanlık Sokak (düz) | 720 | 28 | 1 | 0 |
| 14 | Maliye Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) | 720 | 122 | 2 | 0 |

**K3** — çalışma anında çakışan yeşil: 0 adım; kırmızıda giren araç: 0

| link | Hareket | Toplam yeşil (s) | Yeşilde giren | Sarıda giren | Kırmızıda giren |
|---|---|---|---|---|---|
| 0 | Milli Egemenlik Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (sağ) | 2205 | 117 | 1 | 0 |
| 1 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1260 | 185 | 1 | 0 |
| 2 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1260 | 305 | 2 | 0 |
| 3 | Zübeyde Hanım Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 1260 | 111 | 2 | 0 |
| 4 | Zübeyde Hanım Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (düz) | 540 | 41 | 1 | 0 |
| 5 | Zübeyde Hanım Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) | 540 | 32 | 1 | 0 |
| 6 | Zübeyde Hanım Caddesi [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 405 | 88 | 4 | 0 |
| 7 | Zübeyde Hanım Caddesi [şerit 0] -> Prof. Dr. Necmettin Erbakan Bulvarı (düz) | 405 | 27 | 0 | 0 |
| 8 | Zübeyde Hanım Caddesi [şerit 1] -> Milli Egemenlik Caddesi (sol) | 405 | 18 | 0 | 0 |
| 9 | Milli Egemenlik Caddesi [şerit 0] -> Milli Egemenlik Caddesi (düz) | 1935 | 222 | 5 | 0 |
| 10 | Milli Egemenlik Caddesi [şerit 1] -> Milli Egemenlik Caddesi (düz) | 1935 | 385 | 8 | 0 |
| 11 | Milli Egemenlik Caddesi [şerit 1] -> Prof. Dr. Necmettin Erbakan Bulvarı (sol) | 450 | 64 | 0 | 0 |
| 12 | Prof. Dr. Necmettin Erbakan Bulvarı [şerit 0] -> Milli Egemenlik Caddesi (sağ) | 2790 | 33 | 1 | 0 |
| 13 | Prof. Dr. Necmettin Erbakan Bulvarı [şerit 0] -> Milli Egemenlik Caddesi (sol) | 720 | 100 | 0 | 0 |

Kavşak içi çarpışma denetimi (K1-K3): **0** araç çifti.
K1-K3 dışındaki (sinyalsiz) kavşaklarda: 0 araç çifti.

## 3. Özet

| Senaryo | Çalışma anında çakışan yeşil (adım) | Kırmızıda kavşağa giren | K1-K3 içinde çarpışma | Diğer (sinyalsiz) kavşaklarda çarpışma |
|---|---|---|---|---|
| S1 | 0 | 0 | 0 | 0 |
| S2 | 0 | 0 | 0 | 0 |
| S3 | 0 | 0 | 0 | 0 |

**Toplam sorun: 0** — GEÇTİ
