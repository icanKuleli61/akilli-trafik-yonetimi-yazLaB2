# Karar servisi (betikler/karar_servisi.py) için küçük imaj: Python + confluent-kafka.
# Kod imaja kopyalanmaz; docker-compose.yml ayarlar/ ve betikler/ klasörlerini salt okunur bağlar.
FROM python:3.12-slim

RUN pip install --no-cache-dir "confluent-kafka==2.6.1"

RUN useradd --create-home karar
USER karar
WORKDIR /proje
ENV PYTHONPATH=/proje:/proje/betikler \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8
