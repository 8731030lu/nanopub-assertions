#!/usr/bin/env python3
"""Assemble the final result.json + assertions.jsonl from case + assertions.

Usage:
  python build_result.py --case /input/case.json --assertions /app/work/assertions.json \
      --text /app/work/paper_text.json --out /app/output

Output contract (result.json):
  case_id + verbatim echo of every output_contract key + standard assertion
  structure + status + source metadata + uncertainty + change records +
  completeness (field completeness + limits) + artifacts.

Status is decided by validation, not optimism:
  success  = every output_contract field filled and evidence present
  partial  = some fields unresolved, explicit limits recorded
  unable   = material missing / cannot parse (no fabrication)
"""
import argparse
import json
import os
import re

REQUIRED_ASSERTION_FIELDS = [
    "assertion_id", "claim", "subject", "predicate", "object",
    "scope", "polarity", "evidence", "source", "confidence", "verification_status",
]

# Common output_contract key names and how to auto-fill them from assertions.
CONTRACT_KEY_MAP = {
    "assertions": lambda ids, claims, evids, all_a: [a.get("assertion_id") for a in all_a],
    "claims": lambda ids, claims, evids, all_a: [a.get("claim") for a in all_a],
    "evidence": lambda ids, claims, evids, all_a: evids,
    "assertion_ids": lambda ids, claims, evids, all_a: ids,
    "evidence_ids": lambda ids, claims, evids, all_a: evids,
    "summary": lambda ids, claims, evids, all_a: "; ".join(claims[:3]) if claims else None,
    "answer": lambda ids, claims, evids, all_a: "; ".join(claims) if claims else None,
    "statements": lambda ids, claims, evids, all_a: claims,
    "facts": lambda ids, claims, evids, all_a: claims,
    "results": lambda ids, claims, evids, all_a: claims,
    "triples": lambda ids, claims, evids, all_a: [[a.get("subject"), a.get("predicate"), a.get("object")] for a in all_a],
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def fill_output_contract(contract, fill, assertions):
    """Preserve every output_contract key; fill via explicit fill, else auto-map,
    else null/[] (unknown keys are preserved, never dropped or renamed)."""
    if isinstance(contract, dict):
        keys = list(contract.keys())
    elif isinstance(contract, list):
        keys = [str(k) for k in contract]
    else:
        keys = []

    ids = [a.get("assertion_id") for a in assertions]
    claims = [a.get("claim") for a in assertions]
    evids = [e.get("evidence_id") for a in assertions for e in (a.get("evidence") or [])]

    result = {}
    for k in keys:
        if isinstance(fill, dict) and k in fill and fill[k] is not None:
            result[k] = fill[k]
        elif k in CONTRACT_KEY_MAP:
            result[k] = CONTRACT_KEY_MAP[k](ids, claims, evids, assertions)
        else:
            result[k] = None
    return result


def field_completeness(assertions):
    """Fraction of required assertion fields that are non-empty, averaged over assertions."""
    if not assertions:
        return 0.0
    scores = []
    for a in assertions:
        present = sum(1 for k in REQUIRED_ASSERTION_FIELDS if a.get(k) not in (None, "", []))
        scores.append(present / len(REQUIRED_ASSERTION_FIELDS))
    return round(sum(scores) / len(scores), 4)


def determine_status(assertions, output_contract, completeness):
    """success / partial / unable, decided by validation not optimism."""
    limits = []
    if not assertions:
        return "unable", ["no assertions produced; material missing or cannot be parsed"]
    if any(v in (None, "", []) for v in output_contract.values()):
        missing = [k for k, v in output_contract.items() if v in (None, "", [])]
        limits.append(f"output_contract field(s) unfilled: {', '.join(missing)}")
    if completeness < 1.0:
        limits.append(f"field completeness {completeness:.2f} < 1.0 (some assertion fields empty)")
    if limits:
        return "partial", limits
    return "success", []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--assertions", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    case = load_json(args.case)
    inp = load_json(args.assertions)
    assertions = inp.get("assertions", []) if isinstance(inp, dict) else inp
    if isinstance(inp, dict):
        source_metadata = inp.get("source_metadata", {})
        contract_fill = inp.get("output_contract_fill", {})
        uncertainty = inp.get("uncertainty", [])
        change_records = inp.get("change_records", [])
    else:
        source_metadata, contract_fill = {}, {}
        uncertainty, change_records = [], []

    case_id = case.get("case_id", "unknown")
    contract = case.get("output_contract", {})
    output_contract = fill_output_contract(contract, contract_fill, assertions)

    completeness = field_completeness(assertions)
    status, limits = determine_status(assertions, output_contract, completeness)

    result = {
        "case_id": case_id,
        "status": status,
        "output_contract": output_contract,
        "source_metadata": source_metadata,
        "assertions": assertions,
        "uncertainty": uncertainty,
        "change_records": change_records,
        "completeness": {"field_completeness": completeness, "limits": limits},
        "artifacts": ["result.json", "assertions.jsonl", "quality_report.md"],
    }

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    with open(os.path.join(args.out, "assertions.jsonl"), "w", encoding="utf-8") as f:
        for a in assertions:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")

    print(json.dumps({"case_id": case_id, "status": status,
                      "assertions": len(assertions),
                      "output_contract_keys": len(output_contract),
                      "field_completeness": completeness,
                      "limits": limits}))


if __name__ == "__main__":
    main()
