# literature_digest

本仓库包含两个可独立安装的 skill：

| Skill | 用途 | 公开产物 |
| --- | --- | --- |
| `literature-analysis` | 源文献分类、完整论文分析、评分、references 与 citation analysis | `digest.md`、`references.json`、`citation_analysis.json`、`citation_analysis.md`、`literature_matching_metadata.json`、`literature_score.json` |
| `literature-digest` | 分类驱动的 digest-only 生成 | `digest.md` |

## 输入

两个 skill 都从 prompt payload 读取 `source_path` 与 `language`。`source_path` 是唯一内容来源，支持：

- Markdown / UTF-8 plain text
- PDF
- 单文件 `.tex`
- LaTeX 工程目录
- 无扩展名文本文件

格式按文件内容与目录结构探测。显式 `language` 直接使用；否则从 prompt 主语言推断，无法稳定判断时回退 `zh-CN`。

`literature-analysis` 另读取可选 `score_only` 与 `identifier`。`score_only=true` 时完成 source normalization、文献分类和评分，跳过 plan、digest、references 与 citation analysis。`identifier` 支持 DOI 或 arXiv，只用于精确公开 bibliography 查询。

## literature-analysis

在 skill 目录执行：

```bash
pwd
python scripts/run_analysis.py init_runtime \
  --source-path "/abs/path/paper.md" \
  --language "zh-CN"
```

在 repo 根目录执行时使用 `python literature-analysis/scripts/run_analysis.py`。

`init_runtime` 固化运行路径、初始化 SQLite、持久化模板与 profile catalogue 快照，并标准化源文献。正常主路径：

1. `persist_literature_classification`
2. `persist_analysis_plan`
3. `persist_digest`
4. `persist_literature_score`
5. `persist_references`
6. `persist_citation_analysis`
7. final render；必要时用 `finalize_outputs` 恢复

`status` 根据当前 SQLite 状态返回 `next_action`。分类支持八个 profile：`quantitative_empirical`、`qualitative_empirical`、`interpretive_historical`、`conceptual_normative`、`formal_theoretical`、`review_synthesis`、`mixed_methods`、`general`。低置信分类使用 effective `general` 并记录 warning。

- 公开 stdout 只输出一个 JSON 对象，路径字段固定为 `digest_path`、`references_path`、`citation_analysis_path`、`literature_matching_metadata_path`、`literature_score_path`，并包含 provenance、warnings 与 error。评分产物使用 `literature_score.v2`，`dimensions` 固定 6 项，权重顺序统一为 25/20/15/15/15/10，最后一项为 `writing_quality`；key/name 和分项按所选 profile 定义，数组位置不代表跨 profile 同义。

## literature-digest

digest-only 路径分两步执行：

```bash
python scripts/run_digest.py --mode normalize \
  --source-path "/abs/path/paper.md"

python scripts/run_digest.py --mode render \
  --source-path "/abs/path/paper.md" \
  --language "zh-CN" \
  --payload-file "/tmp/digest_payload.json"
```

该 skill 只生成源文件所在目录的 `digest.md`，不执行评分、references 或 citation analysis。其 profile 定义来自包内 `literature-digest/assets/literature_profiles.json`，可独立安装运行。

## 文档入口

- 完整分析执行契约：[literature-analysis/SKILL.md](literature-analysis/SKILL.md)
- digest-only 执行契约：[literature-digest/SKILL.md](literature-digest/SKILL.md)
- 开发与运行架构：[docs/dev_paper_digest_skill.md](docs/dev_paper_digest_skill.md)
