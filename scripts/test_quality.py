#!/usr/bin/env python3
"""Run the reusable test set (TEST_SET.json) against the quality checks.

Usage:
  python scripts/test_quality.py

Verifies that each assertion's expected findings appear in the actual
per-assertion findings, and that the expected cross-assertion rules
(DEDUPLICATE / CONFLICT) fire. Exits 0 when all checks pass.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_assertions as vq  # noqa: E402


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ts_path = os.path.join(here, "..", "TEST_SET.json")
    ts = json.load(open(ts_path, "r", encoding="utf-8"))
    corpus, _ = vq.paper_text_corpus(ts["paper_text"])
    assertions = ts["assertions"]

    per_actual = {}
    for a in assertions:
        findings = []
        vq.check_assertion(a, corpus, findings)
        per_actual[a["assertion_id"]] = {f["rule"] for f in findings}

    cross = []
    vq.check_cross_assertion(assertions, cross)
    cross_rules = {f["rule"] for f in cross}

    failures = []
    for a in assertions:
        aid = a["assertion_id"]
        expected = set(a.get("expected_findings", []))
        actual = per_actual.get(aid, set())
        if not expected <= actual:
            failures.append(f"{aid}: expected {sorted(expected)} but got {sorted(actual)}")

    expected_cross = set(ts.get("expected_cross_rules", []))
    if not expected_cross <= cross_rules:
        failures.append(f"cross: expected {sorted(expected_cross)} but got {sorted(cross_rules)}")

    print(json.dumps({
        "per_assertion": {k: sorted(v) for k, v in per_actual.items()},
        "cross_rules": sorted(cross_rules),
        "failures": failures,
        "passed": len(failures) == 0,
    }, ensure_ascii=False, indent=2))
    sys.exit(0 if not failures else 1)


if __name__ == "__main__":
    main()
