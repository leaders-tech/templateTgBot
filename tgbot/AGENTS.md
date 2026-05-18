# tgbot Package Agent Notes

- This package contains the bot runtime, config, storage, and feature modules.
- Keep startup code explicit and easy to follow.
- Put Telegram handlers under `tgbot/handlers`.
- Put SQL and database helpers under `tgbot/db`.
- Do not make handlers open SQLite connections directly; pass the shared DB object through aiogram context.
- Keep production webhook behavior in `tgbot/web.py` and development polling behavior in `tgbot/polling.py`.
