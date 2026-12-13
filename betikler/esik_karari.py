"""Eşik tabanlı plan seçimi: saf karar mantığı (TraCI, Kafka ya da Spark bilmez). Ayarlar: ayarlar/adaptif_ayarlar.py

İki yerde aynen kullanılır, böylece kural tek bir yerde yazılıdır:
  * betikler/karar_servisi.py    (karar kaynağı "servis"): Spark'ın pencere göstergelerinden karar verir, Kafka'ya yazar
  * betikler/adaptif_kontrol.py  (karar kaynağı "yerel"):  SUMO ile aynı süreçte, TraCI ölçümünden karar verir

Kural (her kavşak için ayrı, her pencere sonunda bir kez):
  1. Düzey: toplam kuyruk < orta -> "dusuk";  orta <= kuyruk < yuksek -> "orta";  kuyruk >= yuksek -> "yuksek"
  2. "yuksek" ARDISIK_PENCERE kez üst üste -> B (ana cadde ağırlıklı) ya da C (yan kol ağırlıklı);
     B <-> C geçişi için PLAN_SECIM_PAYI kadar belirgin fark gerekir.
     "dusuk" ARDISIK_PENCERE kez üst üste -> A (baz plan).  "orta" -> plan korunur (hysteresis bandı).
  3. Bir kavşakta iki plan değişikliği arasında en az MIN_KONTROL_ARALIGI_S saniye geçer.
"""

AYNI = "ayni"            # hedef plan = etkin plan: değişiklik yok
DEGISTIR = "degistir"    # hedef farklı ve uygulanabilir
BEKLE = "bekle"          # hedef farklı ama minimum kontrol aralığı dolmadı (ya da plan tanımlı değil)


class EsikKarar:
    def __init__(self, ad, kavsaklar):
        """ad: ayarlar.sozluk()["adaptif"]; kavsaklar: kavşak kimlikleri (K1, K2, K3)."""
        self.ad = ad
        self.plan = {k: "A" for k in kavsaklar}
        self.son_degisim = {k: float("-inf") for k in kavsaklar}
        self.yuksek_sayac = {k: 0 for k in kavsaklar}
        self.dusuk_sayac = {k: 0 for k in kavsaklar}

    def gecerli_planlar(self, k):
        return ["A"] + list(self.ad["planlar"].get(k, {}))

    def duzey(self, k, toplam):
        e = self.ad["esikler"][k]
        return "yuksek" if toplam >= e["yuksek"] else "orta" if toplam >= e["orta"] else "dusuk"

    def degerlendir(self, k, t, ana, yan):
        """Bir pencerenin ortalama kuyrukları (ana / yan kol, araç) ile kuralı uygular.
        Dönüş: (düzey, hedef plan, sonuç) — sonuç AYNI / DEGISTIR / BEKLE. Durum (sayaçlar) güncellenir;
        plan ancak uygulandi() çağrılınca değişir."""
        duzey = self.duzey(k, ana + yan)
        if duzey == "yuksek":
            self.yuksek_sayac[k] += 1
            self.dusuk_sayac[k] = 0
        elif duzey == "dusuk":
            self.dusuk_sayac[k] += 1
            self.yuksek_sayac[k] = 0
        else:                       # orta: hysteresis bandı, mevcut plan korunur
            self.yuksek_sayac[k] = self.dusuk_sayac[k] = 0
        hedef = self.plan[k]
        if self.yuksek_sayac[k] >= self.ad["ardisik_pencere"]:
            hedef = self._yogun_plan(k, ana, yan)
        elif self.dusuk_sayac[k] >= self.ad["ardisik_pencere"]:
            hedef = "A"
        if hedef == self.plan[k]:
            sonuc = AYNI
        elif t - self.son_degisim[k] >= self.ad["min_kontrol_araligi_s"] and hedef in self.gecerli_planlar(k):
            sonuc = DEGISTIR
        else:
            sonuc = BEKLE
        return duzey, hedef, sonuc

    def _yogun_plan(self, k, ana, yan):
        """Yüksek yoğunlukta B (ana cadde) ya da C (yan kol) planı; B <-> C arasında hysteresis payı uygulanır."""
        var = self.ad["planlar"].get(k, {})
        pay = self.ad["plan_secim_payi"]
        if self.plan[k] == "B":
            secim = "C" if yan > ana * pay else "B"
        elif self.plan[k] == "C":
            secim = "B" if ana > yan * pay else "C"
        else:
            secim = "C" if yan > ana else "B"
        return secim if secim in var else self.plan[k]

    def uygulandi(self, k, yeni, t):
        """Plan değişikliği gerçekleşti: etkin plan ve son değişiklik zamanı güncellenir."""
        self.plan[k] = yeni
        self.son_degisim[k] = t
