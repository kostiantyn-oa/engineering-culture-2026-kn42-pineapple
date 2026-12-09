"""Розрахунок вартості замовлення.

Модуль дістався разом із проєктом від попередньої команди. Він працює: тести
в `tests/legacy/` фіксують його поточну поведінку. Рефакторити цей модуль ви
будете на ЛР3, і ті самі тести мають лишитись зеленими без жодної правки.
"""

from typing import NamedTuple

BULK_QUANTITY = 10
BULK_DISCOUNT = 0.05

MEDIUM_ORDER_THRESHOLD = 500
LARGE_ORDER_THRESHOLD = 1000


class DiscountTier(NamedTuple):
    """Частки знижки за типом клієнта: для суми понад MEDIUM і понад LARGE поріг."""

    over_medium: float
    over_large: float


CUSTOMER_DISCOUNTS = {
    "regular": DiscountTier(over_medium=0.05, over_large=0.1),
    "vip": DiscountTier(over_medium=0.1, over_large=0.15),
    "staff": DiscountTier(over_medium=0.15, over_large=0.2),
}

WELCOME_PROMO = "WELCOME"
WELCOME_DISCOUNT = 0.05
SPRING_PROMO = "SPRING"
SPRING_MIN_TOTAL = 300
SPRING_DISCOUNT = 50

REGION_LOCAL = "local"
REGION_NATIONAL = "national"

FREE_DELIVERY_THRESHOLD = 800
NATIONAL_DELIVERY = 60
ABROAD_DELIVERY = 150
ABROAD_DELIVERY_ABOVE_THRESHOLD = 100


def _apply_percent_discount(amount, rate):
    return amount - amount * rate


def _line_total(item):
    """Сума позиції з оптовою знижкою; без додатних ціни і кількості позиція дає 0."""
    price = item["price"]
    quantity = item["quantity"]
    if not (quantity > 0 and price > 0):
        return 0
    line = price * quantity
    if quantity >= BULK_QUANTITY:
        line = _apply_percent_discount(line, BULK_DISCOUNT)
    return line


def _items_total(items):
    # Додаємо позиції по черзі, а не через sum(): sum() рахує флоати
    # інакше, і копійки в підсумку могли б розійтись зі старою версією.
    total = 0
    for item in items:
        total = total + _line_total(item)
    return total


def _customer_discounted(total, customer_type):
    tier = CUSTOMER_DISCOUNTS.get(customer_type)
    if tier is None:
        return total
    if total > LARGE_ORDER_THRESHOLD:
        return _apply_percent_discount(total, tier.over_large)
    if total > MEDIUM_ORDER_THRESHOLD:
        return _apply_percent_discount(total, tier.over_medium)
    return total


def _promo_discounted(total, promo_code):
    if promo_code == WELCOME_PROMO:
        return _apply_percent_discount(total, WELCOME_DISCOUNT)
    if promo_code == SPRING_PROMO and total > SPRING_MIN_TOTAL:
        return total - SPRING_DISCOUNT
    return total


def _delivery_cost(total, region):
    if region == REGION_LOCAL:
        return 0
    above_threshold = total > FREE_DELIVERY_THRESHOLD
    if region == REGION_NATIONAL:
        return 0 if above_threshold else NATIONAL_DELIVERY
    return ABROAD_DELIVERY_ABOVE_THRESHOLD if above_threshold else ABROAD_DELIVERY


def calculate_order_total(items, customer_type, promo_code, region):
    total = _items_total(items)
    total = _customer_discounted(total, customer_type)
    total = _promo_discounted(total, promo_code)
    total = total + _delivery_cost(total, region)
    return round(max(total, 0), 2)
