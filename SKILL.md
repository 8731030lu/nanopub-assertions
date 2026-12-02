---
name: nanopub-assertions
description: 将科研论文的关键结论拆分为细粒度、可独立判真假的 Nanopublication 断言，为每条断言绑定最小充分证据片段与原文位置（页码/段落/图表/公式），记录论文、作者、年份、版本与标识符等来源元数据，做去重合并与质量检查，并输出可机器读取的断言结构（JSON/JSONL）。触发词：nanopublication、断言拆解、证据绑定、claim extraction、evidence grounding、assertion decomposition、把结论拆成断言、给结论找证据、科研断言、claim-evidence extraction。
---

# nanopub-assertions：论文结论 → 可复核的断言-证据结构

把一段论文结论**拆成若干条各自可判真假的科研断言**，为每条断言绑定**真正支撑它的最小证据片段**，并让**断言→证据→论文→作者→年份→版本**的链路完整可回溯，经**去重合并与确定性质量检查**后，最终导出**下游程序可直接解析、无需人工清洗**的机器可读结构。

产出不是把整段摘要塞进一个 `assertion` 字段，而是一条条具有明确主体、关系、对象、限定条件、证据片段与来源的断言记录。

## 目标四原则（必须逐条满足）

1. **拆得细**：一段结论必须拆成若干条**单一、可独立判真**的断言；不把复合句（并列、因果、让步）整段作为一个断言。
2. **对得上**：每条断言都要找到**最小充分**的证据片段（原文引文），并能指出其原文位置（页码、段落、图/表/公式）；区分「直接证据」与「间接推论」。
3. **追得回**：断言、证据、论文、作者、年份、版本、标识符之间的链路完整；他人能据此回到原文逐条复核。
4. **读得懂**：导出的结构符合字段字典（FIELD_DICTIONARY.md）与序列化形态（JSON + JSONL），字段命名稳定、类型明确、受控词表取值，且经过去重、合并与完整性校验。

## 聚焦的子问题（最小成果）

本 Skill **聚焦「断言拆解 + 证据绑定 + 质量检查」这一个明确子场景**，交付可独立运行、可复核、可持续改进的最小成果：把论文结论段拆成原子断言 → 逐条绑定最小充分证据与原文位置 → 用确定性脚本做质量检查 → 导出机器可读结构。**不承担**全文问答、翻译、知识图谱等其它 Nanopublication 环节；若 `case.json` 额外要求这些字段，仅在 `output_contract` 中以断言/证据为限回填，并标注范围。

对四个关注点的处理边界：
- **拆得细 / 对得上 / 追得回 / 读得懂** → 本 Skill 核心，全部覆盖；
- 来源检索、知识融合、实体链接等 → 不在范围内，以 `relation_unknown` / `uncertainty` 标注并交由下游。

## 触发条件

- 用户要求把论文/段落拆成断言、提取 claim、绑定证据、生成 nanopublication 或 claim-evidence 结构。
- 任务要求「读取科研材料并完成解析/提取/知识结构化，关键结果回到原文证据」。
- 输入为论文 PDF（或文本）+ 任务说明，需要「给材料、出断言结构」。

## 输入（运行时，事实依据以实际文件为准）

- `/input/case.json`：案例规格，含 `case_id`、任务要求、论文材料路径、`output_contract`（`result.json` 必须覆盖的字段）。
- `/input/task.md`：题目任务说明（若存在）。
- 论文材料：PDF（路径由 `case.json` 指定，常在 `/input/` 或 `environment/reference/`）。**必须读取实际文件内容**，不得依据文件名或领域标签臆造；PDF 解析拿到的是原始 PDF，没有预抽取答案层。
- 若任务指定了要拆解的段落范围/结论清单，以任务说明为边界；未指定的，优先覆盖摘要、结果、讨论、结论中的可判真论断。

## 输出（写入 `/app/output/`，工作目录用 `/app/work/`）

| 文件 | 内容 |
|---|---|
| `result.json` | 结果契约：`case_id` + 全部 `output_contract` 字段 + 标准断言结构 + 状态/来源/不确定性/变更记录 + 完整性指标 |
| `assertions.jsonl` | 每行一条断言（与 `result.json` 中 `assertions` 一致），供下游逐条解析 |
| `quality_report.md` | 质量检查结果（过宽、非逐字、定位缺失、关系未知、来源缺失、字段缺失、证据不足、重复、冲突）与字段完整率 |
| `extraction/paper_text.json` | 逐页/逐段原文提取结果（供复核） |
| `extraction/candidates.json` | 候选可判真句子（供缩小搜索范围） |

