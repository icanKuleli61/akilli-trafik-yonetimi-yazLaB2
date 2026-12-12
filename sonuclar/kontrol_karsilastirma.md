# Sabit zamanlı ve adaptif kontrol karşılaştırması

`python betikler/ana.py` tarafından üretildi. Her senaryoda yalnızca iki kontrolle de çalıştırılmış tohumlar kullanılır: aynı rota dosyası (MD5 denetlenir), aynı SUMO tohumu, aynı süre. Hücre: tohum ortalaması ± std. Isınma süresi (300 s) öncesinde kalkan araçlar dışlanmıştır. **Değişim** = (adaptif − sabit) / sabit; ✓ iyileşme, ✗ kötüleşme.

## S1 - Normal trafik (baz senaryo)

Tohumlar: t42, t43, t44 (rota dosyaları aynı). Adaptif plan değişikliği (koşu başına): 2, 3, 4.

| Metrik | Sabit | Adaptif | Değişim |
|---|---|---|---|
| arac_sayisi | 2227.0 ± 45.7 | 2227.0 ± 45.7 | +0.0% |
| tamamlanma_orani_% | 100.0 ± 0.0 | 100.0 ± 0.0 | +0.0% |
| ort_seyahat_suresi_s | 152.8 ± 9.1 | 151.2 ± 7.4 | -1.0% ✓ |
| ort_bekleme_suresi_s | 59.4 ± 7.7 | 57.9 ± 6.1 | -2.5% ✓ |
| ort_durus_sayisi | 1.9 ± 0.1 | 1.9 ± 0.1 | -0.5% ✓ |
| ort_hiz_kmh | 24.3 ± 0.8 | 24.4 ± 0.7 | +0.2% ✓ |
| throughput_arac_saat | 2222.9 ± 45.4 | 2224.7 ± 45.9 | +0.1% ✓ |
| co2_arac_basi_g | 464.9 ± 16.0 | 460.9 ± 12.9 | -0.9% ✓ |
| isinlanma | 0.0 ± 0.0 | 0.0 ± 0.0 | — |
| ort_giris_gecikmesi_s | 0.5 ± 0.0 | 0.5 ± 0.0 | -0.6% ✓ |
| giremeyen_arac | 0.0 ± 0.0 | 0.0 ± 0.0 | — |
| K1_ort_kuyruk | 4.0 ± 0.2 | 4.0 ± 0.2 | +0.2% ✗ |
| K2_ort_kuyruk | 15.9 ± 3.1 | 15.1 ± 1.9 | -4.9% ✓ |
| K3_ort_kuyruk | 19.2 ± 2.7 | 19.0 ± 2.7 | -1.0% ✓ |

## S2 - Yüksek yoğunluk (ana yönde ani talep artışı + yan yoldan yüksek katılım)

Tohumlar: t42, t43, t44 (rota dosyaları aynı). Adaptif plan değişikliği (koşu başına): 13, 13, 15.

| Metrik | Sabit | Adaptif | Değişim |
|---|---|---|---|
| arac_sayisi | 3128.7 ± 59.7 | 3172.0 ± 39.0 | +1.4% ✓ |
| tamamlanma_orani_% | 98.7 ± 0.2 | 99.2 ± 0.8 | +0.5% ✓ |
| ort_seyahat_suresi_s | 337.8 ± 22.6 | 291.3 ± 11.4 | -13.7% ✓ |
| ort_bekleme_suresi_s | 196.6 ± 16.8 | 161.9 ± 8.4 | -17.7% ✓ |
| ort_durus_sayisi | 5.2 ± 0.4 | 4.4 ± 0.3 | -15.3% ✓ |
| ort_hiz_kmh | 14.2 ± 0.8 | 16.0 ± 0.9 | +12.2% ✓ |
| throughput_arac_saat | 2777.8 ± 13.7 | 2949.5 ± 64.0 | +6.2% ✓ |
| co2_arac_basi_g | 922.8 ± 54.6 | 814.4 ± 51.8 | -11.7% ✓ |
| isinlanma | 1.0 ± 1.0 | 0.0 ± 0.0 | -100.0% ✓ |
| ort_giris_gecikmesi_s | 98.7 ± 3.7 | 51.5 ± 30.2 | -47.8% ✓ |
| giremeyen_arac | 48.0 ± 50.7 | 4.7 ± 8.1 | -90.3% ✓ |
| K1_ort_kuyruk | 31.9 ± 7.3 | 30.3 ± 9.7 | -5.0% ✓ |
| K2_ort_kuyruk | 45.7 ± 1.1 | 47.3 ± 6.5 | +3.6% ✗ |
| K3_ort_kuyruk | 56.4 ± 13.6 | 48.1 ± 8.1 | -14.8% ✓ |

## S3 - Kapasite azalması (K3 güneybatı yaklaşımı, Milli Egemenlik Cd. sağ şerit kapalı)

Tohumlar: t42, t43, t44 (rota dosyaları aynı). Adaptif plan değişikliği (koşu başına): 2, 6, 10.

| Metrik | Sabit | Adaptif | Değişim |
|---|---|---|---|
| arac_sayisi | 2213.0 ± 38.5 | 2223.0 ± 43.9 | +0.5% ✓ |
| tamamlanma_orani_% | 98.5 ± 0.6 | 99.5 ± 0.8 | +0.9% ✓ |
| ort_seyahat_suresi_s | 181.3 ± 9.1 | 190.0 ± 9.9 | +4.8% ✗ |
| ort_bekleme_suresi_s | 78.5 ± 7.8 | 86.0 ± 8.5 | +9.6% ✗ |
| ort_durus_sayisi | 2.5 ± 0.1 | 2.6 ± 0.1 | +4.3% ✗ |
| ort_hiz_kmh | 21.0 ± 0.7 | 20.7 ± 0.8 | -1.7% ✗ |
| throughput_arac_saat | 1975.6 ± 37.7 | 1982.9 ± 45.8 | +0.4% ✓ |
| co2_arac_basi_g | 529.5 ± 13.2 | 553.5 ± 19.5 | +4.5% ✗ |
| isinlanma | 0.0 ± 0.0 | 0.0 ± 0.0 | — |
| ort_giris_gecikmesi_s | 194.1 ± 39.7 | 174.8 ± 46.5 | -9.9% ✓ |
| giremeyen_arac | 14.0 ± 17.1 | 4.0 ± 6.9 | -71.4% ✓ |
| K1_ort_kuyruk | 3.9 ± 0.3 | 3.9 ± 0.3 | +1.0% ✗ |
| K2_ort_kuyruk | 14.2 ± 2.2 | 14.2 ± 2.2 | +0.4% ✗ |
| K3_ort_kuyruk | 26.9 ± 2.9 | 31.7 ± 4.2 | +17.6% ✗ |

