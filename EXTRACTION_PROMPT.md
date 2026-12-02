# EXTRACTION_PROMPT.md — 可复用的断言拆解提示模板

本文件提供一个**可复制的提示模板**（system/指令片段），供 Agent 在 Phase 3–5 做「断言拆解 → 证据绑定 → 来源记录」时直接使用，保证不同案例下的输出一致。使用时把 `{...}` 占位符替换为实际内容。

## 模板（复制到 Agent 的任务指令中）

```
你是一名科研断言提取器。输入是论文文本片段（含页码/段落定位）与任务要求。
请严格按以下规则工作，只依据给定原文，不依据文件名或领域标签臆造内容。

## 任务
把原文中可判真的结论拆成单一断言，每条断言绑定最小充分证据，并记录来源。

## 输出要求（JSON，逐条断言）
{
  "assertion_id": "A001 起递增",
  "claim": "单一、可独立判真假的断言（不要整段摘要）",
  "subject": "断言主体（实体/概念/方法）",
  "predicate": "受控关系类型（见 RELATION_ONTOLOGY.md；不确定用 relation_unknown）",
  "object": "断言对象/结果/数值",
  "scope": {"conditions": ["成立条件"], "domain": "语境/领域", "limitations": ["作者声明的局限"]},
  "polarity": "positive | negative | modal | conditional",
  "evidence": [{
    "evidence_id": "E001",
    "quote": "原文逐字最小充分片段",
    "locator": {"page": 页, "paragraph": 段, "sentence": 段内句子序号(从1起), "anchor": "Fig./Table/Eq. 编号（若跨图表）"},
    "evidence_type": "direct | indirect",
    "sufficiency": "minimal_sufficient | redundant | partial | insufficient"
  }],
  "source": {"paper_id": "", "title": "", "authors": [], "year": null, "version": "", "doi": ""},
  "confidence": {"level": "high | medium | low", "basis": "explicit | inference | assumption"},
  "verification_status": "verified | unverified | conflict | unreported",
  "uncertainty": "未报告/无法判断/冲突的原因，或 null"
}

## 硬规则
1. 拆得细：遇到「A 和 B」「X 因此 Y」等复合句，拆成多条，各自可独立判真。
2. 对得上：quote 必须逐字取自原文；找不到支撑片段时 evidence 给 []，verification_status 给 unreported。
3. 追得回：source 的 paper_id/title/authors/year/version/doi 尽量齐全，缺失写 null/"unreported"，不编造。
4. 读得懂：predicate 只取受控词表；字段类型稳定；数值/单位/变量与原文一致。
5. 对未报告、无法判断、材料冲突，如实写进 uncertainty，不写成事实。
6. 主体与关系方向必须与原文一致：原文只说相关，不要用因果词（用 correlates_with）。

## 输入片段（带定位）
{在此粘贴候选句与所在段落，每段标注 page/paragraph}
```

## 使用建议

- 将「输入片段」替换为 `preprocess.py` 输出的候选句及其所在段落原文。
- 分块处理：每次只给一个段落/候选集，避免单次输入过长、输出被截断。
- 输出直接写入 `/app/work/assertions.json` 的 `assertions` 数组，再跑 `validate_assertions.py` 与 `build_result.py`。

## 少量示例（示意，非正式案例）

原文：「Our method achieves 94.2% accuracy, surpassing the baseline by 3.1 points.」

正确拆解（两条）：
- 断言 A：`Our method achieves 94.2% accuracy.`（subject=Our method, predicate=reports, object=94.2% accuracy, evidence=「Our method achieves 94.2% accuracy」）
- 断言 B：`Our method surpasses the baseline by 3.1 points.`（subject=Our method, predicate=outperforms, object=baseline, evidence=「surpassing the baseline by 3.1 points」）

错误示范：把整句塞成一条 `claim`（含「achieves … accuracy」与「surpassing … by 3.1 points」两个可独立判真命题）——这就是「过宽」，应拆开。
