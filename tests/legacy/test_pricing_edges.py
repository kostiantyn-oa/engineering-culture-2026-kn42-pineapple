"""Тести на межі `calculate_order_total`.

Усі очікувані значення пораховані вручну з умов задачі, а не взяті з виводу
функції. Тестується тільки публічна функція: допоміжні функції модуля можуть
змінитись або зникнути після рефакторингу.
"""

import pytest

from legacy.pricing import calculate_order_total


def one(price, quantity=1):
    return [{"price": price, "quantity": quantity}]


def total(items, customer="guest", promo=None, region="local"):
    return calculate_order_total(items, customer, promo, region)


# Позиції, які не мають потрапляти в суму


def test_empty_order_costs_nothing_for_local_delivery():
    assert total([]) == 0


def test_empty_order_still_pays_national_delivery():
    assert total([], region="national") == 60


def test_item_with_zero_quantity_is_ignored():
    items = one(100, 0) + one(50)

    assert total(items) == 50


def test_item_with_negative_quantity_is_ignored():
    items = one(100, -2) + one(50)

    assert total(items) == 50


def test_item_with_zero_price_is_ignored():
    items = one(0, 5) + one(50)

    assert total(items) == 50


def test_item_with_price_of_one_is_counted():
    assert total(one(1)) == 1


def test_item_with_fractional_price_is_counted():
    assert total(one(0.5)) == 0.5


def test_item_with_negative_price_is_ignored():
    items = one(-10, 3) + one(50)

    assert total(items) == 50


# Сума позицій


def test_single_item_with_quantity_one_costs_its_price():
    assert total(one(70)) == 70


def test_several_items_are_summed():
    items = one(10, 2) + one(5, 4)

    assert total(items) == 40


def test_total_is_rounded_to_two_decimals():
    assert total(one(19.999)) == 20.0


# Знижка за кількістю


def test_nine_items_do_not_get_bulk_discount():
    assert total(one(10, 9)) == 90


def test_ten_items_get_five_percent_bulk_discount():
    assert total(one(10, 10)) == 95


def test_bulk_discount_applies_to_the_line_not_to_the_whole_order():
    items = one(10, 10) + one(10, 1)

    assert total(items) == 105


# Знижка за типом клієнта


@pytest.mark.parametrize("customer", ["regular", "vip", "staff"])
def test_order_of_exactly_500_gets_no_customer_discount(customer):
    assert total(one(500), customer) == 500


@pytest.mark.parametrize(
    ("customer", "expected"),
    [("regular", 570), ("vip", 540), ("staff", 510)],
)
def test_order_between_500_and_1000_gets_medium_discount(customer, expected):
    assert total(one(600), customer) == expected


@pytest.mark.parametrize(
    ("customer", "expected"),
    [("regular", 950), ("vip", 900), ("staff", 850)],
)
def test_order_of_exactly_1000_still_gets_only_medium_discount(customer, expected):
    assert total(one(1000), customer) == expected


@pytest.mark.parametrize(
    ("customer", "expected"),
    [("regular", 475.95), ("vip", 450.9), ("staff", 425.85)],
)
def test_order_of_501_already_gets_medium_discount(customer, expected):
    assert total(one(501), customer) == expected


@pytest.mark.parametrize(
    ("customer", "expected"),
    [("regular", 900.9), ("vip", 850.85), ("staff", 800.8)],
)
def test_order_of_1001_already_gets_large_discount(customer, expected):
    assert total(one(1001), customer) == expected


@pytest.mark.parametrize(
    ("customer", "expected"),
    [("regular", 1800), ("vip", 1700), ("staff", 1600)],
)
def test_order_above_1000_gets_large_discount(customer, expected):
    assert total(one(2000), customer) == expected


@pytest.mark.parametrize("customer", ["guest", "", None])
def test_unknown_customer_type_gets_no_discount(customer):
    assert total(one(2000), customer) == 2000


# Промокоди


def test_welcome_promo_takes_five_percent_off():
    assert total(one(200), promo="WELCOME") == 190


def test_welcome_promo_is_applied_after_customer_discount():
    assert total(one(600), "regular", "WELCOME") == 541.5


def test_spring_promo_takes_fifty_off_order_above_300():
    assert total(one(400), promo="SPRING") == 350


def test_spring_promo_does_not_work_on_order_of_exactly_300():
    assert total(one(300), promo="SPRING") == 300


def test_spring_promo_works_on_order_just_above_300():
    assert total(one(301), promo="SPRING") == 251


def test_spring_promo_is_applied_after_customer_discount():
    # 600 після знижки regular стає 570, і лише від них віднімається 50
    assert total(one(600), "regular", "SPRING") == 520


def test_unknown_promo_code_changes_nothing():
    assert total(one(400), promo="WINTER") == 400


def test_spring_promo_does_not_apply_under_other_code():
    assert total(one(400), promo=None) == 400


# Доставка


@pytest.mark.parametrize(
    ("region", "expected"),
    [("local", 800), ("national", 860), ("international", 950)],
)
def test_order_of_exactly_800_pays_delivery(region, expected):
    assert total(one(800), region=region) == expected


@pytest.mark.parametrize(
    ("region", "expected"),
    [("local", 801), ("national", 801), ("international", 901)],
)
def test_order_above_800_gets_free_or_reduced_delivery(region, expected):
    assert total(one(801), region=region) == expected


def test_local_delivery_is_free_for_small_order():
    assert total(one(100), region="local") == 100


def test_delivery_threshold_is_checked_after_discounts():
    # 840 з регулярною знижкою стає 798, тобто нижче 800, і доставка платна
    assert total(one(840), "regular", region="national") == 858


def test_unknown_region_is_billed_as_international():
    assert total(one(100), region="mars") == 250
