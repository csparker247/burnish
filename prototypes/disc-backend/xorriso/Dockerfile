# Runs the xorriso dialog-mode prototype against Debian's packaged xorriso.
FROM debian:trixie
RUN apt-get update \
    && apt-get install -y --no-install-recommends xorriso python3 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY xorriso_probe.py run.sh ./
CMD ["/src/run.sh"]
