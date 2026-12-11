# Sinyal Düzenleme Raporu — K1, K2, K3

Tarih: 11 Aralık 2026. Yedek: `arsiv/v4_sinyal_duzenleme_oncesi_20261211_1723/`.
Ayrıntılı faz/bağlantı tabloları ve çalışma anı test sonuçları: `sonuclar/sinyal_dogrulama_raporu.md`
(`python betikler/sinyal_dogrula.py`).

## 0. Kaynaklar ve doğrulanabilenler

| Bilgi | Kaynak | Durum |
|---|---|---|
| Kavşak kolları, tek yön bilgisi, şerit sayıları | OSM (`highway`, `oneway`, `lanes`) | OSM'den doğrulandı |
| Hangi kolda sinyal var | OSM `highway=traffic_signals` düğümleri (`traffic_signals:direction=forward`) | OSM'den doğrulandı |
| Hangi şeridin hangi yöne döndüğü | OSM'de `turn:lanes` yok → netconvert tahmini | **Doğrulanamadı** |
| Ayrı sol dönüş cebi / şeridi | OSM'de yok (yaklaşımlar 2 şerit) | **Doğrulanamadı** |
| Sinyal grupları, faz sırası, süreler | OSM'de bulunmaz; açık kaynakta bulunamadı | **Doğrulanamadı — tasarım** |
| U dönüşü izni | OSM'de yasak (`restriction`) kaydı yok | **Doğrulanamadı** |
| Sahadaki güncel durum | Saha, sokak görüntüsü ya da belediye verisi kullanılamadı | **Doğrulanamadı** |

Bu yüzden "gerçek kavşak düzeni" burada **OSM'deki fiziksel düzen** (kollar, yönler, şeritler, sinyalli yaklaşımlar)
anlamına gelir. Faz düzeni bu düzene ve güvenlik kuralına göre tasarlanmıştır; gerçek kavşaktaki programı temsil
ettiği iddia edilmez.

## 1. Eski plandaki hatalar (tespit edilenler)

Kontrol, ağdaki SUMO çatışma matrisine göre yapıldı (kesişen ya da aynı çıkış şeridine birleşen bağlantılar).

| Kavşak | Hata | Ayrıntı |
|---|---|---|
| K1 | İzinli sol (g) karşı akışla aynı fazda | Bağlantı 2 (MEC → adsız sokak sol) ile 4, 5 (karşı yön düz) kesişiyor; 3 ile aynı çıkışa birleşiyor |
| K2 | İzinli sollar karşı akışla aynı fazda | Ana faz: 3g–9G, 3g–10G (kesişme), 3g–8G (birleşme), 11g–1G, 11g–2G (kesişme). Yan yol fazı: 14g–5G, 14g–6G, 7g–13G (kesişme) |
| K2 | **Sarı yanan akımla çakışan korumalı sol** | "Kuzeydoğu kolu sarı" fazında 1, 2, 3 sarıyken karşı yönün solu 11 yeşil — kırmızıya geçmekte olan araçlar ile sola dönenler aynı anda kavşakta |
| K3 | İzinli sol karşı akışla aynı fazda | 11g–1G, 11g–2G (kesişme), 11g–0G (birleşme); sarı fazında da aynı çakışma |
| K3 | **Kesişen yan yol akımlarına aynı anda yeşil** | "Zübeyde Hanım / Erbakan" fazında 9 çakışan çift: iki Zübeyde taşıt yolu birbirini kesiyor (4G–6g, 5G–6g, 5G–7g) ve Erbakan solu (13g) Zübeyde akımlarını kesiyor |
| Hepsi | Önceki doğrulama bunları yakalamıyordu | `sinyal_planlari_olustur.py` yalnızca iki büyük `G` çiftine bakıyordu; `g` ve sarı–yeşil çakışması denetlenmiyordu |
| — | Gözlenen sonuç | Eski planla S1 tohum 42'de **K2 içinde 1 çarpışma**, S2'de K2 içinde 1 + Güngör Sk. kavşağında 3 çarpışma çifti (`--collision.check-junctions`) |

SUMO'da `g` "yol vererek geç" demektir; araçlar boşluk kollar. Bu, gerçek hayatta Türkiye'de yaygın olan izinli sol
dönüşe benzer, ama kullanıcı isteğine göre çakışan akımlara aynı anda yeşil verilmesine artık izin verilmiyor.

## 2. Yapılan düzeltmeler

1. **Planlar yeniden kuruldu** (`yapilandirma/ayarlar.yaml` → `sinyal.planlar`): her faz bir "yeşil bağlantı kümesi";
   aynı kümede çakışan iki bağlantı yok. İzinli `g` kullanılmıyor.
