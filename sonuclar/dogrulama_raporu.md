# Doğrulama Raporu

`python betikler/dogrula.py` tarafından otomatik üretilmiştir.

| Kontrol | Sonuç | Ayrıntı |
|---|---|---|
| 1. Ağ yükleniyor | **GEÇTİ** | 44 kenar, 37 düğüm, 3 trafik ışığı |
| 2. Tam 3 sinyalize kavşak (OSM kaynaklı) | **GEÇTİ** | ağdaki trafik ışığı sayısı: 3; K1: 9 bağlantı, OSM'de 60 m içinde 2 sinyal düğümü; K2: 15 bağlantı, OSM'de 60 m içinde 4 sinyal düğümü; K3: 14 bağlantı, OSM'de 60 m içinde 4 sinyal düğümü |
| 3. Kavşaklar birbirine bağlı | **GEÇTİ** | K1->K2: 304 m (arada başka sinyal: 0); K2->K3: 339 m (arada başka sinyal: 0); K2->K1: 287 m (arada başka sinyal: 0); K3->K2: 323 m (arada başka sinyal: 0) |
| 4a. Çakışan hareketlere aynı anda yeşil verilmiyor | **GEÇTİ** | tüm fazlarda çakışan yeşil (G ya da g) çifti yok; her yeşil->kırmızı geçişinde sarı var |
| 4b. Trafik ışıkları çalışıyor | **GEÇTİ** | K1: 351 durum değişimi, 9/9 faz görüldü; K2: 579 durum değişimi, 15/15 faz görüldü; K3: 581 durum değişimi, 15/15 faz görüldü; etkin program: sabit_zamanli |
| 6a. Kırmızı ışıkta kavşağa giren araç yok | **GEÇTİ** | ihlal sayısı = 0 |
| 6b. Araçlar kırmızıda duruyor / yeşilde geçiyor | **GEÇTİ** | kırmızıda durak çizgisinde bekleyen farklı araç: 1025; yeşilde K1-K3'ten geçen araç: 5075 |
| 5. Araçlar oluşturuluyor ve rotalarını tamamlıyor | **GEÇTİ** | S1: 2175 araç ({'binek': 1766, 'hafif_ticari': 262, 'agir_vasita': 147}), 27 farklı başlangıç kenarı, tamamlanma %100.0, ışınlanma 0 |
| 7. S2'de yoğunluk S1'e göre artıyor | **GEÇTİ** | araç: 2175 -> 3151; ort. bekleme 51.0 -> 195.9 s; K1-K3 toplam ort. kuyruk 32.9 -> 133.0 araç; ort. hız 25.2 -> 13.9 km/sa |
| 8. S3'te kapasite azalmasının etkisi görülüyor | **GEÇTİ** | kapatılan yaklaşımın kavşağı K3: ort. kuyruk 16.1 -> 23.6 araç, en uzun kuyruk 123 -> 150 m; ağ ort. bekleme 51.0 -> 69.7 s; seyahat süresi 143 -> 171 s; yolculuk talebi S1 ile aynı (2175 / 2175 araç); ışınlanma 0 |

## Senaryo metrikleri (tohum 42, ısınma 300 s sonrası)

| Metrik | S1 | S2 | S3 |
|---|---|---|---|
| arac_sayisi | 2175 | 3151 | 2175 |
| tamamlanma_orani_% | 100.0 | 98.9 | 99.2 |
| ort_seyahat_suresi_s | 142.9 | 336.7 | 171.0 |
| ort_bekleme_suresi_s | 51.0 | 195.9 | 69.7 |
| ort_durus_sayisi | 1.8 | 5.2 | 2.4 |
| ort_hiz_kmh | 25.2 | 13.9 | 21.8 |
| throughput_arac_saat | 2170.9 | 2790.5 | 1946.2 |
| co2_arac_basi_g | 447.2 | 952.2 | 514.4 |
| isinlanma | 0 | 1 | 0 |
| K1 ort. kuyruk (araç) | 3.9 | 24.9 | 3.6 |
| K2 ort. kuyruk (araç) | 12.9 | 46.9 | 11.9 |
| K3 ort. kuyruk (araç) | 16.1 | 61.1 | 23.6 |

![Kavşak kuyrukları](grafikler/kavsak_kuyruklari_S1_S2_S3.png)