（若 `case.json` 额外要求翻译、问答等字段，一并回填到 `result.json` 的 `output_contract` 对应键。）

## 工作流

### Phase 0 — 读输入与边界
1. 读 `/input/case.json`：取 `case_id`、`output_contract`、论文路径、任务要求。
2. 读 `/input/task.md`（若有）。
3. 明确哪些字段机器可判、哪些需人工确认；把「未报告 / 无法判断 / 材料冲突」作为合法结果，不写成事实。

### Phase 1 — 提取原文（带定位）与候选句
运行 `scripts/extract_pdf.py <paper.pdf> --out /app/work/paper_text.json`，得到逐页文本与页号、段落号。再运行 `scripts/preprocess.py --text /app/work/paper_text.json --out /app/work/candidates.json`，抽取候选可判真句子（含数字/结论动词），缩小后续模型搜索范围、节省请求预算。
- 优先用环境中的 `pdf-text-tool`；脚本 `extract_pdf.py` 作为确定性回退（需要 `pypdf`/`pdfplumber`）。
- 文本层缺失（扫描件）→ 用 `ocr-tool`，结果标注 `ocr: true` 与置信度。
- 加密/权限受限 → 记录错误，产出「无法判断」状态，不编造。
- 双栏错序/页眉页脚噪声 → 按页提取后按段重排，噪声段标注跳过。

### Phase 2 — 定位可判真段落
从 `candidates.json` 的候选句入手，回溯到所在段落，选出承载**可判真结论**的段落（结果、讨论、结论、摘要的结论句；或任务指定的范围）。跳过纯背景、致谢、未来工作等无断言内容。

### Phase 3 — 断言拆解（拆得细，核心）

**先机械拆、再模型精修（保证「拆得细」不依赖模型自觉）**：
1. 运行 `scripts/decompose.py --text /app/work/paper_text.json --out /app/work/drafts.json`，按并列/因果/让步/对比/动名词续接把候选句**机械拆成原子断言草稿**（每条含 subject/predicate/object/polarity 的初猜，`refine: true`、`confidence: "machine"`）。
2. 对每条草稿做**精修**（按下方规程）：补全主体（动名词续接的 subject 继承上一分句）、纠正谓词方向（相关≠因果）、拆分「分别/respectively」的主体-值对、把「因果未证实」等元陈述移入 `scope.limitations`、填 scope/polarity。
3. 精修后按 Phase 4 绑定证据、Phase 5 填来源。

用 `EXTRACTION_PROMPT.md` 的模板，按下列「原子断言」规程逐句拆解。**一条断言 = 一个主体 + 一个关系 + 一个对象 + 一组限定条件**，可独立判真假；拆完应能对每条单独说「真/假」，而不必再引用别的句子。

**必须拆成多条的复合结构**：
1. 并列：`A 和 B 都…`、`X、Y 与 Z`、`both A and B`、`以及/且/并/同时` → 拆成 A、B 各一条，各绑各的证据。
2. 因果链：`X 导致 Y，因此 Z`、`X leads to Y, which causes Z` → 拆成「X causes Y」+「Y leads to Z」两条，方向分别是 X→Y、Y→Z。
3. 转折/让步：`although X, Y`、`X，但 Y` → 拆成「X（让步，negative/modal）」与「Y（主结论）」两条。
4. 对比：`X 比 Y 高 Z`、`X outperforms Y by Z` → 一条 `outperforms/differs_from`（subject=X, object=Y，差异值写进 object 或 scope）；不要拆成「X 高」和「Y 低」两条，否则丢失比较对象。
5. 列举「分别」：`A 与 B 分别为 x、y`（respectively）→ 若 x、y 属不同主体拆成多条；属同一主体的并列值保留一条并在 object 列全。

**保持一条、不要过度拆分**：同一主体+同一关系+同一对象的完整命题（句子再长也是一条）；比较级句的主宾不可拆。

