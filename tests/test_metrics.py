from datetime import date, timedelta

import pytest

from metrics import binary_effect, retention


def test_retention_uses_fixed_denominator_maturity_and_unique_users():
    d0 = date(2025, 3, 8)
    d1, d2, d3 = (d0 + timedelta(days=offset) for offset in range(1, 4))
    entries = [("a", d0), ("a", d1), ("b", d0), ("c", d2)]
    returns = [("a", d1), ("a", d1), ("c", d3), ("never_entered", d1)]
    kwargs = dict(coverage_start=d0, complete_before=d3, days=(1, 2))
    exact = retention(entries, returns, **kwargs)
    assert [(r["eligible"], r["retained"], r["rate"], r["mature"]) for r in exact] == [
        (2, 1, .5, True), (2, 0, 0.0, True), (1, None, None, False), (1, None, None, False),
    ]
    rolling = retention(entries, [("a", d2)], **kwargs, horizon=2)
    assert [r["retained"] for r in rolling] == [1, 1, None, None]


def test_retention_rejects_non_calendar_inputs_and_reversed_windows():
    first = date(2025, 3, 8)
    with pytest.raises(ValueError, match="complete date window"):
        retention([], [], coverage_start=first, complete_before=first)
    with pytest.raises(ValueError, match="user key"):
        retention([(None, first)], [], coverage_start=first, complete_before=first + timedelta(days=1))


def test_binary_effect_matches_independent_score_inversion_oracle():
    # Independent numeric inversion of each arm's score equation,
    # followed by Newcombe's difference interval.
    result = binary_effect(32, 100, 64, 100, expected_control_share=.5)
    assert result["status"] == "interval_available"
    assert result["difference"] == pytest.approx(.32)
    assert result["interval"] == pytest.approx((.182626944529464, .440662628669124))
    assert result["srm_p"] == 1


def test_binary_effect_suppresses_formal_interval_for_srm_or_sparse_outcomes():
    mismatch = binary_effect(40, 150, 30, 50, expected_control_share=.5)
    sparse = binary_effect(0, 100, 2, 100, expected_control_share=.5)
    assert (mismatch["status"], mismatch["interval"]) == ("allocation_mismatch", None)
    assert (sparse["status"], sparse["interval"]) == ("sparse_outcomes", None)
    with pytest.raises(ValueError):
        binary_effect(0, 0, 2, 10, expected_control_share=.5)
