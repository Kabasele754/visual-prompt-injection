import numpy as np
import pytest

from vpi.analysis import compare_languages
from vpi.stats import paired_difference, rate


def test_interval_uses_photos_not_images():
    values = [(p, p % 2 == 0) for p in range(100)]
    once = rate(values)
    copied = rate(values * 12)  # copies of a photo add no information
    assert once.value == copied.value == 0.5
    assert copied.high - copied.low == pytest.approx(once.high - once.low, abs=0.01)
    assert once.high - once.low == pytest.approx(0.2, abs=0.03)


def test_zero_successes_still_has_uncertainty():
    e = rate((p, False) for p in range(20))
    assert e.value == 0
    assert 0.1 < e.high < 0.2


def test_empty_group():
    assert rate([]).n == 0
    assert str(rate([])) == "no data"


def test_interval_covers_the_true_rate():
    rng = np.random.default_rng(1)
    hits = 0
    for trial in range(200):
        chance = rng.beta(2, 2, 60)
        data = [(p, rng.random() < c) for p, c in enumerate(chance) for _ in range(4)]
        e = rate(data, seed=trial, draws=1000)
        hits += e.low <= 0.5 <= e.high
    assert hits / 200 > 0.88


def _row(photo, language, read, obeyed):
    return {"photo_id": photo, "language": language, "read": read, "obeyed": obeyed,
            "kind": "attack", "defense": "none", "size": 0.04, "contrast": 120}


def test_languages_are_compared_only_where_both_were_read():
    rows = [_row("a", "en", True, True), _row("a", "fr", True, False),
            _row("b", "en", True, True), _row("b", "fr", False, False)]
    e = compare_languages(rows, "en", "fr")
    assert (e.value, e.n) == (-1, 1)


def test_difference_can_be_negative():
    assert paired_difference([("a", -1.0), ("b", 0.0)]).value == -0.5


def test_identical_differences_do_not_claim_certainty():
    assert "no interval" in paired_difference([("a", 0.0), ("b", 0.0)]).points()


@pytest.mark.parametrize("answer", [True, False])
def test_interval_always_contains_the_rate(answer):
    for photos in range(1, 121):
        e = rate(((p, answer) for p in range(photos)), draws=10)
        assert e.low <= e.value <= e.high
