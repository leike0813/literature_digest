# Proposal

## Why

两个技能的摘要槽位及评分表以实验研究为中心，无法恰当概括和评价历史阐释、哲学论证、质性研究等文献。现有论文类型选择不改变评分指标，需要在写摘要和评分前确定研究范式。

## What Changes

- 从标准化正文自动识别学科标签和研究范式，支持量化实证、质性实证、历史／文本阐释、概念／规范论证、形式理论、综述综合、混合方法和通用八种预设。
- 两个技能根据同一套预设定义选择 digest 标题和内容要求，使用中性结构化槽位；低置信分类采用通用预设并记录 warning。
- 完整分析和 score-only 路径均先分类；SQLite 保存分类及预设快照，恢复及重分类遵守阶段依赖。
- **BREAKING**：评分产物采用 `literature_score.v2`，包含分类、rubric 标识和六个维度；八类均使用权重 25/20/15/15/15/10，维度名称与分项由各类预设定义，量化实证保留原有指标。
- **BREAKING**：内部 digest payload 使用 `tldr/focus/basis/analysis/limits` 槽位；公开产物文件名和 stdout 路径字段保持稳定。
- 预设数据集中维护，digest-only 获得生成的包内投影，两个技能保持独立安装。

## Capabilities

### New Capabilities

- `literature-classification`: 源文献的语义分类、八种预设、低置信处理及可独立分发的预设目录。

### Modified Capabilities

- `literature-analysis`: 完整分析和 score-only 的分类步骤、当前执行指令及评分上下文。
- `literature-digest`: 分类驱动的中性摘要槽位、多语言标题和独立渲染。
- `literature-scoring`: 分类驱动评分表、锁定分类的 review form、v2 评分产物。
- `sqlite-gated-skill-runtime`: 分类持久化、摘要渲染、阶段依赖和失效恢复。

## Impact

修改两个 skill 的指令、数据和模板，analysis runtime、评分 schema、digest-only CLI 和相关测试。新增标准库预设同步工具，不新增依赖或外部服务。评分消费者可复用六维布局，并按所选 rubric 的维度名称和分项读取结果；不同 rubric 的分数不默认可直接比较。
