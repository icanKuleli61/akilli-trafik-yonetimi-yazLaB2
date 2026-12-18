# Sabit zamanlı ve adaptif kontrol karşılaştırması

`python betikler/ana.py` tarafından üretildi. Her senaryoda yalnızca iki kontrolle de çalıştırılmış tohumlar kullanılır: aynı rota dosyası (MD5 denetlenir), aynı SUMO tohumu, aynı süre. Hücre: tohum ortalaması ± std. Isınma süresi (300 s) öncesinde kalkan araçlar dışlanmıştır. **Değişim** = (adaptif − sabit) / sabit; ✓ iyileşme, ✗ kötüleşme.

## S1 - Normal trafik (baz senaryo)

Tohumlar: t42, t43, t44 (rota dosyaları aynı). Adaptif plan değişikliği (koşu başına): 2, 3, 4.

| Metrik | Sabit | Adaptif | Değişim |
|---|---|---|---|
| arac_sayisi | 2227.0 ± 45.7 | 2227.0 ± 45.7 | +0.0% |
| tamamlanma_orani_% | 100.0 ± 0.0 | 100.0 ± 0.0 | +0.0% |
| ort_seyahat_suresi_s | 152.8 ± 9.1 | 152.6 ± 8.5 | -0.1% ✓ |
| ort_bekleme_suresi_s | 59.4 ± 7.7 | 59.1 ± 7.0 | -0.6% ✓ |
| ort_durus_sayisi | 1.9 ± 0.1 | 1.9 ± 0.1 | +0.5% ✗ |
| ort_hiz_kmh | 24.3 ± 0.8 | 24.3 ± 0.8 | -0.4% ✗ |
| throughput_arac_saat | 2222.9 ± 45.4 | 2224.0 ± 45.6 | +0.0% |
| co2_arac_basi_g | 464.9 ± 16.0 | 464.6 ± 15.9 | -0.1% ✓ |
| isinlanma | 0.0 ± 0.0 | 0.0 ± 0.0 | — |
| ort_giris_gecikmesi_s | 0.5 ± 0.0 | 0.5 ± 0.0 | +0.1% ✗ |
| giremeyen_arac | 0.0 ± 0.0 | 0.0 ± 0.0 | — |
| K1_ort_kuyruk | 4.0 ± 0.2 | 4.0 ± 0.2 | +0.3% ✗ |
| K2_ort_kuyruk | 15.9 ± 3.1 | 15.5 ± 2.3 | -2.7% ✓ |
| K3_ort_kuyruk | 19.2 ± 2.7 | 19.4 ± 3.1 | +1.1% ✗ |

## S2 - Yüksek yoğunluk (ana yönde ani talep artışı + yan yoldan yüksek katılım)

Tohumlar: t42, t43, t44 (rota dosyaları aynı). Adaptif plan değişikliği (koşu başına): 16, 13, 16.

| Metrik | Sabit | Adaptif | Değişim |
|---|---|---|---|
| arac_sayisi | 3128.7 ± 59.7 | 3175.7 ± 36.0 | +1.5% ✓ |
| tamamlanma_orani_% | 98.7 ± 0.2 | 99.2 ± 0.4 | +0.5% ✓ |
| ort_seyahat_suresi_s | 337.8 ± 22.6 | 292.4 ± 16.2 | -13.4% ✓ |
| ort_bekleme_suresi_s | 196.6 ± 16.8 | 162.6 ± 11.7 | -17.3% ✓ |
| ort_durus_sayisi | 5.2 ± 0.4 | 4.4 ± 0.3 | -15.4% ✓ |
| ort_hiz_kmh | 14.2 ± 0.8 | 15.9 ± 1.2 | +11.8% ✓ |
| throughput_arac_saat | 2777.8 ± 13.7 | 2949.8 ± 48.0 | +6.2% ✓ |
| co2_arac_basi_g | 922.8 ± 54.6 | 813.9 ± 57.8 | -11.8% ✓ |
| isinlanma | 1.0 ± 1.0 | 0.3 ± 0.6 | -66.7% ✓ |
| ort_giris_gecikmesi_s | 98.7 ± 3.7 | 54.8 ± 20.3 | -44.4% ✓ |
| giremeyen_arac | 48.0 ± 50.7 | 1.0 ± 1.7 | -97.9% ✓ |
| K1_ort_kuyruk | 31.9 ± 7.3 | 28.9 ± 10.1 | -9.2% ✓ |
| K2_ort_kuyruk | 45.7 ± 1.1 | 47.8 ± 6.9 | +4.6% ✗ |
| K3_ort_kuyruk | 56.4 ± 13.6 | 48.2 ± 9.7 | -14.6% ✓ |

## S3 - Kapasite azalması (K3 güneybatı yaklaşımı, Milli Egemenlik Cd. sağ şerit kapalı)

Tohumlar: t42, t43, t44 (rota dosyaları aynı). Adaptif plan değişikliği (koşu başına): 2, 6, 10.

| Metrik | Sabit | Adaptif | Değişim |
|---|---|---|---|
| arac_sayisi | 2213.0 ± 38.5 | 2226.7 ± 45.5 | +0.6% ✓ |
| tamamlanma_orani_% | 98.5 ± 0.6 | 99.5 ± 0.9 | +1.0% ✓ |
| ort_seyahat_suresi_s | 181.3 ± 9.1 | 189.3 ± 9.8 | +4.4% ✗ |
| ort_bekleme_suresi_s | 78.5 ± 7.8 | 85.2 ± 8.2 | +8.5% ✗ |
| ort_durus_sayisi | 2.5 ± 0.1 | 2.6 ± 0.1 | +4.1% ✗ |
| ort_hiz_kmh | 21.0 ± 0.7 | 20.7 ± 0.8 | -1.6% ✗ |
| throughput_arac_saat | 1975.6 ± 37.7 | 1986.2 ± 54.2 | +0.5% ✓ |
| co2_arac_basi_g | 529.5 ± 13.2 | 551.1 ± 19.2 | +4.1% ✗ |
| isinlanma | 0.0 ± 0.0 | 0.0 ± 0.0 | — |
| ort_giris_gecikmesi_s | 194.1 ± 39.7 | 171.3 ± 48.6 | -11.7% ✓ |
| giremeyen_arac | 14.0 ± 17.1 | 0.3 ± 0.6 | -97.6% ✓ |
| K1_ort_kuyruk | 3.9 ± 0.3 | 4.0 ± 0.3 | +1.8% ✗ |
| K2_ort_kuyruk | 14.2 ± 2.2 | 14.4 ± 2.1 | +1.6% ✗ |
| K3_ort_kuyruk | 26.9 ± 2.9 | 31.5 ± 4.2 | +17.1% ✗ |