2. **Geçişler otomatik**: biten her hareket için 3 s sarı + 2 s güvenlik geçişi (biten yönler kırmızı); iki fazda da
   yeşil olan uyumlu hareketler (ör. sağ dönüşler) kesintisiz devam eder.
3. **Doğrulama sıkılaştırıldı** (`sinyal_planlari_olustur.py`, `dogrula.py`): `G` ve `g` ayrımı yok; sarı yanan
   bağlantı ile yeşil bağlantının çakışması da hata.
4. **Yeni test** (`betikler/sinyal_dogrula.py`): statik faz tabloları + S1/S2/S3'te TraCI ile her adımda çakışan
   yeşil, kırmızıda giren araç ve kavşak içi çarpışma denetimi.
5. **Görsel**: yakın çekim görünümlerinde her durma çizgisinde sinyal bağlantı numarası (linkIndex). Ekran görüntüleri
   TraCI ile alınıyor ve o andaki gerçek faz adı/durum `ekran_goruntuleri/isik_durumlari.md`'ye yazılıyor
   (sumo-gui'nin `<snapshot>` ayarının eski kareyi kaydettiği görüldü).
6. **Değiştirilmeyenler**: yol geometrisi, kavşak konumları, şeritler, bağlantılar (hiçbir bağlantı eklenmedi ya da
   silinmedi), U dönüşü durumu, rotalar (yeniden üretilen 9 rota dosyası yedekle birebir aynı), S1–S3 tanımları.

### Denenen ve bırakılan tasarımlar (S1, tohum 42, ortalama bekleme)

| Tasarım | Bekleme | Neden bırakıldı |
|---|---|---|
| Eski plan (izinli sollu, 90 s) | 27.5 s | Çakışan akımlara aynı anda yeşil |
| İki yön düz + korumalı sollar, 100 s, ilk süreler | ~50 s | K2'de sol talebine 10 s yetmedi; kuyruk Güngör Sk. kavşağına taştı → süreler yeniden dağıtıldı |
| Aynı yapı, 120 s döngü | 65.6 s | Uzun kırmızılar gecikmeyi artırdı |
| Her ana kola ayrı faz (split) | 91.2 s | Ana caddenin iki yönü aynı anda akamıyor; K3 tıkandı |
| K3'te ana yöne daha uzun yeşil | 53.4 s | Kazanç yok |
| **Seçilen: iki yön düz + korumalı sollar, 100 s, yeniden dağıtılmış süreler** | **50.5 s** | — |

Bedel: çakışmasız plan, izinli sollu eski plana göre belirgin biçimde daha fazla gecikme üretir. Ana neden OSM'de ayrı
sol dönüş şeridinin olmaması: sol şerit düz ve sol için ortak, bu yüzden sola dönmek için bekleyen araç düz akımı da
tutuyor. Gerçek kavşakta sol dönüş cebi varsa (doğrulanamadı) gecikme daha düşük olur.

## 3. Kavşak başına sonuç

Bağlantı numaraları (linkIndex) SUMO'daki durum dizisindeki sıradır; yakın çekim görüntülerinde durma çizgilerinde
mor numara olarak görünür. Her fazın tam durum dizisi, sarı ve güvenlik geçişleri ile:
`sonuclar/sinyal_dogrulama_raporu.md` bölüm 1.

### K1 — Milli Egemenlik Cd. × Gökçe Sk. (40.77207, 30.39235)

1. **Yol kolları (OSM):** MEC kuzeydoğu kolu (2 şerit, K2'ye gider), MEC K2'den gelen kol (2 şerit), Gökçe Sk.
   (kavşağa gelen, 2 şerit), çıkış olarak adsız tek yönlü konut sokağı (140817759).
2. **Gerçek sinyal bilgisi:** OSM'de 2 sinyal düğümü (618274137, 1040766687), MEC ile Gökçe kesişim düğümlerinde;
   üç yaklaşımın sinyalli olduğu kabul edildi. Faz düzeni bilinmiyor.
3. **SUMO:** tek denetleyici `K1`, 9 bağlantı. Gruplar: MEC kuzeydoğu (0, 1 düz; 2 sol), MEC K2'den (3 sağ; 4, 5 düz),
   Gökçe (6 sağ, 7 düz, 8 sol).
4. **Fazlar (100 s, ofset 12):**

   | Faz | Yeşil | Yeşil bağlantılar |
   |---|---|---|
   | Gökçe Sk. (tüm hareketler) | 23 s | 6, 7, 8 |
   | MEC kuzeydoğu kolu: düz + korumalı sol | 12 s | 0, 1, 2 |
   | MEC iki yön düz (+ K2'den gelen sağ) | 50 s | 0, 1, 3, 4, 5 |

5. **Eski hata:** sol dönüş 2 izinli (`g`) olarak karşı yön düzü (4, 5) ile aynı fazdaydı.
6. **Düzeltme:** sol 2 yalnızca karşı yön kırmızıyken (korumalı) yanıyor; 0 ve 1 iki faz boyunca kesintisiz yeşil.
7. **Test:** çakışan yeşil 0 adım, kırmızıda giren 0, kavşak içi çarpışma 0 (S1, S2, S3).

### K2 — Milli Egemenlik Cd. × Maliye Cd. × Harmanlık Sk. (40.76974, 30.39003, merkez)

1. **Yol kolları (OSM):** MEC her iki yönde ayrık taşıt yolu (2+2 şerit), Maliye Cd. (kuzeybatıdan, 2 şerit),
   Harmanlık Sk. (güneydoğudan, 1 şerit).
2. **Gerçek sinyal bilgisi:** OSM'de 4 sinyal düğümü, ayrık yolun dört köşesinde; dört yaklaşım sinyalli. Dört düğümün
   tek denetleyicinin parçası olduğu varsayıldı (aynı kavşak, aralarında 30 m'den az mesafe). Faz düzeni bilinmiyor.
3. **SUMO:** tek denetleyici `K2`, 15 bağlantı. MEC K1'den (0 sağ, 1–2 düz, 3 sol), Harmanlık (4 sağ, 5–6 düz, 7 sol),
   MEC K3'ten (8 sağ, 9–10 düz, 11 sol), Maliye (12 sağ, 13 düz, 14 sol).
4. **Fazlar (100 s, ofset 18):**

   | Faz | Yeşil | Yeşil bağlantılar |
   |---|---|---|
   | MEC K1'den gelen kol: düz + korumalı sol | 7 s | 0, 1, 2, 3, 4 |
   | MEC iki yön düz + sağlar | 27 s | 0, 1, 2, 8, 9, 10 |
   | MEC K3'ten gelen kol: düz + korumalı sol | 18 s | 8, 9, 10, 11, 12 |
   | Harmanlık Sk. (tüm hareketler) | 7 s | 4, 5, 6, 7, 12 |
   | Maliye Cd. (tüm hareketler) | 16 s | 0, 12, 13, 14 |

5. **Eski hatalar:** iki izinli sol (3, 11) karşı akımla; yan yol fazında Maliye solu (14) ile Harmanlık düzü (5, 6) ve
   Harmanlık solu (7) ile Maliye düzü (13) aynı anda; korumalı sol 11, karşı yön 1–3 sarıyken yeşil. S1'de bu
   kavşakta 1 çarpışma gözlendi.
6. **Düzeltme:** Maliye ve Harmanlık ayrı fazlarda; sollar korumalı; korumalı sol, karşı yönün sarı ve güvenlik geçişi
   bittikten sonra başlıyor. K3'ten gelen sol fazı 18 s (10 s'de sol kuyruğu Güngör Sk. kavşağına taşıyordu).
7. **Test:** çakışan yeşil 0 adım, kırmızıda giren 0, kavşak içi çarpışma 0 (S1, S2, S3).

### K3 — MEC × Zübeyde Hanım Cd. × Prof. Dr. Necmettin Erbakan Blv. (40.76701, 30.38761)

1. **Yol kolları (OSM):** MEC kuzeydoğu (K2'den, 2 şerit) ve güneybatı kolu (2 şerit), Zübeyde Hanım Cd. iki ayrı tek
   yönlü taşıt yolu (doğu ve batı, ikisi de kavşağa doğru, 2'şer şerit), Erbakan Blv. (1 şerit). İki serbest sağ dönüş
   kolu (secondary_link) sinyalin dışında: Zübeyde doğu → MEC kuzeydoğu, MEC güneybatı → Zübeyde batı.
2. **Gerçek sinyal bilgisi:** OSM'de 4 sinyal: Zübeyde doğu, Erbakan, MEC güneybatı ve MEC kuzeydoğu yaklaşımları.
   **Zübeyde batı taşıt yolunda OSM sinyali yok**; bu yaklaşımın da K3'ün parçası olarak sinyalli olduğu
   **varsayıldı** (sinyalsiz bırakılırsa MEC akımlarını kesen bir hareket kontrolsüz kalır). Zübeyde Hanım'ın iki
   kolunun da kavşağa doğru tek yön olması OSM'deki haliyle alındı; doğrulanamadı.
3. **SUMO:** tek denetleyici `K3`, 14 bağlantı. MEC K2'den (0 sağ, 1–2 düz), Zübeyde doğu (3 sağ, 4 düz, 5 sol),
   Zübeyde batı (6 sağ, 7 düz, 8 sol), MEC güneybatı (9–10 düz, 11 sol), Erbakan (12 sağ, 13 sol).
4. **Fazlar (100 s, ofset 0):**

   | Faz | Yeşil | Yeşil bağlantılar |
   |---|---|---|
   | MEC iki yön düz (+ K2'den gelen sağ) | 28 s | 0, 1, 2, 9, 10 |
   | MEC güneybatı kolu: düz + korumalı sol | 10 s | 9, 10, 11, 12 |
   | Zübeyde Hanım doğu taşıt yolu | 12 s | 3, 4, 5, 12 |
   | Zübeyde Hanım batı taşıt yolu | 9 s | 6, 7, 8, 12 |
   | Erbakan Blv. (+ uyumlu sağlar) | 16 s | 0, 3, 12, 13 |

5. **Eski hatalar:** sol 11 izinli; tek "Zübeyde/Erbakan" fazında 9 çakışan çift (iki Zübeyde kolu birbirini kesiyor,
   Erbakan solu ikisini de kesiyor).
6. **Düzeltme:** iki Zübeyde kolu ve Erbakan ayrı fazlarda; Erbakan sağı (12) yalnızca uyumlu fazlarda yeşil.
7. **Test:** çakışan yeşil 0 adım, kırmızıda giren 0, kavşak içi çarpışma 0 (S1, S2, S3).

## 4. Test sonuçları (hepsi bu turda çalıştırıldı)

| Test | Komut | Sonuç |
|---|---|---|
| Plan doğrulama (çatışma matrisi, sarı, güvenlik geçişi, sürekli kırmızı) | `sinyal_planlari_olustur.py` | Geçti |
| Çalışma anı sinyal testi, S1/S2/S3, tohum 42, her adım | `sinyal_dogrula.py` | Geçti: çakışan yeşil 0, kırmızıda giren 0, K1–K3 içinde çarpışma 0 |
| Genel doğrulama | `dogrula.py` | 10/10 |
| 3 senaryo × 3 tohum metrik koşusu | `senaryo_calistir.py --senaryo hepsi --tum-tohumlar` | Tamamlandı (tablo README'de) |
| Ekran görüntüleri ve ışık durumu kaydı | `ekran_goruntusu_al.py` | 12 görüntü; her yakın çekim kendi kavşağının yeşil fazında; durum `isik_durumlari.md`'de |

**Gecikme karşılaştırması (3 tohum ortalaması):**

| | Eski plan (çakışmalı) | Yeni plan (çakışmasız) |
|---|---|---|
| S1 ort. bekleme | 29.1 s | 58.6 s |
| S2 ort. bekleme | 72.5 s | 158.1 s |
| S3 ort. bekleme | 31.8 s | 77.0 s |
| S1 / S2 / S3 tamamlanma | %100 / %100 / %100 | %100 / %99.1 / %99.3 |

**Bilinen sorun:** S2'de K2'nin 74 m güneybatısındaki **sinyalsiz** Güngör Sk. kavşağında, K2 kuyruğu geri taştığında
SUMO tohum 42'de 51 araç çifti için kavşak içi çarpışma uyarısı veriyor (eski planla aynı koşuda 3). Ayrıca iki başka
sinyalsiz düğümde 1'er. K1–K3 içinde çarpışma yok. Bu kavşak sinyalli olmadığı ve gerçek düzeni bilinmediği için
değiştirilmedi.

## 5. Notlar

- Mesajınızda bahsedilen ekran görüntüsü bu konuşmaya ulaşmadı; şüpheli durum, tüm fazların çatışma matrisiyle
  denetlenmesi ile araştırıldı ve yukarıdaki hatalar bulundu.
- Değiştirilen dosyalar: `yapilandirma/ayarlar.yaml` (sinyal bölümü), `betikler/sinyal_planlari_olustur.py`,
  `betikler/dogrula.py`, `betikler/senaryo_hazirla.py` (bağlantı numarası gösterimi), `betikler/ekran_goruntusu_al.py`,
  `betikler/harita_bilgisi_uret.py`, `README.md`. Yeni: `betikler/sinyal_dogrula.py`, bu rapor,
  `sonuclar/sinyal_dogrulama_raporu.md`. Yeniden üretilen: `simulasyon/trafik_isiklari/sabit_zamanli.add.xml`,
  senaryo dosyaları, koşu çıktıları, `haritalar/secilen_bolge/harita_bilgisi.md`, `ekran_goruntuleri/`.
- `betikler/routes.rou.xml`: bugün oluşmuş, randomTrips'in yan ürünü olduğu anlaşılan bir dosya; silinmedi.
