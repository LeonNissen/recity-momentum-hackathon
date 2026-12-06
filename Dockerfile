# Autocity on a server (#i174, docs/deploy.md): the twin on :5273 and the autocity API inside the container, whose
# agents run `claude -p` signed in with a Claude Code subscription token instead of an API key.
FROM node:22-bookworm-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl git make tini \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /uvx /usr/local/bin/
RUN npm install -g @anthropic-ai/claude-code

# Everything below runs as the unprivileged node user. Claude Code keeps its state (and the PangeAI toolkit
# sign-in) in CLAUDE_CONFIG_DIR, a volume in compose.yaml.
ENV HOME=/home/node \
    CLAUDE_CONFIG_DIR=/home/node/.claude \
    UV_PYTHON_INSTALL_DIR=/home/node/.uv-python \
    UV_LINK_MODE=copy \
    CALLLOG_ROOT=/app
WORKDIR /app
RUN chown node:node /app
USER node

COPY --chown=node:node pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project
COPY --chown=node:node twin/package.json twin/package-lock.json twin/
RUN cd twin && npm ci --no-audit --no-fund

# The code only. data/, twin/public/data and runs/ come from the host checkout as bind mounts (compose.yaml), so
# runs write into the checkout as they do locally and no gigabytes are copied into the image.
COPY --chown=node:node . .
RUN mkdir -p runs data twin/public/data "$CLAUDE_CONFIG_DIR"

EXPOSE 5273
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["deploy/start.sh"]
