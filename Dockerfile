
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY database/ ./database/
COPY ingestion/ ./ingestion/
COPY transformations/ ./transformations/
COPY pipeline/ ./pipeline/

CMD ["python", "-m", "pipeline.main"]
