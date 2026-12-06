# Benchmark image: the frozen corpus, this plugin, and warm package and model caches.
# Built by bench/build_image.sh, which assembles the build context. The corpus is not
# part of this repository.
FROM python:3.12-slim-bookworm

# nodejs, npm, procps and curl are what Harbor's claude-code agent installs when they are
# missing. Baking them in keeps every trial from running apt.
RUN apt-get update \
 && apt-get install -y --no-install-recommends bash ca-certificates curl git nodejs npm procps ripgrep \
 && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv==0.11.30

ARG CLAUDE_CODE_VERSION=2.1.337
RUN curl -fsSL https://downloads.claude.ai/claude-code-releases/bootstrap.sh | bash -s -- "${CLAUDE_CODE_VERSION}" \
 && /root/.local/bin/claude --version
ENV PATH="/root/.local/bin:${PATH}"

# Harbor's stdio MCP config has no env field, so the plugin's ${CLAUDE_PLUGIN_DATA}
# locations are set here instead.
ENV HF_HOME=/opt/lcn-data/huggingface \
    SEMBLE_CACHE_LOCATION=/opt/lcn-data/semble-cache

COPY plugin/ /opt/lcn/
COPY warm.py /opt/lcn-bench/warm.py
# Downloads Serena's packages and language server and Semble's embedding model against a
# throwaway project, so no trial pays for a download and /app stays the exact corpus.
RUN python3 /opt/lcn-bench/warm.py

COPY corpus/ /app/
WORKDIR /app
