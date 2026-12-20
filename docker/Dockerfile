# Local stand-in for quay.io/jupyter/pyspark-notebook:2026-07-13, used ONLY
# because quay.io is not reachable from the machine this lab was built on.
# Same Spark (4.1.2, Scala 2.13), same Java (21), same paths
# (/usr/local/spark, /home/jovyan, user jovyan uid 1000 gid 100), same entry
# point behaviour (JupyterLab reading JUPYTER_TOKEN). Where quay.io is
# reachable, leave SPARK_IMAGE unset and the pinned upstream image is used.
FROM eclipse-temurin:21-jre-noble

ARG SPARK_VERSION=4.1.2
ENV SPARK_HOME=/usr/local/spark \
    PYSPARK_PYTHON=python3 \
    PATH=/opt/venv/bin:/usr/local/spark/bin:$PATH \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-venv procps tini curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# An optional build secret "ca" lets the build run behind a TLS-intercepting
# proxy; without it, the system trust store is used.
RUN --mount=type=secret,id=ca,required=false \
    CA=$([ -f /run/secrets/ca ] && echo /run/secrets/ca || echo /etc/ssl/certs/ca-certificates.crt) \
    && curl --cacert "$CA" -fsSL https://archive.apache.org/dist/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-hadoop3.tgz \
      -o /tmp/spark.tgz \
    && tar -xzf /tmp/spark.tgz -C /usr/local \
    && ln -s /usr/local/spark-${SPARK_VERSION}-bin-hadoop3 /usr/local/spark \
    && rm /tmp/spark.tgz

RUN --mount=type=secret,id=ca,required=false \
    CA=$([ -f /run/secrets/ca ] && echo /run/secrets/ca || echo /etc/ssl/certs/ca-certificates.crt) \
    && python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --cert "$CA" --no-cache-dir \
        "pyspark==${SPARK_VERSION}" "pandas==3.0.6" "pyarrow==23.0.1" "numpy==2.5.5" \
        jupyterlab "pytest==9.2.0"

RUN (getent passwd 1000 && userdel -r $(getent passwd 1000 | cut -d: -f1) || true) \
    && useradd -m -u 1000 -g 100 -s /bin/bash jovyan \
    && mkdir -p /home/jovyan/work /home/jovyan/data /home/jovyan/lake /home/jovyan/tools \
    && chown -R 1000:100 /home/jovyan
USER 1000
WORKDIR /home/jovyan
ENTRYPOINT ["tini", "--"]
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--ServerApp.root_dir=/home/jovyan"]
