# Template Telegram Bot Agent Notes

- The main user of this template is a student learning Telegram bots.
- Keep the project small, explicit, and readable.
- Keep all user-facing text in simple English.
- Do not add heavy frameworks. Use aiogram, sqlite3, aiohttp, pytest, and Ruff.
- Development runs with polling. Production runs with Telegram webhooks.
- Keep production deployment as one public `web` service for tlfpaas.
- Do not add `ports`, Compose `user`, `privileged`, `network_mode`, `caddy.*` labels, or extra `tlfpaas.*` labels to `docker-compose.yml`.
- Put SQL only under `tgbot/db`.
- Put Telegram handlers under `tgbot/handlers`.
- When adding a feature, prefer: handler -> db helper -> tests.
- Every source/config file should start with a short English header comment or docstring when the format allows it.
- Use `.env` for student-facing local config, `.docker.env` for local Docker config, and `.agent.env` for hidden agent runtime config.
- `make aweb` starts the web server in the foreground. Run it as a background process and stop it with `make astop`.
- Before calling work done, run `make test` and `make lint`.
