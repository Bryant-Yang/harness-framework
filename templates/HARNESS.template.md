# <PROJECT> 工程契约（HARNESS）

> 作者：<AUTHOR>　最近更新：<YYYY-MM-DD>　Harness Framework：2.7.0（来源 commit：<sha>）
>
> 这是 **工程侧的契约文档**：北极星原则、技术栈、目录结构、红线、决策入口。配套 [`docs/SPEC.md`](docs/SPEC.md)（业务规格）与 [`docs/workflow.md`](docs/workflow.md)（按场景的工作流）。
>
> 业务 / 产品同事请直接看 SPEC.md；本文是写代码、改架构、合 PR 的钢印。

<!--
占位符清单：<PROJECT> <AUTHOR> <MISSION> 技术栈表 目录树 红线条目 性能预算。
红线必须可稳定机械判断；grep 仅检测文本模式，语法 / 语义保证采用 AST / lint / 结构测试并说明边界。
-->

## 文档地图

| 你要做什么 | 直接读 |
| --- | --- |
| 了解全貌 | [`README.md`](README.md) → [`docs/workflow.md`](docs/workflow.md) |
| 看用例（业务） | [`docs/SPEC.md`](docs/SPEC.md) |
| 看依赖与配置 | [`docs/deps-and-configs.md`](docs/deps-and-configs.md) |
| 看里程碑 / DoD | [`docs/roadmap.md`](docs/roadmap.md) |
| 起决策 | [`docs/adr/README.md`](docs/adr/README.md) |
| 业务决议 | [`docs/decisions/README.md`](docs/decisions/README.md) |
| 看 Guide / Sensor / Experience Promotion 闭环 | [`docs/harness-controls.md`](docs/harness-controls.md) |

---

## 0.0 项目使命（不可让步）

<用 2–4 句写清「完工口径」是什么——不是模糊愿景，而是可验收的终态。如果项目是替换/迁移型，写清「旧依赖在何处被删除、CI 如何守门防回归」。>

这条使命在任何阶段优先级 > 单个新功能优先级。

> 示例（dw_gis3d）：使命是彻底替代 HT 商业库——能力对等 + 接口透明 + 依赖卸载，终态组织内不再有任何 HT 运行时与 license 占用。

### Direction Contract

> 保持短小；引用已有 SPEC / roadmap / ADR / Sensor，不在这里复制计划。普通任务仍按 `docs/workflow.md` 进入。

- **当前基线**：<现有能力、历史债 baseline 或来源 commit>。
- **目标状态**：<可以被外部证据验收的终态>。
- **不变量 / 非目标**：<绝不能退化什么；本阶段明确不做什么>。
- **Closure Evidence**：<SPEC 用例 / 测试 / 外部 fixture / 人工签收锚点>。
- **Change Authority**：<谁可改方向、接受例外或宣告完成>。

## 0. 北极星原则

> 项目级价值排序。两个做法冲突时用它裁决。建议 5–7 条。

| 原则 | 解释 |
| --- | --- |
| 单一来源 | 一种坐标系、一种时间格式、一种事件总线、一种 i18n。不并存多套方案。 |
| 边界先行 | 先定层间契约，再写实现。 |
| 可测胜过可看 | 核心逻辑必须有单测；UI 用集成测试覆盖关键路径。 |
| 职责优先于行数 | 文件 > <N> 行默认只触发职责与变更热度审查。反复膨胀时可在 §8 启用分级阈值，限制新超限和存量超限文件继续增长。按职责拆分，避免为达标切碎代码。 |
| 显式状态机 | 复杂交互以 FSM 表达，禁止散落布尔标志。 |
| 性能预算 | 关键指标有明确上限，不达标即未完成。 |

## 1. 技术栈与版本基线

| 类别 | 选型 |
| --- | --- |
| 框架 | <...> |
| 语言 | <...> |
| 构建 | <...> |
| 状态 | <...> |
| 测试 | <...> |
| Lint | <...> |
| 包管理 | <...> |

**不允许的依赖**：<列出明确拉黑的库，包括「同类第二套」与被替换的旧库>。

