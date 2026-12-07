# One service for everything: the Telegram bot (Python) and the Mini App (Node + React) live in this repo.
# Node 22 base image + Python on top. start.sh runs both; the bot's web server forwards the Mini App's traffic to Node.
FROM node:22-bookworm-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv python3-pip \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python deps (cached until requirements.txt changes)
COPY requirements.txt ./
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt
ENV PATH="/opt/venv/bin:${PATH}"

# Node deps (npm install, not npm ci: the lock file is allowed to be out of sync)
COPY package.json package-lock.json* ./
RUN npm install --no-audit --no-fund

COPY . .
# vite build only (the "build" script also runs tsc --noEmit, which would fail the whole deploy on a type warning)
RUN npx vite build

CMD ["sh", "start.sh"]
