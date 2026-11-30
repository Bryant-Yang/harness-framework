# 工作流（<PROJECT> Workflow）

> 作者：<AUTHOR>　最近更新：<YYYY-MM-DD>
>
> 本文是 <PROJECT> 的「开车手册」。每次任务开工前先翻这里：你处的场景需要先读哪份文档、必须守哪条红线、产出落在哪里、DoD 是什么。
>
> 顶层契约源仍是 [`../HARNESS.md`](../HARNESS.md) 与 [`SPEC.md`](SPEC.md)。控制闭环见 [`harness-controls.md`](harness-controls.md)。本文不复述规则，只做「按场景的索引 + 红线提醒」。

<!--
这是整套框架的核心齿轮：把「一堆契约文档」转成「可操作流程」。
场景数量按项目调（小项目 3–4 行即可）。每行必须答全 5 列。
-->

## 1. 典型场景

| # | 场景 | 先读哪份 | 必守红线（[`../HARNESS.md`](../HARNESS.md) §8） | 产出落在哪 | DoD |
| --- | --- | --- | --- | --- | --- |
| 1 | **新增 / 修改业务功能（用例级）** | [`SPEC.md`](SPEC.md) 对应用例 + 数据契约 | R<单一职责> R<命名> R<状态机> R<i18n> | 实现 + 单测 + 必要时新增用例编号 | 用例验收通过 + 关联里程碑 DoD 勾选 |
| 2 | **改动 <核心封装层> / 共享包** | [`../HARNESS.md`](../HARNESS.md) §4.x | R<反应性> R<禁止裸 import> R<资源清理> | `src/<封装层>/**` 或 `packages/*`，不反向依赖应用层 | mount/unmount 不泄漏 + 下游消费包 typecheck 与契约测试全绿 |
| 3 | **新增 / 改动 UI 组件** | [`../HARNESS.md`](../HARNESS.md) §4.x UI 段 | R<禁多 UI 库> R<UI 不耦合重依赖> R<文案接 t()> | `src/ui/<组件>/` | 无新增 UI 依赖，主题可切，a11y 焦点可见，涉及异步数据时加载/空/错/成功四态齐备且真实渲染页面无新增报错 |
| 4 | **对接外部 / 改通信契约** | 通信契约文档 + 对应 spec | R<消息走统一信封> R<origin 白名单> | `src/<通信层>/` + 类型 + 双向映射 | 新增动作同步契约文档 + ADR + 单测 |
| 5 | **加 / 改 / 删依赖** | [`deps-and-configs.md`](deps-and-configs.md) + [`adr/README.md`](adr/README.md) | R<禁旧依赖复活> R<禁第二套库> | `package.json`（lockfile 同步）+ 新 ADR | `install --frozen-lockfile` 无漂移 + ADR Accepted |
| 6 | **写一篇 ADR** | [`adr/_template.md`](adr/_template.md) | 「决策被推翻时新建而非编辑旧 ADR 正文」 | `docs/adr/NNNN-<kebab>.md` + 同步索引 | 评审通过、状态 Accepted、HARNESS 交叉引用 |
| 7 | **PR 评审** | 先看 `git diff --stat` + 改动涉及的 spec / 子系统 Owner Doc + [`../HARNESS.md`](../HARNESS.md) §8 启用红线 | 适用红线 | 触发条件与前后行为 + 实现 / 验收证据 | §5 适用检查、无无关格式化/重构夹带且审阅版本明确 |
| 8 | **业务填一张决议卡** | [`SPEC.md`](SPEC.md) 决议卡正文 | （业务侧无工程红线） | 在 SPEC 卡片中签名，工程同步 [`decisions/README.md`](decisions/README.md) | 状态 ⏳ → ✅ 后对应里程碑解锁 |
| 9 | **修复行为回归** | 报告的真实输入 + 实际运行路径的 Owner Doc | 适用红线 | 修复 + 可区分旧 / 新实现的检查 | 目标行为修复前失败、修复后通过；邻近情形不退化，限制明示 |

## 2. 红线速记

> 详见 [`../HARNESS.md`](../HARNESS.md) §8，编号严格对齐。这里只放一行速记，方便扫。

| § | 速记 |
| --- | --- |
| R1 | <一行速记> |
| R2 | <一行速记> |
| … | … |

## 3. Context Routing Contract

> 稳定入口保持不变；不同任务和阶段只载入相关事实，减少噪声。在平台规则与用户当前指令之下，项目事实 / Owner Doc > Skills > memory / 建议性上下文。

