#!/usr/bin/env python3
"""Deterministic quality checks for nanopub assertions.

Usage:
  python validate_assertions.py --assertions assertions.json --text paper_text.json --out quality_report.md

Checks implemented (see QUALITY_RULES.md):
  TOO_BROAD, EVIDENCE_NOT_VERBATIM, LOCATOR_MISSING, RELATION_UNKNOWN,
  SOURCE_MISSING, COMPLETENESS_MISSING, SUBJECT_MISSING, EVIDENCE_SUFFICIENCY,
  DIRECTION_MISMATCH, DEDUPLICATE, CONFLICT.

This module is importable: test_quality.py imports check_assertion and
check_cross_assertion to run the reusable test set.
"""
import argparse
import json
import re
import sys

RELATION_VOCAB = {
    "reports", "demonstrates", "shows", "finds", "concludes", "suggests",
    "causes", "increases", "decreases", "correlates_with", "predicts",
    "outperforms", "matches", "differs_from", "approximates",
    "is_a", "consists_of", "belongs_to",
    "equals", "greater_than", "less_than", "within_range",
    "uses", "applies", "implements", "evaluates",
    "relation_unknown",
}

REQUIRED_ASSERTION_FIELDS = [
    "assertion_id", "claim", "subject", "predicate", "object",
    "scope", "polarity", "evidence", "source", "confidence", "verification_status",
]

CONJUNCTION_RE = re.compile(
    r"\b(and|or|therefore|so that|although|whereas|while|but)\b|；|、|且|并|因此|因而|然而|尽管|但是|并且|同时",
    re.IGNORECASE,
)

RESPECTIVELY_RE = re.compile(r"分别|respectively", re.IGNORECASE)

RELATION_VERB_RE = re.compile(
    r"\b(achieves?|shows?|demonstrates?|finds?|reports?|concludes?|suggests?|"
    r"surpasses?|outperforms?|correlates?|causes?|increases?|decreases?|predicts?|"
    r"matches?|differs?)\b",
    re.IGNORECASE,
)

CAUSAL_WORD_RE = re.compile(
    r"\bcauses?\b|\bleads?\s+to\b|\bdue\s+to\b|导致|引起|使得|造成|因为|由于",
    re.IGNORECASE,
)

CORREL_WORD_RE = re.compile(r"\bcorrelat\w*\b|\bassociated\s+with\b|相关", re.IGNORECASE)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def paper_text_corpus(text_doc):
    pages = text_doc.get("pages", [])
    corpus = "\n".join(p.get("text", "") for p in pages)
    return corpus, pages


def norm_text(s):
    return re.sub(r"[^\w\u4e00-\u9fff]+", "", (s or "").lower())


def bigrams(s):
    s = norm_text(s)
    return {s[i:i + 2] for i in range(max(0, len(s) - 1))} if len(s) >= 2 else {s}


def jaccard(a, b):
    if not a and not b:
        return 1.0
    return len(a & b) / max(1, len(a | b))


