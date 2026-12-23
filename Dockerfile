FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai \
    IMAOTAI_DATA_DIR=/app/data

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY imaotai/ ./imaotai/
COPY webui/ ./webui/
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# 配置与缓存经 IMAOTAI_DATA_DIR 直落数据卷，镜像内不包含任何密钥
VOLUME ["/app/data"]
EXPOSE 8765

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["python", "-m", "webui", "--host", "0.0.0.0", "--port", "8765", "--no-browser"]
