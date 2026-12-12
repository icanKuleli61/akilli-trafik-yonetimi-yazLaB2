"""Canlı veri toplama ayarları (TraCI ile, simülasyon çalışırken).

Sabit ve adaptif koşuların ikisinde de K1, K2, K3'ün bütün E2 detektörleri (giriş şeritleri) TraCI ile okunur ve
aynı biçimde JSON Lines dosyasına yazılır: sonuclar/<senaryo>/<sabit|adaptif>/t<tohum>/canli_veri.jsonl
(her satır = bir zaman anında bir şeridin ölçümü). Bu kayıtlar sonraki aşamada Kafka'ya gönderilecek veridir.

Bu dosya rota ve sinyal dosyalarını etkilemez; değiştirmek yalnızca bir sonraki koşunun canlı verisini değiştirir.
"""
CANLI_VERI = {
    # True : sabit kontrol de TraCI ile çalışır ve canlı veri yazılır (sinyal planı ve sonuçlar aynı kalır).
    # False: canlı veri yazılmaz; sabit kontrol eski yolla (sumo komutu, TraCI'sız) çalışır.
    "etkin": True,
    "kayit_araligi_s": 5,            # kaç simülasyon saniyesinde bir ölçüm yazılır (değerler o adımın anlık değeri)
    "dosya_adi": "canli_veri.jsonl",
}
