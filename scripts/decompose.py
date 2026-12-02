#!/usr/bin/env python3
"""Deterministic clause-splitter: decompose conclusion sentences into atomic assertion drafts.

Usage:
  python decompose.py --text paper_text.json --out assertions_draft.json

Purpose
-------
This is a DETERMINISTIC first pass that enforces fine-grained decomposition
(one clause = one draft assertion) BEFORE the model refines subject/predicate/
object, applies direction rules, binds minimal evidence, and fills source
metadata. It removes the model's freedom to emit a paragraph blob as one
"assertion" and guarantees the "拆得细" requirement is met mechanically.

Output
------
{"drafts": [{"draft_id": "D001", "claim": "...", "subject": "...",
             "predicate": "...", "object": "...", "polarity": "...",
             "locator": {"page":..,"paragraph":..,"sentence_index":..},
             "refine": true, "confidence": "machine"}]}

Each draft is a candidate atomic claim; the model must (a) verify/correct the
subject-predicate-object split, (b) apply the direction rules in SKILL.md,
(c) bind minimal evidence, and (d) fill source metadata before finalizing.
"""
import argparse
import json
import re

# Relation-verb surface forms -> controlled predicate vocabulary.
VERB_TO_PREDICATE = {
    "achieve": "reports", "achieves": "reports", "achieved": "reports",
    "show": "shows", "shows": "shows", "showed": "shows", "shown": "shows",
    "demonstrate": "demonstrates", "demonstrates": "demonstrates", "demonstrated": "demonstrates",
    "find": "finds", "finds": "finds", "found": "finds",
    "report": "reports", "reports": "reports", "reported": "reports",
    "observe": "reports", "observes": "reports", "observed": "reports",
    "suggest": "suggests", "suggests": "suggests", "suggested": "suggests",
    "indicate": "suggests", "indicates": "suggests", "indicated": "suggests",
    "conclude": "concludes", "concludes": "concludes", "concluded": "concludes",
    "cause": "causes", "causes": "causes", "caused": "causes",
    "lead": "causes", "leads": "causes", "led": "causes",
    "induce": "causes", "induces": "causes", "induced": "causes",
    "increase": "increases", "increases": "increases", "increased": "increases",
    "raise": "increases", "raises": "increases", "raised": "increases",
    "improve": "increases", "improves": "increases", "improved": "increases",
    "decrease": "decreases", "decreases": "decreases", "decreased": "decreases",
    "reduce": "decreases", "reduces": "decreases", "reduced": "decreases",
    "correlate": "correlates_with", "correlates": "correlates_with", "correlated": "correlates_with",
    "associate": "correlates_with", "associates": "correlates_with", "associated": "correlates_with",
    "outperform": "outperforms", "outperforms": "outperforms", "outperformed": "outperforms",
    "surpass": "outperforms", "surpasses": "outperforms", "surpassed": "outperforms",
    "match": "matches", "matches": "matches", "matched": "matches",
    "differ": "differs_from", "differs": "differs_from", "differed": "differs_from",
    "equal": "equals", "equals": "equals", "equaled": "equals",
    "predict": "predicts", "predicts": "predicts", "predicted": "predicts",
    "propose": "proposes", "proposes": "proposes", "proposed": "proposes",
    "apply": "applies", "applies": "applies", "applied": "applies",
    "implement": "implements", "implements": "implements", "implemented": "implements",
    "evaluate": "evaluates", "evaluates": "evaluates", "evaluated": "evaluates",
    "consist": "consists_of", "consists": "consists_of", "consisted": "consists_of",
    "belong": "belongs_to", "belongs": "belongs_to", "belonged": "belongs_to",
    "approximate": "approximates", "approximates": "approximates", "approximated": "approximates",
    "is": "equals", "are": "equals", "was": "equals", "were": "equals", "be": "equals",
    "surpassing": "outperforms", "outperforming": "outperforms",
    "leading": "causes", "resulting": "causes", "causing": "causes",
    "reducing": "decreases", "increasing": "increases", "improving": "increases",
    "matching": "matches", "differing": "differs_from",
}

