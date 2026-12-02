# RELATION_ONTOLOGY.md — 断言关系受控词表

`assertion.predicate` 必须取自下表。目标是让「主体-关系-对象」三元组方向准确、类型可被下游程序稳定消费，避免自由文本造成的清洗成本。

## 1. Finding（发现/结论类）

主体报告、发现或展示某结果。

| 取值 | 含义 | 方向示例 |
|---|---|---|
| `reports` | 报告/陈述某结果 | (论文) reports (结果) |
| `demonstrates` | 展示/证明某现象成立 | (方法) demonstrates (性能) |
| `shows` | 表明某关系存在 | (数据) shows (趋势) |
| `finds` | 发现某事实 | (研究) finds (差异) |
| `concludes` | 得出结论 | (作者) concludes (观点) |
| `suggests` | 提示（弱结论） | (证据) suggests (可能机制) |

## 2. Causal / Associative（因果/关联类）

| 取值 | 含义 | 方向示例 |
|---|---|---|
| `causes` | 导致/引起 | (变量A) causes (变量B) |
| `increases` | 使…增加 | (处理) increases (指标) |
| `decreases` | 使…降低 | (处理) decreases (指标) |
| `correlates_with` | 与…相关（非因果） | (A) correlates_with (B) |
| `predicts` | 预测/解释 | (模型) predicts (观测) |

## 3. Comparative（比较类）

| 取值 | 含义 | 方向示例 |
|---|---|---|
| `outperforms` | 优于 | (方法X) outperforms (方法Y) |
| `matches` | 与…一致 | (结果) matches (参考) |
| `differs_from` | 与…不同 | (结果) differs_from (基准) |
| `approximates` | 近似于 | (近似) approximates (解析解) |

## 4. Taxonomic / Compositional（分类/构成类）

| 取值 | 含义 | 方向示例 |
|---|---|---|
| `is_a` | 属于某类 | (对象) is_a (类别) |
| `consists_of` | 由…构成 | (系统) consists_of (部件) |
| `belongs_to` | 隶属于 | (样本) belongs_to (组) |

## 5. Quantitative（数量/关系类）

| 取值 | 含义 | 方向示例 |
|---|---|---|
| `equals` | 等于 | (值) equals (数值) |
| `greater_than` | 大于 | (A) greater_than (B) |
| `less_than` | 小于 | (A) less_than (B) |
| `within_range` | 处于某区间 | (观测) within_range ([a,b]) |

## 6. Methodological（方法类）

| 取值 | 含义 | 方向示例 |
|---|---|---|
| `uses` | 使用某方法/数据 | (研究) uses (方法) |
| `applies` | 应用某技术到 | (作者) applies (技术) |
| `implements` | 实现某方案 | (系统) implements (算法) |
| `evaluates` | 评估某对象 | (实验) evaluates (模型) |

## 使用规则

1. 关系类型不确定时，用 `relation_unknown`，并在 `assertion.uncertainty` 记录原文用词（如「原文写作“was associated with”，未判定因果」）。
2. 因果与关联必须区分：原文只报告相关性时，用 `correlates_with`，不得升格为 `causes`。
3. 主体与对象方向必须与原文一致：`A outperforms B` 表示 A 优于 B；若原文是「B 劣于 A」，仍写 `A outperforms B` 或改用 `B less_than A`，二者择一并保持一致。
4. 一条断言只用一个 `predicate`；复合关系拆成多条断言。
