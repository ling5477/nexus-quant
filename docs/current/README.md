# Current Docs

`docs/current/` 保存当前控制面。当前状态唯一 authority 是 [STATUS.md](STATUS.md) 顶部的 `nq-current-authority` 机器可读区块；本文件只作为入口和简要摘要。

## 当前摘要

<!-- nq-current-summary:start -->
- 最近冻结的业务阶段已接受并打 tag；固定身份及 CI 以 [STATUS.md](STATUS.md) 为准，13-role [strict archive](../gates/gate-z/README.md) 保留冻结前历史快照。
- 当前正式版为 [NexusQuant v1.0.8](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.8) / V58。Self-Hosted 和独立 Python Research Companion 的来源、下载校验和资格范围见 [STATUS](STATUS.md#v108-正式发行)。
- [v1.0.4 Release](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.4)（431438991，V52）及此前记录保留。原 FAILED、update exit 1、raw DIFFERENT、CI 根因 UNRESOLVED 和目标 NOT_COMPARABLE 不改写，恢复仅历史数据与稳定控制 QUALIFIED。
- accepted batch、work batch 与唯一 next action 从 [STATUS.md](STATUS.md) 的机器区块读取；[ROADMAP.md](ROADMAP.md) 解释后续工作。
- 历史范围与设计输入见 [归档计划](../gates/gate-z/GATEZ_PLAN.md)；下一动作由本 STATUS 的 `next_action` 决定。
- GateY pilot 的验收事实见 [STATUS.md](STATUS.md)；该历史验收不授予再次执行权。
- Shadow trading：`NOT ENABLED`（未启用）；AI：`NOT STARTED`（未开始）；DH runtime：`NOT INTEGRATED`（未集成）。
<!-- nq-current-summary:end -->

## Authority Map

历史 V1 主链、事实归属及产品包定义见已接受的 [NQ V1 产品收敛计划](NQ_V1_CLOSURE_PLAN.md)；当前正式发行事实与唯一下一动作由 [STATUS.md](STATUS.md) 表达，原计划不覆盖发布终态。

| 职责 | 文件 | 是否决定 current Gate |
| --- | --- | --- |
| 唯一阶段状态 | [STATUS.md](STATUS.md) | 是 |
| 下一允许动作 | [ROADMAP.md](ROADMAP.md) | 否 |
| 历史阶段计划 | [GATEZ_PLAN.md](../gates/gate-z/GATEZ_PLAN.md) | 否 |
| Authority 分层 | [FACT_SOURCE_INDEX.md](FACT_SOURCE_INDEX.md) | 否；必须服从 STATUS |
| GateAUDIT strict archive | [../gates/gate-audit/README.md](../gates/gate-audit/README.md) | 否；已冻结 historical evidence |
| API / Schema / 架构 | [API.md](API.md)、[DB_SCHEMA.md](DB_SCHEMA.md)、[ARCHITECTURE.md](ARCHITECTURE.md)、[MODULES.md](MODULES.md) | 否 |
| Evidence ledger | [TESTING.md](TESTING.md) / [WORKLOG.md](WORKLOG.md) | 否；append-only |

## Historical Evidence

以下一行是冻结前的摘要原文，仅作为历史记录；当前冻结身份以上方摘要和 STATUS 为准。

- 最近冻结的 GateAUDIT 已接受并打 tag；固定身份及 CI 以 [STATUS.md](STATUS.md) 为准，历史证据见 [strict archive](../gates/gate-audit/README.md)。

- Gate archive：[../gates/](../gates/)；GateY pilot 的历史证据见 [GateY strict archive](../gates/gate-y/README.md)。
- General archive：[../archive/](../archive/)。
- Historical evidence 不覆盖 [STATUS.md](STATUS.md)，也不授权新的 runtime、pilot、LIVE、transfer/withdraw、AI 或 DH 操作。

## Current Is Not

- F-002 只接受 Phase4 restart foundation；Phase6 full L4资格已由后续B6聚合接受，L5/L6也已接受，详见[Phase6 final acceptance](../audit/evidence/GATEAUDIT_PHASE6_L5_L6_FINAL_ACCEPTANCE.md)；不得用早期F-002 foundation替代后续资格证据。
- 不是第二 pilot、通用 LIVE、自动策略交易、多订单、多账户、多交易所、合约/杠杆或资金移动已授权。
- 不是 AI/DH runtime 可执行交易。
