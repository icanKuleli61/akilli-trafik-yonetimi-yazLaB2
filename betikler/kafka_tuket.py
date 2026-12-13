"""Kafka topic'lerindeki mesajları okur (izleme ve test aracı). Ayarlar: ayarlar/kafka_ayarlari.py

Örnekler:
  python betikler/kafka_tuket.py --ozet                      # trafik.olcumler: koşu başına mesaj sayıları
  python betikler/kafka_tuket.py --topic kosular             # koşu başladı / bitti olaylarını yazdır
  python betikler/kafka_tuket.py --sayi 5                    # ilk 5 ölçüm mesajını yazdır
  python betikler/kafka_tuket.py --kosu-id S1_sabit_t42_20261212T030000 --ozet
  python betikler/kafka_tuket.py --canli                     # yalnızca bundan sonra gelen mesajlar

Varsayılan olarak topic'in başından okur; --zaman-asimi saniye boyunca yeni mesaj gelmezse durur.
Okuma işaretçisi (offset) kaydedilmez: her çalıştırma bağımsızdır.
"""
import argparse
import collections
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import ayarlari_oku  # noqa: E402


def tuket(topic, en_bastan=True, zaman_asimi=5.0, sayi=None, kosu_id=None):
    """Mesajları (anahtar, değer sözlüğü, bölüm, offset) olarak üretir."""
    from confluent_kafka import Consumer
    ay = ayarlari_oku()
    c = Consumer({"bootstrap.servers": ay["kafka"]["sunucu"], "group.id": f"izleme-{uuid.uuid4().hex[:8]}",
                  "auto.offset.reset": "earliest" if en_bastan else "latest", "enable.auto.commit": False})
    c.subscribe([topic])
    n = 0
    try:
        while sayi is None or n < sayi:
            m = c.poll(zaman_asimi)
            if m is None:
                break
            if m.error():
                print(f"Kafka hatası: {m.error()}", file=sys.stderr)
                continue
            try:
                deger = json.loads(m.value())
            except ValueError:
                print(f"JSON olmayan mesaj atlandı: bölüm {m.partition()}, offset {m.offset()}", file=sys.stderr)
                continue
            if kosu_id and deger.get("kosu_id") != kosu_id:
                continue
            n += 1
            yield (m.key().decode() if m.key() else None), deger, m.partition(), m.offset()
    finally:
        c.close()


def main():
    ay = ayarlari_oku()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--topic", default="olcumler", choices=list(ay["kafka_topicler"]))
    p.add_argument("--sayi", type=int, help="en fazla bu kadar mesaj")
    p.add_argument("--kosu-id", help="yalnızca bu koşunun mesajları")
    p.add_argument("--ozet", action="store_true", help="mesajları yazdırma, koşu/kavşak başına say")
    p.add_argument("--canli", action="store_true", help="topic'in başından değil, şimdiden itibaren oku")
    p.add_argument("--zaman-asimi", type=float, default=5.0)
    a = p.parse_args()
    topic = ay["kafka_topicler"][a.topic]["ad"]
    ozet = collections.defaultdict(lambda: {"mesaj": 0, "kavsak": collections.Counter(), "bolum": collections.Counter(),
                                            "zaman_s": [float("inf"), float("-inf")]})
    for anahtar, d, bolum, offset in tuket(topic, not a.canli, a.zaman_asimi, a.sayi, a.kosu_id):
        if not a.ozet:
            print(json.dumps({"topic": topic, "bolum": bolum, "offset": offset, "anahtar": anahtar, "deger": d},
                             ensure_ascii=False))
            continue
        o = ozet[d.get("kosu_id")]
        o["mesaj"] += 1
        o["bolum"][bolum] += 1
        if "kavsak" in d:
            o["kavsak"][d["kavsak"]] += 1
            z = d.get("zaman_s", d.get("pencere_baslangic_s"))     # ölçüm ya da gösterge mesajı
            if z is not None:
                o["zaman_s"] = [min(o["zaman_s"][0], z), max(o["zaman_s"][1], z)]
    if a.ozet:
        print(f"{topic}: {sum(o['mesaj'] for o in ozet.values())} mesaj, {len(ozet)} koşu")
        for k, o in ozet.items():
            print(f"  {k}: {o['mesaj']} mesaj | kavşak {dict(sorted(o['kavsak'].items()))} | "
                  f"bölüm {dict(sorted(o['bolum'].items()))} | zaman {o['zaman_s'][0]:.0f}-{o['zaman_s'][1]:.0f} s")


if __name__ == "__main__":
    main()
