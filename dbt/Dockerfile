FROM python:3.12-slim

WORKDIR /app/dbt

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV DBT_PROFILES_DIR=/app/dbt

ENTRYPOINT ["dbt"]
CMD ["--help"]
