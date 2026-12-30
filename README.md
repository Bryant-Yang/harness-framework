# Harness Framework 2.7.0 —— 可验证的工程契约

> 作者：Bryant Yang
>
> 这是一套从 `dw_gis3d` 工程沉淀出来的**通用工程契约框架**，与具体技术栈无关。
> 它解决一个问题：**让任何 AI 编码 agent 进场即知道「这是什么项目、不能碰什么、产出落在哪、提交前必跑什么」；做完后还能被 Sensor 检测、自我修正，并把重复失败反馈到下一版契约。**

> **读者是 agent,不是人。** Claude Code / Codex / Cursor / Gemini CLI / Google 反重力 Antigravity 等各家工具找的入口文件名不同(`CLAUDE.md` / `AGENTS.md` / `GEMINI.md` …)。本框架以 `AGENTS.md` 为**唯一项目入口**(已是 Linux 基金会主推的开放标准,20+ 工具原生读取),其余工具用**薄指针文件**指回它——见下方「机制 0」。

---

## 2.7 升级了什么

日常仍从 `AGENTS.md → workflow` 进入，沿用项目的验证命令。minimal 保持四份模板，不增加日常必填项、服务或第三方依赖。已接入项目只合并受影响的部分。

| 遇到的情况 | 接入方式 |
| --- | --- |
| 单个文件反复膨胀 | 默认按职责审查。可选[行数门禁](templates/enforcement/README.md#可选架构门禁)区分生产和测试，拦截新超限和存量超限文件继续增长 |
| 测试写回了批准样本 | 可选[夹具检查](templates/enforcement/README.md#可选架构门禁)在同一次测试前后比较指定目录的文件清单和 SHA-256 |
| Agent 收到失败后无从定位 | 门禁以 `Violation / Fix / See` 报告现场、修复动作和契约位置 |
| 边界错误只说预期 | [错误处理规范](templates/HARNESS.template.md)要求写出观察到的状态，由 Review 判断，默认不设禁词表 |

## 2.6 的验证机制

| 遇到的情况 | 接入方式 |
| --- | --- |
| 改动也修改了检查规则或历史基线 | [CI 模板](templates/enforcement/README.md)比较受保护版本，`check-baseline.py --base` 拒绝扩大已批准计数 |
| 项目有多组昂贵检查 | 保留必跑项，按改动路径补相关验证。优先复用现有工具，缺少等价入口才用 [verify.py](templates/enforcement/scripts/verify.py) |
| 要判断某个验证器能否发现已知缺陷 | [历史回放](examples/experience-loop/README.md)分别统计目标缺陷检出、合法对照误拦和合成违规检出 |
| 验证或审阅反复失败 | [按风险选证据](docs/change-verification.md)，复审聚焦上轮未决项和新增影响，缺乏进展时更换诊断方法或报告阻塞 |

服务端强制保护依赖项目独立管理的必跑工作流或等价策略。模板和本地自检无法确认远端已启用。

## 这套框架是什么

它不是代码库，而是一组**文档模板 + 协作机制**。核心思想：

> **把项目方向和「钢印级约束」固化成可路由的 Guides，把关键风险编译成可执行的 Sensors，再用 Self-correction 与 Candidate-first Experience Promotion 形成可学习闭环。**

2.0 在原有 docs-as-contract 与红线 enforcement 之上补齐了 Harness Engineering 的上位模型：

```text
Guide 预先引导 → Agent 变更 → Sensor 检测 → Agent 自我修正
       ↑                                      │
       └── Evidence → Candidate → Eval → Owner：稳定经验晋级 ─┘
```

完整概念与边界见 [`docs/HARNESS-ENGINEERING.md`](docs/HARNESS-ENGINEERING.md)。框架仍然是方法与契约库，不是重型 agent 编排平台。

2.1 补充三项不增加日常负担的维护能力：已接入项目按变更影响做增量维护；仅在项目实际存在 Agent / Skill / 编排资产时审计悬空引用、职责重叠与复用机会；关键边界的 Sensor 同时验证 producer 实际输出、contract / transform 与 consumer 预期。它们不新增机制编号、目标项目文件、日常必做步骤或 CI 任务。

2.2 把这条闭环向前后各延伸一步，但**不改变使用入口**：

- 开工时按 `always-on / task-loaded / phase-loaded` 路由上下文，并用 Routing Probe 检查有没有漏载关键事实；
- 在现有 `HARNESS.md §0.0` 内明确 Direction Contract：当前基线、目标状态、不变量 / 非目标、关闭证据与变更权限；
- 重复失败或高严重度逃逸先生成带证据的 Candidate，经反例评测和 Owner 批准后，才晋级为 Guide、Sensor、Skill 或 Gate；
- 项目实际存在 Codex Goal、Mission Driver 等 runner 时，才补一段可选 Consumption Contract；Harness 仍不承担运行时编排。

已有 2.1 项目可增量吸收；没有新命令、日常清单、强制顶层文件或空台账。正常任务仍然从 `AGENTS.md → workflow 场景` 进入，只有出现高价值候选、上下文冲突或高风险边界时才增加可见反馈。

2.3 将这些要求变成可回放的交付：

- 检查区分 PASS / FAIL / ERROR，漏配和扫描错误阻断；每条文本规则、baseline、TS 与 commitlint 都有实际探针，grep 的语义边界明确。
- [经验学习](docs/experience-learning.md)采用首个事件引用、按任务召回、稳定 ID、候选 / 评测 / 生效 / 退役；[真实样例](examples/experience-loop/README.md)回放旧脚本假绿。Skill 模型 A/B 尚未运行，门禁回放不代表模型收益。
- [最小 / 产品组合](docs/instantiation-profiles.md)让裁剪后的文档和锚点闭合；旧项目只合并必要改动，已批准 baseline 只拦新增。当前 HARNESS 可维护，Accepted ADR 保存历史。
- Skill 同步先完整暂存并验证，再替换目标；保留共享符号链接、旧版本备份和内容清单，可只读检查漂移。

2.4 补齐[变更与审阅证据](docs/change-verification.md)，保持现有机制和任务入口：

- 复杂子系统可选[运行路径契约模板](templates/docs/subsystem.template.md)，已有 Owner Doc 在原处维护；语义变化说明触发条件、前后行为与邻近不变情形。
- 普通修复补旧实现目标失败 / 新实现通过的证明；普通任务的验证和 review 绑定代码及相关输入版本，相关变更后复验，环境覆盖按风险记录。
- 自检实际渲染完整 product 模板和裁剪组合；修复契约 HTML 标记被当成占位符，以及 HARNESS 对未复制 `enforcement/` 资源的悬空引用。结构通过仍不证明语义或模型收益。

2.5 面向长周期演进与 Monorepo 补齐存量审计、本地钩子与规则治理：

- **现行文档减负与阶段封存**：`HARNESS.md` 与模块 Owner Doc 只写当前生效规则，不抄写跨多篇 ADR 的推翻过程；MVP / 阶段规格验收后封存，不再回头打补丁；改进优先落代码结构、类型或静态门禁，锁死且历史债清零后删掉文档里的重复叮嘱。
- **Monorepo 子包入口与跨包影响面**：根 `AGENTS.md` 管全局边界，子包 `packages/<pkg>/AGENTS.md` 按需只写本包命令与局部约束（由实例化检查自动校验闭合）；改共享包必须连带验证下游消费包。
- **存量体检、基线收紧与本地钩子**：新增 `scripts/audit-project.py` 检查已接入项目的版本落后、`|| true` 假绿脚本、红线编号失步与 ADR 重号/漏索引；`check-baseline.py` 增加 `tighten` 单向收紧旧债；`templates/enforcement/githooks/` 提供零 Node 依赖的本地 `pre-commit` 与 `commit-msg`，补上远端 CI 尚未接线前的空窗。
- **验收边界与测试纪律（2.5.1）**：补齐规格默认拒绝与枚举就地定义、测试稳定性（防 flaky / 硬等待 / 隐式时区与全局计数依赖）、真实服务联调与纯编译 / Mock 区分，以及收口前逐条对照验收条目的核验口径。

已有项目按影响吸收到 workflow，不新增必读全集、日常台账或固定全量测试；minimal 仍只有四份必要模板。

11 个可复用机制（详见 [`METHODOLOGY.md`](METHODOLOGY.md)）：

| # | 机制 | 模板文件 | 一句话作用 |
| --- | --- | --- | --- |
| 0 | **多工具入口指针** | `CLAUDE.md` / `GEMINI.md` / `.github/` / `.cursor/` | 每个 agent 工具找的文件名不同，各放一个薄指针指回 AGENTS.md |
| 1 | **唯一项目入口** | `AGENTS.template.md` | 入口只此一份，事实分别由 Owner Doc 持有，指针只路由 |
| 2 | **工程契约（方向 + 北极星 + 红线）** | `HARNESS.template.md` | 用轻量 Direction Contract 冻结目标与关闭证据，再声明北极星、技术栈、目录和驳回级红线 |
| 2.5 | **红线守门（牙齿）** | `enforcement/` | 把红线编译成 grep / lint / commitlint / CI 闸门——违反就合不进。**没这层红线是装饰** |
| 3 | **业务规格总纲** | `docs/SPEC.template.md` | 用例索引 + 用例模板 + 阶段一览，业务/开发的共同语言 |
| 4 | **场景化工作流 + 上下文路由** | `docs/workflow.template.md` | 「我属于哪种任务」→ 只装入该任务 / 阶段所需事实，并用 Routing Probe 防漏载 |
| 5 | **ADR 决策记录** | `docs/adr/` | 工程「为什么这么做」的不可变档案；改契约先开 ADR |
| 6 | **业务决议卡** | `docs/decisions/` | 业务「系统该做什么」的待决问题，⏳ 状态可阻断里程碑 |
| 7 | **提交规范** | `docs/git-commit-conventions.template.md` | Conventional Commits，CI commitlint 强制 |
| 8 | **文档地图（按角色）** | `PROJECT-README.template.md` | 不同角色/任务的文档入口表 |
| 9 | **提交前自查清单** | 内嵌于 workflow / AGENTS | 适用项通过；失败、未运行和不适用分别报告 |
| 10 | **控制台账 + Experience Promotion** | `docs/harness-controls.template.md` | 最小登记控制；稳定经验先成为 Candidate，经评测与批准后再晋级，runner 契约按存在性启用 |

---

## 机制 0 —— 多工具入口（agent-first 的关键）

各家工具自动发现的入口文件名不同。本框架的策略：**`AGENTS.md` 一个入口，事实由指定 Owner Doc 持有，其余工具配置保持薄指针**。

| 工具 | 它自动找的文件 | 原生读 `AGENTS.md`? | 框架放什么 |
| --- | --- | --- | --- |
| **Codex CLI** | `AGENTS.md` | ✅ 原生 | 真契约,无需额外 |
| **Cursor** | `AGENTS.md`（亦支持 `.cursor/rules/*.mdc`） | ✅ 原生 | 可选 `.cursor/rules/000-agents.mdc` 指针（旧版/优先级需要时） |
| **GitHub Copilot** | `AGENTS.md` / `.github/copilot-instructions.md` | ✅ 原生 | 可选 `.github/copilot-instructions.md` 指针 |
| **Windsurf / Amp / Devin / Zed / Aider / Jules / Junie 等** | `AGENTS.md` | ✅ 原生 | 真契约,无需额外 |
| **Google 反重力 Antigravity** | `GEMINI.md`（最高）→ `AGENTS.md` → `.agent/rules/` | ✅ 原生（低优先级） | 放 `GEMINI.md` 薄指针,避免被空覆盖 |
| **Gemini CLI** | `GEMINI.md` | ❌ | **必须** `GEMINI.md` 指针（`@AGENTS.md` 导入） |
| **Claude Code** | `CLAUDE.md` / `AGENTS.md` | ✅（存在 `CLAUDE.md` 时优先读它） | 放 `CLAUDE.md` 薄指针（`@AGENTS.md` 导入），避免被局部文件遮蔽 |

> 原则:**指针只指,不写规则**。任何指针文件里出现实质规则,就是漂移的开始——搬回对应 Owner Doc，由 `AGENTS.md` 路由。Monorepo 可在 `apps/<app>/AGENTS.md` 或 `packages/<pkg>/AGENTS.md` 放子包局部命令与边界，但绝不重复抄写根 `AGENTS.md` 的通用规则。
> 数据来源:[agents.md 开放标准](https://agents.md/)、Antigravity 官方文档(v1.20.3 起读 AGENTS.md)。各家支持随版本变化,落地前核对当时文档。

---

## 目录结构

```
harness-framework/
├── VERSION                            # 框架版本
├── README.md                          # 本文：框架是什么 + 如何实例化
├── METHODOLOGY.md                     # 方法论：每个机制为什么存在、如何裁剪
├── docs/HARNESS-ENGINEERING.md        # Direction / Context / Guides / Sensors / Experience 上位模型
├── docs/MISSION-DRIVER-AGE-COMMUNICATION-KB.md # 2.2 外部研究与证据边界（非规范）
├── AI-ADOPTION-PROTOCOL.md            # AI 自动接入与增量维护协议
├── INSTANTIATION-CHECKLIST.md         # 复用到新工程的逐步检查清单
├── LICENSE                            # MIT
├── SKILL.md                           # 标准 skill 根入口；npx 安装时携带本仓完整资源
├── .github/workflows/check-framework.yml # 本仓自证 CI，执行隔离探针与锁定 TS / commitlint
├── scripts/check-framework.sh         # 结构、锚点、实例化、体检、baseline、回放与安装探针入口
├── scripts/check-baseline.py          # 对照批准版本检查旧债，支持单向收紧
├── scripts/audit-project.py           # 已接入项目的版本落后、假绿扫描器、红线对齐与 ADR 索引体检
├── scripts/sync-skill.sh             # 仓库维护者本地组装、同步 skill 的兼容脚本
└── templates/                         # 拷过去即可（带 <占位符> 的填空，指针文件直接用）
    ├── AGENTS.template.md              # ← 唯一项目入口（机制 1）
    ├── CLAUDE.md                       # ┐
    ├── GEMINI.md                       # │ 机制 0：多工具入口指针，内容只指回 AGENTS.md
    ├── .github/copilot-instructions.md # │
    ├── .cursor/rules/000-agents.mdc    # ┘
    ├── HARNESS.template.md
    ├── PROJECT-README.template.md
    ├── enforcement/                    # ← 红线的牙齿（机制 2.5）
    │   ├── README.md                   #   接线 + 黄金判据 + 本地钩子 + 跨语言抽象
    │   ├── githooks/                   #   【零 Node】pre-commit 跑红线 + commit-msg 验提交格式
    │   ├── scripts/check-redlines.sh   #   【语言无关】grep 闸门，改后缀即跨语言
    │   ├── scripts/verify.py           #   可选的按路径选择检查入口
    │   ├── scripts/check-architecture.py # 可选的文件行数与夹具检查
    │   ├── scripts/install-githooks.sh #   安全挂载 core.hooksPath=.githooks
    │   ├── commitlint.config.cjs       #   【语言无关】CI 范围校验配置
    │   ├── ci.yml                      #   骨架：redlines→typecheck→lint→test→build
    │   ├── ts/eslint.config.skeleton.ts   #   JS/TS：no-restricted-imports
    │   ├── java/ArchUnitRedlinesTest.java #   Java：ArchUnit 分层/禁依赖
    │   └── python/pyproject-redlines.toml #   Python：import-linter + ruff + mypy
    └── docs/
        ├── SPEC.template.md
        ├── workflow.template.md
        ├── harness-controls.template.md # 控制台账 + SPEC 引用 + Candidate-first 经验晋级
        ├── git-commit-conventions.template.md
        ├── roadmap.template.md           # 支撑文档：里程碑 + DoD
        ├── deps-and-configs.template.md  # 支撑文档：依赖白/黑名单 + 配置
        ├── data-contracts.template.md    # 支撑文档：跨模块数据结构
        ├── glossary.template.md          # 支撑文档：术语速查
        ├── adr/
        │   ├── README.template.md
        │   └── _template.md
        └── decisions/
            └── README.template.md

examples/node-orders-api/              # 假想 Node 后端样例：字段完整，检测边界明确
├── README.md                          #   对照「机制相同、内容不同」
├── HARNESS-redlines.md                #   §8 三列表填好版
├── workflow-scenes.md                 #   场景表填好版
├── SPEC.md                            #   Behaviour Evidence 唯一事实源节选
├── harness-controls.md                #   Control Map、SPEC 引用与 Experience Promotion
└── scripts/check-redlines.sh          #   可运行、已验证能拦违规
```

---

## 如何复用到新工程（30 秒版）

1. 按[实例化组合](docs/instantiation-profiles.md)选择必要模板；小工具用 `templates/minimal/`，产品按实际范围使用根模板。旧项目在已有事实源最小合并，禁止整份覆盖。
2. 全局替换占位符（见每个模板顶部的「占位符清单」）：
   - `<PROJECT>` → 你的项目名
   - `<MISSION>` → 项目使命一句话
   - `<STACK_*>` → 技术栈选型
   - 红线、目录、场景表按项目实情增删。
3. 删掉每个模板里标了 `> 示例（dw_gis3d）：` 的引用块——那只是给你看「填成什么样」。
4. 把 `*.template.md` 重命名去掉 `.template`（如 `AGENTS.template.md` → `AGENTS.md`）。
5. 仅为实际需要的工具加入薄指针；原生读取 AGENTS 的工具不额外复制规则。
6. 跟着 [`INSTANTIATION-CHECKLIST.md`](INSTANTIATION-CHECKLIST.md) 逐条核对。

> **给团队的说明**：`*.template.md` 文件正文里的内部链接（如 `HARNESS.md`、`docs/workflow.md`）
> 指向的是**改名实例化之后**的文件，所以在 `templates/` 里直接点会显示「找不到」——这是正常的。
> 第 4 步把 `.template` 去掉后，全部链接自动解析。不要因为模板里「链接打不开」以为框架坏了。

> 完整方法论与裁剪建议见 [`METHODOLOGY.md`](METHODOLOGY.md)。
> 小项目使用闭合的最小组合；仅对启用的机械红线接门禁，不凑规则数量。删去未采用的 SPEC / ADR / 里程碑引用，并运行实例化检查。
>
> 想看填好的成品长什么样？读 [`examples/node-orders-api/`](examples/node-orders-api/)（一个异构的 Node 后端样例）。

## 如何让 AI 自动接入或维护

新旧项目首次接入、已接入项目后续维护都按 [`AI-ADOPTION-PROTOCOL.md`](AI-ADOPTION-PROTOCOL.md) 执行。首次接入核心流程为：

```text
发现事实与 Harnessability → 冻结方向 / 路由上下文 → 实例化文档 → 建 Control Map
→ 生成红线并接 enforcement → 负向验证与自修 → 在 SPEC 补行为证据
→ 按触发条件输出 Experience Candidate / 未决项
```

把协议里的「给 AI 的固定指令」交给 Codex / Claude Code / Gemini CLI 等 agent，即可让 AI 自动审计项目、填充模板、接红线守门并完成负向验证。

已经完成实例化的项目不重跑整套接入流程。修改控制、Context Routing、Experience Candidate、Runner Consumption 或 AI-facing 资产时，按协议的[维护矩阵](AI-ADOPTION-PROTOCOL.md#已接入项目维护口径)只同步受影响的事实源、引用和配套控制；普通业务改动不会额外触发 Harness 维护步骤。

## 与外部开发工作流的协作边界

本框架只负责**仓库级的常驻工程契约、上下文路由与机械守门**，不内置具体开发手法或任务编排器。日常研发各环节按需组合外部方法或独立 skill，再把最终沉淀的事实与证据收回仓库契约：

- **需求澄清与原型探索**：在写代码前通过追问或一次性原型收敛模糊需求，结论落回 `docs/SPEC.md` 与 `docs/decisions/`。
- **实现、排障与真实环境验收**：采用 TDD、问题诊断、真实运行环境 / 浏览器实测等方法完成实现与验证，产出接入 `HARNESS.md` §6–§7 质量门禁与测试策略，验证与审阅证据按 `docs/workflow.md` §5 落盘（细则见[变更验证指南](docs/change-verification.md)）。
- **独立审阅与有界循环**：高风险变更可做干净上下文的规格 / 标准双轨审阅，长任务可交给带预算与停等条件的外部 runner 或有界循环（仅通过 `docs/harness-controls.md` §8 消费契约，不接管项目事实）。

## 作为 skill 安装（一键触发，免手动翻协议）

本框架已封装成 [agentskills.io](https://agentskills.io) 格式的 skill，让 Claude Code / Codex
在**任意新旧项目**里被自动发现并触发——不必每次手动把协议贴给 agent。

```bash
npx skills add Bryant-Yang/harness-framework \
  --skill harness-framework \
  -g \
  -a codex \
  -a claude-code \
  -y
```

该命令直接从 GitHub 安装，并把同一份完整 skill（入口、模板、样例和方法文档）链接到 Codex 与 Claude Code 的全局技能目录。
安装前想先确认仓库中可用的 skill：

```bash
npx skills add Bryant-Yang/harness-framework --list
```

以后更新到仓库最新版：

```bash
npx skills update harness-framework -g -y
```

- **Claude Code**：在目标项目里说「用 harness 给这个项目立规矩」，或直接 `/harness-framework`。
- **Codex**：同名 skill 已就位，触发方式一致。


## 维护与验证

```bash
npm ci --prefix tests/enforcement/ts --ignore-scripts
bash scripts/check-framework.sh --with-toolchains
# stdlib 结构 / shell / baseline / 回放检查，不执行 TS
bash scripts/check-framework.sh
# 同步现有全局 Skill；已有链接共享时只更新一次，保留旧版备份
bash scripts/sync-skill.sh
bash scripts/sync-skill.sh --check
```

需要 Python 3.10+、Bash、Git、grep 和 tar。toolchain fixture 使用锁定 npm 依赖，Node 22.13+。CI 执行同一完整命令。改动扫描器、验证入口、基线检查、CI 模板或对应探针的 PR 还会用 base 的相关评测集核验待合入版本。首次从 2.5.1 升级时，旧版缺少新增的路由探针，须独立审阅。安装清单记录版本、来源 commit、工作树状态和文件哈希。备份放在技能根目录外的 `skill-backups/`，`--check` 检测已安装副本的漂移。

验证边界：文档闭合不证明语义路由完整；文本 smoke 不证明 AST 覆盖；业务样例是虚构设定；Java / Python 的专用 lint / ArchUnit toolchain 和模型 Skill A/B 本轮未运行。
