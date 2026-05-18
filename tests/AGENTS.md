# Test Agent Notes

- This folder owns pytest coverage for the template.
- Keep tests direct and readable.
- Prefer direct handler tests with simple fake objects over live Telegram calls.
- Add dispatcher-level tests when routing, FSM state, or aiogram dependency injection matters.
- Use `tests/support/fake_telegram.py` for polling or webhook tests that need Telegram-like HTTP behavior.
- Do not contact Telegram in tests.
- Add tests before or with behavior changes.
