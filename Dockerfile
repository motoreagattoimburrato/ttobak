# ttobak in a container — an alternative to running it from source. Still a LOCAL tool:
# the port is published on 127.0.0.1 only.
#
# Your notes are NOT bind-mounted: they live in a named volume (/data) and are copied in by
#   ./ttobak.sh docker sync        (or .\ttobak.ps1 docker sync)
# so the container never sees the rest of your disk. Without a sync it shows the examples.
#
#   ./ttobak.sh docker up          (= docker compose up -d --build, then a sync)
FROM python:3.13-slim

LABEL org.opencontainers.image.title="ttobak" \
      org.opencontainers.image.description="A cozy sticky-note board built from Markdown files" \
      org.opencontainers.image.licenses="MIT"

RUN useradd --create-home --uid 10001 ttobak
WORKDIR /app
COPY --chown=ttobak ttobak.py ./
COPY --chown=ttobak site/ site/
RUN rm -f site/data.js

# /data is the volume: config + notes. Seeded with the examples, replaced by `docker sync`.
COPY --chown=ttobak ttobak.json /data/ttobak.json
COPY --chown=ttobak examples/ /data/notes/
RUN chown -R ttobak:ttobak /data

# inside the container the server must listen on all interfaces;
# the 127.0.0.1:8888:8888 mapping keeps it reachable from this computer only
ENV TTOBAK_HOST=0.0.0.0 \
    TTOBAK_PORT=8888 \
    TTOBAK_CONFIG=/data/ttobak.json \
    TTOBAK_NOTES=/data/notes \
    PYTHONUNBUFFERED=1
VOLUME ["/data"]
EXPOSE 8888
USER ttobak
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8888/', timeout=2)" || exit 1
CMD ["python", "ttobak.py", "serve"]
