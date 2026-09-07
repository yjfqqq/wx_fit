# 后端镜像（在 server 目录构建；线上部署见 ../deploy/）
FROM python:3.12-slim

# 容器默认 UTC：不设时区的话，提醒的小时校验（北京时间 22 点）永远对不上
ENV TZ=Asia/Shanghai
RUN apt-get update && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["sh", "-c", "python scripts/init_db.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
