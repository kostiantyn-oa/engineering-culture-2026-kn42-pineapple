from app.archive import SAMPLE_EVERY, WINDOW_SECONDS, RecentWindow


def expired_window() -> RecentWindow:
    """Вікно, чия зміна вже минула: стан, у якому сервіс опиняється через 90 секунд."""
    window = RecentWindow()
    window._started -= WINDOW_SECONDS + 1
    return window


def test_every_third_call_returns_the_average_of_the_previous_two():
    window = RecentWindow()

    results = [window.observe(4), window.observe(6), window.observe(0)]

    assert SAMPLE_EVERY == 3
    assert results == [None, None, 5.0]


def test_expired_window_does_not_divide_by_zero():
    window = expired_window()

    results = [window.observe(5) for _ in range(30)]

    assert all(result is None or isinstance(result, float) for result in results)


def test_expired_window_keeps_returning_averages_after_rotating():
    window = expired_window()

    results = [window.observe(4), window.observe(6), window.observe(9)]

    assert results == [None, None, 5.0]


def test_rotation_happens_once_and_drops_values_from_the_old_window():
    window = RecentWindow()
    window.observe(100)
    window.observe(100)
    window._started -= WINDOW_SECONDS + 1

    results = [window.observe(0), window.observe(8), window.observe(10), window.observe(0)]

    assert results == [None, None, None, 9.0]
