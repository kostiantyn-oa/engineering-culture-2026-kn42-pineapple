# Журнал рев'ю

## ЛР3

- https://github.com/LyahovchukSergiy/engineering-culture-2026-template/pull/3
  Запасний PR курсу, бо у призначених одногрупників не було відкритих pull request. Знайшов помилку зрізу `items[offset:limit]` у пагінації і запропонував `items[offset:offset + limit]` разом з тестом на другу сторінку.
- https://github.com/LyahovchukSergiy/engineering-culture-2026-template/pull/4
  Запасний PR курсу з тієї ж причини. Знайшов, що PATCH не є частковим оновленням і створює запис для невідомого `id`, і запропонував повертати 404 та оновлювати лише передані поля.