def check_assertion(a, corpus, findings):
    """Per-assertion checks. Appends findings as dicts and returns the assertion id."""
    aid = a.get("assertion_id") or "?"
    claim = a.get("claim") or ""
    subject = a.get("subject") or ""
    predicate = a.get("predicate") or ""
    object_ = a.get("object") if "object" in a else None
    evidence = a.get("evidence") or []
    source = a.get("source") or {}
    verification = a.get("verification_status", "")

    # COMPLETENESS_MISSING
    missing = [k for k in REQUIRED_ASSERTION_FIELDS if k not in a]
    if missing:
        findings.append({"id": aid, "rule": "COMPLETENESS_MISSING", "detail": f"missing fields: {', '.join(missing)}"})

    # SUBJECT_MISSING / object missing
    if not subject.strip():
        findings.append({"id": aid, "rule": "SUBJECT_MISSING", "detail": "subject is empty"})
    elif subject.lower() not in claim.lower():
        findings.append({"id": aid, "rule": "SUBJECT_MISSING", "detail": "subject not found in claim text (needs review)"})

    # TOO_BROAD
    if CONJUNCTION_RE.search(claim):
        findings.append({"id": aid, "rule": "TOO_BROAD", "detail": "claim contains conjunctions; may join multiple claims"})

    if RESPECTIVELY_RE.search(claim):
        findings.append({"id": aid, "rule": "TOO_BROAD", "detail": "claim uses '分别/respectively'; check whether subjects/objects should be split"})

    verbs = sorted(set(RELATION_VERB_RE.findall(claim)))
    if len(verbs) >= 2:
        findings.append({"id": aid, "rule": "TOO_BROAD", "detail": f"claim contains multiple relation verbs {verbs}; may join several assertions"})

    # DIRECTION_MISMATCH: predicate says correlation but claim says causal (or vice versa)
    if predicate == "correlates_with" and CAUSAL_WORD_RE.search(claim):
        findings.append({"id": aid, "rule": "DIRECTION_MISMATCH", "detail": "predicate is correlates_with but claim has causal wording"})
    if predicate == "causes" and CORREL_WORD_RE.search(claim):
        findings.append({"id": aid, "rule": "DIRECTION_MISMATCH", "detail": "predicate is causes but claim has correlational wording"})

    # RELATION_UNKNOWN
    if predicate and predicate not in RELATION_VOCAB:
        findings.append({"id": aid, "rule": "RELATION_UNKNOWN", "detail": f"predicate '{predicate}' not in ontology"})
    elif predicate == "relation_unknown":
        findings.append({"id": aid, "rule": "RELATION_UNKNOWN", "detail": "predicate is relation_unknown (needs human review)"})

    # SOURCE_MISSING
    required_source = ["paper_id", "title", "authors", "year"]
    if all(not source.get(k) for k in required_source):
        findings.append({"id": aid, "rule": "SOURCE_MISSING", "detail": "source metadata incomplete"})

    # evidence checks
    if verification == "unreported":
        return aid
    if not evidence:
        findings.append({"id": aid, "rule": "EVIDENCE_MISSING", "detail": "no evidence but status is not unreported"})
        return aid

    for e in evidence:
        eid = e.get("evidence_id", "?")
        quote = e.get("quote") or ""
        locator = e.get("locator") or {}

        if quote and quote.strip() not in corpus:
            findings.append({"id": aid, "rule": "EVIDENCE_NOT_VERBATIM", "detail": f"evidence {eid} quote not found verbatim in paper text"})

        if not isinstance(locator.get("page"), int) or not isinstance(locator.get("paragraph"), int):
            findings.append({"id": aid, "rule": "LOCATOR_MISSING", "detail": f"evidence {eid} locator missing page/paragraph"})

        # EVIDENCE_SUFFICIENCY heuristic: short quote for long/complex claim
        if len(quote) < 24 and len(claim) > 80:
            findings.append({"id": aid, "rule": "EVIDENCE_SUFFICIENCY", "detail": f"evidence {eid} quote may be too short for the claim (needs review)"})

    return aid


def check_cross_assertion(assertions, findings):
    """Cross-assertion checks: dedup and conflict."""
    # dedup by claim bigram Jaccard
    for i in range(len(assertions)):
        for j in range(i + 1, len(assertions)):
            ai = assertions[i]
            aj = assertions[j]
            ci = ai.get("claim") or ""
            cj = aj.get("claim") or ""
            sim = jaccard(bigrams(ci), bigrams(cj))
            if ci and cj and sim >= 0.85:
                findings.append({"id": ai.get("assertion_id", "?"),
                                 "rule": "DEDUPLICATE",
                                 "detail": f"claim nearly duplicates {aj.get('assertion_id', '?')} (similarity {sim:.2f})"})

            # conflict: same subject+predicate, opposite polarity
            if (norm_text(ai.get("subject") or "") and
                    norm_text(ai.get("subject")) == norm_text(aj.get("subject")) and
                    ai.get("predicate") == aj.get("predicate") and
                    norm_text(ai.get("object") or "") == norm_text(aj.get("object") or "") and
                    {ai.get("polarity"), aj.get("polarity")} == {"positive", "negative"}):
                findings.append({"id": ai.get("assertion_id", "?"),
                                 "rule": "CONFLICT",
                                 "detail": f"contradicts {aj.get('assertion_id', '?')} (same subject+predicate, opposite polarity)"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assertions", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    assertions = load_json(args.assertions)
    if isinstance(assertions, dict):
        assertions = assertions.get("assertions", [])
    text_doc = load_json(args.text)
    corpus, _ = paper_text_corpus(text_doc)

    findings = []
    for a in assertions:
        check_assertion(a, corpus, findings)
    check_cross_assertion(assertions, findings)

    blocking_rules = {"EVIDENCE_NOT_VERBATIM", "SOURCE_MISSING", "COMPLETENESS_MISSING"}
    blocking = [f for f in findings if f["rule"] in blocking_rules]

    # completeness summary
    present = 0
    total = 0
    for a in assertions:
        for k in REQUIRED_ASSERTION_FIELDS:
            total += 1
            if k in a:
                present += 1
    completeness = round(present / total, 3) if total else 1.0

    lines = ["# Quality Report", ""]
    lines.append(f"- assertions: {len(assertions)}")
    lines.append(f"- findings: {len(findings)}")
    lines.append(f"- field completeness: {completeness:.3f} ({present}/{total})")
    lines.append(f"- blocking findings: {len(blocking)}")
    lines.append("")
    lines.append("| assertion_id | rule | detail |")
    lines.append("|---|---|---|")
    for f in findings:
        lines.append(f"| {f['id']} | {f['rule']} | {f['detail']} |")

    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(json.dumps({"assertions": len(assertions), "findings": len(findings),
                      "blocking": len(blocking), "completeness": completeness}))
    sys.exit(2 if blocking else 0)


if __name__ == "__main__":
    main()