**方向性（主体/关系方向必须与原文一致）**：
- 原文只说相关（correlate / associated with / 相关）→ 用 `correlates_with`，**不得**用 `causes`。
- 原文说因果（causes / leads to / due to / 导致 / 引起）→ 用 `causes`，subject=原因、object=结果。
- 「方法 X 达到 94.2% 准确率」→ subject=X、predicate=`reports`、object=94.2%（不要倒置成「94.2% 达到 X」）。
- 否定（not / no / 未 / 没有 / 不含）→ `polarity: negative`；可能（may / could / 可能 / 推测）→ `modal`；条件（if / when / 在…条件下）→ `conditional`，条件写入 `scope.conditions`。

**数值与单位**：数值、单位、变量名、实验条件（物种/温度/pH/样本量/置信区间）必须与原文逐字一致，不四舍五入、不换单位、不把「约 94%」写成「94.2%」。

**拆完自检**：这条能否被单独判真假？若仍需另一句话才能判，说明还没拆细；若 `claim` 里仍含「和/且/因此/分别/respectively」等词，回看是否该拆。

**拆解示例（好坏对照，示意）**：
- 原句：`Our method achieves 94.2% accuracy, surpassing the baseline by 3.1 points.`
  - 好：拆成两条 —— A) `Our method achieves 94.2% accuracy.`（reports）＋ B) `Our method surpasses the baseline by 3.1 points.`（outperforms）
  - 坏：整句塞成一条 `claim`（含两个可独立判真命题 → TOO_BROAD）
- 原句：`Temperature increase accelerates the reaction and improves yield.`
  - 好：拆成 `Temperature increase accelerates the reaction.`（causes）＋ `Temperature increase improves yield.`（causes）两条，各绑各的证据
  - 坏：一条 `claim` 里同时含 accelerate 与 improve 两个关系动词
- 原句：`Variable A correlates with variable B, but causality was not established.`
  - 好：`Variable A correlates with variable B.`（correlates_with），并把 `causality was not established` 写进 `scope.limitations`，**不得**升格为 `causes`

### Phase 4 — 证据绑定（对得上）
为每条断言找**最小充分**证据（QUALITY_RULES.md §2）：
- `evidence.quote`：原文逐字片段（最小充分：刚好能支撑该断言，不多不少）。
- `evidence.locator`：`page` + `paragraph` + 可选 `sentence`（段内句子序号，从 1 起）+ 图表/公式定位（如 `{"page":3,"paragraph":2,"sentence":1,"anchor":"Fig.1"}`）。
- `evidence.evidence_type`：`direct`（原文直接陈述）或 `indirect`（需一步推论）。
- 找不到支撑片段 → `evidence: null, verification_status: "unreported"`，并在 `uncertainty` 说明；不要把推论写成直接证据。
- 证据跨图表/公式 → 用 `anchor` 指向具体图/表/公式编号，quote 保留编号与关键数值。

**最小充分裁剪（逐条执行）**：
1. 先在 `paper_text.json` 里定位支撑该断言的句子（用 `preprocess.py` 输出的 `sentence_index`）。
2. 从该句删除不影响支撑力的修饰语、过渡词、并列子句，得到**最短**仍能独立支撑 `claim` 的片段作为 `quote`。
3. 若删后仍含冗余 → `sufficiency: redundant`；若删多了不足以支撑 → `partial`；正好支撑 → `minimal_sufficient`。
4. 跨句支撑（数值在前句、主体在后句）→ 用多条 evidence 分别指向各句，`uncertainty` 说明拼接关系。

### Phase 5 — 来源元数据（追得回）
每条断言与 `result.json.source_metadata` 记录：论文标题、作者、年份、版本、DOI/arXiv/标识符、材料路径。字段缺失写 `null` 或 `"unreported"`，不补造。

**来源元数据提取（从原文，不编造）**：
1. 标题：取论文首行/首页的大号标题；若 `paper_text.json` 无标题字段，从首页首段取。
2. 作者/年份：从首页作者行与日期/版权行提取；`et al.` 保留为 `["Author et al."]`。
3. DOI/arXiv/标识符：从首页脚注、URL 或 `case.json` 元数据提取；找不到写 `null`。
4. `version`：有版本号（v1/v2/preprint/revised）就写，否则 `null`。
5. 全部缺失时 `source` 各字段显式 `null`/`"unreported"`，`uncertainty` 记录「来源信息未在材料中提供」，不补造。

