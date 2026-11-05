# 项目级 AGENTS（`literature-analysis` / `literature-digest`）

本文件仅包含本仓库两个 skill 的项目级约定，用于补充上级/全局 `AGENTS.md`；全局通用规则不在此重复。

---

## 1. 运行形态（后台自动化）

- 本仓库内的 skill 设计为后台自动化执行：运行过程中不得询问用户做决策。
- 任何分支或不确定性都应采用默认行为并继续执行，确保可批量运行、可重复。
- stdout 只允许输出一个 JSON 对象，不得夹杂日志、解释文本或多段输出。

---

## 2. 适用范围

本仓库当前包含两个相关 skill：

- `literature-analysis`
  - SQLite runtime 主路径
  - 产出 `literature_score.json`、`digest.md`、`references.json`、`citation_analysis.json`、`citation_analysis.md`、`literature_matching_metadata.json`
- `literature-digest`
  - 简化版 digest-only 主路径
  - 只产出 `digest.md`

若任务明确针对其中一个 skill，应优先遵守对应 skill 目录内的 [SKILL.md](/home/joshua/Workspace/Code/Skill/literature_digest/literature-analysis/SKILL.md) 或 [SKILL.md](/home/joshua/Workspace/Code/Skill/literature_digest/literature-digest/SKILL.md)。

---

## 3. 输入约定

### `literature-analysis`

- 从 prompt payload 中读取：
  - `source_path`
  - `language`
  - `score_only`（可选，默认 `false`）
  - `identifier`（可选，默认空）
- `source_path` 是唯一内容来源。
- 输入可以是：
  - Markdown
  - PDF
  - 单文件 `.tex`
  - LaTeX 工程目录
  - 无扩展名文本文件
- `language` 若用户显式指定则直接使用；否则先从 prompt 主要语言推断；仅在无法稳定判断时回退 `zh-CN`。
- `score_only=true` 时完成源归一化、文献分类和论文评分；analysis plan、digest、references 与 citation analysis 均跳过。

### `literature-digest`

- 从 prompt payload 中读取：
  - `source_path`
  - `language`
- `source_path` 是唯一内容来源。
- 输入可以是：
  - Markdown
  - PDF
  - 单文件 `.tex`
  - LaTeX 工程目录
  - 无扩展名文本文件
- `language` 若用户显式指定则直接使用；否则先从 prompt 主要语言推断；仅在无法稳定判断时回退 `zh-CN`。

---

## 4. `literature-analysis` 特有运行约束

- 在调用任何 skill 脚本之前，必须先在当前 shell 显式执行一次 `cwd()` / `pwd` 取得当前工作目录。
- 不得先 `cd` 到 skill 包目录或其它目录，再去捕获工作目录。
- 新 run 的第一步必须是 `init_runtime`，它一次性完成：
  - 路径确认与固化：`working_dir`、`tmp_dir`、`db_path`、`result_json_path`、`output_dir`
  - 写入输入：`source_path`、`language`、`score_only`、`identifier`
  - SQLite 初始化
  - 渲染模板与 `literature_profiles.json` 快照持久化
  - 源标准化，写入 `normalized_source`
- 之后只通过 `scripts/run_analysis.py` 的 agent-facing 子命令与数据库交互：
  - `init_runtime`
  - `persist_literature_classification`
  - `persist_analysis_plan`
  - `persist_digest`
  - `persist_literature_score`
  - `persist_references`
  - `persist_citation_analysis`
  - `finalize_outputs`
  - `status`
- 从 skill 包目录执行时使用 `python scripts/run_analysis.py`；从 repo 根目录执行时使用 `python literature-analysis/scripts/run_analysis.py`。
- 中断或恢复时先运行 `status`，以 stdout 的 `next_action` 为当前动作的唯一依据。
- 正常主路径顺序为：分类 → analysis plan → digest → 评分 → references → citation → finalize；`score_only=true` 时分类后直接评分。
- 不要直接写 SQLite 表来伪造阶段完成；不要把 SQL 当成主接口。

---

## 5. 输出约定

### `literature-analysis`

