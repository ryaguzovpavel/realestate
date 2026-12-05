FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY requirements.txt ./notification_service/requirements.txt
RUN pip install --no-cache-dir -r notification_service/requirements.txt

COPY . ./notification_service

ENV PYTHONPATH=/workspace

EXPOSE 8000

CMD ["uvicorn", "notification_service.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
