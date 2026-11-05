# Development Guide: literature-analysis And literature-digest

本仓库包含两个 skill：`literature-analysis` 是 SQLite runtime 驱动的完整分析路径，`literature-digest` 是独立的 digest-only 生成路径。两者共享同一套 profile 语义，但不共享 runtime 代码。

## Repository Layout

```
literature-analysis/
  SKILL.md                     agent-facing 主路径契约
  references/                  阶段指南（source/plan、digest、scoring、references、citation、finalization）
  scripts/run_analysis.py      唯一 CLI 入口
  scripts/analysis_runtime/    runtime 实现
  assets/                      templates、render schemas、profile catalogue、input/output schema
literature-digest/
  SKILL.md                     digest-only 主路径契约
  scripts/run_digest.py        normalize / render 两段式 CLI
  assets/                      templates、profile projection
scripts/sync_literature_profiles.py   profile catalogue 投影与校验
```

## literature-analysis Runtime

### CLI

```bash
python scripts/run_analysis.py init_runtime --source-path <path> --language <lang> [--score-only]
python scripts/run_analysis.py persist_literature_classification --db-path <db> --payload-file <file>
python scripts/run_analysis.py persist_analysis_plan --db-path <db> --payload-file <file>
python scripts/run_analysis.py persist_digest --db-path <db> --payload-file <file>
python scripts/run_analysis.py persist_literature_score --db-path <db> [--payload-file <file>]
python scripts/run_analysis.py persist_references --db-path <db> [--payload-file <file>]
python scripts/run_analysis.py persist_citation_analysis --db-path <db> [--payload-file <file>]
python scripts/run_analysis.py finalize_outputs --db-path <db>
python scripts/run_analysis.py status --db-path <db>
```

从 repo 根目录调用时使用 `python literature-analysis/scripts/run_analysis.py`。首个脚本调用前先执行 `pwd`。

### Modules

- `runtime.py`：运行路径固化、DB bootstrap、模板与 profile catalogue 快照、source normalization 入口。
- `runtime_db.py`：SQLite schema、表级持久化、render context 构建、artifact registry。
- `stages.py`：agent-facing 阶段封装与模式约束。
- `profiles.py`：classification 校验、有效 profile 选择、rubric resolution、digest headings。
- `scoring.py`：review form 生成与校验、evidence 定位、N/A 归一化、聚合计算与 score 渲染。
- `references.py` / `citations.py`：reference 与 citation 的确定性预处理、workset 与语义持久化。
- `deterministic_core.py`：payload 校验与渲染辅助。
- `gate_contract.py`：`status` 的 `next_action`、prerequisites、instruction refs 与 payload shape。

### SQLite As Process Truth

DB 位于 `<working_dir>/.literature_analysis_tmp/literature_analysis.db`。关键表：

- `runtime_inputs`、`source_documents`、`workflow_state`：固化输入、normalized source 与当前动作。
- `action_receipts`：已完成动作；`artifact_registry`：已登记公开产物。
- `outline_nodes`、`section_scopes`、`literature_matching_metadata`：analysis plan 结果。
- `literature_classification`：单行状态，保存 classification、有效 profile、resolved rubric 与 source-hash 快照。
- `digest_slots`、`digest_section_summaries`、`literature_score`：digest 与评分语义结果。
- `reference_*`、`citation_*`：reference/citation workset、review 与语义结果。
- `runtime_warnings`、`runtime_errors`：可审计的 warning 与结构化错误。

中间 JSON/Markdown 是审阅副产物，不是过程真源。

### Classification And Profile Snapshot

`init_runtime` 把包内 `assets/literature_profiles.json` 复制成 runtime catalogue snapshot，并记录 `literature_profiles_path`。classification 阶段：

- 校验 `disciplines`、`profile_id`、`confidence`、`reason`。
- `confidence=low` 时 effective profile 为 `general` 并记录 warning。
- 把 effective profile 与 resolved rubric 写入 `literature_classification`。
- 写 `scoring_rubric_path` 作为审计镜像；评分表单与渲染读取 SQLite `literature_classification` 里的 rubric 快照。

相同分类重复提交幂等；分类或 source 变化会清理依赖表、receipts 与 artifact registry，再按运行模式回到 plan 或 scoring。

### Workflow Order

`status` 是当前动作的依据：

```
init_runtime
  -> persist_literature_classification
     -> persist_analysis_plan      (normal mode)
        -> persist_digest
           -> persist_literature_score
              -> persist_references
                 -> persist_citation_analysis
                    -> final render
```

`score_only=true` 时 classification 之后直接 `persist_literature_score`。classification 是所有后续动作的前置条件，status 与实际 stage 都会阻止跳过。

### Rendering

- 模板：`assets/templates/`。`references.json` 与 `citation_analysis.json` 的模板渲染 canonical artifact 对象，并对渲染后的实际 JSON 使用 `assets/render_schemas/` 中的 artifact schema 校验；Markdown 模板使用 context schema。
- `references.json` 是 `source_reference_artifact.v1`（`{schema, references}`，每项含 `sourceReferenceId`、`extraction`、`bibliography`、`matching`）；`citation_analysis.json` 是 `citation_analysis_artifact.v1`（`{schema, meta, summary, timeline, items, unresolved}`），其 item/timeline ID 引用 References 的 `sourceReferenceId`。`citation_analysis.md` 从 Citation DB 内容独立派生，不嵌入 canonical JSON。
- digest context 含 `digest_slots`、`digest_sections`、`section_summaries` 与固定标题；标题来自 persisted profile，非 zh/en 语言使用 `digest_heading_translations`。
- score context 来自 `literature_score` 与 SQLite rubric snapshot，产物 schema 为 `literature_score.v2`；`dimensions` 固定 6 项，权重顺序统一为 25/20/15/15/15/10，最后一项为 `writing_quality`。
- 渲染后完成 schema、跨产物 ID、mention 覆盖校验，登记 `artifact_registry`，并把 stdout JSON 镜像写入 `result_json_path`。

## literature-digest Runtime

```bash
python scripts/run_digest.py --mode normalize --source-path <path>
python scripts/run_digest.py --mode render --source-path <path> --language <lang> --payload-file <file>
```

- normalize 负责输入探测、PDF/LaTeX 标准化与 input hash。
- render 负责 classification 校验、profile 选择、标题选择、模板渲染与写出 `digest.md`。
- 脚本不生成摘要，不做关键词分类，不调用外部模型 API。
- profile 定义来自包内 `literature-digest/assets/literature_profiles.json`，该 skill 单独安装时即可运行。

### Profile Catalogue And Projection

- canonical catalogue 是 `literature-analysis/assets/literature_profiles.json`，定义八个 profile 的描述、digest headings、每个 profile 的固定六维 rubric 与统一权重。digest-only 使用其投影：

```bash
python scripts/sync_literature_profiles.py --check
```

`--check` 只比较语义 JSON 并在漂移时返回非零，不写文件；不带参数则重新生成投影。

## Output Contracts

literature-analysis 成功 stdout：`digest_path`、`references_path`、`citation_analysis_path`、`literature_matching_metadata_path`、`literature_score_path`、provenance、warnings、error；可选 `citation_analysis_report_path` 与 `representative_image`。

literature-digest 成功 stdout：`digest_path`、provenance、warnings、error。

两者的公开产物路径都必须是绝对路径；固定文件名保持稳定。

## Change Checklist

改动阶段或公开结构时同步更新：

- `SKILL.md` 主路径与对应 `references/` 指南。
- `assets/templates/` 与 `assets/render_schemas/`。
- profile catalogue 与 digest-only 投影（运行 `--check`）。
- 相关测试。
