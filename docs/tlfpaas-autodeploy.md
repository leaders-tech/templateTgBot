# tlfpaas Autodeploy Contract

This document is for agents and template authors who edit this Telegram bot template. It keeps the Docker shape compatible with tlfpaas autodeploy.

## Deployment Shape

This bot uses Telegram webhooks in production, so it is a single public web service:

- `web` serves the aiohttp webhook app on port `8080`;
- `GET /health` is the health check;
- `/telegram/<WEBHOOK_SECRET>` receives Telegram updates;
- SQLite data lives under `/data`;
- `/data` is backed by the `sqlite_data` named volume.

If `PUBLIC_BASE_URL` is missing, the container must still start and serve `/health`.
Webhook registration is skipped until `PUBLIC_BASE_URL` is set to the public project URL.

## Base Compose Rules

Keep `docker-compose.yml` deploy-safe:

- use `expose`, not `ports`;
- keep `tlfpaas.route: "web"`;
- do not add Compose `user`;
- do not add external networks or external volumes;
- do not add `privileged`, `network_mode`, `cap_add`, `devices`, `extra_hosts`, `secrets`, or `configs`;
- do not add `caddy.*` labels;
- do not add custom `tlfpaas.*` labels except `tlfpaas.route`.

Local-only port publishing belongs in `docker-compose.local.yml`.

## Dockerfile Rules

The final runtime image must run as a non-root user:

- keep `EXPOSE 8080`;
- keep `USER app`;
- write persistent SQLite data under `/data`;
- write temporary files only to `/tmp` or `/data`.

Do not solve non-root runtime by adding Compose `user`; tlfpaas rejects that field.

## Environment Rules

`.docker.env.example` may contain placeholders only. Real tokens and webhook secrets belong in tlfpaas settings or secrets.

Important values:

```env
APP_MODE=prod
APP_PORT=8080
DB_PATH=/data/bot.sqlite3
PUBLIC_BASE_URL=https://your-project.tlfedu.tech
WEBHOOK_SECRET=change-this-webhook-secret
BOT_TOKEN=replace-me
```

## Pre-Merge Checks

Before changing Docker files, confirm:

- `docker-compose.yml` has no `ports`;
- `docker-compose.yml` has no Compose `user`;
- public service has exactly one exposed port;
- final Dockerfile stage sets non-root `USER`;
- `.docker.env.example` contains no real secrets;
- local Docker-only behavior remains in `docker-compose.local.yml`.

Useful checks:

```bash
docker compose --env-file .docker.env -f docker-compose.yml config --quiet
docker compose --env-file .docker.env -f docker-compose.yml -f docker-compose.local.yml config --quiet
```
