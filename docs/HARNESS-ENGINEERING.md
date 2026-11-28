# Harness Engineering 上位模型

<!-- harness:boundary-sensor=producer-contract-consumer -->
<!-- harness:context-routing=progressive-and-probed -->
<!-- harness:experience-promotion=candidate-first -->
<!-- harness:runner-consumption=optional -->

> Harness Framework 2.5.0 将 Birgitta Böckeler 在 Martin Fowler 网站发表的
> [Harness engineering for coding agent users](https://martinfowler.com/articles/harness-engineering.html)
> 中提出的控制系统视角，落成一套轻量、可实例化的工程契约方法。
>
> 本文是方法说明，不是工具清单。框架仍坚持 docs-as-contract，不演变成重型平台。

## 1. 边界：我们建设的是用户侧 Outer Harness

模型与 coding agent 产品自身已经带有 system prompt、代码检索、工具调用和编排等内层 harness。
本框架关注更外层的用户 harness：团队针对自己的代码库、业务边界和风险建立的 Guides、Sensors
与治理流程。

```text
用户 Harness（本框架）
└── Coding Agent Harness（工具厂商提供）
    └── Model
```

## 2. Harness 不是规则包，而是控制闭环

```text
Guide 预先引导
  → Agent 产生变更
  → Sensor 检测偏差
  → Agent 自我修正
  → Sensor 再验证
  → 重复或高严重度逃逸形成 Candidate
  → Eval + Owner 决定是否升级 Guide / Sensor / Skill / Gate
```

- **Guides（feedforward）**：行动前提高首次做对的概率。
- **Sensors（feedback）**：行动后提供可定位、可修复、可复验的信号。
- **Self-correction**：当前变更内的修正循环。
- **Experience Promotion**：同类失败至少出现两次，或一次高严重度逃逸后，才把证据分类为 Candidate；自主候选未经评测和对应 Owner 授权不改正式控制；明确维护授权不重复请求。

只有 Guide，没有 Sensor，无法证明规则生效；只有 Sensor，没有 Guide，agent 会反复犯同一种错误。

### 2.1 Direction Contract：先冻结“向哪里”

控制闭环必须有明确方向，但不需要为此引入新的顶层文档。项目在 `HARNESS.md §0.0` 轻量记录：

- 当前基线与目标状态；
- 不变量和明确非目标；
- 关闭证据引用；
- 谁有权修改方向、接受风险或宣告完成。

这让 Codex Goal、Mission Driver 或普通人工任务使用同一套“完成”语义：依据 Closure Evidence，而不是 executor 自报。

### 2.2 Context Routing：只加载现在需要的

稳定入口仍是 `AGENTS.md → workflow 场景`。上下文按 `always-on / task-loaded / phase-loaded` 分层，Routing Probe 检查场景、改动路径 / 边界和关闭证据是否都有对应 Owner Doc。在平台规则与用户当前指令之下，项目事实 / Owner Doc > Skills > memory / 建议性上下文。冲突必须显式暴露。

这是文档路由契约，不要求另建检索服务、向量库或编排器。Monorepo 中根 `AGENTS.md` 负责全局方向与包级路由；子包 `packages/<pkg>/AGENTS.md` 仅按需声明本包命令与局部边界，不重复抄写根规则。

### 2.3 现行契约与历史记录分开

长周期演进时，不把历史推翻过程和当前规则混写在同一份文件里：`HARNESS.md`、模块文档和 `SPEC.md` 只写当前生效的行为与边界；“当年为什么这么改、哪篇取代哪篇”留在 `docs/adr/`；阶段性 MVP 规格验收后封存，不再跨版本回头打补丁。

## 3. 四个正交维度：审计视角，不是填表任务

四个维度用于审计 Harness 是否存在盲区、错配或过高成本，不要求每条控制都填满一张四维矩阵。项目落地时，Control Map 只记录行动所需的 Guide、Sensor / 人工确认、失败处置和 Owner；只有出现歧义时才追加执行类型、目标类别和生命周期注记。

| 维度 | 选项 | 要回答的问题 |
| --- | --- | --- |
| 方向 | Feedforward / Feedback | 它在行动前引导，还是行动后检测？ |
| 执行 | Computational / Inferential / Human | 它是确定性执行、模型判断，还是人类裁决？ |
| 目标 | Maintainability / Architecture Fitness / Behaviour | 它调节哪类质量？ |
| 时机 | 本地 / 提交门禁 / 集成后 / 持续健康 / 运行时 | 它在何时运行，成本与范围多大？ |

### 3.1 控制矩阵

| | Feedforward 前馈 | Feedback 反馈 |
| --- | --- | --- |
| Computational 计算型 | LSP、脚本、codemod、生成器 | 测试、lint、类型检查、结构分析 |
| Inferential 推理型 | AGENTS.md、Skills、原则、How-to | AI review、架构 review、LLM judge |

原则：**能计算的不要推理；无法可靠形式化的，不要伪装成确定性门禁。**

### 3.2 三种约束等级

| 等级 | 含义 | 处理方式 |
| --- | --- | --- |
| Deterministic Gate | 可以稳定、低误报地机械判断 | 违反必拦，并提供可修复报错 |
| Inferential Review Criterion | 需要语义和权衡判断 | 给出证据与建议，由 review 流程处理 |
| Human Acceptance Decision | 涉及业务意图、风险与责任 | 必须由明确责任人验收或批准 |

红线须可稳定机械判断；grep 的有限文本检测不等于语义保证。无法可靠形式化的判断仍很重要，应进入推理型 review criterion 或人类验收。

## 4. 三类调节目标与信任边界

### Maintainability Harness

当前最成熟。重复代码、复杂度、覆盖率、依赖方向和风格适合确定性检测；语义重复、暴力修复与过度设计只能概率性判断。

### Architecture Fitness Harness

把承重架构属性变成持续 fitness functions，例如模块边界、性能预算、可观察性和错误处理。ADR 解释“为什么”，Sensor 负责持续检查“是否仍成立”。

关键边界不能只分别证明两端“存在”。边界 Sensor 应验证完整链路：**producer 实际输出 → contract / transform → consumer 真实预期**。优先使用 contract test、集成测试、schema 校验，或针对路由和状态转换的确定性检查；无法稳定形式化时，明确降级为 Inferential Review Criterion 或 Human Acceptance Decision。只有项目存在具体且高影响的边界时才实例化这类 Sensor，不扩成通用 QA 清单。

### Behaviour Harness

当前最薄弱。Agent 解释需求、实现功能、再生成测试证明自己正确，不是独立证据。关键行为至少需要一种来源独立的验收依据：

- 人工批准的 fixtures；
- 既有 contract tests；
- 外部验收样例；
- 生产回放数据；
- 关键路径人工测试。

覆盖率和 mutation score 能评价测试强度，不能单独证明需求理解正确。

## 5. 反馈生命周期

```text
本地循环 → 提交门禁 → 人工 Review → 集成后检查 → 持续漂移 / 运行时反馈
  快、局部、便宜                                  慢、全局、昂贵
```

- 秒级确定性检查尽量左移到 agent 每轮修改之后。
- 全库架构分析、mutation testing、深度语义 review 放在更晚阶段。
- Dead code、依赖风险和覆盖质量属于持续漂移 Sensor。
- SLO、错误率、延迟和日志异常属于运行时 Sensor。
- 左移不是把所有生产验证搬到本地；执行时机必须匹配信号真实性与成本。

普通变更与 runner 使用相同的证据边界：先确认真实执行路径，行为修复保留旧 / 新实现的区分证据，验证和 review 对应实际版本。按风险扩大检查并记录环境覆盖，相关变化后重验受影响部分。具体方法及可选子系统模板见 [变更验证指南](change-verification.md)；不新增运行时编排或日常台账。

## 6. Harnessability

Harnessability 是代码库“能否被清晰引导、可靠检测、低歧义修正”的程度。审计至少检查：

- 类型和编译反馈是否可靠；
- 模块边界是否可表达、可检查；
- 测试是否可隔离、可重复；
- 关键行为是否有独立验收证据；
- 运行日志是否足以诊断；
- 历史债是否能建立 baseline，只拦新增。

Legacy 项目建议按 `观察 → baseline → 只拦新增 → 逐步收紧` 演进，不追求第一天全绿。

## 7. Harness Templates：结构 × 技术栈 × 控制

成熟组织常见的服务拓扑可以沉淀为 Harness Template：不仅提供代码骨架，还把结构、技术栈、Guides 和 Sensors 一起打包。例如“Node 数据看板”“JVM CRUD 服务”“Go 事件处理器”应拥有不同的边界、门禁和反馈预算。

模板不是强迫所有项目一致，而是给 80% 常见拓扑一个经过验证的起点。实例化后必须记录来源版本、本地事实差异和升级策略；上游更新不能自动覆盖项目决策。

```text
Structure + Tech Stack + Guides + Sensors → Harness Template → Project Instance
```

## 8. Harness 也需要被治理

- Guide 与 Sensor 必须保持一致，避免一个要求 A、另一个奖励 B。
- Sensor 从不触发，既可能代表高质量，也可能代表检测失效；必须用负向探针校准。
- 指标会产生 Goodhart 风险，门禁通过不等于系统更好。
- 模板实例会与上游漂移，必须记录版本并走人工审查的升级协议；维护或升级时可用 `scripts/audit-project.py` 检查版本落后、`|| true` 假绿门禁、红线编号对齐和 ADR 索引遗漏。
- 已经被类型、接口或阻断门禁全仓挡死且历史债清零的规则，顺手从常驻文档正文删掉重复叮嘱，只留门禁表项。
- 已接入项目修改 Harness 时按影响范围同步唯一事实源、引用与配套控制，并最小复验；不重跑完整实例化，也不触碰无关控制。
- 高影响 harness 变更提供失败样例和影响面，核对对应授权；已有明确维护授权不重复求批准。
- Harness 的目标不是消灭人，而是把人的注意力留给业务意图、例外、风险和责任判断。

## 9. Experience Promotion：Harness 如何安全地长出 Skill

真正的自生长不是自动堆 Skill，而是把失败证据经过分类、评测和批准后晋级：

```text
失败 / 人工纠正 / 审计漏检
→ 修复当前任务
→ 重复或高严重度逃逸
→ Evidence Packet
→ 分类与 Candidate
→ 原失败回放、反例 / 非适用例、路由 smoke
→ Owner 批准
→ 发布、观察、回滚
```

项目事实进入 SPEC / ADR，复用工作方法才进入 Candidate Skill；机械可拒模式进入 Gate，语义漏检进入 Sensor，重试 / 状态 / 幂等问题进入普通代码。优先按从硬到软选落点：改接口/结构消除错法 → 类型/Schema 锁死 → 阻断 Gate（配 baseline） → 测试/Sensor → 文档提醒排最后。Candidate 至少携带来源证据、适用 / 不适用范围、触发条件、正反例、目标输出、Owner、版本和回滚条件；单项目经验在至少两个独立仓库验证前不升入个人全局技能。

首个普通失败引用既有任务 / PR 的类别与证据，不新增日常日志。重复按同根因的独立事件计算。达到触发条件后才建立薄索引和主题条目，使用稳定 ID 与 candidate → evaluated → active → retired 状态；按场景召回并只在一个正式事实源维护规则。自主候选须评测及对应授权；已明确维护授权直接实现并验证。Skill 用同条件有 / 无 Skill 评测，确定性 Gate 回放不代表模型收益。失效或成本过高时退役并保留替代关系。完整方法及真实回放见 [经验学习协议](experience-learning.md)。

## 10. Runner 是消费者，不是 Harness 本体

只有检测到 Codex Goal、Mission Driver 等 runner 时，项目才补可选 Runner Consumption Contract：

- 输入目标、范围、非目标、Guides、Sensors、关闭证据、权限、预算与停止 / 升级条件；
- 输出状态、证据、失败 Sensor、下一动作、外部副作用与审计记录；证据绑定输入、代码与契约版本，相关变更后重新验收；结果未知的外部操作先查询状态 / 幂等键，避免盲目重复；
- runner 不拥有项目事实，不得静默弱化控制，也不能把 fresh session 或 verifier 自报冒充来源独立验收。

本框架不实现 runner、Flow DSL、任务恢复或模型编排；它只规定 runner 进入项目后必须消费和返回什么。

落地载体见 [`../templates/docs/harness-controls.template.md`](../templates/docs/harness-controls.template.md)。
