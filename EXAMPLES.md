# EXAMPLES.md — 最小调用示例与 20 条断言样例

> 本文件所有内容均为**示意示例**（基于虚构材料），仅用于说明接口与字段形态，**不冒充任何正式案例结果**。

## 1. 最小调用示例

### 输入（示意）

`/input/case.json`：

```json
{
  "case_id": "demo-001",
  "paper_path": "/input/paper.pdf",
  "task": "将论文中关于方法有效性的结论拆分为断言并绑定证据",
  "output_contract": {
    "summary": "",
    "claims": [],
    "evidence": []
  }
}
```

### 调用步骤（示意）

```bash
# 1) 提取原文（逐页/逐段）
python scripts/extract_pdf.py /input/paper.pdf --out /app/work/paper_text.json
# 2) Agent 读原文产出断言（写入 /app/work/assertions.json）
# 3) 质量检查
python scripts/validate_assertions.py --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output/quality_report.md
# 4) 组装 result.json + assertions.jsonl
python scripts/build_result.py --case /input/case.json --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output
```

### 示意输出（标明为示例）

`/app/output/result.json`：

```json
{
  "case_id": "demo-001",
  "status": "success",
  "output_contract": {
    "summary": "方法在示例数据集上优于基准（示意）。",
    "claims": ["A001", "A002"],
    "evidence": ["E001", "E002"]
  },
  "source_metadata": {
    "paper_id": "demo-paper",
    "title": "An Illustrative Method for Example Tasks",
    "authors": ["Alice Example", "Bob Sample"],
    "year": 2026,
    "version": "v1",
    "doi": null,
    "material_path": "/input/paper.pdf"
  },
  "assertions": [
    {
      "assertion_id": "A001",
      "claim": "所提方法在示例数据集上优于基线方法",
      "subject": "所提方法",
      "predicate": "outperforms",
      "object": "基线方法",
      "scope": {"conditions": ["在示例数据集上"], "domain": "示例任务", "limitations": ["未在其他数据集验证"]},
      "polarity": "positive",
      "evidence": [{
        "evidence_id": "E001",
        "quote": "Our method achieves 94.2% accuracy, surpassing the baseline by 3.1 points.",
        "locator": {"page": 5, "paragraph": 2, "anchor": "Table 2"},
        "evidence_type": "direct",
        "sufficiency": "minimal_sufficient"
      }],
      "source": {"paper_id": "demo-paper", "title": "An Illustrative Method for Example Tasks", "authors": ["Alice Example", "Bob Sample"], "year": 2026, "version": "v1", "doi": null},
      "confidence": {"level": "high", "basis": "explicit"},
      "verification_status": "verified",
      "uncertainty": null
    }
  ],
  "uncertainty": [],
  "change_records": [{"step": "decompose", "action": "拆分为 2 条断言", "reason": "原段含并列与因果"}],
  "artifacts": ["result.json", "assertions.jsonl", "quality_report.md"]
}
```

## 2. 二十条断言样例（示意，覆盖各类关系与边界）

以下样例均为虚构，用于展示字段形态。每条给出 `claim / predicate / evidence_type / verification_status` 要点。

1. **finding**：`(该方法) demonstrates (相比基线更低的误差)` — direct / verified — 「Our method reduces RMSE to 0.12, versus 0.18 for the baseline.」
2. **finding（数值）**：`(激活能) equals (42.7 kJ/mol)` — direct / verified — 原文「The activation energy is 42.7 kJ/mol.」
3. **finding（弱结论）**：`(数据) suggests (可能存在剂量依赖)` — indirect / unverified — 原文只给趋势，无显著性检验。
4. **causal**：`(温度升高) increases (反应速率)` — direct / verified — 原文明确陈述因果。
5. **associative**：`(变量A) correlates_with (变量B)` — direct / verified — 原文只报告相关系数，未声称因果（`RELATION_OVERCLAIM` 处置示例）。
6. **comparative**：`(模型X) outperforms (模型Y)` — direct / verified — 原文报告 X 在指标上更高。
7. **comparative**：`(结果) matches (理论预测)` — direct / verified — 原文「in agreement with」。
8. **taxonomic**：`(样本) belongs_to (处理组)` — direct / verified。
9. **compositional**：`(系统) consists_of (三个模块)` — direct / verified。
10. **quantitative**：`(观测值) within_range ([0.8, 1.2])` — direct / verified。
11. **methodological**：`(研究) uses (GRI-Mech 3.0 机理)` — direct / verified。
12. **conditional**：`(在低流量条件下) (方法) maintains (精度)` — direct / verified，`polarity: conditional`，`scope.conditions` 注明低流量。
13. **negative**：`(处理) does not (显著改变结果)` — direct / verified，`polarity: negative`。
14. **modal**：`(作者) suggests (该机制可能为...但需进一步验证)` — indirect / unverified，`polarity: modal`。
15. **evidence missing**：`(某关键参数) equals (?)` — `evidence: []` / `unreported` — 原文未报告该参数。
16. **conflict**：`(图3) reports (X) 而 (正文) reports (Y)` — `conflict` — 图与正文数值不一致，`uncertainty` 保留双方。
17. **cross-reference evidence**：`(结论) 由 Fig.2 与 Table 1 共同支撑` — direct / verified — 两条证据分别指向图与表。
18. **indirect evidence**：`(限制条件) implies (结论)` — indirect / unverified — 需要一步推论，`confidence.level: medium`。
19. **relation unknown**：`(X) relation_unknown (Y)` — direct / verified — 原文「was associated with」，未判因果。
20. **low confidence assumption**：`(未报告的默认值) 为 (常见默认)` — `confidence.level: low` / `basis: assumption` — 原文未给出，标记为假设。

以上 20 条覆盖：finding/causal/associative/comparative/taxonomic/compositional/quantitative/methodological 八类关系，以及 conditional/negative/modal 极性、证据缺失、冲突、跨图表、间接推论、未知关系、低置信假设等边界情形，可作为字段字典与关系词表的配套题集。
