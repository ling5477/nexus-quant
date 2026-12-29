## V109 个人研究工具

**V109_FEATURE_DEVELOPMENT = COMPLETE**。v1.0.9 / V58 已[正式发行](STATUS.md#v109-正式发行)。**V109 = RELEASED / CLOSED**。[发行资格](STATUS.md#v109-发行资格) 为 `QUALIFIED_FOR_VERIFIED_SCOPE`，Windows 11 amd64 普通升级仅覆盖正式 v1.0.8/V58 非空实例至 v1.0.9/V58。唯一后续入口为 `NQ-NEXT-VERSION-PLAN / NOT_STARTED`，规划尚未启动。

[事前设计](STATUS.md#v109-事前统计设计) · [合成演练](STATUS.md#v109-独立合成研究与来源隔离) · [开发候选安装验收](STATUS.md#v109-windows-companion-离线安装)

| 工作项 | 状态 | 范围 |
| --- | --- | --- |
| V109-01 | ACCEPTED / CI_GREEN | 用户自填假设，估算样本预算、缺口、功效与最小可检测效应，只读复核。结果仅限事前统计设计，不授予交易准入 |
| V109-02 | ACCEPTED / CI_GREEN | 固定合成演练与来源隔离。IID 的 FEASIBLE 不证明盈利、真实市场样本有效或交易准入。Constant 和 Overlap 的退出码 3、4 均为有效观察裁决。三例仅可 CLOSE_SYNTHETIC |
| V109-03 | ACCEPTED / CI_GREEN | Windows Companion 未发布开发候选全新离线安装，双入口完成个人设计、合成演练、跨入口复核与旧用户兼容验证 |

## V108 研究能力产品化

**V108_FEATURE_DEVELOPMENT = COMPLETE**，**V108_RELEASE_READINESS = COMPLETE**。v1.0.8 / V58 已正式发行并收口（`RELEASED / CLOSED`）。发行收口时登记的下一项为 `NQ-V109-PLAN / NOT_STARTED`。[发行记录](STATUS.md#v108-正式发行) · [验收证据](STATUS.md#v108-发行资格)

| 工作项 | 状态 | 范围 |
| --- | --- | --- |
| RESEARCH-CAPABILITY-PLAN | ACCEPTED | 可复用的离线语料、工作区和研究验证能力 |
| CAPABILITY-01 | ACCEPTED / CI_GREEN | 注册、历史暴露、协议冻结、探索切片及证据验真 |
| CAPABILITY-02 | ACCEPTED / CI_GREEN | 统计研究设计、日对准入、依赖估计、处置及合成复算 |
| CAPABILITY-03 | ACCEPTED / CI_GREEN | Companion 集成与开发候选离线安装验收 |

Windows 11 amd64 的 Self-Hosted 与独立 Windows amd64、CPython 3.11.9 x64 的 Companion 已分别验证，`OFFICIAL_V108_ARTIFACT_QUALIFICATION = PASS`。两项研究均无合格新策略。原风险预算仅作汇总核对，评价段继续封存。

## V108 日频风险预算研究已关闭

| 批次 | 处置 | 依据 |
| --- | --- | --- |
| RISK-BUDGET-01 可检验性 | COMPLETE / INSUFFICIENT_EVIDENCE | BTC、ETH 预计功效分别为 52.15%、36.21%，均低于 90%。 |
| RISK-BUDGET-02 历史经济评价 | NOT_STARTED / NOT_REQUIRED | 统计容量未达标，评价段继续封存，未生成新研究标签。 |
| RISK-BUDGET-03 无候选收口 | CLOSED / NO_QUALIFIED_CANDIDATE | 无合格候选，独立确认窗口和正式回测均为 0，未进入策略实现或 SIM。 |

保留三年离线语料、原始失败与恢复记录、统计工具及历史暴露边界。研究在原样本范围和功效条件下关闭，当时的正式版本为 v1.0.7 / V58。[研究结果与封存摘要](STATUS.md#v108-日频风险预算研究收口)

放量反转与日频风险预算研究均已关闭，继续保留无合格候选的裁决。

## V108 放量反转研究计划已关闭

| 批次 | 处置 | 依据 |
| --- | --- | --- |
| V108-01 机制检验 | COMPLETE / INSUFFICIENT_EVIDENCE | BTC、ETH 分别匹配 2 对、1 对，均低于每标的 5 对的门槛。两标的全部完整放量事件平均净收益均为负。 |
| V108-02 策略实现与历史验证 | NOT_STARTED / NOT_REQUIRED | 无合格研究候选，正式回测 0 次。 |
| V108-03 无候选收口 | CLOSED / NO_QUALIFIED_CANDIDATE | 独立确认窗口 0 个，90 日前向确认及 SIM 均未启动。 |

本轮完成原研究计划的无候选分支，产品版本仍为 v1.0.7 / V58。v1.0.8 保留给后续实际产品迭代。当时登记的下一项为 `NQ-V108-NEXT-RESEARCH-PLAN / NOT_STARTED`，用于单独规划新的研究方向。[研究结果与封存摘要](STATUS.md#v108-放量急跌反转研究收口)

## v1.0.7 正式发行与收口

**NexusQuant v1.0.7 / RELEASED** 于 2026-12-07 12:33:42（北京时间）公开，Release ID `471807652`，Flyway V58。 [正式发行身份](STATUS.md#nexusquant-v107-正式发行2026-12-07) · [GitHub Release](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.7)

| 阶段 | 状态 | 范围 |
| --- | --- | --- |
| V107-01 历史研究基线 | `ACCEPTED / CLOSED` | 两份 OKX SPOT BTC-USDT、ETH-USDT 1h Dataset V2 完成冻结与独立读回，每份 4,320 根，缺口 0。 |
| V107-02 策略研究决策 | `ACCEPTED / CLOSED` | 98 个逻辑 Run 全部成功，SMA 与 Channel Breakout 均为 `REJECTED`，只读决策预览已交付。 |
| V107-03 研究至 SIM | `CLOSED / NO_QUALIFIED_CANDIDATE` | 合格候选 0，Owner 确认不适用，未捕获种子、激活、发布或启动前向 SIM。 |
| V107 Functional Scope | `COMPLETE` | 已接受技术身份、原研究结果及无候选处置见 [STATUS](STATUS.md#nexusquant-v107-功能收口)。 |
| V107 Release Readiness | `COMPLETE` | Windows 11 amd64 / Docker Desktop Linux Containers / PostgreSQL 16.15 / Flyway V58 五项资格通过。独立 Python Companion 通过 Windows amd64 / CPython 3.11.9 / NumPy 2.3.5 离线资格。固定身份见 [STATUS](STATUS.md#nexusquant-v107-发行资格)。 |
| V107 Release Publication | `COMPLETE` | v1.0.7/V58 已公开，发布前认证和发布后匿名完整下载均为 6/6 PASS。 |
| V107 Post-release Closeout | `COMPLETE` | 发行事实文档已通过 CI 并绑定至 Authority。 |

v1.0.7 状态为 **`RELEASED / CLOSED`**。该次发行后收口时登记的下一项为 **`NQ-V108-PLAN / NOT_STARTED`**。

## v1.0.6 正式发行与收口

NexusQuant **v1.0.6 / RELEASED** 于 2026-12-02 11:53:02（北京时间）公开，Release ID `465784571`，Flyway V58。正式 Snapshot、六项资产及 Windows Self-Hosted、独立 Python Companion 和普通升级限定范围见 [STATUS](STATUS.md)。 [GitHub Release](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.6)

| 阶段 | 状态 | 范围 |
| --- | --- | --- |
| V106-01 Bounded Continuous SIM | `ACCEPTED / CLOSED` | 有界 Continuous SIM 已交付。功能验收、PR CI 与合并后 CI 身份见 [STATUS](STATUS.md)。 |
| V106-02 Public Market Snapshot | `ACCEPTED / CLOSED` | 首页和行情页共用 OKX SPOT 只读行情快照，显示最新公开成交价、近期 K 线及形成中／已闭合状态。 |
| V106-03 OKX Demo Balance | `ACCEPTED / CLOSED` | OKX Demo 账户余额只读展示已交付，范围限获准 Demo 账户的所有者。 |
| V106 Release Readiness | `COMPLETE` | Windows Self-Hosted 五项资格及独立 Python Companion 已通过。固定来源和冻结资产见 [STATUS](STATUS.md)。 |
| V106 Release Publication | `COMPLETE` | 正式 Release 已公开，原发布前认证及发布后匿名完整下载均为 6/6 PASS。 |
| V106 Post-release Closeout | `COMPLETE` | 已将准确文档 CI 绑定至 Authority。合并、合并后 CI 与清理证据见维护者报告 `NQ_V106_POST_RELEASE_CLOSEOUT.md`。 |

v1.0.6 状态为 **`RELEASED / CLOSED`**。当时登记的下一项为 `NQ-V107-PLAN / NOT_STARTED`，当前阶段见 [STATUS](STATUS.md)。

V106-02 已完成功能验收与源码交付。首页和行情页在可见且在线的「跟随最新」模式每 30 秒刷新，保留固定历史区间查询。形成中转闭合、同桶历史接管、来源冲突、断网和限流的验证范围及固定证据见 [STATUS](STATUS.md)。展示快照与历史入库、策略闭合行情、运行估值和交易写入隔离，开发 Schema 仍为 V58。

v1.0.6/V58 的功能范围为 V106-01 至 V106-03。真实 OKX Demo 远端联调、长期运行和稳定盈利能力未验证，生产部署未执行。 [当前状态](STATUS.md)

v1.0.5 七日运营验证通过，策略盈利能力为 `NOT_ESTABLISHED`，人工复盘结论为 `RETURN_TO_RESEARCH / CLOSED`。当前阶段、安全状态及下一项以 [STATUS](STATUS.md) 的机器区块为准。

## 历史记录：v1.0.5 发行候选资格（2026-11-17）

下节保留发行前的原记录，当前发行状态见上方。

唯一authority见[STATUS](STATUS.md)。NQ_V105_RELEASE_READINESS_QUALIFIED，Source eb323eddbf5a81416e623b6ece083026b7dd5f67 / PR108 / Source CI44046457785与merge CI44050203113各9/9。Windows11 amd64、Docker Desktop Linux Containers、PG16/V52安装/非空1.0.4升级/备份恢复/核心页面/主动回滚/一次真实失败自动恢复及独立Python离线资格完成，限定QUALIFIED_FOR_VERIFIED_SCOPE。三个原driver FAILED、原故障update FAILED、raw DIFFERENT和旧CI根因UNRESOLVED保留。候选包及具体证据由STATUS登记；这四份current文档不进入固定发行投影。

V105-01/02已交付，六项限定功能与七日168小时/169边界运营验证已接受；策略盈利NOT_ESTABLISHED、RETURN_TO_RESEARCH/CLOSED、62窗内与41窗后独立保持。LIVE DISABLED、Kill ENGAGED，原Continuous STOPPED及两调度DISABLED。Linux仅SCOPED_OPERATIONAL_EVIDENCE。正式Release仍v1.0.4，v1.0.5未Tag/未公开发布/未部署；下一任务NQ-V105-RELEASE-PUBLICATION，等待相应指令，不自动执行。

# Roadmap

当前阶段和安全状态由 [STATUS.md](STATUS.md) 的机器区块唯一拥有。本文件解释当前迭代及历史发布动作，不授予提交、公开发行或部署权限。

## v1.0.4已发布与下一规划入口

v1.0.0、v1.0.1、v1.0.2、v1.0.3、v1.0.4均RELEASED。[v1.0.4 / Release431438991](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.4)于2026-11-02T12:37:58Z公开，Schema V52。正式Qualified Source=f5a24b5d9ac5c89dc7fbf6a53361f5d2b1a31bd0，Source/merge CI41374718081/41376688035各9/9；无父Snapshot=2c5cc6d1d90ce9e1112c1968b0b1fade6518ada4，tree=ccef37c3a006b4d97f33f9aa45f7a7f8c8c6c672，2230文件；annotated tag object=92cd23fa5d44e96cba240d13be13c6228e10fabd。完整六资产大小/SHA256、双重完整下载及unsigned来源映射由[STATUS](STATUS.md)登记。新文档CI独立绑定，不替换正式Source或已接受功能pair。

V104-01原24小时自然首用、02只读事件诊断和03独立Companion研究交接均已接受。发行前认证完整下载6/6、发行后正式URL匿名完整下载6/6通过；原工具TLS超时、Draft缓存URL导致404与纠正结果分别保留。Windows新安装、正式v1.0.3/V52→v1.0.4/V52普通升级、备份恢复、主动回滚及历史业务/稳定控制范围自动恢复已取得固定候选证据，本次不重跑。

两轮原取证driver FAILED、原故障update exit1、raw DIFFERENT、历史CI根因UNRESOLVED及原Forward目标NOT_COMPARABLE保留；24小时不证明长期盈利。仅Windows11 amd64/Docker Linux Containers/PG16.15/V52、独立Companion Windows CPython3.11.9/NumPy2.3.5获限定资格；其他平台/Python/长期运行未资格。Java是唯一交易authority，LIVE=DISABLED、Kill Switch=ENGAGED。

以上保留v1.0.4发行后时点；当前V105功能收口和候选准备见本页上方及STATUS机器区块。

## 历史记录：v1.0.2及v1.0.3准备

以下原文属于各自形成时点，不覆盖上述已发布状态或STATUS机器区块，也不作为新的执行授权。

功能收口V103_FUNCTIONAL_CLOSEOUT_ACCEPTED已完成。唯一当前后续工作为NQ-V103-RELEASE-READINESS：Self-Hosted1.0.3/V52正式来源闭包、独立Python Companion1.0.3离线资产，以及新包Windows安装、v1.0.2普通升级/恢复资格。复用三个阶段有效业务证据，不重新开发业务、不无条件重跑72小时；准确源码CI和新包资格分别取证，未创建正式发行。

v1.0.0、v1.0.1、v1.0.2 均已发布。v1.0.2 的 V102-01～05（数据集、现货策略、实验编排、Walk-Forward、Backtest/Continuous SIM 比较）已完成；固定 RC3 正式资格及最终准入已接受，[GitHub Release 427705563](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.2) 于 2026-10-29T10:15:34Z 公开。

发行 Source 为 `e4eca0b23c769602999043b3b95b8777a33bd285`，无父 Snapshot 为 `6b5ddcfac9f9ac02e343975ffe2d061df9785318`，Tag 为 `v1.0.2`，schema V49。完整固定身份以 [STATUS](STATUS.md) 为准；[TESTING](TESTING.md) 和 [WORKLOG](WORKLOG.md) 追加最终资格及发布证据，原[构包前准备报告](evidence/NQ_V102_RELEASE_READINESS.md) 保持历史时点。

Windows 11 amd64 Self-Hosted 新安装、v1.0.1 普通更新、历史数据保留、包级备份恢复、主动回滚与失败更新自动恢复均通过。本轮只同步发行事实，不重跑资格，不重构 RC3。Linux 仅低内存安装与 600 秒短时运行 SCOPED_PASS；正式 Linux 支持和长期稳定性仍未验证。既存低内存断言差异是有证据的非阻断残留，原失败保留，未来版本可定向调整预期。

v1.0.3 第一项功能 NQ-V103-01 有界长历史研究已完成实现和功能候选验证，准确接受 pair 由 [STATUS](STATUS.md) 拥有。原研究页面支持 OKX SPOT BTC/ETH 1h、1～180完整UTC日、最多4320根；分页接入保留每次3000根预算与显式续传；长输入使用不可变V2版本/分块，旧V1继续兼容；原回测/参数实验与90/180日预设Walk-Forward消费同一冻结版本。长实验最多4候选，不扩大Continuous SIM边界。[实施证据](evidence/NQ_V103_01_HISTORICAL_RESEARCH_EXPANSION.md)记录本地真实PG/浏览器、资源及PR交付适用范围。开发V51不改变正式v1.0.2/V49发行。

NQ-V103-02 前向 SIM 评价与人工复盘已完成实现和功能候选验证，准确接受pair由 [STATUS](STATUS.md) 拥有。复用原canonical绩效与分析路由，新增明确UTC/asOf窗口、目标/到期/覆盖、样本充分性、期间指标、风险/执行解释和不可变人工复盘历史；STOP只关闭研究记录。V52只保存研究元数据，原720/500 SIM边界与Legacy 409保持。真实PG、Chrome闭环及定向历史回归通过，一次独立审查PASS；[实施证据](evidence/NQ_V103_02_FORWARD_SIM_EVALUATION.md)区分合成时间推进与长期真实观察。PR95已合并。NQ-V103-03离线Python因子研究也已完成实现和功能候选验证，准确接受pair由[STATUS](STATUS.md)拥有：原V2数据只读导出、实际观察与回放时间分离、动量/实现波动率/成交量异常、purged时间切分及有界块Bootstrap、独立诊断Artifact、原research页本地文件只读核验。真实PG与Chrome的BTC4320/ETH2160闭环、54业务表零差异和一次独立定向审查通过，Python3.11准确CI通过；[03实施证据](evidence/NQ_V103_03_PYTHON_FACTOR_RESEARCH.md)记录来源、数值、限制及证据身份。开发仍V52，没有新增策略或交易绩效事实。下一任务仅NQ-V103-FUNCTIONAL-CLOSEOUT，待后续指令，不自动构建或发布v1.0.3。保留 canonical Order/Trade/Ledger、LIVE=DISABLED、Kill Switch=ENGAGED、历史 C4 NOT_ACCEPTED / EVIDENCE_GAPS 与用户例外；不重跑72小时。Public Demo、其他正式平台及v1.0.0直接普通升级不属于本次发行。

下文为2026-10-20发布准备历史，保留原始身份与结论，不作为本轮待办。

## 历史状态

截至 2026-10-20，dev 集成源码为 `565764cce5862ecc02ca7d1ce18d56fc382d8841`，tree=`39d472ade2d678e0e053875fcd425611f991614f`；PR #64 已合并，同一 head 的 CI `39373837941` 为 completed/success、9/9 SUCCESS。该CI只绑定集成基线，新文档与Snapshot提交的远端CI必须单独获得。

C1/C2/C3 已完成；下一阶段是解决 Release 发布门槛，再进入版本迭代。C4 的实际原始终态为 **72小时观察完成 / NOT_ACCEPTED / EVIDENCE_GAPS / SAFE_STOP_CONFIRMED**：候选 `064b6801f08486943c6e4691537de641dcd25c4d`、release=`nq-064b6801f084-04b6ffbe6403e926`，缺 T+12/18/36/60h 定点 UI 证据。当前候选的撮合、记账、调度与 schema 差异已按正式白名单逐项绑定已有集成/CI证据及39项定向PG/HTTP/跨JVM证明；原C4不承担新增代码的正确性证明。旧 V58 不作为新 V34 的运行升级来源，正式安装仍要求空库。用户随后明确决定：`C4_OWNER_DECISION=ACCEPT_WITH_EVIDENCE_EXCEPTION`、`C4_72H_RERUN=WAIVED`，接受历史定点 UI 证据缺口并豁免72小时重跑；原审查仍为 `NOT_ACCEPTED / EVIDENCE_GAPS`，没有后续独立改判报告。这是单独的 owner 决定，不追认缺失证据、不改写历史审查；新增运行路径另由本次定向证据证明。

本次用户已授权Release Admission裁定；现有合同不禁止在保留原审查的前提下单列历史证据例外。历史定点UI缺口按 `ADMITTED_WITH_DOCUMENTED_EXCEPTION` 准入，新增行为由独立定向审查与上述证据覆盖，未降低或修改validator。`C4_REVIEW=NOT_ACCEPTED/EVIDENCE_GAPS`、`C4_72H_RERUN=WAIVED` 均保留。新文档提交及独立Release Snapshot仍须完成其准确SHA的远端CI，不能用565764cc旧CI代替；本地包冻结与公开发布分开记录。

本地包 `C:/nq-v1-final-20261020-565764cc/package-amd64-final` 的 Release ID 为 `53dc4bd18e2797cfb1327a1c04c3ce374d7565d7db7c5b03d90b517b608f1949`，Windows 11 amd64 / 已运行 Docker Desktop 的隔离全新安装、PG16.15/V34、备份恢复和恢复后重启已通过，范围为 `QUALIFIED_LOCAL_SCOPED`，不等于公开发布或 C4 接受。运行入口 http://127.0.0.1:18580；保持 Web 请求/回执人工交接，不授予 Web 宿主执行权限。严格更新版本条件不满足，保留 `UPGRADE_NOT_VERIFIED`。

保留四项外部数据限制：`ACCOUNT-PERFORMANCE` 普通账户缺可信权益来源时不编造收益；`ACCOUNT-FEE-SOURCE` 不编造真实手续费；`PRICE-EVENTS` 不从 OHLC 编造实际发生时点；`LEGACY-VALUATION` 不更改旧 Paper 未知币种权益。`LIVE=DISABLED`、kill=`ENGAGED`，真实 provider/client/交易所写入关闭。

清理结果为 `NQ_V1_LOCAL_CLEANUP_PARTIAL / EXACT_RETAINED_RESOURCES`，不是全部完成。以 `E:/nq-v1-cleanup-20261020-565764cc/NQ_V1_FINAL_CLEANUP_REPORT.md` 为准；18580、18099 Demo、正式包、必要备份、C4与恢复证据保留。本轮未清理资产。

本轮正式清单内产品文档随新的本地开发提交、独立白名单Snapshot和新目录发行包共同冻结；来源及最终摘要见 `C:/nq-v1-freeze-20261020-565764cc/NQ_V1_FINAL_RELEASE_ADMISSION_AND_PACKAGE_FREEZE_REPORT.md`。旧包不修改、不复用旧摘要代表新内容。开发文档不进入Release，精确白名单不扩大。当前机器work batch指向尚未公开发布的新候选；远端exact-head CI未经执行，不声明已通过。

## 历史下一允许工作

1. 保留已接受的历史UI证据例外和重跑豁免，复用已完成的39项定向证明及独立审查；后续发布前取得新SOURCE_SHA和Release Snapshot准确身份的远端CI，不重跑72小时。
2. 本轮已授权文档本地提交及新包冻结；最终源码、包与安装恢复身份由本轮最终报告记录，原包保持不变。
3. release/1.0.0采用独立白名单Snapshot历史；包SOURCE_SHA绑定完整开发提交，Snapshot只作精确投影，映射见最终报告。远端CI和发布动作仍须明确授权；没有Tag或GitHub Release。
4. 发布后版本迭代继续保留 canonical Java 交易 authority；多交易所、完整研究框架、AI/DH、LIVE 自动执行及历史兼容列清理另行规划。

C1 空库主链、C2 benchmark/OOS、C3 同源 UX 不再列为下一实现任务。历史工作包定义见 [V1计划](NQ_V1_CLOSURE_PLAN.md)，其原始计划语句不覆盖本页。

## 证据索引

- C4 原始终态（本地证据，非Git文件）：`E:/Project/nexus-quant/artifacts/runtime/v1-c4-064b6801-20261006/attempt-02/evidence/final-rc-report.md`；JSON、final-evidence-index、controlled-restart 与 final-facts-review-confirmed 在同目录，均为只读历史。
- 本地发行：`C:/nq-v1-final-20261020-565764cc/NQ_V1_FINAL_LOCAL_RELEASE_REPORT.md`。
- 清理：`E:/nq-v1-cleanup-20261020-565764cc/NQ_V1_FINAL_CLEANUP_REPORT.md`。
- 本轮闭包/文档报告：`E:/nq-v1-release-closure-20261020-565764cc/` 下两份 NQ_V1_*_REPORT.md；机器证据在其 evidence 目录，独立 Git-blob 快照为 release-source-565764cc。
