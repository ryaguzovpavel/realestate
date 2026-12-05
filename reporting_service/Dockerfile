FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY requirements.txt ./reporting_service/requirements.txt
RUN pip install --no-cache-dir -r reporting_service/requirements.txt

COPY . ./reporting_service

ENV PYTHONPATH=/workspace

EXPOSE 8000

CMD ["uvicorn", "reporting_service.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