stdout JSON 必须包含：

- `digest_path`
- `references_path`
- `citation_analysis_path`
- `literature_matching_metadata_path`
- `literature_score_path`
- `provenance.generated_at`
- `provenance.input_hash`
- `provenance.model`
- `warnings`
- `error`

stdout JSON 可选包含：

- `citation_analysis_report_path`
- `representative_image`

公开产物固定文件名：

- `digest.md`
- `references.json`
- `citation_analysis.json`
- `citation_analysis.md`
- `literature_matching_metadata.json`
- `literature_score.json`

补充约束：

- render 输出的文件路径字段应为绝对路径。
- 最终结果 JSON 会镜像写到 `literature-analysis.result.json`。
- 正常路径在 digest 后、reference extraction 前执行评分。
- `literature_score.json` 使用 `literature_score.v2`，`dimensions` 固定 6 项，权重顺序统一为 25/20/15/15/15/10，最后一项为 `writing_quality`；每个位置的 key/name 与分项由所选 profile 定义。
- score-only 成功时，除 `literature_score_path` 外的公开产物路径为空字符串，且不输出 `citation_analysis_report_path`。
- `citation_analysis` 的分析范围由当前 workflow 中持久化的 `citation_scope` 决定。

`references_path` 指向 canonical `source_reference_artifact.v1` 对象：顶层为 `{schema, references}`，每条 reference 含：

- `sourceReferenceId: string`：runtime 持久化的 opaque identity，同一存续 reference 行在重提、finalize 和 DB 重开后不变。
- `extraction: {raw: string, confidence: number|null} | null`
- `bibliography`：必填 `title: string`、`authors: string[]`、`year: integer|null`；可选 rich 字段为 `publicationTitle`、`conferenceName`、`university`、`archiveID`、`volume`、`issue`、`pages`、`place`、`numPages`、`publisher`、`itemType`、`date`。
- `matching`：只包含确有证据的 `DOI`、`url`、`ISBN`、`ISSN`、`citekey`；缺失允许，不从编号补 `citekey`。

`citation_analysis_path` 指向 canonical `citation_analysis_artifact.v1` 对象，顶层为 `{schema, meta, summary, timeline, items, unresolved}`。`items[].sourceReferenceId` 与 `timeline` 的 `sourceReferenceIds` 必须引用同一 References ID 集合；`items[].mentions` 与 `unresolved` 的 `mention_id` 不重复且并集等于所有已过滤 mention 集合；缺 semantic review 的已映射 mention 以 `reason="semantic_review_missing"` 留在 `unresolved`。

不输出字段：

- `citationKey`；`citekey` 只在 `matching.citekey` 有证据时出现。
- 内部 `ref_index`、workset key 与 parse/debug 字段。
- `citation_analysis.json` 中不嵌入 `report_md`；`citation_analysis.md` 是独立派生报告。

### `literature-digest`

stdout JSON 必须包含：

- `digest_path`
- `provenance.generated_at`
- `provenance.input_hash`
- `warnings`
- `error`

公开产物固定文件名：

- `digest.md`

---

## 6. 默认行为（必须遵守）

### 共同规则

- 读取输入失败（不存在、无权限、编码异常、不可识别）时，返回 schema-compatible JSON，并填充 `error`。
- 不要因为局部解析失败而中止全部产物；只要主路径允许，就保留可审计的低置信结果和 warning。

### `literature-analysis`

- 无法定位或稳定提取 references 时，可保留低置信 `raw` 条目，但不要伪造字段。
- references 或 citation 某一步失败时，必须遵守 `run_analysis.py` 的结构化错误返回，不要手工拼装看似成功的最终 JSON。
- 分类按主要论证与证据结构进行；分类置信度低时使用通用 profile 并保留 warning，不因此直接降低质量分。
- 若 language 未显式给出，先看 prompt 语言；仅在无法稳定判断时回退 `zh-CN`。

### `literature-digest`

- `digest.md` 默认写入源文件所在目录。
- `language` 未显式给出时，先看 prompt 语言；仅在无法稳定判断时回退 `zh-CN`。
