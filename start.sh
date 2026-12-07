#!/bin/sh
# Mini App (Node) listens on an internal port; the bot's web server owns Railway's public $PORT and forwards to it.
MINIAPP_INTERNAL_PORT=3001
(
  while true; do
    NODE_ENV=production PORT=$MINIAPP_INTERNAL_PORT npx tsx server.ts
    echo "[start.sh] mini app stopped, restarting in 5s"
    sleep 5
  done
) &
export MINIAPP_INTERNAL_PORT
exec python main.py
