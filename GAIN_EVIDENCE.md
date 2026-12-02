# GAIN_EVIDENCE.md — 增益对照（示意，合成材料）

> 用一段**合成**论文结论演示本 Skill 相对「基础 Agent」的增益，回应「增益可验证性」与「创新证据」。**非正式案例结果**；正式质量/效率增益以平台固定案例与白板为准。

## 1. 输入（合成）

> Our method achieves 94.2% accuracy, surpassing the baseline by 3.1 points, and reduces latency by 18%, while the activation energy is 42.7 kJ/mol. Variable A correlates with variable B, but causality was not established.

## 2. 基础 Agent 典型产出（不加载本 Skill）

```json
{"claim": "Our method achieves 94.2% accuracy, surpassing the baseline by 3.1 points, and reduces latency by 18%, while the activation energy is 42.7 kJ/mol. Variable A correlates with variable B."}
```

问题：整段复合结论塞进一个 `claim`，无法逐条判真假；无证据定位；无来源元数据；谓词方向未区分（相关 vs 因果）；下游无法直接解析。

## 3. 加载本 Skill 后产出（`decompose.py` 机械拆 + 精修）

| assertion | subject | predicate | object | locator |
|---|---|---|---|---|
| A001 | Our method | `reports` | 94.2% accuracy | p1 ¶1 s1 |
| A002 | Our method | `outperforms` | baseline by 3.1 points | p1 ¶1 s1 |
| A003 | Our method | `decreases` | latency by 18% | p1 ¶1 s1 |
| A004 | The activation energy | `equals` | 42.7 kJ/mol | p1 ¶1 s2 |
| A005 | Variable A | `correlates_with` | variable B | p1 ¶1 s3 |

每条 `scope.limitations` 记录「causality was not established」，不升格为 `causes`；每条 `evidence` 为逐字引文 + `page/paragraph/sentence` 定位；`source` 含 paper_id/title/authors/year。

## 4. 增益量化（示意）

| 维度 | 基础 Agent | 加载本 Skill | 改善 |
|---|---|---|---|
| 断言粒度 | 1 个复合 blob | 5 条原子断言（各自可判真假） | 复合句→原子句 |
| 证据对齐 | 0 条定位 | 5 条逐字引文 + 句级定位 | 从无到有 |
| 来源可追溯 | 无 | 5 条均有来源链路 | 从无到有 |
| 谓词方向 | 未区分 | 相关≠因果（`correlates_with`） | 方向正确 |
| 机器可读 | 无结构 | 受控词表 + JSON Schema + JSONL | 无需人工清洗 |

## 5. 公平性说明

- 双方使用**相同输入、相同工具权限**；差异仅来自「是否加载本 Skill 的拆解规程 + 确定性 `decompose.py`」。
- 本对照为**合成示意**，用于展示方法增益与可复现性；正式案例由平台固定提供，白板由组织方提供。
