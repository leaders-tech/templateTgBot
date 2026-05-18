# Template Telegram Bot

This is a small teaching template for Telegram bots. It uses aiogram, SQLite, and a SQLite-backed FSM storage so a beginner can see the whole path from a command handler to persistent data.

## What Is Inside

- **aiogram bot** with separate handler files.
- **SQLite database** for app data and FSM state.
- **Development polling** for local work.
- **Production webhooks** for deployment on tlfpaas.
- **Tests** for storage, database helpers, handlers, and runtime setup.
- **Make commands** for students and agents.

Messages are sent as plain text by default. If you later enable HTML or Markdown formatting, escape user text and command examples like `<id>`.

## Before You Start

Install `uv` if it is not available:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Install Python 3.14:

```bash
uv python install 3.14
```

## First-Time Setup

```bash
make setup
```

Then edit `.env` and set your real Telegram bot token:

```env
BOT_TOKEN=123456789:your-real-token-from-botfather
```

## Run Locally With Polling

Polling is the easiest mode for development because Telegram sends updates when your computer asks for them.

```bash
make bot
```

Open your bot in Telegram and try:

- `/start`
- `/note`
- `/notes`
- `/delete <id>`
- `/cancel`

## Run The Webhook Server Locally

This starts the aiohttp web app and exposes the health check. In local dev mode it does not register a Telegram webhook.

```bash
make web
curl http://localhost:8080/health
```

## Add A New Handler

1. Create a new file in `tgbot/handlers/`.
2. Add command or message functions in that file.
3. Add a `create_router()` function that creates a fresh aiogram `Router` and registers those handlers.
4. Include `create_router()` in `tgbot/handlers/__init__.py`.
5. Add tests in `tests/test_handlers.py` or a new focused test file.

Keep handlers small. Put SQL only in `tgbot/db/`.

## Tests And Formatting

```bash
make test
make lint
make format
```

`make test` runs pytest. `make lint` runs Ruff checks. `make format` formats Python files with Ruff.

Runtime tests use a small local fake Telegram Bot API, so they do not need a real token or internet access.

## Docker And tlfpaas

Production uses webhooks, so this bot is deployed as a single public web service. The public route is required because Telegram must reach the webhook URL.

Local Docker check:

```bash
cp .docker.env.example .docker.env
# Edit .docker.env and replace BOT_TOKEN and WEBHOOK_SECRET first.
make docker
curl http://localhost:8088/health
make stop-docker
```

The example Docker env skips Telegram webhook registration, but production mode still rejects placeholder secrets. Use a real `BOT_TOKEN` and a real `WEBHOOK_SECRET` before starting the container. For real Telegram webhook registration, set `SKIP_TELEGRAM_WEBHOOK_SETUP=0`.

For tlfpaas:

- keep one `web` service;
- keep `expose: ["8080"]`;
- keep `tlfpaas.route: "web"`;
- do not add `ports`, `user`, `privileged`, `network_mode`, or `caddy.*` labels to the base compose file;
- store SQLite data under `/data`.

Set these in `.docker.env` for local Docker, and in tlfpaas project settings or secrets for production:

```env
APP_MODE=prod
APP_HOST=0.0.0.0
APP_PORT=8080
DB_PATH=/data/bot.sqlite3
PUBLIC_BASE_URL=https://your-project.tlfedu.tech
WEBHOOK_SECRET=use-a-long-random-secret
SKIP_TELEGRAM_WEBHOOK_SETUP=0
BOT_TOKEN=123456789:your-real-token-from-botfather
```

If `PUBLIC_BASE_URL` is missing in production, the container still starts and `/health` works, but Telegram webhook registration is skipped. Set `PUBLIC_BASE_URL` to the exact public URL shown by tlfpaas, then redeploy.

The webhook path is:

```text
/telegram/<WEBHOOK_SECRET>
```

The full webhook URL is:

```text
<PUBLIC_BASE_URL>/telegram/<WEBHOOK_SECRET>
```

## Agent Commands

Agents should use the hidden runtime commands when normal local ports may be busy:

```bash
make aweb
make ahealth
make asql SQL='select name from sqlite_master'
make adb-path
make astop
make aclean
```

Agent runtime files live under `.agent/`.
