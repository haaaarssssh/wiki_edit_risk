# Airflow installed on top of the same Spark image, so its tasks can run spark-submit.
FROM spark:3.5.8-java17-python3
USER root
# The constraints file is Airflow's official list of library versions that work together.
RUN python3 -m pip install --no-cache-dir "apache-airflow==3.3.2" \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.3.2/constraints-3.10.txt"