## 2. 目录结构

```text
<PROJECT>/
├── HARNESS.md
├── README.md
├── docs/
└── <单包填 src/；Monorepo 填 apps/ 与 packages/ 并标明单向依赖>
```

**约束（违反即驳回）：**

- <分层或包间单向依赖约束，例如共享包禁止反向依赖应用包，跨包只走公开导出入口>
- <哪一层不准依赖哪一层>

## 3. 工程规范

脚本、Lint 配置、Prettier、Git/提交规范、CI 阶段、依赖与配置模板：见 [`docs/deps-and-configs.md`](docs/deps-and-configs.md)。

提交侧硬约束：

- `git add` 必须显式列出文件，禁止 `git add .` / `git add -A`；
- Commit message 走 Conventional Commits；
- 单 PR 改动行数 > <M> 视为拆分信号；
- CI 必走 `<CI_CMD>`，缺一不合。

## 4. 技术架构

### 4.1 分层模型

```
<画出层间单向依赖箭头>
```

任何反向依赖在 PR 中视为架构违规。

### 4.2 ~ 4.N 各层封装规范

<逐层写关键约束：入口工厂、禁止的写法、必须走的统一入口、反应性/资源清理红线等。每层一小节。>

### 4.x 错误处理与可观测性

边界错误写明失败操作、对象和实际状态，例如 `load order: session not found`。只写 `session must exist` 无法区分缺参和查询未命中。诊断可保留有意义的期望值与实测值，避免泄露令牌和个人数据。默认由 Review 判断，禁词正则不作通用门禁。

<异步初始化必须 try/catch + 统一 notify；自定义 DomainError；统一日志入口；关键交互打点。>

## 5. 数据契约与配置入口

跨模块数据结构、消息信封、配置项与依赖白/黑名单不在本文重复维护：

- 数据契约见 [`docs/data-contracts.md`](docs/data-contracts.md)；
- 依赖与配置见 [`docs/deps-and-configs.md`](docs/deps-and-configs.md)（多包项目按包隔离公开配置与敏感配置，不共用同一环境变量文件）。

本文与模块契约只写当前生效规则；修改契约时同步更新调用方、测试和必要 ADR，不在正文中堆叠历史推翻过程。

## 6. 质量门禁

CI 与本地提交前检查按同一顺序执行（多包项目按影响面执行；修改共享包必须连带验证直接消费它的下游包）：

```text
redlines → typecheck → lint → test → build
```

远端 CI 尚未接线或多客户端协作时，同步挂载 `.githooks/`（`pre-commit` + `commit-msg`）。任何阶段失败都视为未完成；规定验证环境不可用时如实报告未运行，不得私搭假环境或用 `--no-verify` 绕过门禁。

完整控制闭环见 [`docs/harness-controls.md`](docs/harness-controls.md)：硬门禁只登记可稳定机械判断的约束；语义与权衡进入 Inferential Review；业务意图与风险由明确责任人验收。

## 7. 测试策略

| 层级 | 工具 | 环境 |
| --- | --- | --- |
| 单测 | <...> | <...> |
| 组件 | <...> | <...> |
| 集成 | <...> | <...> |
| E2E | <...> | <...> |

**约束：**

- <环境陷阱，例如「不允许用 jsdom 测 WebGL，会假性绿」>
- 测试不允许从公网拉数据；走本地 fixtures。
- 批准夹具只读。需要写入时使用临时副本，必要时在原测试前后比对指定目录。更新批准样本走独立审阅。
- 资源在 `beforeEach` setup、`afterEach` 销毁，验证 mount/unmount 不泄漏。
- 偶发失败（flaky）按失败查根因，禁止靠调大 retries 或 skip 掩盖，“重跑一次过了”不算通过。
- 异步与页面测试禁止硬等待（`sleep` / `waitForTimeout`），只等待明确的状态或元素条件。
- 涉及时钟、时区或本地日期的逻辑显式注入时钟 / 时区，不依赖运行环境的隐式默认时区或 UTC 截断。
- 共享数据 / 状态下的测试只断言本用例自身的副作用（如记录存在、消失或相对顺序），不依赖全局计数。
- 关键 Behaviour 必须有至少一种独立证据来源；当前实现 agent 新生成的测试不能成为唯一验收证据。
- 按风险选用真实用户路径冒烟、不变量的生成式反例或迁移前后同输入差分。复用项目命令，只在需要时保留复现输入、随机种子或批准的预期差异。

