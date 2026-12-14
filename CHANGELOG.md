# Changelog

Формат за Keep a Changelog 1.1.0, версії за SemVer 2.0.0.

## [Unreleased]

## [0.1.0] - 2026-12-14

### Added

- Перший реліз сервісу «Бюро знахідок»: записи про знахідки зі статусами `new`, `in_progress`, `done`, створення (`POST /items`) і читання (`GET /items`, `GET /items/{id}`).
- Фільтр списку за статусом (`?status=`) і сортування за часом створення (`?sort=created_at` або `?sort=-created_at`).
- Часткове оновлення запису (`PATCH /items/{id}`): змінюються лише передані поля.
- Образ Docker у GHCR і запуск однією командою: `docker run --rm -p 8000:8000 ghcr.io/kostiantyn-oa/engineering-culture-2026-kn42-pineapple:v0.1.0`.
