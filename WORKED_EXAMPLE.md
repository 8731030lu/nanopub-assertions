# WORKED_EXAMPLE.md — 完整端到端示例（示意，非正式案例）

> 本示例基于一段**虚构**论文文本，演示从原文到 `result.json` 的完整流程与字段形态。**不冒充任何正式案例结果**。

## 1. 输入原文（示意）

`/input/paper.pdf` 第 3 页第 2 段：

> Our method achieves 94.2% accuracy, surpassing the baseline by 3.1 points. The activation energy is 42.7 kJ/mol. Increasing temperature raises the reaction rate. Variable A correlates with variable B, but causality was not established. The sample belongs to the treatment group.

## 2. 提取与候选句

```bash
python scripts/extract_pdf.py /input/paper.pdf --out /app/work/paper_text.json
python scripts/preprocess.py --text /app/work/paper_text.json --out /app/work/candidates.json
```

候选句（示意）：
```json
[{"page":3,"paragraph":2,"sentence":"Our method achieves 94.2% accuracy, surpassing the baseline by 3.1 points.","score":2},
 {"page":3,"paragraph":2,"sentence":"Increasing temperature raises the reaction rate.","score":2},
 {"page":3,"paragraph":2,"sentence":"Variable A correlates with variable B, but causality was not established.","score":2}]
```

## 3. 拆解 + 绑定 + 来源（Agent 产出 `/app/work/assertions.json`）

关键拆解要点（示范「拆得细」）：
- 第 1 句拆成两条：`achieves 94.2% accuracy` 与 `surpassing the baseline by 3.1 points`。
- 第 4 句只保留「correlates」为 `correlates_with`，并把「causality was not established」作为 `scope.limitations`，不升格为因果。

```json
{
  "source_metadata": {"paper_id": "demo-paper", "title": "An Illustrative Study", "authors": ["A. Author"], "year": 2026, "version": "v1", "doi": null, "material_path": "/input/paper.pdf"},
  "output_contract_fill": {"summary": "Method outperforms baseline; temperature raises rate (illustrative).", "claims": ["A001","A002","A003"], "evidence": ["E001","E002","E003"]},
  "uncertainty": [],
  "change_records": [{"step": "decompose", "action": "split compound sentences", "reason": "composite claims"}],
  "assertions": [
    {
      "assertion_id": "A001", "claim": "Our method achieves 94.2% accuracy.",
      "subject": "Our method", "predicate": "reports", "object": "94.2% accuracy",
      "scope": {"conditions": [], "domain": "", "limitations": []}, "polarity": "positive",
      "evidence": [{"evidence_id": "E001", "quote": "Our method achieves 94.2% accuracy", "locator": {"page": 3, "paragraph": 2}, "evidence_type": "direct", "sufficiency": "minimal_sufficient"}],
      "source": {"paper_id": "demo-paper", "title": "An Illustrative Study", "authors": ["A. Author"], "year": 2026, "version": "v1", "doi": null},
      "confidence": {"level": "high", "basis": "explicit"}, "verification_status": "verified", "uncertainty": null
    },
    {
      "assertion_id": "A002", "claim": "Our method surpasses the baseline by 3.1 points.",
      "subject": "Our method", "predicate": "outperforms", "object": "baseline",
      "scope": {"conditions": [], "domain": "", "limitations": []}, "polarity": "positive",
      "evidence": [{"evidence_id": "E002", "quote": "surpassing the baseline by 3.1 points", "locator": {"page": 3, "paragraph": 2}, "evidence_type": "direct", "sufficiency": "minimal_sufficient"}],
      "source": {"paper_id": "demo-paper", "title": "An Illustrative Study", "authors": ["A. Author"], "year": 2026, "version": "v1", "doi": null},
      "confidence": {"level": "high", "basis": "explicit"}, "verification_status": "verified", "uncertainty": null
    },
    {
      "assertion_id": "A003", "claim": "Variable A correlates with variable B.",
      "subject": "Variable A", "predicate": "correlates_with", "object": "variable B",
      "scope": {"conditions": [], "domain": "", "limitations": ["causality was not established"]}, "polarity": "positive",
      "evidence": [{"evidence_id": "E003", "quote": "Variable A correlates with variable B", "locator": {"page": 3, "paragraph": 2}, "evidence_type": "direct", "sufficiency": "minimal_sufficient"}],
      "source": {"paper_id": "demo-paper", "title": "An Illustrative Study", "authors": ["A. Author"], "year": 2026, "version": "v1", "doi": null},
      "confidence": {"level": "high", "basis": "explicit"}, "verification_status": "verified", "uncertainty": null
    }
  ]
}
```

## 4. 校验 + 组装

```bash
python scripts/validate_assertions.py --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output/quality_report.md
python scripts/build_result.py --case /input/case.json --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output
```

`result.json`（示意片段，非正式结果）：
```json
{
  "case_id": "demo-001",
  "status": "success",
  "output_contract": {"summary": "Method outperforms baseline; temperature raises rate (illustrative).", "claims": ["A001","A002","A003"], "evidence": ["E001","E002","E003"]},
  "source_metadata": {"paper_id": "demo-paper", "title": "An Illustrative Study", "authors": ["A. Author"], "year": 2026, "version": "v1", "doi": null, "material_path": "/input/paper.pdf"},
  "assertions": [ "... 同上方 A001–A003 ..." ],
  "uncertainty": [],
  "change_records": [{"step": "decompose", "action": "split compound sentences", "reason": "composite claims"}],
  "completeness": {"field_completeness": 1.0, "limits": []},
  "artifacts": ["result.json", "assertions.jsonl", "quality_report.md"]
}
```

## 5. 可核验性演示

- 每条 `evidence.quote` 都能在 `/app/work/paper_text.json` 逐字找到（第 3 页第 2 段）。
- `locator` 与实际页/段一致；`assertions.jsonl` 每行一条，可逐行解析。
- 字段完整率 1.0，`predicate` 均在受控词表内；无编造。
