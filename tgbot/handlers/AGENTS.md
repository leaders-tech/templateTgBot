# Handler Agent Notes

- This folder owns Telegram command and message handlers.
- Keep handlers short and pass data work to `tgbot/db`.
- Use one router per focused feature file.
- Expose `create_router()` from each handler module so tests can build fresh Dispatchers.
- Include new routers in `tgbot/handlers/__init__.py`.
- Add direct handler tests for each new command.
