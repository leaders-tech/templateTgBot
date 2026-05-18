"""Test command-line entrypoint wiring.

Edit this file when module entrypoints or Makefile runtime commands change.
Copy this test pattern when adding another script-style module.
"""

from pathlib import Path


def test_tgbot_main_module_calls_main_when_run_as_script():
    source = Path("tgbot/main.py").read_text()

    assert 'if __name__ == "__main__":' in source
    assert "main()" in source.split('if __name__ == "__main__":', maxsplit=1)[1]
