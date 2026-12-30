# 让启用控制真正守门

每条启用的机械红线都要有实际检查；观察模式、待实现规则、语义 review 和人工验收分别登记，不能宣称全部已执行。

## 接线

1. 从 HARNESS §8 选启用的阻断规则，确定输入范围、匹配语义与检测边界。
2. 复制 `scripts/check-redlines.sh` 到项目 `scripts/`，独立填写 `EXPECTED_IDS` 和启用的 `check` 行，改语言后缀与路径。未配置模板返回 ERROR，不能当绿灯。
3. 对语法 / 结构保证接 AST / lint / 结构测试。TS 骨架注册 parser / plugin，适配层仅豁免重依赖，不豁免全局旧依赖禁令。
4. 有对应提交规范时复制 `commitlint.config.cjs`，并将 CLI 和 preset 写进项目 lockfile；同时可复制 `githooks/` 到项目 `.githooks/`、复制 `scripts/install-githooks.sh` 到 `scripts/` 并运行 `bash scripts/install-githooks.sh`，无需 Node 即可在本地提交时执行 `pre-commit`（跑 `check-redlines.sh`）与 `commit-msg`（验 Conventional Commits）。本地钩子能堵住远端 CI 尚未接线前的本地提交空窗，但因 Git 存在 `--no-verify`，服务端 CI 仍是最终兜底。
5. 合并到现有 CI，按实际授权配置 required checks / branch protection；无权限则列出具体外部待办。
6. 验证每条规则的合法、违规与错误输入。清理本次探针，必要检查再通过。自有门禁用 `Violation` 给出规则和实测位置或状态，`Fix` 指出修复动作，`See` 指向项目实际契约。第三方工具保留原始诊断。

## 可信规则与变更路由

已有 CI 和验证命令优先在原处接入。保留必跑门禁，不需要额外的本地提交步骤。

**独立保护。** [CI 骨架](ci.yml)在 PR 的干净检出上先核对实际测试的合入版本，再将规则、路由入口、baseline、批准样本和工作流与事件中的 base commit 比较。输出包含规则 base、PR head 和实际测试 SHA。差异或读取失败阻断普通路径。按项目补齐实际的规则依赖和路径，例如承载检查的 npm scripts、lint 配置和固定评测集。

这一步本身要由候选变更无法改写的必跑工作流或等价的服务端策略执行。仅复制 YAML、给 job 同名或在 PR 内指定自己的 base 都不能提供该保证。首次接入及规则更新通过项目独立的 Owner 审批路径落地，在隔离环境保留原版检查与候选规则正反例。无独立路径时报告尚未接通，不在 PR 加放行开关。候选代码只在无发布凭证、无写权限的环境执行。

**可选入口。** 缺少等价命令时才复制 [verify.py](scripts/verify.py) 到项目 `scripts/`。沿用 `CHECKS` 中的必跑红线，按需填入额外的检查 ID、固定命令参数、触发和排除路径。目录写结尾的 `/`，文件名精确匹配，不解析通配符。空触发集表示必跑。每个 ID 只定义一次，排除按单个文件计算。触发条件由脚本持有，Control Map 只引用入口。不要解析 PR 文档或文件名作为命令。

从项目根运行。默认比较 HEAD 与工作区，包含未忽略的新文件和重命名两端。已提交分支显式给出比较点，干净工作区对 HEAD 只运行必跑项。无法取得 diff 会报错。没有 Git 历史或需要扩大范围时可用 `--all`。命令返回 1 视为失败，其他非零视为错误，均停止，不自动重试。

```bash
python3 -I scripts/verify.py
python3 -I scripts/verify.py --base "$BASE_SHA" --plan
python3 -I scripts/verify.py --base "$BASE_SHA"
```

`--plan` 只解释选择，不能当作通过证据。CI 骨架默认直接跑原红线。需要在 CI 复用此入口时，确认它保留原必跑项，再启用 `VERIFY_ENTRY` 并将实际路径纳入保护。该步骤在安装依赖前执行。依赖真实服务、浏览器或工具链的检查接在就绪之后，项目命令负责启动、断言和回收。路径匹配不推断依赖关系，公共包要显式包含消费方。

## 可选架构门禁

两项独立启用，默认均关闭。缺少等价检查时复制 [check-architecture.py](scripts/check-architecture.py) 到项目 `scripts/`，从仓库根运行，仅需 Python 3.10+ 标准库，行数检查另需 Git。沿用现有 CI，保护脚本、调用参数和批准样本路径。返回 0 表示通过或仅警告，1 表示违规，2 表示配置或执行错误。两种非零都阻断。

**文件行数。** 默认按职责审查。需要限制膨胀时，在 HARNESS §8 登记范围和命令，在 [CI 骨架](ci.yml) 中启用 `LINE_GATE`。无需启用 `VERIFY_ENTRY`。

```bash
python3 -I scripts/check-architecture.py lines
python3 -I scripts/check-architecture.py lines --base "$BASE_SHA" \
  --production 500 1000 --tests 1200 2000 --exclude 'src/datasets/*'
```

