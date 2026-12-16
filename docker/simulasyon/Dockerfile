# Simülasyon servisi için imaj: SUMO + TraCI istemcisi (betikler/ana.py) ve ölçüm betikleri.
# SUMO bilgisayara ayrıca kurulmaz: Eclipse SUMO'nun resmî Python paketi (eclipse-sumo) sumo ikili dosyasını,
# tools/ klasörünü (traci, sumolib, randomTrips) ve gerekli kütüphaneleri içerir. Sürüm, projenin geliştirildiği
# SUMO sürümüyle aynıdır (1.28.0): aynı rota dosyası + aynı tohum = aynı sonuç.
# Kod imaja kopyalanmaz; docker-compose.yml proje klasörünü /proje olarak bağlar (sonuçlar sonuclar/ altına yazılır).
FROM python:3.12-slim

# SUMO ikili dosyalarının paketle gelmeyen sistem kütüphaneleri (GUI kullanılmasa da sumo bunlara bağlıdır);
# tzdata: koşu kimliğindeki saat (S2_adaptif_t42_<tarih>T<saat>) bilgisayardaki koşularla aynı saat diliminde olsun
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgl1 libx11-6 libxext6 libxrender1 libatomic1 libexpat1 tzdata \
 && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "eclipse-sumo==1.28.0" "confluent-kafka==2.6.1" "matplotlib==3.10.*" \
 && python -c "import sumo, os; assert os.path.exists(os.path.join(sumo.SUMO_HOME, 'tools', 'traci'))" \
 && /usr/local/lib/python3.12/site-packages/sumo/bin/sumo --version | head -1 \
 && /usr/local/lib/python3.12/site-packages/sumo/bin/duarouter --version | head -1

ENV SUMO_HOME=/usr/local/lib/python3.12/site-packages/sumo \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    MPLBACKEND=Agg
WORKDIR /proje
CMD ["python", "betikler/ana.py", "--help"]
