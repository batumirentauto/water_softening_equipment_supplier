"""
Google Sign-in Launcher using native Google Chrome.
Bypasses Google's 'This browser or app may not be secure' bot block by launching
the official installed Google Chrome app directly with a dedicated profile folder.
"""

import os
import subprocess
import time
from pathlib import Path
from loguru import logger

CHROME_PROFILE_DIR = Path(__file__).resolve().parent / "chrome_profile"
CHROME_PROFILE_DIR.mkdir(parents=True, exist_ok=True)


def open_real_chrome():
    chrome_app = "/Applications/Google Chrome.app"
    if not os.path.exists(chrome_app):
        logger.error(f"Google Chrome not found at: {chrome_app}")
        return

    logger.info("Opening official Google Chrome for authentication...")
    cmd = [
        "open", "-na", chrome_app,
        "--args",
        f"--user-data-dir={str(CHROME_PROFILE_DIR)}",
        "https://accounts.google.com/ServiceLogin?hl=en&continue=https%3A%2F%2Fwww.google.com%2Fmaps%3Fhl%3Den"
    ]
    subprocess.run(cmd)

    print("\n" + "=" * 60)
    print("  ИНСТРУКЦИЯ:")
    print("  1. На экране открылось официальное приложение Google Chrome.")
    print("  2. Войдите в свой Google-аккаунт обычным образом (Google больше не будет ругаться на безопасность).")
    print("  3. После успешного входа закройте это окно браузера (Cmd+Q или крестик).")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    open_real_chrome()
