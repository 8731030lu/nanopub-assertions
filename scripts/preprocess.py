#!/usr/bin/env python3
"""Preprocess extracted paper text into candidate claim-bearing sentences.

Usage:
  python preprocess.py --text paper_text.json --out candidates.json

Output:
  {"candidates": [{"page":3,"paragraph":2,"sentence_index":1,"sentence":"...","score":2}]}

Each candidate keeps page/paragraph/sentence_index so evidence.locator can be
filled precisely (page + paragraph + sentence). Sentences are split on English
terminal punctuation (followed by space + capital/number) and Chinese
。！？；, while protecting common scientific abbreviations (et al., e.g.,
i.e., Fig., Eq., vs., approx.) from false splits.
"""
import argparse
import json
import re

CLAIM_HINTS = re.compile(
    r"\b(we|our|results|finding|show|demonstrat|suggest|indicate|report|observe|"
    r"conclude|support|consistent|increase|decrease|reduce|improve|achieve|"
    r"compare|significant|correlat|caus|equal|greater|less|higher|lower|outperform|"
    r"surpass|respective|propose|method|accuracy|performance|difference|effect)\w*\b",
    re.IGNORECASE,
)
NUMBER_RE = re.compile(r"\d")

_ABBR = re.compile(
    r"\b(et al|e\.g|i\.e|fig|figs|eq|eqs|vs|cf|approx|ref|refs|no|vol|sec|suppl)\b\.?",
    re.IGNORECASE,
)


def _protect(text):
    return _ABBR.sub(lambda m: m.group(0).replace(".", "\u0001"), text)


def _restore(text):
    return text.replace("\u0001", ".")


def split_sentences(text):
    text = text.replace("\n", " ")
    text = _protect(text)
    # Chinese terminators split unconditionally
    text = re.sub(r"(?<=[。！？；])", "\n", text)
    # English terminators split when followed by space + capital letter/number
    text = re.sub(r"(?<=[.!?])\s+(?=[A-Z0-9])", "\n", text)
    out = []
    for p in text.split("\n"):
        p = _restore(p).strip()
        if len(p) >= 12:
            out.append(p)
    return out


def score(s):
    n = 0
    if CLAIM_HINTS.search(s):
        n += 1
    if NUMBER_RE.search(s):
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    doc = json.load(open(args.text, "r", encoding="utf-8"))
    candidates = []
    for page in doc.get("pages", []):
        pageno = page.get("page")
        # fall back to the whole page as one paragraph when paragraphs are absent
        paras = page.get("paragraphs") or [{"paragraph": 1, "text": page.get("text", "")}]
        for para in paras:
            parano = para.get("paragraph")
            sentences = split_sentences(para.get("text", ""))
            for idx, s in enumerate(sentences, 1):
                sc = score(s)
                if sc >= 1:
                    candidates.append({
                        "page": pageno,
                        "paragraph": parano,
                        "sentence_index": idx,
                        "sentence": s,
                        "score": sc,
                    })

    candidates.sort(key=lambda c: (-c["score"], c["page"], c["paragraph"], c["sentence_index"]))
    out = {"candidates": candidates, "count": len(candidates)}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({"candidates": len(candidates)}))


if __name__ == "__main__":
    main()
