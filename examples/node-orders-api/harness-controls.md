# node-orders-api · Harness Controls（填好版节选）

<!-- harness:control-map=minimum -->
<!-- harness:behaviour-evidence=spec-reference-only -->
<!-- harness:experience-trigger=repeat-2-or-high-severity-1 -->
<!-- harness:context-routing=progressive-and-probed -->
<!-- harness:experience-promotion=candidate-first -->
<!-- harness:runner-consumption=optional -->

> 展示同一个目标如何同时拥有 Guide、Sensor / 人工确认、失败处置和责任边界。

## 覆盖边界

| 调节目标 | 当前覆盖 | 证据索引（不复制内容） | 明确不保证什么 |
| --- | --- | --- | --- |
| Maintainability | 成熟 | typecheck、lint、红线 grep、单测 | 不能可靠判断是否过度设计 |
| Architecture Fitness | 部分 | domain 禁 Prisma、路由禁裸 SQL | 尚无真实性能与可观测性 Sensor |
| Behaviour | 部分 | [`SPEC.md#uc-ord-001-创建订单`](SPEC.md#uc-ord-001-创建订单) | AI 新写的测试不能单独证明业务正确 |

## Control Map

| ID | 目标 | Guide | Sensor / 人工确认 | 失败处置 | Owner |
| --- | --- | --- | --- | --- | --- |
| C1 | domain 保持纯业务 | `AGENTS.md` + 分层说明 | R1 grep + eslint import rule | agent 修复并复验 | Tech Lead |
| C2 | 旧单体不复活 | 迁移账目 + R2 | baseline diff + R2 grep | 阻断新增引用 | Migration Owner |
| C3 | 下单行为符合业务 | `SPEC.md` UC-ORD-001 | contract tests + 产品验收 | 修实现或重新澄清 SPEC | Product Owner |
| C4 | 不引入无必要抽象 | 北极星原则 | PR architecture review | 给出证据，由 reviewer 裁决 | Reviewer |

## Behaviour Evidence 引用

| 用例 / 风险 | SPEC 证据位置 | 相关 Control |
| --- | --- | --- |
| 创建订单 | [`SPEC.md#uc-ord-001-创建订单`](SPEC.md#uc-ord-001-创建订单) | C3 |

## Legacy baseline（R2）

```bash
# 接入日生成一次并纳入版本控制（扫描器错误返回 2 直接阻断，不使用 || true 吞错）
python3 ../../scripts/check-baseline.py capture docs/baselines/R2-legacy-monolith.txt -- \
  rg -n --no-heading --color never '@acme/monolith' src

# CI 检查相对已批准基线的新增引用（保留同文件重复命中计数）
python3 ../../scripts/check-baseline.py check docs/baselines/R2-legacy-monolith.txt -- \
  rg -n --no-heading --color never '@acme/monolith' src

# 清理一批旧单体引用后单向收紧基线
python3 ../../scripts/check-baseline.py tighten docs/baselines/R2-legacy-monolith.txt -- \
  rg -n --no-heading --color never '@acme/monolith' src
```

## Context Routing Sensor

`AGENTS.md → workflow-scenes.md` 必须命中一个场景，并能找到目标层契约与 `SPEC.md` 关闭证据。若任务只改依赖，不把整份 SPEC 和全部 ADR 装入上下文。

## Experience Promotion（虚构字段示范）

> 下表日期、diff #118 / #126 和评测为虚构写作素材，不是本仓事件或执行证据；禁止据此宣称收益或批准。实际可运行经验见 [experience-loop](../experience-loop/README.md)。

| 日期 | Evidence / 触发 | 分类与 Candidate | 适用 / 不适用 | Eval | Owner / 发布与回滚 |
| --- | --- | --- | --- | --- | --- |
| 2026-06-06 | 两次在 route 中拼 SQL；关联 diff #118 / #126 | R6 已有有限文本 smoke；Candidate R6-v2 AST Sensor 扩充语法覆盖 | 适用 `src/routes/**`；不适用 repository migration | not-run；应补原失败、repository 反例和路由 smoke | Tech Lead（虚构角色）；候选未生效，不代表正式 R6 的批准记录 |

## Runner Consumption Contract

本样例没有 Codex Goal、Mission Driver 或外部 runner，因此不创建 runner 配置或空表。
