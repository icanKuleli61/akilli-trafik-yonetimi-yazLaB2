# Sistem performansı (PDF §8: uçtan uca gecikme, işlenen kayıt/saniye, veri akışının sürekliliği)

Bu dosya `python betikler/performans.py kosu` ve `python betikler/performans.py yuk` ile üretilir (ayarlar: `ayarlar/performans_ayarlari.py`). Bütün süreler **gerçek (duvar saati) saniyedir**; ClickHouse'taki zaman damgalarından hesaplanır. Karar servisli adaptif koşuda simülasyon gerçek zamandan ~30 kat hızlı ilerler (4 500 simülasyon saniyesi ≈ 2.5 dk), yani her 5 simülasyon saniyelik ölçüm adımı gerçekte ~0.15 s'de bir gelir. Sayılarda ondalık ayırıcı nokta, binlik ayırıcı boşluktur.

## Özet

- **Uçtan uca gecikme** (ölçüm → karar, karar servisiyle 3 adaptif koşu): ortalama 2.44 s, en kötü p95 3.01 s.
- **Süreklilik (gerçek koşular):** 4 koşuda kayıp kayıt 0, eksik ölçüm adımı 0.
- **İşlenen kayıt/saniye:** Spark, 1 000 kayıt/s'ye kadar gecikme p95 ≤ 5 s ile yetişti (6 sanal kavşak); bu hız, karar servisli bir adaptif koşunun (~139 kayıt/s) ~7 katıdır. Gerçek zamanlı çalışan bir kavşak ~1.5 kayıt/s ürettiğine göre bu, kabaca 682 kavşağa karşılık gelir (doğrusal ölçekleme varsayımıyla).
- **Darboğaz Spark'tır:** daha yüksek hızlarda Spark'ın işleme hızı ~2 161 kayıt/s'de sabitlenir ve gecikme birikir; Kafka 249 579 kayıt/s'yi, ClickHouse da aynı yükü (gecikme p95 2.50 s) kayıpsız aldı. Spark tarafında pencere hesabı her koşu-kavşak için Python'da (pandas) yapılır.
- **Süreklilik (yük testi):** yük testinin bütün kademelerinde kayıp kayıt 0; beklenen bütün Spark pencereleri kapandı (gecikse bile veri düşmedi).

## 1. Gerçek koşular: uçtan uca gecikme

| Koşu | Kontrol | Ölçüm → karar ort. / p95 / maks (s) | Ölçüm → plan uygulandı ort. / p95 (s) | SUMO → Spark ort. / p95 (s) | Spark → karar ort. (s) | SUMO → ClickHouse ort. / p95 (s) |
|---|---|---|---|---|---|---|
| S2 t42 `20261213T234422` | adaptif | 2.33 / 3.01 / 4.37 | – / – | 2.08 / 3.62 | 0.19 | 0.69 / 1.36 |
| S2 t42 `20261214T211516` | adaptif | 2.58 / 2.85 / 10.28 | – / – | 2.16 / 3.55 | 0.30 | 0.71 / 1.25 |
| S2 t42 `20261214T220802` | adaptif | 2.42 / 2.97 / 3.11 | 2.79 / 3.69 | 1.99 / 3.04 | 0.30 | 0.69 / 1.25 |
| S1 t42 `20261215T234542` | sabit | – / – / – | – / – | 5.11 / 8.51 | – | 0.60 / 1.08 |

- **Ölçüm → karar:** pencerenin en yeni ölçümünün SUMO'da yazılmasından karar servisinin kararına kadar. **Ölçüm → plan uygulandı:** plan değişikliği olan kararlarda, değişikliğin SUMO'da (TraCI `setProgram`) uygulanmasına kadar (kosu_bilgisi.json; yalnızca son koşusu diskte olan koşular için dolu).
- Gecikmenin çoğu Spark tarafındadır: pencere, filigran (10 s simülasyon toleransı) ilerleyince kapanır ve Spark 1 s'lik mikro-partilerle çalışır. Karar servisi ve karar → SUMO yolu milisaniyeler mertebesindedir.
- Sabit zamanlı koşularda karar yoktur; yalnızca veri akışı ölçülür.

![Ölçüm → karar gecikmesi](grafikler/performans_gecikme.png)

## 2. Gerçek koşular: işlenen kayıt/saniye ve süreklilik

