"""Розрахунок вартості замовлення.

Модуль дістався разом із проєктом від попередньої команди. Він працює: тести
в `tests/legacy/` фіксують його поточну поведінку. Рефакторити цей модуль ви
будете на ЛР3, і ті самі тести мають лишитись зеленими без жодної правки.
"""

BULK_QUANTITY = 10
BULK_DISCOUNT = 0.05

MEDIUM_ORDER_THRESHOLD = 500
LARGE_ORDER_THRESHOLD = 1000

# Знижка за типом клієнта: (знижка від суми понад 500, знижка від суми понад 1000).
CUSTOMER_DISCOUNTS = {
    "regular": (0.05, 0.1),
    "vip": (0.1, 0.15),
    "staff": (0.15, 0.2),
}

WELCOME_PROMO = "WELCOME"
WELCOME_DISCOUNT = 0.05
SPRING_PROMO = "SPRING"
SPRING_MIN_TOTAL = 300
SPRING_DISCOUNT = 50

FREE_DELIVERY_THRESHOLD = 800
NATIONAL_DELIVERY = 60
ABROAD_DELIVERY = 150
ABROAD_DELIVERY_ABOVE_THRESHOLD = 100


def apply_percent_discount(amount, rate):
    return amount - amount * rate


def line_total(item):
    """Сума позиції з оптовою знижкою; позиції з нульовою ціною чи кількістю дають 0."""
    if item["quantity"] <= 0 or item["price"] <= 0:
        return 0
    line = item["price"] * item["quantity"]
    if item["quantity"] >= BULK_QUANTITY:
        line = apply_percent_discount(line, BULK_DISCOUNT)
    return line


def customer_discounted(total, customer_type):
    rates = CUSTOMER_DISCOUNTS.get(customer_type)
    if rates is None:
        return total
    medium_rate, large_rate = rates
    if total > LARGE_ORDER_THRESHOLD:
        return apply_percent_discount(total, large_rate)
    if total > MEDIUM_ORDER_THRESHOLD:
        return apply_percent_discount(total, medium_rate)
    return total


def promo_discounted(total, promo_code):
    if promo_code == WELCOME_PROMO:
        total = apply_percent_discount(total, WELCOME_DISCOUNT)
    if promo_code == SPRING_PROMO and total > SPRING_MIN_TOTAL:
        total = total - SPRING_DISCOUNT
    return total


def delivery_cost(total, region):
    if region == "local":
        return 0
    free_delivery = total > FREE_DELIVERY_THRESHOLD
    if region == "national":
        return 0 if free_delivery else NATIONAL_DELIVERY
    return ABROAD_DELIVERY_ABOVE_THRESHOLD if free_delivery else ABROAD_DELIVERY


def items_total(items):
    # Додаємо позиції по черзі, а не через sum(): sum() рахує флоати
    # інакше, і копійки в підсумку могли б розійтись зі старою версією.
    total = 0
    for item in items:
        total = total + line_total(item)
    return total


def calculate_order_total(items, customer_type, promo_code, region):
    total = items_total(items)
    total = customer_discounted(total, customer_type)
    total = promo_discounted(total, promo_code)
    total = total + delivery_cost(total, region)
    return round(max(total, 0), 2)
