# Builds and runs the libburnia prototype against Debian's packaged libraries.
FROM debian:trixie
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        g++ pkg-config libburn-dev libisofs-dev libisoburn-dev xorriso \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY burn_probe.cpp run.sh ./
RUN g++ -std=c++20 -Wall -Wextra -O2 -o /usr/local/bin/burn_probe burn_probe.cpp \
        $(pkg-config --cflags --libs libburn-1 libisofs-1)
CMD ["/src/run.sh"]