| Koşu | Kontrol | Ölçüm kaydı (gelen / beklenen) | Kafka'ya gönderilen | Kayıp | Süre (s) | Kayıt/s | Spark göstergesi (gelen / beklenen) | Karar (gelen / beklenen) | Eksik adım | En uzun boşluk (s) | Not |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S2 t42 `20261213T234422` | adaptif | 19800 / 19800 | 19800 | 0 | 129 | 153 | 1719 / 1719 | 132 / 132 | 0 (eksik kayıtlı 0) | 4.37 |  |
| S2 t42 `20261214T211516` | adaptif | 19800 / 19800 | 19800 | 0 | 150 | 132 | 1719 / 1719 | 132 / 132 | 0 (eksik kayıtlı 0) | 10.47 |  |
| S2 t42 `20261214T220802` | adaptif | 19800 / 19800 | 19800 | 0 | 151 | 131 | 1719 / 1719 | 132 / 132 | 0 (eksik kayıtlı 0) | 2.96 |  |
| S1 t42 `20261215T234542` | sabit | 17050 / 17050 | 17050 | 0 | 11 | 1525 | 1476 / 1476 | – | 0 (eksik kayıtlı 0) | 0.03 |  |

- **Kayıt/s:** koşu boyunca SUMO'nun ürettiği ve ClickHouse'a yazılan ölçüm kaydı (22 detektör × her 5 simülasyon saniyesi). Bu hızı simülasyon belirler; sistemin sınırı bölüm 3'tedir. Karar servisli adaptif koşu SUMO'yu her 100 s'lik pencerede kararı beklemek için durdurur (~130-150 kayıt/s). Sabit zamanlı ve yerel kararlı koşular beklemediği için çok daha hızlı üretir (~1 500 kayıt/s); bu hız Spark'ın sınırına yakın olduğundan bu koşularda SUMO → Spark gecikmesi de yükselir (bölüm 3 ile tutarlı).
- **Süreklilik:** beklenen her simülasyon adımı (5 s) ve her detektör kaydı ClickHouse'ta var mı; *en uzun boşluk*, art arda iki ölçüm adımının arasındaki en uzun gerçek süredir. Adaptif koşularda SUMO her 100 s'lik pencere sonunda kararı beklediği (senkron çevrim) için boşluk ~2-3 s olur; veri kaybı değildir. Daha uzun boşluk ve maksimum gecikme genelde koşunun ilk penceresindedir (Spark'ın yeni koşu için ilk partisi).

## 3. Yük testi: Kafka → Spark → ClickHouse kapasitesi

Kaynak: `sonuclar/S2_yuksek_yogunluk/adaptif/t42/canli_veri.jsonl` (gerçek koşunun ölçümleri). Her kademede kayıtlar kopyalanıp ayrı koşu kimlikleriyle hedef hızda Kafka'ya gönderildi (bir kopya = 3 kavşak; SUMO ve karar servisi devre dışı). Bir kademe, kayıp yoksa, bütün Spark pencereleri kapandıysa ve Spark gecikmesi p95 ≤ 5 s ise *yetişti* sayılır.

| Hedef (kayıt/s) | Sanal kavşak | Gönderilen kayıt | Gönderim hızı (kayıt/s) | Uçtan uca işlenen (kayıt/s) | Kayıp | Spark göstergesi (gelen / beklenen) | Spark gecikmesi ort. / p95 / maks (s) | ClickHouse gecikmesi ort. / p95 (s) | Yetişti |
|---|---|---|---|---|---|---|---|---|---|
| 500 | 3 | 19800 | 500 | 469 | 0 | 1719 / 1719 | 1.35 / 3.20 / 5.49 | 0.67 / 1.44 | evet |
| 1000 | 6 | 39600 | 1000 | 950 | 0 | 3438 / 3438 | 1.20 / 1.76 / 2.66 | 0.65 / 1.38 | evet |
| 2000 | 9 | 59400 | 2000 | 1774 | 0 | 5157 / 5157 | 2.99 / 5.15 / 6.92 | 0.60 / 1.09 | hayır |
| 4000 | 18 | 118800 | 4000 | 1771 | 0 | 10314 / 10314 | 20.48 / 38.44 / 42.77 | 0.55 / 1.01 | hayır |
| maks | 30 | 198000 | 249579 | 2161 | 0 | 17190 / 17190 | 46.67 / 85.38 / 91.08 | 1.82 / 2.50 | hayır |

- **Uçtan uca işlenen:** gönderilen kayıt sayısı / (ilk gönderimden son Spark göstergesine kadar geçen süre). Gönderim hızına yakınsa Spark yetişiyor demektir.
- "maks" kademesinde hız sınırı yoktur: Python üreticisinin tek iş parçacığıyla gönderebildiği en yüksek hızdır.
- Gerçek bir koşu ~130-150 kayıt/s üretir; yetişilen en yüksek kademe ile oranı, sistemin kaç kavşağı aynı anda izleyebileceğini gösterir.

![Yük testi](grafikler/performans_yuk_testi.png)
