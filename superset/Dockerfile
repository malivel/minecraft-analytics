FROM apache/superset:4.1.1

USER root

RUN pip install --no-cache-dir \
    clickhouse-connect==0.8.15 \
    psycopg2-binary==2.9.10 \
    redis==5.2.1

USER superset
