"""Tests for Bonus B1: StickyRouter canary session routing."""

import pytest

from lab.canary import StickyRouter


def _find_session_ids(router: StickyRouter, low: int, high: int, count: int = 3) -> list[str]:
    """Find deterministic session IDs whose bucket falls in [low, high)."""
    found = []
    i = 0
    while len(found) < count:
        sid = f"sess-{low}-{high}-{i}"
        if low <= router.bucket(sid) < high:
            found.append(sid)
        i += 1
    return found


def test_sticky_assignment_across_ramp_and_drop():
    router = StickyRouter(salt="test-ramp")
    canary_at_5 = _find_session_ids(router, 0, 5, 2)
    stable_at_5_in_25 = _find_session_ids(router, 5, 25, 2)
    stable_at_5_in_50 = _find_session_ids(router, 25, 50, 2)

    router.set_percent(5)
    for sid in canary_at_5:
        assert router.assign(sid) == "canary"
    for sid in stable_at_5_in_25 + stable_at_5_in_50:
        assert router.assign(sid) == "stable"

    # Ramp 5% -> 25% -> 50%: existing stable sessions MUST stay stable
    router.set_percent(25)
    for sid in stable_at_5_in_25:
        assert router.assign(sid) == "stable"
    for sid in canary_at_5:
        assert router.assign(sid) == "canary"

    router.set_percent(50)
    for sid in stable_at_5_in_25 + stable_at_5_in_50:
        assert router.assign(sid) == "stable"
    for sid in canary_at_5:
        assert router.assign(sid) == "canary"

    # Drop 50% -> 0%: existing canary sessions MUST stay canary
    router.set_percent(0)
    for sid in canary_at_5:
        assert router.assign(sid) == "canary"

    # Fresh session in [0, 5) at 0% gets stable
    fresh_at_0 = _find_session_ids(router, 0, 5, 3)[-1]
    assert router.assign(fresh_at_0) == "stable"


def test_abort_drains_and_blocks_new_canary():
    router = StickyRouter(salt="test-abort")
    canary_sids = _find_session_ids(router, 0, 20, 3)
    stable_sids = _find_session_ids(router, 20, 100, 2)
    unseen_low_bucket = _find_session_ids(router, 0, 20, 4)[-1]

    router.set_percent(20)
    for sid in canary_sids:
        assert router.assign(sid) == "canary"
    for sid in stable_sids:
        assert router.assign(sid) == "stable"

    draining = router.abort()
    assert router.aborted is True
    assert router.canary_percent == 0
    assert draining == sorted(canary_sids)

    # Existing canary sessions stay sticky after abort
    for sid in canary_sids:
        assert router.assign(sid) == "canary"

    # New sessions route to stable, even if bucket < previous percent or percent raised again
    assert router.assign(unseen_low_bucket) == "stable"
    router.set_percent(100)
    unseen_after_raise = _find_session_ids(router, 0, 100, 10)[-1]
    assert router.assign(unseen_after_raise) == "stable"


def test_end_session_releases_assignment():
    router = StickyRouter(salt="test-end")
    sid = _find_session_ids(router, 10, 30, 1)[0]

    router.set_percent(10)
    assert router.assign(sid) == "stable"

    # Still sticky at 50% while session is active
    router.set_percent(50)
    assert router.assign(sid) == "stable"

    # Ending the session clears stickiness so next assign uses current percent
    router.end_session(sid)
    assert router.assign(sid) == "canary"

    # Ending an unknown session is a no-op
    router.end_session("nonexistent-session")


def test_set_percent_validation():
    router = StickyRouter()
    router.set_percent(0)
    assert router.canary_percent == 0
    router.set_percent(100)
    assert router.canary_percent == 100

    with pytest.raises(ValueError):
        router.set_percent(-1)
    with pytest.raises(ValueError):
        router.set_percent(101)
