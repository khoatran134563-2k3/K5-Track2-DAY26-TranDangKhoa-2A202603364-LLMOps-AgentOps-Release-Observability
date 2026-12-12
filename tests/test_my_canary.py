from lab.canary import StickyRouter


def test_ramp_preserves_existing_cohorts():
    router = StickyRouter()
    sessions = [f"session-{i}" for i in range(1000)]
    router.set_percent(5)
    original = {session: router.assign(session) for session in sessions}
    count = sum(cohort == "canary" for cohort in original.values())
    assert 25 < count < 75
    router.set_percent(100)
    assert {session: router.assign(session) for session in sessions} == original
    assert router.assign("new") == "canary"


def test_abort_drains_existing_canaries_and_routes_new_sessions_to_stable():
    router = StickyRouter()
    assert router.assign("stable") == "stable"
    router.set_percent(100)
    for session in ("z", "a", "closed"):
        assert router.assign(session) == "canary"
    router.end_session("closed")
    assert router.abort() == ["a", "z"]
    assert router.canary_percent == 0
    router.set_percent(100)
    assert router.assign("a") == "canary"
    assert router.assign("stable") == router.assign("closed") == "stable"


def test_bucket_boundary_and_assignment_reproduce_across_routers():
    first, second = StickyRouter(), StickyRouter()
    for router in (first, second):
        router.set_percent(25)
    for i in range(1000):
        session = str(i)
        expected = "canary" if first.bucket(session) < 25 else "stable"
        assert first.assign(session) == second.assign(session) == expected
