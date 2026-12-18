"""Спостережуваність: структуровані логи, лічильники і ендпойнт `/metrics`.

Один запит це один рядок JSON у stdout, з часом, `request_id`, кодом і
тривалістю. Лічильники живуть у пам'яті процесу і після перезапуску
починаються з нуля. Для одного сервісу з одним процесом цього досить.

Підключається одним викликом `install(app)` у `main.py`.
"""

import json
import logging
import sys
import threading
import time
import uuid
from collections import Counter, deque
from datetime import UTC, datetime

from fastapi import APIRouter, FastAPI, Request

# Скільки останніх тривалостей пам'ятаємо для p95. Більше не треба: пам'ять
# сервісу не повинна рости разом із кількістю запитів.
DURATION_SAMPLE = 10_000


class JsonFormatter(logging.Formatter):
    """Робить із запису логера один рядок JSON.

    Обов'язкові поля `ts`, `level`, `event` пише сам, решту бере з
    `extra={"fields": {...}}`. Час у UTC з часовим поясом. ASCII-екранування
    лишається ввімкненим навмисно: рядок однаково читається в будь-якому
    кодуванні консолі, зокрема в Windows.
    """

    def format(self, record: logging.LogRecord) -> str:
        row = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname.lower(),
            "event": record.getMessage(),
        }
        row.update(getattr(record, "fields", {}))
        return json.dumps(row, default=str)


class StdoutHandler(logging.StreamHandler):
    """Пише в поточний `sys.stdout`, а не в той, що був на момент створення.

    Так вивід можна перехопити в тестах, а запуск з `> service.log` працює
    так само, як без перенаправлення.
    """

    def __init__(self) -> None:
        logging.Handler.__init__(self)

    @property
    def stream(self):
        return sys.stdout


logger = logging.getLogger("app.events")


def configure_logging() -> None:
    """Вішає JSON-обробник на логер подій. Повторний виклик нічого не міняє."""
    if logger.handlers:
        return
    handler = StdoutHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


configure_logging()


def log_event(event: str, level: int = logging.INFO, **fields: object) -> None:
    """Пише подію одним рядком JSON: `log_event("item.created", item_id=7)`."""
    logger.log(level, event, extra={"fields": fields})


def level_for(status: int) -> int:
    """info до 400, warning від 400 до 500, error від 500."""
    if status >= 500:
        return logging.ERROR
    if status >= 400:
        return logging.WARNING
    return logging.INFO


def percentile(values: list[float], share: float) -> float:
    """Значення, нижче за яке лягли `share` запитів. Та сама формула, що в tools/load.py."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round(share * (len(ordered) - 1))))
    return ordered[index]


class Metrics:
    """Лічильники запитів. Рухаються на кожен запит, незалежно від коду."""

    def __init__(self, sample_size: int = DURATION_SAMPLE) -> None:
        self._lock = threading.Lock()
        self._sample_size = sample_size
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._requests = 0
            self._errors = 0
            self._codes: Counter[int] = Counter()
            self._durations: deque[float] = deque(maxlen=self._sample_size)

    def record(self, status: int, duration_ms: float) -> None:
        with self._lock:
            self._requests += 1
            if status >= 500:
                self._errors += 1
            self._codes[status] += 1
            self._durations.append(duration_ms)

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "requests_total": self._requests,
                "errors_total": self._errors,
                "status_codes": {str(code): n for code, n in sorted(self._codes.items())},
                "duration_ms_p95": round(percentile(list(self._durations), 0.95), 2),
            }


metrics = Metrics()
router = APIRouter()


@router.get("/metrics")
def get_metrics() -> dict:
    """Лічильники сервісу. `errors_total` це лише 5xx: помилка клієнта не аварія."""
    return metrics.snapshot()


def elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 2)


async def observe_request(request: Request, call_next):
    """Рахує і логує кожен запит, також той, що впав усередині ендпойнта."""
    request_id = uuid.uuid4().hex[:8]
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as error:
        # Без цього блоку падіння ендпойнта пройшло б повз лог і лічильники:
        # клієнт бачив би 500, а errors_total лишався б нулем.
        duration_ms = elapsed_ms(started)
        metrics.record(500, duration_ms)
        log_event(
            "request",
            logging.ERROR,
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status=500,
            duration_ms=duration_ms,
            error=type(error).__name__,
        )
        raise
    duration_ms = elapsed_ms(started)
    metrics.record(response.status_code, duration_ms)
    log_event(
        "request",
        level_for(response.status_code),
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=duration_ms,
    )
    response.headers["X-Request-ID"] = request_id
    return response


def install(app: FastAPI) -> None:
    """Підключає middleware і ендпойнт `/metrics` до застосунку."""
    app.middleware("http")(observe_request)
    app.include_router(router)
