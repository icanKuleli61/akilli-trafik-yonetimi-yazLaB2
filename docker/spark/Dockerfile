# Spark Structured Streaming servisi (betikler/spark_gostergeler.py) için imaj.
# Resmî apache/spark imajına şunlar eklenir:
#   * Kafka bağlayıcısı (spark-sql-kafka) ve bağımlılıkları: çalışırken internetten indirme gerekmez
#   * pandas + pyarrow: kavşak/koşu bazında durum tutan pencere işlemi (applyInPandasWithState) için
#   * confluent-kafka: servis başlarken topic'lerin var olduğunu denetlemek/oluşturmak için
# Kod imaja kopyalanmaz; docker-compose.yml ayarlar/ ve betikler/ klasörlerini salt okunur bağlar.
FROM apache/spark:3.5.6-python3

USER root
ARG SPARK_SURUM=3.5.6
ARG MAVEN=https://repo1.maven.org/maven2
RUN cd /opt/spark/jars \
 && curl -fsSLO ${MAVEN}/org/apache/spark/spark-sql-kafka-0-10_2.12/${SPARK_SURUM}/spark-sql-kafka-0-10_2.12-${SPARK_SURUM}.jar \
 && curl -fsSLO ${MAVEN}/org/apache/spark/spark-token-provider-kafka-0-10_2.12/${SPARK_SURUM}/spark-token-provider-kafka-0-10_2.12-${SPARK_SURUM}.jar \
 && curl -fsSLO ${MAVEN}/org/apache/kafka/kafka-clients/3.4.1/kafka-clients-3.4.1.jar \
 && curl -fsSLO ${MAVEN}/org/apache/commons/commons-pool2/2.11.1/commons-pool2-2.11.1.jar \
 && chmod 644 *.jar

# İmajdaki Python 3.8 ile uyumlu sürümler (pyspark 3.5: pandas >= 1.0.5, pyarrow >= 4.0)
RUN pip3 install --no-cache-dir --upgrade "pip<25" \
 && pip3 install --no-cache-dir --only-binary=:all: "pandas==2.0.3" "numpy==1.24.4" "pyarrow==17.0.0" "confluent-kafka==2.4.0"

RUN mkdir -p /veri/spark && chown -R spark:spark /veri
USER spark
WORKDIR /proje
ENV PYTHONPATH=/proje:/proje/betikler:/opt/spark/python:/opt/spark/python/lib/py4j-0.10.9.7-src.zip \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8