RELATION_VERB_RE = re.compile(
    r"\b(" + "|".join(sorted(VERB_TO_PREDICATE.keys(), key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# clause-splitting markers (comma + conjunction / causal / relative / contrast)
_CLAUSE_SPLIT = re.compile(
    r",\s+(?:and|or|but|whereas|while)\s+(?=[A-Za-z\u4e00-\u9fff])"
    r"|,?\s+(?:therefore|thus|hence|thereby|consequently)\s*,?\s+"
    r"|,\s+which\s+(?:leads?\s+to|causes?|results?\s+in|is|are)\s+"
    r"|,\s+(?=surpassing|outperforming|reducing|increasing|decreasing|improving|leading|resulting|causing|matching|differing)\s*"
    r"|;\s+",
    re.IGNORECASE,
)

_ABBR = re.compile(
    r"\b(et al|e\.g|i\.e|fig|figs|eq|eqs|vs|cf|approx|ref|refs|no|vol|sec)\b\.?",
    re.IGNORECASE,
)

NEGATION_RE = re.compile(r"\b(no|not|never|without|neither)\b|未|没有|不含|无法", re.IGNORECASE)
MODAL_RE = re.compile(r"\b(may|might|could|can|possibly|likely|大概|可能|推测|或可)\b", re.IGNORECASE)


def _protect(text):
    return _ABBR.sub(lambda m: m.group(0).replace(".", "\u0001"), text)


def _restore(text):
    return text.replace("\u0001", ".")


def split_sentences(text):
    text = text.replace("\n", " ")
    text = _protect(text)
    text = re.sub(r"(?<=[。！？；])", "\n", text)
    text = re.sub(r"(?<=[.!?])\s+(?=[A-Z0-9])", "\n", text)
    return [_restore(p).strip() for p in text.split("\n") if len(p.strip()) >= 12]


def split_clauses(sentence):
    """Split one sentence into clause fragments, each a candidate atomic claim."""
    sentence = _protect(sentence)
    parts = _CLAUSE_SPLIT.split(sentence)
    clauses = []
    for p in parts:
        p = _restore(p).strip().strip(",;.")
        if len(p) >= 8:
            clauses.append(p)
    return clauses if clauses else [_restore(sentence).strip()]


def extract_spo(clause):
    """Heuristic subject/predicate/object split. Prefers a finite (non-gerund)
    relation verb so sentence-initial gerunds like "Increasing temperature" are
    kept as part of the subject rather than mistaken for the predicate."""
    matches = list(RELATION_VERB_RE.finditer(clause))
    if not matches:
        return clause, "", "relation_unknown", ""
    chosen = None
    for m in matches:
        if not m.group(1).endswith("ing"):
            chosen = m
            break
    if chosen is None:
        chosen = matches[0]
    verb = chosen.group(1).lower()
    predicate = VERB_TO_PREDICATE.get(verb, "relation_unknown")
    subject = clause[: chosen.start()].strip().strip(",;. ")
    object_ = clause[chosen.end():].strip().strip(",;. ")
    return clause, subject, predicate, object_


def polarity_of(clause):
    if NEGATION_RE.search(clause):
        return "negative"
    if MODAL_RE.search(clause):
        return "modal"
    return "positive"


def decompose_document(doc):
    drafts = []
    n = 0
    for page in doc.get("pages", []):
        pageno = page.get("page")
        paras = page.get("paragraphs") or [{"paragraph": 1, "text": page.get("text", "")}]
        for para in paras:
            parano = para.get("paragraph")
            sentences = split_sentences(para.get("text", ""))
            for sidx, sent in enumerate(sentences, 1):
                for clause in split_clauses(sent):
                    claim, subject, predicate, object_ = extract_spo(clause)
                    n += 1
                    drafts.append({
                        "draft_id": f"D{n:03d}",
                        "claim": claim,
                        "subject": subject,
                        "predicate": predicate,
                        "object": object_,
                        "polarity": polarity_of(clause),
                        "locator": {"page": pageno, "paragraph": parano, "sentence_index": sidx},
                        "refine": True,
                        "confidence": "machine",
                    })
    return drafts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    doc = json.load(open(args.text, "r", encoding="utf-8"))
    drafts = decompose_document(doc)
    out = {"drafts": drafts, "count": len(drafts),
           "note": "deterministic clause split; model must refine SPO, bind evidence, fill source"}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({"drafts": len(drafts)}))


if __name__ == "__main__":
    main()
