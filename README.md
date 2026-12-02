# nanopub-assertions — 论文结论的断言-证据结构化 Skill

围绕 **Nanopublication** 的一个明确子场景：把科研论文的关键结论拆成**单一、可独立判真**的断言，为每条断言绑定**最小充分证据片段**与原文定位，记录来源元数据，并导出**下游可直接解析**的 JSON/JSONL 结构。

## 选择的问题与边界

- **选择的方向**：断言拆解 + 证据绑定 + 结构化导出（对应「拆得细、对得上、追得回、读得懂」四个关注点）。
- **不覆盖**：完整的 Nanopublication 发布系统、跨论文知识图谱合并、自动判读图表科学含义。这些留作后续迭代。
- **输入**：一篇论文 PDF + 可选任务说明（`/input/case.json` 与 `/input/task.md`）。
- **输出**：`/app/output/result.json`（含 `case_id` 与全部 `output_contract` 字段）+ `assertions.jsonl` + 质量报告 + 原文提取稿。

## 目录结构

```
SKILL.md               主技能（触发条件、工作流、异常处理、自检清单）
FIELD_DICTIONARY.md    断言/证据/来源字段字典（类型、必需性、取值约束）
RELATION_ONTOLOGY.md   关系类型受控词表（六类 + relation_unknown）
QUALITY_RULES.md       粒度/证据/定位/关系/来源/去重合并/完整性/冲突判定规则
EXAMPLES.md            最小调用示例 + 20 条断言样例（示意）
WORKED_EXAMPLE.md      完整端到端示例（原文→断言→result.json，示意）
EXTRACTION_PROMPT.md   可复制的断言拆解提示模板
GAIN_EVIDENCE.md       增益对照（基础 Agent vs Skill，示意）
TEST_SET.json          可运行题集：22 条断言（含期望检查项），供 test_quality.py 回归
schema/assertion.schema.json  断言对象 JSON Schema（下游可用 jsonschema 校验）
schema/result.schema.json     result.json JSON Schema
scripts/extract_pdf.py       PDF 逐页/逐段提取（pypdf/pdfplumber 回退）
scripts/preprocess.py        候选可判真句子抽取（含 sentence_index）
scripts/decompose.py         确定性拆解：复合句→原子断言草稿
scripts/validate_assertions.py 确定性质量检查（含去重/冲突/完整性，输出 quality_report.md）
scripts/build_result.py       组装 result.json + assertions.jsonl
scripts/test_quality.py       运行 TEST_SET.json 自测（应 passed: true）
README.md              本文件
```

## 调用步骤

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `case_id`、`output_contract`、论文路径与任务边界。
2. 提取原文与候选句：
   ```bash
   python scripts/extract_pdf.py <paper.pdf> --out /app/work/paper_text.json
   python scripts/preprocess.py --text /app/work/paper_text.json --out /app/work/candidates.json
   ```
3. Agent 读候选句与原文，按 SKILL.md Phase 3–5 拆断言、绑证据、填来源，写成 `/app/work/assertions.json`。
4. 去重合并 + 质量检查：
   ```bash
   python scripts/validate_assertions.py --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output/quality_report.md
   ```
5. 组装结果：
   ```bash
   python scripts/build_result.py --case /input/case.json --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output
   ```
6. 自测（可选）：
   ```bash
   python scripts/test_quality.py   # 应输出 "passed": true
   ```

## 关键方法

- **断言粒度判据**（QUALITY_RULES.md §1）：一个 claim 只含一个可独立赋真假的主体-关系-对象；连词/因果/让步连接多个可判真单元即过宽。
- **证据最小充分性**（§2）：引文须逐字可定位，且删除任意子句后不再足以支撑该断言；区分 `direct`/`indirect`。
- **关系受控词表**（RELATION_ONTOLOGY.md）：八类关系取值，因果与关联严格区分，未知关系标 `relation_unknown`。
- **确定性脚本**：`validate_assertions.py` 自动判定逐字匹配、定位缺失、词表外关系、来源缺失，输出可复现判定依据。

## 依赖

- Python 3（环境 `scientific-python`）；可选 `pypdf` 或 `pdfplumber`（缺失时脚本报错并提示改用 `pdf-text-tool`）。
- 安装（可选）：`pip install pypdf`。

## 限制与失败处理

- 扫描版无文本层：需 `ocr-tool`，标注 `ocr: true`；失败则 `status: unable`，不编造。
- 断言找不到支撑片段：`evidence: []` + `verification_status: unreported`，写入 `uncertainty`。
- 材料冲突：`verification_status: conflict`，保留双方原文。
- 超长论文：按章节分块处理再合并去重。
- 本 Skill 不自动判定图表的科学含义，只对文本证据做逐字/定位核验。

## 自查方法

- 结果逐条可回到原文：每条 `evidence.quote` 都能在 `extraction/paper_text.json` 逐字找到，`locator` 与实际页/段一致。
- `result.json` 含 `case_id` 与全部 `output_contract` 字段，缺值显式 `null`/`[]`。
- `assertions.jsonl` 每行一条，字段与 FIELD_DICTIONARY.md 一致，`predicate` 均在词表内。
- 未报告/无法判断/冲突均如实标注，无编造成绩、答案或日志。
