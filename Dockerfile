# Spark plus the few libraries this project needs.
FROM spark:3.5.8-java17-python3
USER root
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m pip install --no-cache-dir -r /tmp/requirements.txt

# Spark's official Kafka connector is a Java library, so pip cannot install it.
# These four files are the connector and the libraries it needs.
ARG MAVEN=https://repo1.maven.org/maven2
ADD --chmod=644 $MAVEN/org/apache/spark/spark-sql-kafka-0-10_2.12/3.5.8/spark-sql-kafka-0-10_2.12-3.5.8.jar /opt/spark/jars/
ADD --chmod=644 $MAVEN/org/apache/spark/spark-token-provider-kafka-0-10_2.12/3.5.8/spark-token-provider-kafka-0-10_2.12-3.5.8.jar /opt/spark/jars/
ADD --chmod=644 $MAVEN/org/apache/kafka/kafka-clients/3.4.1/kafka-clients-3.4.1.jar /opt/spark/jars/
ADD --chmod=644 $MAVEN/org/apache/commons/commons-pool2/2.11.1/commons-pool2-2.11.1.jar /opt/spark/jars/
