# Proposal

## Why

聚合发布用开发源整包覆盖了未回流的 canonical References/Citation 和 matching metadata 修正，下游因此无法按公开契约入库和关联引文。修正必须进入开发源，并在真实发布入口阻止再次静默覆盖目标侧修改。

## What Changes

- **BREAKING**：开发源恢复 `source_reference_artifact.v1` 和 `citation_analysis_artifact.v1`，以持久化 opaque `sourceReferenceId` 关联 References、Citation 和 timeline；公开 Citation JSON 不含 `report_md`。
- 保留部分/空 citation semantic review 的 best-effort 行为，公开 unresolved 保留全部未消费 mention 证据。
- 将 JSON schema 用于实际渲染产物，恢复扁平 matching metadata 校验；在写入前校验跨产物身份与 mention 覆盖。
- 聚合仓两个发布入口共用回流 guard，检查目标侧相对上次发布的净变化；仅允许内容保留或精确 SHA 的显式回流审阅。
- 保留分类、八个 profile、profile digest 标题、六维 `literature_score.v2`、score-only 和非中英文六标题翻译。

## Capabilities

### New Capabilities

- `skill-publication`: 聚合 main 和独立 skill 分支的发布回流保护与精确目标审阅。

### Modified Capabilities

- `literature-analysis`: canonical 引用产物、身份生命周期、mention 保全与真实渲染产物校验。

## Impact

开发仓修改 literature-analysis runtime、schemas/templates、运行契约及相关行为回归。聚合仓 `/home/joshua/Workspace/Code/Skill/agent-skills` 修改 publish.sh/update-vendor.sh 并新增共享 guard 和离线测试；用户已授权跨仓范围。下游评分 v2 读取/展示适配不在此实施；不提交、不推送、不实际发布。
