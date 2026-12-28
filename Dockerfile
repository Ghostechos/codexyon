FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    CODEX_CONFIG=/config/config.json CODEX_DATA=/data CODEX_FICHIER_CLE=/config/cle-donnees

RUN groupadd --system --gid 10001 codexyon && useradd --system --uid 10001 --gid 10001 --home-dir /data --shell /usr/sbin/nologin codexyon
WORKDIR /opt/codexyon
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY deploiement/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod 755 /usr/local/bin/docker-entrypoint.sh && mkdir -p /data /config && chown codexyon:codexyon /data /config

USER codexyon
EXPOSE 8086
VOLUME ["/data", "/config"]
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:8086/api/session', timeout=4)" || exit 1
ENTRYPOINT ["docker-entrypoint.sh"]
