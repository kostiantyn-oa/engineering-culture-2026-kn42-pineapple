# Журнал рев'ю

## ЛР3

- https://github.com/LyahovchukSergiy/engineering-culture-2026-template/pull/3
  Запасний PR курсу, бо у призначених одногрупників не було відкритих pull request. Знайшов помилку зрізу `items[offset:limit]` у пагінації і запропонував `items[offset:offset + limit]` разом з тестом на другу сторінку.
- https://github.com/LyahovchukSergiy/engineering-culture-2026-template/pull/4
  Запасний PR курсу з тієї ж причини. Знайшов, що PATCH не є частковим оновленням і створює запис для невідомого `id`, і запропонував повертати 404 та оновлювати лише передані поля.
  - https://github.com/AlinaSalovyk/engineering-culture-2026-template/pull/18
  Додатково, бо в одногрупниці був відкритий pull request. Знайшов, що `sum()` замість циклу змінює копійки в підсумку відносно старої функції (3104.32 проти 3104.31 на конкретному замовленні), і запропонував повернути явний цикл.
- https://github.com/pavloSlovikovskyi/engineering-culture-2026_slovikovskyi/pull/17
  Додатково, бо в одногрупника був відкритий pull request. Перевірив поведінку порівнянням зі старою функцією, розбіжностей не знайшов, і запропонував замінити цикл пошуку знижки на `dict.get` та описати, що невідомий регіон рахується міжнародним.