### Phase 6 — 去重合并与质量检查（脚本确定性执行）
先按 QUALITY_RULES.md §7 去重合并：高度相似或相同的 `claim` 保留证据更充分者，被合并 id 写入 `merged_from`；同一主体+关系+对象但证据定位不同者合并为一条、保留多条证据。

再运行 `scripts/validate_assertions.py --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output/quality_report.md`：
- 断言过宽（复合句未拆）→ `TOO_BROAD`；
- 证据非逐字/无法定位 → `EVIDENCE_NOT_VERBATIM` / `LOCATOR_MISSING`；
- 关系类型不在词表 → `RELATION_UNKNOWN`；
- 主体缺失/方向不对 → `SUBJECT_MISSING`；
- 来源缺失 → `SOURCE_MISSING`；
- 必填字段缺失 → `COMPLETENESS_MISSING`；
- 证据过短不足以支撑长断言 → `EVIDENCE_SUFFICIENCY`；
- 跨断言重复 → `DEDUPLICATE`；相互矛盾 → `CONFLICT`。
脚本给出可复现判定依据与**字段完整率**；不可自动判定的项标记「需人工复核」。

### Phase 7 — 写 result.json 与自检
运行 `scripts/build_result.py --case /input/case.json --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output`，生成：
- `result.json`：`case_id` + **原样回填全部 `output_contract` 字段**（缺值 `null`/`[]`，不改名、不删未知键）+ `assertions` + `source_metadata` + `status` + `uncertainty` + `change_records` + `completeness`（字段完整率与 limits）+ `artifacts`。
- `assertions.jsonl`：每条断言一行。
- `status` 取值：`success`（全部字段回填且有证据）、`partial`（部分字段无法完成，明确 limits）、`unable`（材料缺失/无法解析，不编造）。
- 材料缺失、无法判断、运行失败分别说明，并标注可人工接管位置。

### 预算与部分结果协议（重要）
- 评测预算有限（模型请求/时间/单次 token 均有上限），**边做边存**：每完成一批断言就写 `assertions.json`，再增量补充，避免最后一次性产出超预算。
- 超时/预算耗尽时，**提交已完成的部分结果**并标注 `status: partial` 与 limits：哪些字段/段落已覆盖、哪些未完成、为何未完成、可人工接管的位置。部分结果必须诚实标识，不冒充完整结果。
- 若 `extract_pdf.py`/`pdf-text-tool` 均不可用，仍可对已有文本做断言拆解；在 `result.json.uncertainty` 说明原文不可访问，不编造文本。

## 断言与证据字段字典

完整字段定义见 `FIELD_DICTIONARY.md`；机器可读的 JSON Schema 见 `schema/assertion.schema.json` 与 `schema/result.schema.json`（下游可用 `jsonschema` 直接校验）。核心结构（每条断言）：

```json
{
  "assertion_id": "A001",
  "claim": "单一可判真断言",
  "subject": "断言主体",
  "predicate": "受控关系类型",
  "object": "断言对象/结果",
  "scope": {"conditions": [], "domain": "", "limitations": []},
  "polarity": "positive|negative|modal|conditional",
  "evidence": [{
    "evidence_id": "E001",
    "quote": "原文最小充分引文",
    "locator": {"page": 3, "paragraph": 2, "anchor": "Fig.1 / Eq.(4) / Table 2"},
    "evidence_type": "direct|indirect",
    "sufficiency": "minimal_sufficient|redundant|partial|insufficient"
  }],
  "source": {"paper_id": "", "title": "", "authors": [], "year": null, "version": "", "doi": ""},
  "confidence": {"level": "high|medium|low", "basis": "explicit|inference|assumption"},
  "verification_status": "verified|unverified|conflict|unreported",
  "uncertainty": "未报告/无法判断/冲突的原因，或 null"
}
```

## 关系受控词表

`predicate` 必须取自 `RELATION_ONTOLOGY.md`（含 finding / causal / comparative / taxonomic / quantitative / methodological 六类）。未知关系不硬造，标 `relation_unknown` 并注明原文用词。

## 可运行题集与自测

