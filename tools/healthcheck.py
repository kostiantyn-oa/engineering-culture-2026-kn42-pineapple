#!/usr/bin/env python3
"""Перевірка живості сервісу: стукає в `/health` і віддає результат кодом виходу.

Код 0 означає, що сервіс відповів 200. Будь-що інше, зокрема мовчання сервісу,
помилка з'єднання чи таймаут, дає ненульовий код. Саме так скрипт можна
ставити в пайплайн, у планувальник або запускати рукою.

Залежностей немає, тільки стандартна бібліотека.

Запуск:

    python tools/healthcheck.py                          http://127.0.0.1:8000
    python tools/healthcheck.py http://127.0.0.1:8000    шлях /health дописується сам
    python tools/healthcheck.py http://127.0.0.1:8000 --timeout 2
"""

from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request

DEFAULT_URL = "http://127.0.0.1:8000"
DEFAULT_TIMEOUT = 3.0

EXIT_OK = 0
EXIT_UNHEALTHY = 1
EXIT_USAGE = 2


def check(base_url: str, timeout: float = DEFAULT_TIMEOUT) -> tuple[bool, str]:
    """(чи живий сервіс, пояснення). Таймаут обов'язковий: без нього перевірка може зависнути."""
    url = base_url.rstrip("/") + "/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            if response.status == 200:
                return True, f"{url}: 200"
            return False, f"{url}: код {response.status}"
    except urllib.error.HTTPError as error:
        return False, f"{url}: код {error.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return False, f"{url}: сервіс не відповідає ({type(error).__name__})"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Перевірка живості сервісу курсу")
    parser.add_argument("url", nargs="?", default=DEFAULT_URL, help="адреса сервісу без /health")
    parser.add_argument(
        "--timeout", type=float, default=DEFAULT_TIMEOUT, help="скільки секунд чекати відповіді"
    )
    args = parser.parse_args(argv)

    if not args.url.startswith(("http://", "https://")):
        print(
            f"Адреса має починатися з http:// або https://, отримано {args.url!r}", file=sys.stderr
        )
        return EXIT_USAGE

    alive, message = check(args.url, args.timeout)
    if alive:
        print(message)
        return EXIT_OK
    print(message, file=sys.stderr)
    return EXIT_UNHEALTHY


if __name__ == "__main__":
    sys.exit(main())
