# Design

## Context

动机见 proposal。Analysis 使用 SQLite、动作 receipts 和 runtime renderer；digest-only 使用 normalize/render 两种 CLI 模式。评分计算已按 rubric 遍历，但公开 schema 强制六维，digest 则在校验、数据库和模板中重复固定 STEM 槽位。

## Goals / Non-Goals

保证分类、大纲和评分使用一致的源文献与预设；支持独立安装、恢复和后台非交互运行。不增加外部模型 API、自动关键词分类、跨 rubric 排名、用户配置系统或 v1 兼容适配层。

## Decisions

1. **一份目录，包内投影。** Analysis 的 assets/literature_profiles.json 为定义真源；共享维度只定义一次，各 profile 引用维度和权重。同步工具生成 digest-only 的摘要投影，--check 只读校验。不采用跨 skill runtime import，以保留独立分发。
2. **LLM 分类，脚本校验。** 分类字段为 disciplines、profile_id、confidence、reason。学科为短标签数组；profile 为八种固定研究范式。low confidence 采用 general，保留依据和 warning。分类置信度与评分置信度相互独立。
3. **新增独立分类动作。** init_runtime 后进入 persist_literature_classification。SQLite 新增单行分类表，包含分类、选中 profile、resolved rubric JSON；初始化保存目录快照路径。分类动作完成后，正常路径进入 plan，score-only 进入 scoring。status 和实际动作都阻止跳过分类。
4. **按真实依赖失效。** 相同分类及定义重复提交不重置状态；源归一化或分类改变清理依赖结果及 receipts/registry，回到相应起点。旧数据库缺少分类时由 status 请求分类。评分 form identity 包含源、rubric 和分类，防止复用旧 draft。
5. **中性槽位，profile 拥有语义。** 固定 tldr.paragraphs 和 focus/basis/analysis/limits.items；由 profile 定义后四者标题及写作要求。保留 section_summaries、代表图规则、信息密度与覆盖检查。渲染上下文包含由 profile 派生的 digest_sections，模板只遍历内容。非 zh/en 提交六标题的 heading_translations，保留模板覆盖。
6. **复用评分引擎，统一六维结构。** 八类均为六维，权重依次为 .25/.20/.15/.15/.15/.10，末维为共享 writing_quality。量化指标完整保留；其余类别拆分既有复合维度，每个原分项恰好保留一次。qualitative、interpretive、conceptual、mixed 将贡献与边界分开；formal 将既有成果定位与新增理论价值分开；review 将脉络梳理与缺口识别分开；general 将可追踪性与局限分开。专属分项满分仍为 5，维度可含一个或多个分项。v2 使用 literature_classification 和 rubric_id，公开 schema 约束六项，名称、分项与权重按选中 rubric 校验，维持 evidence、N/A、confidence、舍入算法。N/A 维度仍保留，分数和置信度为 null、有效权重为零。

## Risks / Trade-offs

- 初始人文社科权重未经过真实样本校准 → 保留清晰 rubric 标识和理由，人工检查代表样例，不声称跨类可比。
- 内部槽位及评分公开版本变化 → 更新全部仓库调用方、fixtures、schema 和指南；stdout 路径及产物名保持稳定。
- 新增类别定义可能漂移 → 单一目录、生成投影和只读同步检查。
- 重分类残留旧完成状态 → 在实际动作与最终渲染校验分类，并测试失效和恢复。

## Migration Plan

先完成目录和投影，再接入分类与渲染，最后升级评分及调用方。恢复已有数据库时先分类并重新生成依赖结果，不把缺失分类当作量化。既有 v1 导出文件不原地转换；新执行输出 v2。无需新增依赖或变更 Git 历史。
