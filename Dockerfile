# Образ сервісу «Бюро знахідок». Збирається командою `make build`.

FROM python:3.12-slim

WORKDIR /app

# Конфігурація приходить зі змінних оточення, а не з файлу .env: сам .env в
# образ не потрапляє, бо копіюємо лише requirements.txt і src/.
# PYTHONPATH потрібен, бо код лежить у src/app, а пакет в образ не ставиться.
# APP_HOST=0.0.0.0, бо 127.0.0.1 усередині контейнера це сам контейнер, і ззовні
# до сервісу було б не достукатись.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    APP_HOST=0.0.0.0

# Залежності окремим шаром до коду: поки requirements.txt не змінився, цей шар
# береться з кешу, і зміна коду перезбирає лише останні шари.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

# Процес усередині образу працює не від root.
RUN useradd --create-home --uid 1000 app && chown -R app:app /app
USER app

EXPOSE 8000
CMD ["python", "-m", "app"]
