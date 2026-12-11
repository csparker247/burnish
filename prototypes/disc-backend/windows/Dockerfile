# Cross-compiles libburn and libisofs for native Windows to see how far they
# get, and builds spti_probe.exe. Build output lands in /out.
FROM debian:trixie
RUN apt-get update && apt-get install -y --no-install-recommends \
        g++-mingw-w64-x86-64-posix make curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY mingw_build.sh spti_probe.cpp /src/
CMD ["sh", "/src/mingw_build.sh"]
