# Proje Temizliği ve GitHub Deposu Raporu

Tarih: 11 Aralık 2026.

Amaç: depoda yalnızca projenin çalışması, anlaşılması, test edilmesi ve geliştirilmesi için gereken dosyalar
kalsın. Takım arkadaşı depoyu klonlayıp doğrudan çalıştırabilsin; ders hocası depoyu düzenli ve anlaşılır bulsun.

## 1. Kaldırılan klasör ve dosyalar

Kaldırmadan önce hepsi `arsiv/v8_depo_sadelestirme_oncesi_20261211_2029/` klasörüne aynı yapıyla yedeklendi
(36 dosya, dosya listesi karşılaştırılarak doğrulandı).

| Kaldırılan | Kanıt: neden gereksiz |
|---|---|
| `haritalar/aday_bolgeler/` (karşılaştırma notu, 4 PNG, 5 bölgenin Overpass JSON'u) | Hiçbir üretim betiği, yapılandırma ya da senaryo kullanmıyor. JSON'ları yalnızca silinen `betikler/arastirma/uclu_kavsak_ara.py` okuyordu. README'deki tek bağlantı seçim gerekçesiydi; gerekçe güncel haliyle README'nin "Neden bu bölge?" bölümüne taşındı. Eski not ayrıca güncelliğini yitirmişti ("170 kenar", "paralel sokaklar"). |
| `betikler/arastirma/` (`aday_arastir.py`, `finalist_indir.py`, `uclu_kavsak_ara.py`, `net_analiz.py`, `net_ciz.py`) | Hiçbir betik, `kurulum.py` ya da README bu dosyaları çağırmıyor. Yalnızca bölge seçimi sırasında bir kez kullanıldılar. |
| `betikler/rota_karsilastir.py` | Hiçbir betik çağırmıyor. Tek seferlik bir analiz aracıydı: girdisi yerel `arsiv/v5_…` klasörü, yani klonda zaten çalışmazdı. Ürettiği sonuç `ag_sadelestirme_raporu.md` bölüm 4'te duruyor. |
| `haritalar/secilen_bolge/adapazari_milli_egemenlik.osm.xml`, `_kirpilmis.osm.xml`, `.net.xml`, `.poly.xml` | İlk (4 kavşaklı) sürümün haritası. `ayarlar.yaml` ve hiçbir betik kullanmıyor; yalnızca silinen `finalist_indir.py` adını geçiriyordu. Birebir kopyaları `arsiv/v1` içinde de var. |
| `haritalar/secilen_bolge/ara_ciktilar/osm_donusum_ham.net.xml`, `tls_yeniden_adlandirma.nod.xml` | Eski sürümün ara çıktıları. `ag_olustur.py` artık bu dosyaları `adapazari_uc_kavsak_` önekiyle üretiyor. |
| `simulasyon/senaryolar/<S>/kuyruk_detektorleri.add.xml` (3) | Hiçbir `.sumocfg` yüklemiyor. Koşular kendi detektör dosyalarını `sonuclar/<S>/t<tohum>/` altına yazıyor; GUI yapılandırmalarında detektör yok (`senaryo_hazirla.py` 302–313. satırlar). |
| `simulasyon/detektorler/` | Boş klasör; hiçbir yerden başvurulmuyor. |
| `simulasyon/rotalar/<S>/ara/alternatifler_t42.rou.alt.xml`, `yolculuklar_t42.trips.xml` (6) | Talep betiğinin eski sürümünün çıktıları. Bugünkü betik bu adlarla dosya üretmiyor ve hiçbir yerde adları geçmiyor. |
| `sonuclar/<S>/gui/e2_kuyruk.xml` (3) | GUI yapılandırmasında detektör kalmadığı için eski oturumlardan kalma çıktılar. |

Önceki turda ayrıca `betikler/routes.rou.xml` ve `betikler/__pycache__/` kaldırılmıştı (yedek: `arsiv/v6_…`).

**Dokunulmayanlar:** harita geometrisi, kavşaklar, sinyal planları, rotalar ve senaryo mantığı. Bu turda ağ, sinyal,
rota ve yapılandırma dosyalarının hiçbiri değişmedi.

## 2. Güncellenen dosyalar

| Dosya | Değişiklik |
|---|---|
| `README.md` | Seçim gerekçesi "Neden bu bölge?" başlığıyla eklendi. "Proje belgeleri" tablosu eklendi: PDF ve iki görselin içeriği. Klasör ağacından `aday_bolgeler` ve `arsiv` çıkarıldı. `rota_karsilastir.py` satırı ve arşiv atıfları kaldırıldı. |
| `.gitignore` | Silinen eski harita dosyalarına ait kurallar kaldırıldı. `arsiv/` dışarıda kalmaya devam ediyor. |
| `betikler/ag_sadelestir.py` | Yalnızca bir yorum satırı: silinen betiğin adı çıkarıldı. |

Depodaki bütün `.md` dosyalarındaki göreli bağlantılar kontrol edildi: **kırık bağlantı 0**.

Bazı eski raporların metninde yerel yedek klasörlerinin adı geçiyor (ör. `arsiv/v4_…`). Bunlar bağlantı değil,
o günkü işlemin kaydı.

## 3. GitHub'a gönderilecekler (85 dosya, ~9.0 MB)

```
TrafficProject/
├── README.md, requirements.txt, .gitignore, .gitattributes
├── S1_GUI_ac.bat, S2_GUI_ac.bat, S3_GUI_ac.bat, GUI_gorunum_secerek_ac.bat
├── yapilandirma/ayarlar.yaml                       bütün parametreler (tek kaynak)
├── betikler/ (16)                                  ortak, osm_indir, osm_kirp, ag_olustur, ag_sadelestir,
│                                                   sinyal_planlari_olustur, talep_olustur, senaryo_hazirla, kurulum,
│                                                   senaryo_calistir, sonuclari_ozetle, dogrula, sinyal_dogrula,
│                                                   osm_dogrula, harita_bilgisi_uret, ekran_goruntusu_al
├── haritalar/secilen_bolge/ (7)                    adapazari_uc_kavsak.osm.xml (ham OSM), _kirpilmis.osm.xml,
│                                                   .net.xml (tam koridor), _sade.net.xml (simülasyon ağı), .poly.xml,
│                                                   sehir_ici_yol_tipleri.typ.xml, harita_bilgisi.md
├── simulasyon/
│   ├── araclar/arac_tipleri.add.xml
│   ├── trafik_isiklari/sabit_zamanli.add.xml
│   ├── gorunum/ (6)                                GUI görünümleri (üç kavşak, K1/K2/K3 yakın), etiketler, arka plan
│   ├── rotalar/<S>/<S>_t42/43/44.rou.xml (9)
│   └── senaryolar/<S>/                             <S>.sumocfg, senaryo_etiketi.add.xml (+ S3: serit_kapatma.add.xml)
├── sonuclar/                                       8 rapor, metrik_ozeti.csv, grafikler/ (1), <S>/gui/.gitkeep (3)
├── ekran_goruntuleri/ (13)                         12 PNG (3 senaryo × genel, K1, K2, K3) + isik_durumlari.md
└── hocanin_isterleri/ (3)                          proje PDF'i + 2 görsel (README'de açıklandı)
```

Neden gerekli oldukları:
- **Çalıştırma:** `.sumocfg` dosyalarının bütün bağımlılıkları, yani ağ, rotalar, araç tipleri, sinyal planı,
  görünümler ve etiketler.
- **Yeniden üretim:** ham OSM verisi, `ayarlar.yaml` ve üretim betikleri. İnternet gerekmez.
- **Test:** `senaryo_calistir`, `dogrula`, `sinyal_dogrula`, `osm_dogrula` ve `sonuclari_ozetle`.
- **Sonraki aşamalar (adaptif kontrol):** TraCI ile aynı senaryo yapılandırmaları ve **aynı rota dosyaları**
  kullanılacak (PDF bölüm 7). `senaryo_calistir.py` ile `sonuclari_ozetle.py` karşılaştırmanın ölçüm altyapısı.
- **İnceleme:** README, raporlar, metrik tablosu, grafik, ekran görüntüleri ve hocanın belgeleri.

`.gitkeep` dosyaları şu yüzden gerekli: GUI başlatıcıları çıktıyı `sonuclar/<S>/gui/` klasörüne yazıyor. SUMO
eksik klasörü kendisi oluşturmadığı için bu klasörler olmadan başlatıcılar hata verir.

**Büyük dosya / Git LFS:** en büyük dosya 0.74 MB (ham OSM ve S2 rotaları). GitHub 50 MB'ta uyarı verir,
100 MB'ı reddeder. **LFS gerekmiyor.**

## 4. GitHub'a gönderilmeyecek yerel dosyalar

| Yol | Boyut | Neden |
|---|---|---|
| `arsiv/` | 415 MB | Yerel sürüm yedekleri (bölüm 5). `.gitignore` ile depo dışında |
| `sonuclar/<S>/t42`, `t43`, `t44`, `gui/*`, `sinyal_testi/` | ~40 MB | Ham koşu çıktıları; `senaryo_calistir.py` ve `sinyal_dogrula.py` yeniden üretir |
| `simulasyon/rotalar/<S>/ara/` | ~22 MB | duarouter ve randomTrips ara dosyaları; `talep_olustur.py` yeniden üretir |
| `haritalar/secilen_bolge/ara_ciktilar/` | ~0.4 MB | netconvert ara dosyaları; `ag_olustur.py` ve `ag_sadelestir.py` yeniden üretir |
| `__pycache__/`, `*.log`, `ekran_goruntuleri/.gui_ayar_*.xml` | — | Önbellek ve geçici dosyalar |

## 5. `arsiv/` klasörü (415 MB). **Silinmedi; karar bekliyor**

| Klasör | Boyut | İçerik |
|---|---|---|
| `v1_dort_kavsak_koridoru` | 84 MB | İlk sürüm: 4 kavşaklı geniş koridor |
| `v2_gorsel_oncesi_…_1614` | 79 MB | Görsel optimizasyon öncesi, 3 kavşaklı ilk sürüm |
| `v3_gorsel_iyilestirme_oncesi_…_1633` | 79 MB | Görsel iyileştirme öncesi |
| `v4_sinyal_duzenleme_oncesi_…_1723` | 79 MB | İzinli sol dönüşlü **eski sinyal planı** |
| `v5_tam_ag_surumu_…_1827` | 79 MB | Sadeleştirme öncesi tam ağ sürümü; kendi başına çalışır |
| `v6_temizlik_oncesi_…_2016` | 0.2 MB | `routes.rou.xml` ve `__pycache__` yedeği |
| `v7_github_hazirlik_oncesi_…_2019` | 0.7 MB | Mutlak yol temizliği öncesi harita dosyaları ve betikler |
| `v8_depo_sadelestirme_oncesi_…_2029` | 15 MB | Bu turda silinen her şey |

- v1–v5'in her birinin ~70 MB'ı yeniden üretilebilir koşu çıktısı ve rota dosyası.
- Raporlarda anılan "eski planla karşılaştırma" sayılarının (örneğin sinyal düzenlemesi öncesi gecikme)
  kaynağı v4 ve v5.
- Arşiv GitHub'a hiçbir koşulda gitmez.
- Silinirse yalnızca bu yerel geçmiş kaybolur; depodaki projenin çalışması etkilenmez.

## 6. Testler (bu turdaki silme işleminden sonra gerçekten çalıştırıldı)

**Proje klasöründe:**

| Test | Sonuç |
|---|---|
| `senaryo_calistir.py --senaryo hepsi --tum-tohumlar` (S1, S2, S3 × 3 tohum) | Çıkış 0. Metrik tablosu temizlik öncesiyle **birebir aynı** |
| `dogrula.py` | 10/10 |
| `sinyal_dogrula.py` | S1, S2, S3: çakışan yeşil 0, kırmızıda giriş 0, çarpışma 0 |
| `osm_dogrula.py` | Çıkış 0 |

**Temiz klonda:** depoya girecek 85 dosya geçici bir git deposuna işlendi, `git clone` ile boş bir klasöre
klonlandı (8.9 MB) ve her şey orada çalıştırıldı.

| Test | Sonuç |
|---|---|
| `sumo -c <S>.sumocfg` (GUI yapılandırmaları) | S1: 2175 araç · S2: 3151 araç, 1 ışınlanma · S3: 2175 araç. Eksik dosya hatası yok |
| 3 senaryo × 3 tohum | Metrik tablosu proje klasörüyle **birebir aynı** |
| `dogrula.py` / `sinyal_dogrula.py` / `osm_dogrula.py` | 10/10 / çıkış 0 / çıkış 0 |
| `kurulum.py`: internetsiz tam yeniden üretim | Çıkış 0. Sinyal planı ve rota dosyası bayt bayt aynı; ağ dosyalarında yalnızca zaman damgası farklı |
| Mutlak yol ve kullanıcı adı taraması | Hiçbir dosyada yok |
