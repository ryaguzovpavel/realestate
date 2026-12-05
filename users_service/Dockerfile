FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY requirements.txt ./users_service/requirements.txt
RUN pip install --no-cache-dir -r users_service/requirements.txt

COPY . ./users_service

ENV PYTHONPATH=/workspace

EXPOSE 8000

CMD ["uvicorn", "users_service.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
