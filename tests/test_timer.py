from eyesaver.timer import Timer


def test_exact_threshold_and_sleep() -> None:
    timer = Timer(10)
    assert timer.elapsed(9) == 0
    assert not timer.tick(69.99, 1)
    assert timer.tick(70, 1)
    assert not timer.tick(70, 1)
    assert timer.tick(9999, 1)
    assert timer.elapsed(9999) == 0


def test_pause_freezes_and_preserves_partial_seconds() -> None:
    timer = Timer(0)
    timer.toggle(0)
    assert not timer.tick(90, 1)
    assert timer.elapsed(90) == 0
    timer.toggle(90)
    timer.toggle(149.5)
    assert timer.paused
    assert timer.elapsed(500) == 59
    timer.toggle(501)
    assert not timer.paused
    assert not timer.tick(501.25, 1)
    assert timer.tick(501.5, 1)


def test_new_duration_applies_to_current_session() -> None:
    timer = Timer(1)
    assert not timer.tick(500, 50)
    assert timer.tick(500, 5)
