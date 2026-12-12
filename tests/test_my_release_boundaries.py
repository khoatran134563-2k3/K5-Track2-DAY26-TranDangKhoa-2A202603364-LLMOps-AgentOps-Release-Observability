import math

import pytest

from lab.bundle import compute_digest
from lab.drift import drift_level, psi
from lab.gate import QUALITY_CHECKS, decide


def test_digest_canonicalizes_nested_maps_and_preserves_sequence_order():
    bundle = {"tools": [{"x": "đơn", "y": [1, 2]}], "params": {"temperature": 0.2, "max_tokens": 256}}
    reordered = {"params": {"max_tokens": 256, "temperature": 0.2}, "tools": [{"y": [1, 2], "x": "đơn"}]}
    assert compute_digest(bundle) == compute_digest(reordered)
    assert compute_digest(bundle) != compute_digest({**bundle, "tools": [{"x": "đơn", "y": [2, 1]}]})
    assert compute_digest({}) != compute_digest({"tools": None})


def test_gate_inclusive_limits_and_reports_every_failed_check(policy, metrics):
    base = metrics()
    candidate = metrics(n=15, judge_coverage=0.9, json_valid_rate=0.95, tool_error_rate=0.05,
                        score=0.78, p95_latency_ms=1300, cost_per_item_usd=0.0002)
    assert decide(base, candidate, policy)["decision"] == "PASS"
    candidate.update(json_valid_rate=0.9499, tool_error_rate=0.0501, score=0.7799,
                     p95_latency_ms=1300.1, cost_per_item_usd=0.000201)
    result = decide(base, candidate, policy)
    assert result["decision"] == "FAIL"
    assert [item["name"] for item in result["checks"] if not item["ok"]] == list(QUALITY_CHECKS)
    assert len(result["reasons"]) == len(QUALITY_CHECKS)


@pytest.mark.parametrize("invalid", [
    {},
    {"n": 0},
    {"n": 14},
    {"judge_coverage": math.nextafter(0.9, 0)},
    {"p95_latency_ms": 0},
    {"cost_per_item_usd": 0},
    {"score": float("nan")},
    {"json_valid_rate": None},
    {"tool_error_rate": "0"},
])
def test_gate_incomplete_baseline_takes_precedence_over_candidate_failure(policy, metrics, invalid):
    base = metrics(**invalid) if invalid else {}
    result = decide(base, metrics(tool_error_rate=1.0), policy)
    assert result["decision"] == "INCONCLUSIVE"
    assert result["checks"] == []
    assert any("baseline" in reason for reason in result["reasons"])


def test_psi_smoothing_and_boundaries():
    assert psi({}, {}) == psi({"a": 1}, {"a": 1}) == 0
    assert psi({"a": 1}, {"b": 1}) == pytest.approx(2 * 0.9999 * math.log(1 / 0.0001))
    assert 0 < psi({"a": 0.5, "b": 0.5}, {"a": 0.51, "b": 0.49}) < 0.1
    assert drift_level(math.nextafter(0.1, 0)) == "stable"
    assert drift_level(0.1) == drift_level(0.2) == "watch"
    assert drift_level(math.nextafter(0.2, 1)) == "drift"