- `TEST_SET.json`：22 条断言题集（含干净样例与各规则触发样例）。
- `scripts/decompose.py`：确定性拆解脚本（机械把复合句拆成原子断言草稿）。
- 运行 `python scripts/test_quality.py` 自测校验脚本：应打印 `"passed": true` 且退出码 0。他人可用此题集复用与回归。
- 完整端到端示例见 `WORKED_EXAMPLE.md`；可复制拆解提示模板见 `EXTRACTION_PROMPT.md`；增益对照见 `GAIN_EVIDENCE.md`。

## 依赖与安装

- Python 3（环境 `scientific-python` 工具）；`pypdf` 或 `pdfplumber`（PDF 文本提取，可选）。
- 校验/组装脚本仅用标准库；PDF 提取脚本在缺库时降级并提示改用 `pdf-text-tool`。
- 安装（可选）：`pip install pypdf`。

## 异常处理

| 情况 | 处置 |
|---|---|
| 扫描件无文本层 | `ocr-tool`，标注 `ocr: true` 与置信度；失败则 `unable` + 原因 |
| 加密/权限受限 PDF | 记录错误，产出 `unable`，不编造 |
| 断言找不到支撑片段 | `evidence: null, verification_status: unreported`，写入 `uncertainty` |
| 断言与证据冲突 | `verification_status: conflict`，保留双方原文，说明冲突点 |
| 断言过宽无法拆分 | 拆到最小可判真单元；仍含复合关系则标记 `TOO_BROAD` 待人工 |
| 关系类型不在词表 | `predicate: relation_unknown`，`uncertainty` 记录原文用词 |
| 字段缺失 | `output_contract` 未知键原样保留；缺值显式 `null`/`[]`；必填字段缺失触发 `COMPLETENESS_MISSING` |
| 断言重复/矛盾 | `DEDUPLICATE` / `CONFLICT`，按 QUALITY_RULES.md §7 处理 |
| 超长论文 | 按章节/页分块处理，逐块写 `assertions`，再合并去重 |
| 预算耗尽 | 提交部分结果 + `status: partial` + limits，诚实标注未完成项 |
| `pypdf` 缺失 | 仍可借助 `pdf-text-tool` 提取；脚本报错则如实记录并继续 |

## 最小调用示例（示意，非正式案例结果）

```
# 输入 /input/case.json（示意）
{"case_id":"demo","output_contract":{"answer":"","fields":["claim","evidence"]},"paper_path":"/input/paper.pdf"}

# 1) 提取原文 + 候选句
python scripts/extract_pdf.py /input/paper.pdf --out /app/work/paper_text.json
python scripts/preprocess.py --text /app/work/paper_text.json --out /app/work/candidates.json
# 2) Agent 读候选句与原文，产出断言（示意片段，标明为示例）
# 3) 去重合并 + 质量检查
python scripts/validate_assertions.py --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output/quality_report.md
# 4) 组装 result.json + assertions.jsonl
python scripts/build_result.py --case /input/case.json --assertions /app/work/assertions.json --text /app/work/paper_text.json --out /app/output
# 5) 自测校验脚本（可选）
python scripts/test_quality.py
```

示意输出（标明为示例）：

```
/app/output/result.json        # {"case_id":"demo","status":"success","assertions":[...],...}
/app/output/assertions.jsonl   # 每行一条断言
/app/output/quality_report.md  # 质量检查结果与字段完整率
```

## 自检清单（交付前逐项确认）

- [ ] 每个复合结论已拆成多条单一断言，未整段塞入一个字段（拆得细）
- [ ] 每条断言有最小充分证据引文 + 页码/段落/图表定位，且引文逐字可回溯（对得上）
- [ ] 每条断言有论文/作者/年份/版本/标识符来源链路（追得回）
- [ ] 重复断言已去重、可合并者已合并、矛盾已标注（追得回 / 读得懂）
- [ ] 必填字段齐全，字段完整率已计算并写入 `quality_report.md` / `result.json.completeness`（读得懂）
- [ ] `result.json` 为合法 JSON、字段类型稳定、受控词表取值，`assertions.jsonl` 每行一条（读得懂）
- [ ] `result.json` 含 `case_id` 与全部 `output_contract` 字段；缺值/未知键已妥善处理
- [ ] 未报告/无法判断/冲突已如实标注，未被写成事实；partial 结果已标注 limits
- [ ] `python scripts/test_quality.py` 通过（`"passed": true`）
- [ ] 未编造任何测试成绩、正式案例答案或运行日志
