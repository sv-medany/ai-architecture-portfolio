# Airflow, plus Sanad in its own virtual environment so their packages never clash.
FROM apache/airflow:3.4.1

USER root
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /opt/sanad && PIP_USER=false /opt/sanad/bin/pip install --no-cache-dir -r /tmp/requirements.txt
COPY src /app/src
COPY evals /app/evals
USER airflow
