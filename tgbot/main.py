"""Choose the right runtime mode for the template bot.

Edit this file when the dev/prod startup choice changes.
Do not copy this file. Add polling behavior in polling.py and webhook behavior in web.py.
"""

from __future__ import annotations

import asyncio
import logging

from tgbot.config import Settings, load_settings
from tgbot.polling import run_polling
from tgbot.web import run_web_app


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def choose_runtime(settings: Settings) -> str:
    return "webhook" if settings.is_prod else "polling"


def main() -> None:
    configure_logging()
    settings = load_settings()
    if choose_runtime(settings) == "webhook":
        run_web_app(settings)
        return
    asyncio.run(run_polling(settings))


if __name__ == "__main__":
    main()
