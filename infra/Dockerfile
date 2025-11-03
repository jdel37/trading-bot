# infra/Dockerfile
FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    build-essential wget git libffi-dev libssl-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# copy project
COPY . /app

# install python deps
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# create folders
RUN mkdir -p /app/logs /app/state /app/model /app/data

ENV PYTHONUNBUFFERED=1
CMD ["python", "bot/main.py"]
