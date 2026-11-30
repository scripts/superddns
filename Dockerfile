# supperddns — Ubuntu based image
# Build:  docker build -t supperddns:latest .
# Run:    docker run -d --name supperddns -p 9876:9876 -v "$PWD/data:/data" supperddns:latest
FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive
ARG PIP_INDEX_URL=https://pypi.org/simple

LABEL org.opencontainers.image.title="supperddns" \
      org.opencontainers.image.description="Lightweight dynamic DNS (DDNS) service with a web UI" \
      org.opencontainers.image.licenses="MIT"

ENV LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    TZ=Asia/Shanghai \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DDNS_CONFIG_FILE_PATH=/data/myddns_config.yaml \
    PATH=/opt/venv/bin:$PATH

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates \
      curl \
      python3 \
      python3-venv \
      tzdata \
      util-linux \
 && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
 && echo $TZ > /etc/timezone \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencies first, so code changes do not invalidate the pip layer
COPY requirements.txt ./
RUN python3 -m venv /opt/venv \
 && pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir --index-url "$PIP_INDEX_URL" -r requirements.txt

COPY main.py ./
COPY myddns ./myddns
COPY README.md README.CN.md LICENSE ./
COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh

RUN groupadd --gid 10001 myddns \
 && useradd --uid 10001 --gid 10001 --create-home --shell /usr/sbin/nologin myddns \
 && mkdir -p /data \
 && chown -R myddns:myddns /data /app \
 && chmod +x /usr/local/bin/entrypoint.sh

VOLUME ["/data"]
EXPOSE 9876

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python3 -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:9876/', timeout=4).status == 200 else 1)"

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["python3", "main.py", "-l", ":9876"]
