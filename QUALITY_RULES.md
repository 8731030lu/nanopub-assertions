# QUALITY_RULES.md — 断言质量与证据充分性判定规则

本文档给出**可复现**的判定规则，供 Agent 与 `scripts/validate_assertions.py` 共同使用。每条规则给出：触发条件、判定结果、处置建议。

## 1. 断言粒度（拆得细）

| 规则 | 判定 | 处置 |
|---|---|---|
| 一个 `claim` 含多个可独立判真的子命题（并列连词 `and`/`且`、因果 `因此`/`so`、让步 `although`/`尽管` 连接两个可判真单元） | `TOO_BROAD` | 拆成多条断言，保留各自条件与因果方向 |
| `claim` 只有一个主体-关系-对象，可单独判真假 | `OK` | 保留 |
| `claim` 是整段摘要/概述，非单一断言 | `TOO_BROAD` | 逐句拆解，去掉背景与过渡句 |
| `claim` 用「分别/respectively」连接多个主体-值对 | `TOO_BROAD` | 按主体拆成多条；同主体并列值保留一条 |

判定基准：把 `claim` 里的每个「可独立赋真假」的命题单独列出；若多于 1 个，即过宽。

## 2. 证据最小充分性（对得上）

| 规则 | 判定 | 处置 |
|---|---|---|
| `quote` 逐字出现在原文（`paper_text.json` 中可定位），且删除任意子句后不再足以支撑 `claim` | `minimal_sufficient` | 保留 |
| `quote` 逐字可定位，但包含明显超出支撑 `claim` 所需的冗余内容 | `redundant` | 截短到最小充分片段 |
| `quote` 仅部分支撑 `claim`（缺数值/缺条件/缺主体） | `partial` | 补足证据或在 `uncertainty` 标注缺什么 |
| `quote` 与 `claim` 主体或方向不一致 | `insufficient` + `SUBJECT_MISALIGNED` | 换证据或改 `claim`，不得硬绑 |
| 找不到任何支撑片段 | `unreported` | `evidence: []`，`verification_status: unreported`，写入 `uncertainty` |

## 3. 证据定位（追得回）

| 规则 | 判定 | 处置 |
|---|---|---|
| `locator.page`/`paragraph` 缺失或与实际位置不符 | `LOCATOR_MISSING` | 补定位或标 `null` 并说明 |
| 证据来自图/表/公式但 `anchor` 未写编号 | `LOCATOR_MISSING` | 补 `anchor`（如 `Fig.2`、`Table 1`、`Eq.(4)`） |
| 证据跨图表 | `EVIDENCE_CROSS_REF` | 多证据条目分别指向各图/表，`uncertainty` 说明拼接关系 |

## 4. 关系类型（读得懂）

| 规则 | 判定 | 处置 |
|---|---|---|
| `predicate` 不在 `RELATION_ONTOLOGY.md` 词表 | `RELATION_UNKNOWN` | 用 `relation_unknown`，`uncertainty` 记录原文用词 |
| 原文只报告相关，却用了 `causes` 等因果词 | `RELATION_OVERCLAIM` | 降级为 `correlates_with` |
| `predicate` 与 `claim` 措辞方向冲突（相关写成因果 / 因果写成相关） | `DIRECTION_MISMATCH` | 按原文措辞改用 `correlates_with` 或 `causes` |
| 主体与对象方向与原文相反 | `SUBJECT_MISALIGNED` | 修正方向 |

## 5. 来源元数据

| 规则 | 判定 | 处置 |
|---|---|---|
| `paper_id`/`title`/`authors`/`year` 至少一项缺失且原文可查 | `SOURCE_MISSING` | 从论文/材料补齐；确实无法取得写 `"unreported"` |
| DOI/标识符缺失 | `SOURCE_INCOMPLETE` | 写 `null`，不编造 |

## 6. 冲突与不确定

| 规则 | 判定 | 处置 |
|---|---|---|
| 同一案例内两条断言互相矛盾 | `CONFLICT` | 双方 `verification_status: conflict`，`uncertainty` 保留双方原文 |
| 断言与证据冲突 | `CONFLICT` | 不写成事实；记录冲突点 |
| 材料未报告某值 | `unreported` | 显式 `null` + `uncertainty`，不补造 |

## 7. 去重与合并（追得回 / 读得懂）

| 规则 | 判定 | 处置 |
|---|---|---|
| 两条断言 `claim` 归一化后高度相似（字符 bigram Jaccard ≥ 0.85，含完全相同） | `DEDUPLICATE` | 保留证据更充分、定位更精确的一条；被合并 id 写入 `merged_from` |
| 同一主体+关系+对象，但来自不同段落/图表（证据定位不同） | `MERGE` | 合并为一条，`evidence` 保留多条证据与各自定位 |
| 同一断言被重复抽取（完全相同 claim） | `DEDUPLICATE` | 只保留首条，`change_records` 记录去重 |

合并规则：
1. 优先保留 `evidence.sufficiency = minimal_sufficient` 且 `locator` 更精确的版本。
2. 合并后 `assertion_id` 保留先出现的 id，其它被合并 id 写入 `merged_from`。
3. `uncertainty` 合并双方的未报告/不确定项，不丢失信息。

## 8. 完整性（读得懂）

必填字段：`assertion_id`、`claim`、`subject`、`predicate`、`object`、`scope`、`polarity`、`evidence`、`source`、`confidence`、`verification_status`。

| 规则 | 判定 | 处置 |
|---|---|---|
| 任一必填字段缺失 | `COMPLETENESS_MISSING` | 补字段；确实无法提供时写 `null`/`[]` 并记录原因 |
| `result.json` 缺少 `case_id` 或 `output_contract` 某键 | `CONTRACT_INCOMPLETE` | 逐字回填 `output_contract` 全部键 |

字段完整率 = 已填字段数 / 必填字段总数；脚本在 `quality_report.md` 与 `result.json.completeness` 中报告该数值。

## 9. 脚本判定与人工判定

- 脚本可自动判定：`TOO_BROAD`（连词/分别/多关系动词启发式）、`EVIDENCE_NOT_VERBATIM`（引文是否逐字匹配）、`LOCATOR_MISSING`、`RELATION_UNKNOWN`、`SOURCE_MISSING`、`DIRECTION_MISMATCH`（相关↔因果方向冲突）。
- 需人工/模型复核：`SUBJECT_MISALIGNED`、`RELATION_OVERCLAIM`、`minimal_sufficient` 的语义充分性。脚本对这些项标记「需人工复核」，不擅自改内容。
