# Test Support Agent Notes

- This folder owns small helpers used by pytest tests.
- Keep helpers local-only and free of real Telegram or internet calls.
- Prefer explicit fake servers over broad monkeypatching when testing runtime wiring.