- 上例阈值为默认值。物理行数含空行、注释和无换行结尾的末行。严格超过第一档给 WARN，超过第二档才检查增长。同路径从 13000 行变为 13000 或 12999 行只警告，变为 13001 行则失败。新建或改名按新路径判断，不继承旧额度。
- 默认比较 HEAD 与当前工作区，包含未忽略的新文件。CI 和已提交分支显式传可信基准的完整 commit SHA，缺失或读取错误阻断。首次推送没有历史基准时用 `--all` 扫描全部当前文件，不保留历史超限额度。无需另建台账。
- 脚本顶部定义源码后缀、测试目录与命名规则、生成文件及第三方目录排除项。按项目调整，可重复传 `--exclude` 匹配仓库相对路径（Python fnmatch，`*` 可跨目录）。计数无法判断职责，按行为边界拆分，避免压行。

**夹具只读。** 将原测试命令放在 `--` 后，替换 CI 的 Test 命令。按实际位置重复指定目录，避免漏掉嵌套包。

```bash
python3 -I scripts/check-architecture.py fixtures \
  --root tests/fixtures/approved --root internal/snapshot/testdata -- pnpm test
```

递归比较测试前后的文件路径和 SHA-256，包含未跟踪文件。新增、删除、改写均报出路径，原命令只运行一次，失败后仍检查差异。测试退出 1 记 FAIL，其余非零记 ERROR。目录须存在于项目内，拒绝符号链接、特殊文件和读取错误。需要写入时使用临时副本，检查器不自动恢复文件。

前后快照只能发现终态差异。测试前已改动的样本靠上面的可信基准保护，临时改写又恢复需用只读挂载等隔离手段。合法更新走独立审阅。

## 结果与检测边界

`check-redlines.sh`：0 = PASS，1 = 违规 FAIL，2 = 配置 / 扫描 ERROR。CI 两种非零都阻断。规则缺失、重复、搜索路径缺失、正则或工具出错不能显示通过。`EXPECTED_IDS` 由已批准契约维护，不能随着删除 `check` 行同步削弱。

grep 只检查有限文本模式，可能漏掉多行、动态 import、别名、计算属性，也可能命中注释 / 字符串。不得据此保证“任何形式引用”或业务语义。TypeScript `no-restricted-imports` 骨架覆盖静态 import / export；动态 import / require / 间接访问需按实际项目补 AST 控制和探针。Java / Python 目录提供可接入骨架，本框架本轮未执行 ArchUnit、ruff、mypy、import-linter 的实际 toolchain；跨语言 grep smoke 不能冒充这些验证。

## Legacy baseline

框架 `scripts/check-baseline.py` 采集 `文件:行号:内容` 输出，移除行号但保留文件、内容及重复次数；历史移动不误报，同文件新增同样命中仍失败。扫描命令只允许 0 = 有命中、1 = 无命中；其他返回码报 ERROR。不要以 `|| true` 吞错。

```bash
python3 /path/to/framework/scripts/check-baseline.py capture docs/baselines/R1.txt -- \
  rg -n --no-heading --color never 'legacy-lib' src
# 本地快速比较
python3 /path/to/framework/scripts/check-baseline.py check docs/baselines/R1.txt -- \
  rg -n --no-heading --color never 'legacy-lib' src
# CI 从独立来源获得完整 BASE_SHA 和比较脚本，使用相同扫描参数
python3 /path/to/framework/scripts/check-baseline.py --base "$BASE_SHA" check docs/baselines/R1.txt -- \
  rg -n --no-heading --color never 'legacy-lib' src
# 清理一批历史债后单向收紧（若有新增命中则拒绝写回）
python3 /path/to/framework/scripts/check-baseline.py tighten docs/baselines/R1.txt -- \
  rg -n --no-heading --color never 'legacy-lib' src
```

已有 baseline 不会被 capture 覆盖；tighten 仅在无新增命中且存量减少时写回更小的基线。更换匹配模式、扫描目录或批准扩大时明确 review；文本 baseline 允许等量等内容的移动，不保证每个语义引用的身份。

`--base` 仅用于 `check`。在仓库根提供相对路径和受信任的完整 commit SHA。扫描结果必须逐项不超过候选基线，候选基线也不得超过批准版本的计数。即使尚未新增违规也会拒绝提前扩容。缺基准、符号链接和 Git 读取失败均报 ERROR。默认 CI 保护整个基线目录。若允许普通变更同步清债，先为每份基线接好上述独立比较并覆盖新增、删除与改名，再由 Owner 调整目录保护。省略 `--base` 的本地比较只验证所给文件。

## 框架自身验证

```bash
python3 scripts/test-enforcement.py
python3 scripts/test-verification.py
npm ci --prefix tests/enforcement/ts --ignore-scripts
python3 scripts/test-enforcement.py --with-toolchains
```

验证直接运行发货的脚本和 TS 骨架，包含各文本规则、漏配、坏正则、缺路径、scanner failure、baseline、新增重复命中、TS 正反例与 commitlint。普通 Python probes 不执行 TS，输出明确 NOT RUN；仓库 CI 必须执行锁定 toolchain fixture。
