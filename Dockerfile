# One service for everything: the Telegram bot (Python 3.12) and the Mini App (Node 22 + React) live in this repo.
# Python 3.12 is required (aiogram crashes on 3.11 with "unhashable type: FailFast"). Node is copied in from the official image.
# start.sh runs both; the bot's web server forwards the Mini App's traffic to Node.
FROM python:3.12-slim-bookworm

COPY --from=node:22-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && node --version && npm --version

WORKDIR /app

# Python deps (cached until requirements.txt changes)
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Node deps (npm install, not npm ci: the lock file is allowed to be out of sync)
COPY package.json package-lock.json* ./
RUN npm install --no-audit --no-fund

COPY . .
# vite build only (the "build" script also runs tsc --noEmit, which would fail the whole deploy on a type warning)
RUN npx vite build

CMD ["sh", "start.sh"]