| 层级 / 会话目的 | 必载 | 按需 |
| --- | --- | --- |
| Always-on | [`../README.md`](../README.md)、本表、HARNESS §0.0 / §8 | 无 |
| 写新业务功能 | [`SPEC.md`](SPEC.md) 对应用例 | 通信契约（若涉及消息） |
| 改 <核心封装层> | [`../HARNESS.md`](../HARNESS.md) §4.x | 对应里程碑 |
| 改 UI 组件 | [`../HARNESS.md`](../HARNESS.md) §4.x UI 段 | 术语表相关词条 |
| 加 / 改依赖 | [`deps-and-configs.md`](deps-and-configs.md) | 上一篇相关 ADR |
| 起 ADR | [`adr/_template.md`](adr/_template.md) | 相关决议卡 |
| 评审 PR | [`../HARNESS.md`](../HARNESS.md) §8 + 改动涉及 spec | 里程碑 DoD |
| 处理重复失败 / 高严重度逃逸 | [`harness-controls.md`](harness-controls.md) Experience Promotion + 失败证据 | 相关 Guide / Sensor / ADR |
| Phase-loaded：准备 commit / release | [`git-commit-conventions.md`](git-commit-conventions.md) + 对应发布条件 | 回滚 / 运维文档 |
| 新成员 D1 | [`../README.md`](../README.md)、HARNESS §0/§8 | SPEC、术语表按学习目标加载 |

Routing Probe（可由 agent 自检，不新增用户动作）：场景是否命中；改动路径 / 系统边界是否有 Owner Doc；Closure Evidence 锚点是否可达。任一缺失或来源冲突时，先暴露缺口，不猜测或平均融合。

## 4. Self-correction 与 Experience Promotion

当前变更失败时：

1. 读取 Sensor 的编号、命中位置与修复方向；
2. 回到对应 Guide，修复当前变更；
3. 重跑同一 Sensor，直到通过；
4. 不得通过忽略规则、降低阈值或删除测试制造假绿。

先在既有任务 / PR 记录保留首个失败的类别与证据链接，不新增日常日志。同类失败至少两次，或一次高严重度逃逸时：把证据索引写入 [`harness-controls.md`](harness-controls.md)，先分类为项目事实、Candidate Skill、Gate、Sensor、普通代码或一次性记忆。单次普通失败只修当前问题。对自主经验晋级，Agent 先提出 Candidate；原失败回放、反例 / 非适用例、路由 smoke、Owner 批准和回滚条件齐备后才能晋级正式控制。已有针对该 Skill / 契约的明确维护授权不重复审批。状态、召回、A/B 与退役按 controls §7。

## 5. 提交前自查

按当前任务核对适用项；不适用项说明理由：

1. 涉及业务时，实际用例 / 公开行为验收条目已逐条对照、断言能证伪规则，且未覆盖项已如实标明未验证吗？
2. 已设里程碑的相关 DoD 达成了吗？
3. 启用的阻断红线通过，已批准历史 baseline 无新增违规吗？
4. CI 全绿了吗？
5. 涉及新动作 / 新依赖 / 新红线例外，我起 ADR 了吗？
6. 我的 commit message 符合 [`git-commit-conventions.md`](git-commit-conventions.md) 吗？
7. 相关 Sensor 已复验通过，关键 Behaviour 有独立证据或明确的人类验收吗？

### 5.1 运行路径与回归证明

先定位入口、配置 / 状态、调用方、转换与实际执行方；已有子系统 Owner Doc 按需读取。改变职责、接口、状态、路径、兼容或失败行为时，同一变更更新契约；纯内部重构不强制改文档。变更说明写触发条件、前后可观察行为和不变的邻近情形，链接实现与证据。

有行为回归风险的修复，使用真实输入或批准 fixture，在临时副本 / 自有 worktree 保留测试、回退目标实现，确认目标断言失败，恢复后通过；编译失败、依赖失败或跳过不算。不能安全回放时说明原因、替代证据和未验证范围，不降低既有门禁。搜索同类调用方、分支和派生值，按风险扩大检查，不固定要求所有任务全量测试。

### 5.2 证据与审阅版本

在既有任务 / PR / CI 记录检查对象（commit；未提交时为 base + 可追溯 diff / 快照）、命令、环境、结果 / 证据链接及审阅版本。高风险变更做独立审阅时只提供目标契约、diff 与验证输出，不附带实现会话的辩护历史。相关代码、契约、配置或输入变化后重新判断证据有效性，补受影响的验证和 review。实际存在平台 / 浏览器 / 语言差异时记录已覆盖与未覆盖组合；交叉编译、mock 与原生运行分别说明。

已授权合并时核对被审阅版本与合入版本，验证项目要求的整合结果；平台支持时使用 head 校验保护，新 head 的相关变化重新审阅。Git、合并、部署、发布仍各自需要对应授权。测试复用项目隔离工具，不读写真实用户配置 / 凭证；清理本次启动的进程和后台任务。
