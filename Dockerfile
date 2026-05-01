FROM python:3.11.9-slim
WORKDIR /app

RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt
RUN pip install debugpy

COPY . .

RUN python manage.py collectstatic --noinput

EXPOSE 8000