## 8. 红线（违反必驳回）

> **强制规则**：每条红线**必须**填满「守门命令」列——对应项目实际脚本或配置中的那一行
> grep / lint / commitlint。**填不出守门命令的不准当红线**，降级到北极星原则或普通规范。
> 违反不讨论例外，直接 reject。宁少勿滥：几条真红线胜过几十条没人查的红线。

| # | 红线 | 守门命令（对应项目实际脚本 / 配置） | 谁拦 |
| --- | --- | --- | --- |
| R1 | 禁止类型逃逸（`as any` / `as unknown as`） | `check "R1" ... '\bas any\b\|as unknown as'` + eslint `no-explicit-any` | grep + lint |
| R2 | 不允许同时引入第二套 <UI/状态/网络> 库 | `no-restricted-imports` regex 禁 `<lib-a>\|<lib-b>` | lint |
| R3 | 已批准入口范围内禁止旧依赖引用 | 项目 AST / 依赖扫描；静态 import 子集用 `no-restricted-imports` 禁 `^<legacy>` | lint / 结构测试 |
| R4 | 业务层禁止裸 import <重依赖>（多包项目共享包禁止反向依赖应用层） | `no-restricted-imports` / `check "R4"` | lint / grep |
| R5 | 关键模块覆盖率达到项目阈值（不等同逐段新代码必有单测） | CI `pnpm test` + coverage 阈值 | CI |
| R6 | commit 必走 Conventional Commits | `.githooks/commit-msg` + CI `commitlint` | commit-msg + CI |
| R7 | <项目特有红线，例如「文案必须接 t()」> | `check "R7" ... '<grep 模式>'` | grep |

> **每加一条红线，先问「谁来查、用什么命令查」。** 答不上来就不是红线。
> 配套守门实现的位置与运行时机登记在 [`docs/harness-controls.md`](docs/harness-controls.md)，不保留未复制的框架资源链接。
> 写不出机械命令不代表不重要：语义约束登记为 `docs/harness-controls.md` 的 Inferential Review Criterion，业务与风险登记为 Human Acceptance Decision。

## 9. 决策记录（ADR）

每个重大决定写一篇 ADR，模板见 [`docs/adr/_template.md`](docs/adr/_template.md)，索引见 [`docs/adr/README.md`](docs/adr/README.md)。ADR 正文一经合入只能通过新 ADR（标记 `Supersedes`）修订；不允许直接编辑旧 ADR 正文。ADR 索引可更新状态与交叉引用；同一领域多次替代后将合并后的现行规则更新回本文或对应模块文档，阶段性 MVP 规格验收后封存不回改。Accepted ADR 仅在其决策领域生效；最新日期不能覆盖不相关工程决策或业务规格。

## 10. Harness 控制闭环

控制台账见 [`docs/harness-controls.md`](docs/harness-controls.md)。至少维护：

- 三类目标的覆盖边界与明确不保证项；
- 重要目标的 Guide、Sensor / 人工确认、失败处置和 Owner；疑难项才追加类型与生命周期；
- 指向 `SPEC.md` 中关键 Behaviour 独立验收证据的引用；
- 达到触发条件后才建立、经评测与 Owner 批准的 Experience Candidate；
- Legacy baseline 与模板升级记录。

## 11. 入门 Checklist（新成员第一周）

- [ ] 通读本文 §0.0 → §10，使命能用一句话复述
- [ ] 阅读启动期关键 ADR
- [ ] 跑通 `<本地 dev / test / build 命令>`
- [ ] 提交一个不超过 100 行的 PR（修文档 / 加单测 / 修类型）熟悉流程

---

*本文是动态合约。授权范围内更新当前契约；重大决策追加 ADR，保留历史正文并同步有效决策。*
