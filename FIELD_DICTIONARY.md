# FIELD_DICTIONARY.md — 断言-证据结构字段字典

本文档是 `result.json` / `assertions.jsonl` 中每条断言记录的字段规范。字段命名稳定、类型明确；所有「受控取值」在 `RELATION_ONTOLOGY.md` 或本文档中定义。

## 1. 顶层 `result.json`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `case_id` | string | 是 | 案例标识，取自 `/input/case.json` |
| `status` | string | 是 | `success` / `partial` / `unable` |
| `output_contract` | object | 是 | **原样回填** `case.json` 声明的 `output_contract` 全部键；缺值给 `null`/`[]`，未知键不删、不改名 |
| `source_metadata` | object | 是 | 论文级来源：`paper_id`、`title`、`authors[]`、`year`、`version`、`doi`、`material_path` |
| `assertions` | array\<assertion\> | 是 | 断言数组，每条见 §2 |
| `uncertainty` | array\<string\> | 是 | 未报告 / 无法判断 / 冲突项说明 |
| `change_records` | array\<object\> | 是 | 做了什么、为何这样做：`{step, action, reason}` |
| `artifacts` | array\<string\> | 否 | 产物相对路径清单 |

## 2. 断言对象 `assertion`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `assertion_id` | string | 是 | 稳定标识，如 `A001`；同一案例内唯一 |
| `claim` | string | 是 | 单一、可独立判真假的断言语句（不要整段摘要） |
| `subject` | string | 是 | 断言主体（实体/概念/方法/对象） |
| `predicate` | string | 是 | 关系类型，取值见 `RELATION_ONTOLOGY.md` |
| `object` | string | 是 | 断言对象/结果/数值；可为空串（`""`）表示主体性断言 |
| `scope` | object | 是 | 限定范围：`conditions[]`（成立条件）、`domain`（领域/语境）、`limitations[]`（作者声明的局限） |
| `polarity` | string | 是 | `positive` / `negative` / `modal` / `conditional` |
| `evidence` | array\<evidence\> | 是 | 证据片段数组；无支撑时给 `[]` 并标 `unreported` |
| `source` | object | 是 | 来源：`paper_id`、`title`、`authors[]`、`year`、`version`、`doi` |
| `confidence` | object | 是 | `level`：`high`/`medium`/`low`；`basis`：`explicit`/`inference`/`assumption` |
| `verification_status` | string | 是 | `verified` / `unverified` / `conflict` / `unreported` |
| `uncertainty` | string \| null | 是 | 未报告/无法判断/冲突原因；无则 `null` |

## 3. 证据对象 `evidence`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `evidence_id` | string | 是 | 如 `E001` |
| `quote` | string | 是 | 原文**逐字**引文（最小充分片段） |
| `locator` | object | 是 | `page`(int)、`paragraph`(int)、`sentence`(int，段内句子序号，可选)、`anchor`(string，图/表/公式编号) |
| `evidence_type` | string | 是 | `direct`（原文直接陈述）/ `indirect`（需一步推论） |
| `sufficiency` | string | 是 | `minimal_sufficient` / `redundant` / `partial` / `insufficient` |

## 4. 类型与取值约束

- `polarity`：`positive`、`negative`、`modal`（表可能/应当等模态）、`conditional`（含条件才成立）。
- `verification_status`：`verified`（证据直接支持）、`unverified`（仅间接/待复核）、`conflict`（与其它断言或材料冲突）、`unreported`（找不到支撑）。
- `confidence.level`：`high`（原文明确陈述）、`medium`（需要常规推理）、`low`（依赖假设或跨图推断）。
- 所有日期/年份用整数；DOI/标识符缺失写 `null` 或 `"unreported"`，不得编造。

## 5. 与 `output_contract` 的关系

`output_contract` 是平台在 `/input/case.json` 中声明的结果字段契约，可能是一个字段名数组或一个对象。规则：

1. `result.json.output_contract` 必须**逐字**包含 `case.json.output_contract` 的全部键。
2. 每个键按其任务语义回填：能由断言/证据得到的填值，不能得到的填 `null` 或 `[]`。
3. 不得删除未知键、不得改名、不得把多个键合并。
4. 若 `output_contract` 要求翻译/问答等额外动作，按任务要求执行并回填，同时保留标准断言结构。
