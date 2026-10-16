# 后端镜像（在 server 目录构建；线上部署见 ../deploy/）
FROM python:3.12-slim

# 容器默认 UTC：不设时区的话，提醒的小时校验（北京时间 22 点）永远对不上
ENV TZ=Asia/Shanghai
RUN apt-get update && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
# 依赖安装走清华镜像并加大重试/超时：生产服务器直连 files.pythonhosted.org 偶发 ReadTimeout
RUN pip install \
--no-cache-dir \
--retries 5 \
--timeout 120 \
-i https://pypi.tuna.tsinghua.edu.cn/simple \
-r requirements.txt

COPY . .

EXPOSE 8000
CMD ["sh", "-c", "python scripts/init_db.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
