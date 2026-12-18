# Runbook

Для того, хто вже в проєкті, і в кого щось зламалось. Без пояснень: дія, команда,
очікуваний вивід.

## Як запустити

З гілки (потрібен `make`, на Windows це Codespaces):

```bash
make run
```

Очікуваний вивід: `Uvicorn running on http://127.0.0.1:8000` і рядок JSON з
`"event": "service.start"`.

Без `make` (Windows, PowerShell), з тими самими змінними оточення з `.env`:

```powershell
.venv\Scripts\python -X utf8 -m app
```

З готового образу релізу (потрібен Docker):

```bash
docker run -d --rm --name bz -p 8000:8000 -e APP_ENV=production ghcr.io/kostiantyn-oa/engineering-culture-2026-kn42-pineapple:v0.1.1
```

Без `APP_ENV` сервіс не стартує, це навмисно. Ключ для `/summary` передається так
само: додати `-e INTERNAL_API_KEY=<ключ>`. Без нього `/summary` відповідає 503, а
решта сервісу працює.

## Як перевірити, що сервіс живий

```bash
curl http://127.0.0.1:8000/health
```

Очікувана відповідь: `{"status":"ok","version":"0.1.1"}`. Те саме скриптом: він
виходить з нулем, якщо сервіс відповів 200, і з ненульовим кодом, якщо ні:

```bash
python tools/healthcheck.py http://127.0.0.1:8000
echo $?
```

Стан сервісу в цифрах: скільки запитів оброблено, скільки з них 5xx, розбивка за
кодами і p95 тривалості. Лічильники живуть у пам'яті процесу і після
перезапуску починаються з нуля:

```bash
curl http://127.0.0.1:8000/metrics
```

Якщо порт не відповідає, подивитись, чи контейнер живий:

```bash
docker ps --filter name=bz
```

Порожній список означає, що контейнер упав: логи в наступному розділі.

## Де логи

Сервіс пише в стандартний вивід, окремих файлів логів немає. Локально це термінал,
у якому працює `make run`. Один запит це один рядок JSON з полями `ts`, `level`,
`event`, `request_id`, `method`, `path`, `status`, `duration_ms`. Щоб зберегти лог
у файл (`*.log` у git не потрапляє) і відфільтрувати запити, що впали:

```bash
make run > service.log 2>&1
grep '"status": 404' service.log | head -3
grep '"level": "error"' service.log
```

Рядок із потрібного запиту шукається за `request_id`: його повертає заголовок
відповіді `X-Request-ID`. У контейнері:

```bash
docker logs --tail 50 bz
```

Якщо контейнер уже завершився з `--rm`, логів не лишилось: перезапустити без
`-d`, щоб побачити вивід у терміналі. Найчастіші рядки при падінні:

- `RuntimeError: Змінна оточення APP_ENV не задана`: додати `-e APP_ENV=production`;
- у відповіді `/summary` код 503: не задано `INTERNAL_API_KEY`;
- у відповіді `/summary` код 401: ключ у заголовку `X-Internal-Key` не збігається.

## Сервіс віддає 500

Ознаки: клієнти бачать 500, у логу є рядки з `"level": "error"`, у `/metrics`
росте `errors_total`. Приклад: інцидент 2026-12-18, кожен третій `GET /items`
відповідав 500 через 90 секунд після старту
([постмортем](postmortems/2026-12-18-items-500.md)).

Спершу зупинити шкоду, причину шукати потім. Команди для `service.log`:

```bash
curl http://127.0.0.1:8000/metrics
grep '"status": 500' service.log | head -1
grep -c '"status": 500' service.log
grep -B2 -A12 'Exception in ASGI application' service.log | head -40
```

Перший рядок з 500 дає час початку і шлях, поле `error` у ньому це клас винятку,
а трасування нижче в тому самому файлі називає файл і рядок. У PowerShell перший
рядок з 500 це
`Select-String -Path service.log -Pattern '"status": 500' | Select-Object -First 1`.

Якщо помилки почалися після останнього злиття, відкотити його pull request, бо
прямий push у `main` захист не пропустить:

```bash
git log --oneline -5 main
git revert --no-edit <хеш коміту>
```

Перевірити відновлення. Прогін довший за 90 секунд, бо цей клас помилок може
проявлятися лише після того, як сервіс попрацював:

```bash
python tools/healthcheck.py http://127.0.0.1:8000
python tools/load.py --seconds 120
```

Нуль від `healthcheck.py` і жодного рядка 500 у звіті навантаження означають, що
сервіс відновлений. Після цього записати час початку, виявлення і відновлення в
`docs/postmortems/`.

## Як відкотити реліз

Докладно, з прикладом і часом: [rollback.md](rollback.md). З чого починається
відкат: зупинити поточний контейнер і запустити попередній тег.

```bash
docker stop bz
docker run -d --rm --name bz -p 8000:8000 -e APP_ENV=production ghcr.io/kostiantyn-oa/engineering-culture-2026-kn42-pineapple:v0.1.0
```

Перевірка така сама: `curl http://127.0.0.1:8000/health` має віддати
`{"status":"ok","version":"0.1.0"}`.
