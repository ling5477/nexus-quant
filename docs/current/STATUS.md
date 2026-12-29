# Current Status

<!-- nq-current-authority:start
authority_schema=3
last_frozen_gate=GateZ
last_frozen_gate_status=FROZEN|ACCEPTED|TAGGED
last_frozen_gate_tag=nq-gatez-freeze
last_frozen_gate_commit=d106775b6c8a9e17cddb6b99e96c9420fa46df63
active_gate=GateZ
active_gate_status=FROZEN|ACCEPTED|TAGGED
accepted_batch=NQ-V109-RELEASE-READINESS
accepted_batch_status=ACCEPTED|CI_GREEN
accepted_batch_implementation_commit=10d1236e074c56f272d44f3a85dd066fad6de3c6
accepted_batch_acceptance_head=10d1236e074c56f272d44f3a85dd066fad6de3c6
accepted_batch_ci_run=52270634584
work_batch=NQ-V109-POST-RELEASE-CLOSEOUT
work_batch_status=ACCEPTED|CI_GREEN
work_batch_commit=9385a8542359df18825aca37e4d9088b30ed9145
work_batch_ci_run=52438064765
next_action=NQ-NEXT-VERSION-PLAN
production_soak=COMPLETED
kill_switch=ENGAGED
live=DISABLED
shadow_trading=NOT_ENABLED
ai=NOT_STARTED
dh_runtime=NOT_INTEGRATED
integration_runtime=NOT_STARTED
real_provider=NOT_IMPLEMENTED
private_trading=NOT_IMPLEMENTED
nq-current-authority:end -->

`docs/current/STATUS.md` 是 NexusQuant 当前阶段状态的唯一 authority。其他 current 文档只能引用或解释本文件。

## v1.0.9 正式发行

[NexusQuant v1.0.9](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.9) 于 2026-12-29 09:46:47（北京时间，UTC 01:46:47）正式公开，Release ID `501726952`，Latest，非草稿、非预发行。Flyway V58。**V109 = RELEASED / CLOSED**。唯一后续入口为 `NQ-NEXT-VERSION-PLAN / NOT_STARTED`，仅作登记，尚未授权规划或开发。

[发行资格](#v109-发行资格)绑定提交 Q `10d1236e074c56f272d44f3a85dd066fad6de3c6`。两包、三份校验文件与未签名来源映射均按原件发布。公开前认证下载与公开后匿名下载分别为 6/6，逐件与原件一致。匿名 API 初次限流，按服务端重置时间等待后复核通过。GitHub 自动生成的两种源码下载入口另计。

| 附件 | Asset ID | 字节 | SHA-256 |
| --- | ---: | ---: | --- |
| `NexusQuant-1.0.9-provenance.json` | 962082424 | 15832 | `73f40812a54fcb34cc94e2b727febfa6d3b606b9bad2eaa93242f74b7db36b74` |
| `NexusQuant-1.0.9-provenance.json.sha256` | 962082687 | 99 | `55e43dcae1870413740de005352c0fcf20166d1137ab7e347a05b768435bae8c` |
| `NexusQuant-1.0.9-windows-amd64.zip` | 962075506 | 321790010 | `4b06f7397a61c9155cb2c69240f3838ba811ee64533e9bb6a7c4610a9c48f531` |
| `NexusQuant-1.0.9-windows-amd64.zip.sha256` | 962081529 | 102 | `b98b6a8beda344df63938699b0f43b1262e93050b9a7f0c3b3eef4ef27e71d49` |
| `NexusQuant-Python-Research-Companion-1.0.9-windows-amd64-py311.zip` | 962081778 | 13231647 | `56d25afb50e8c38c37e02d4566d458f648510272f29106d2f850372a905a7c89` |
| `NexusQuant-Python-Research-Companion-1.0.9-windows-amd64-py311.zip.sha256` | 962082162 | 134 | `afd2418db0669ee94426820a8fa41f6e496f29a512c9921d164beeaf0d4f77bd` |

发行分支 `release/1.0.9` 与附注标签 `v1.0.9`（对象 `ec7bea2fb8f88e91572816e2d326a283a456026d`）解引用后均指向无父快照 S `c57ea9a2fa749e97f138ed2836f14f3b4e6a698f`，树 `be2b05d336234ae67f249aa75215203c1e13988b`。S 仅含 Q 的 2,267 项 Self-Hosted 文件和原始 `.release-source.json`。独立 Companion 同样来自 Q，51 项含 37 个生产模块，保留 13 项工作台合同，未并入 S。

- Self-Hosted 使用 Docker Desktop 的 containerd 镜像存储。升级用 Manifest 信任值见下方资格表。恢复后的原始结构文本比对仍为 FAILED，独立复核的语义等价与稳定内容对账另计。已核实的上游公开测试材料仅随原合格镜像保留，未用于运行认证。
- 正式 Companion 双入口 96/96 通过，与 V109-03 的内部 1.0.8 候选分别验收。17 项依赖外部资料的研究检查仍未运行。个人设计与独立合成演练均无需维护者历史资料。IID 的 `FEASIBLE`（0）仅指假设下未来容量足够，另两例的有效裁决与关闭规则见[合成演练](#v109-独立合成研究与来源隔离)。
- `UNSIGNED_RELEASE_SOURCE_MAPPING` 只提供来源映射。包内含 PostgreSQL SPDX，前后端 CycloneDX 仅为内部 CI 证据，未公开整包 SBOM。原件的候选措辞、资格字段和支持矩阵保留构建时状态，实际范围以绑定相同字节的发行记录为准。

UTC 评价窗 `[2024-12-02, 2026-12-02)` 继续封存，新增真实市场标签和正式回测均为 0。策略盈利未证实，LIVE 禁用，紧急停止开关保持接合。

## V109 事前统计设计

**V109-01 = ACCEPTED / CI_GREEN**。实现与验收提交均为 `1b76bd7fc10cfff8f4c6cbfa3f9a3942059042e6`，[NQ CI Baseline](https://github.com/ling5477/nexus-quant/actions/runs/51245437531) 第 1 次尝试 9/9 成功。研究测试 173 项通过、17 项因缺少外部资料跳过。[原实现 CI](https://github.com/ling5477/nexus-quant/actions/runs/51244670979) 在 Linux 类型检查中未能识别 Windows 专用接口。修正提交统一了 Windows 平台判断。

开发版支持用户在采集数据前自行填写日频配对假设，计算样本预算、日对缺口、预计功效和最小可检测效应，并凭独立保存的摘要只读复算。F-01 已关闭，发布结果时保留竞争方已创建的目录。`DESIGN_READY` 仅表示申报条件下容量充足，不能证明实际数据质量、策略有效性或交易准入。[命令与使用说明](../../research/py/README.md)

## V109 独立合成研究与来源隔离

**V109-02 = ACCEPTED / CI_GREEN**。实现与验收提交均为 `3906099ce21a7c8b5362d8af3681add20e86282f`，[NQ CI Baseline](https://github.com/ling5477/nexus-quant/actions/runs/51558805131) 首次运行 9/9 成功。研究测试 209 项通过，17 项因缺少外部资料跳过。并发验真 F-01 已关闭，普通验真和严格复算均拒绝写者中断后残留的写锁或未完成的预占。

V109-01 仅评估用户申报的假设。V109-02 仅提供[固定合成演练](../../research/py/README.md)，无需维护者资料。独立合成工作区与已注册语料隔离。IID 的 `FEASIBLE` 只表示虚拟条件下容量足够，不能证明策略盈利、真实市场样本有效或交易准入。Constant 因零方差返回 `INSUFFICIENT_EVIDENCE`（退出码 3），Overlap 因标签重叠返回 `METHOD_NOT_APPLICABLE`（退出码 4）。两者都是有效观察裁决，均消耗唯一一次尝试。三例均只能以 `CLOSE_SYNTHETIC` 关闭。

## V109 Windows Companion 离线安装

**V109-03 = ACCEPTED / CI_GREEN**。实现与验收提交均为 `403996d0e137b196bb97fb173c086dbb1ce1a313`，[NQ CI Baseline](https://github.com/ling5477/nexus-quant/actions/runs/51922496027) 首次运行 9/9 成功。Ubuntu 研究测试 209 项通过、17 项跳过。Companion 15 项通过，公共安装驱动 6 项通过，另 1 项仅适用于 Windows，已在本地 Windows 通过。

未发布开发候选在 Windows 11 amd64、CPython 3.11.9 x64、PowerShell 7.4 下完成[全新离线安装](../../research/py/INSTALL.md)，使用 NumPy 2.3.5。控制台与模块双入口验证通过个人设计 8/8、合成研究 48/48、跨入口复核 12/12、旧用户兼容 28/28。另核对 130 条受测 Python 进程观察记录。整机物理断网和系统级全量活动为 `NOT_VERIFIED`。

V109-03 验收时的正式版为 v1.0.8 / V58，该版发行包不含 V109-01 和 V109-02 新增入口。V109-03 的内部候选沿用 1.0.8，来源映射未签名。个人设计和合成裁决均不证明盈利或授权交易。评价窗继续封存，未新增正式回测。

## v1.0.9 发行资格

**V109_RELEASE_READINESS = QUALIFIED_FOR_VERIFIED_SCOPE**。资格提交 `10d1236e074c56f272d44f3a85dd066fad6de3c6`，树 `0e9b4263877236fd14a05ec081b2aae8d8152bcb`，[NQ CI Baseline](https://github.com/ling5477/nexus-quant/actions/runs/52270634584) 首次运行 9/9 成功。两包与未签名来源映射各附一份独立校验文件，六件在准备阶段已于本地锁定并通过独立审查，当时尚未发行。包内资格状态保持构建时原值。

| 候选 | SHA-256 |
| --- | --- |
| Windows amd64 ZIP | `4b06f7397a61c9155cb2c69240f3838ba811ee64533e9bb6a7c4610a9c48f531` |
| Package Manifest 升级信任值 | `8a334e68a742acbaddba2e7abb7bde413b8b94a3bf22467acf12cf42e065e688` |
| Python Research Companion ZIP | `56d25afb50e8c38c37e02d4566d458f648510272f29106d2f850372a905a7c89` |
| 未签名来源映射 | `73f40812a54fcb34cc94e2b727febfa6d3b606b9bad2eaa93242f74b7db36b74` |

Windows 11 amd64、Docker Desktop Linux 容器、PostgreSQL 16.15、Flyway V58 下，已验证全新安装、正式 v1.0.8/V58 非空普通升级、备份恢复、主动回滚及失败升级自动恢复。134 张表稳定内容一致。恢复后 55 个约束和 6 个索引的表达式写法等价，另有两张运行表的四个时间字段变化。复用上游镜像的测试材料未用于本轮运行认证。其他升级来源、平台与架构未取得资格。

Companion 在 Windows 11 amd64、CPython 3.11.9 x64、PowerShell 7.4.13、NumPy 2.3.5 下离线全新安装，双入口个人设计 8/8、合成研究 48/48、跨入口复核 12/12、公开兼容 28/28。130 条观察仅覆盖受检 Python 进程。整机断网、跨版本与跨运行时复算未验证，未使用历史语料或原工作区。准备阶段的正式版为 v1.0.8，LIVE 禁用，紧急停止开关保持接合。

**V109_FEATURE_DEVELOPMENT = COMPLETE**。准备阶段登记的下一项为 `NQ-V109-RELEASE / NOT_STARTED`。[路线](ROADMAP.md)

## v1.0.8 正式发行

[NexusQuant v1.0.8](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.8) 于 2026-12-22 09:41:17（北京时间，UTC 01:41:17）公开，Release ID `492114565`，当时为 Latest，非草稿、非预发行。Flyway V58，资格仅限[下列实测范围](#v108-发行资格)。

**V108 = RELEASED / CLOSED**。发行事实提交 `0ff4043c472fb5be9e29c09e6313dc9d18136300` 的 [NQ CI Baseline](https://github.com/ling5477/nexus-quant/actions/runs/50960333024) 首次运行 9/9 成功。发行收口时登记的下一项为 `NQ-V109-PLAN / NOT_STARTED`。

- [发行分支](https://github.com/ling5477/nexus-quant/tree/release/1.0.8) 和附注标签 `v1.0.8`（对象 `27dd38be3ebc99f1207984a4cc78d28054eb636a`）均指向无父快照 `6b90296d9fef3fcb4f0060a3c2ec1fc35e416c15`，Tree `915d47afa5d12866cfd1fd19afdcdd057487cfa0`。2,267 项 Self-Hosted 源码与原始 `.release-source.json` 共 2,268 项，路径、模式与 Blob 全部匹配。独立 Companion 沿用同一资格提交的 49 项独立清单。
- 发布前认证下载与发布后匿名下载各 6/6 通过。两份 ZIP、未签名来源映射及三份配套摘要的 ID、大小和 SHA-256 均已核对。GitHub 自动生成的两个源码入口另计。来源类型为 `UNSIGNED_RELEASE_SOURCE_MAPPING`，不提供数字签名。包内 SPDX-2.3 覆盖 PostgreSQL 16.15 linux/amd64，前后端 CycloneDX 仅保存在内部 CI，未作为发行附件。
- 放量反转和日频风险预算研究均已关闭，无合格新策略。原风险预算只保留汇总，不能还原逐日序列。跨运行时数值对照通过，历史严格复算仍为 `REPLAY_UNAVAILABLE`。评价段封存，本版新增正式回测 0，盈利能力 `NOT_ESTABLISHED`。

## v1.0.8 发行资格

**V108_RELEASE_READINESS = COMPLETE**，**OFFICIAL_V108_ARTIFACT_QUALIFICATION = PASS**。资格验收时的正式版为 v1.0.7（Release ID 471807652），目标为 v1.0.8。当时登记的下一项为 `NQ-V108-RELEASE / NOT_STARTED`，尚未创建 v1.0.8 正式标签或 Release。

[PR #130](https://github.com/ling5477/nexus-quant/pull/130) 的资格源码为 `d220b135dbd34a8dadc38d92f16950eb938f76ac`，Tree `87a9a4cba4e0e9225448eb59775a1f8fc1dd4ad5`。[候选 CI](https://github.com/ling5477/nexus-quant/actions/runs/49970589861)、[最终 PR CI](https://github.com/ling5477/nexus-quant/actions/runs/49975835037) 和[合并后 CI](https://github.com/ling5477/nexus-quant/actions/runs/49979200133) 均首次尝试 9/9 成功。两个包绑定资格提交。后续开发分支更新 README 和 INSTALL，已发布快照中的候选措辞及原包保持不变。

| 本地候选 | SHA-256 |
| --- | --- |
| Windows amd64 ZIP | `1a24af6afc759ebab3cbeade253dc8a3fdeae7104c86632f2cf1c9a94479d436` |
| Windows Package Manifest | `44abe64e1c557c60a0c5e87f46a0c878cf91ea200214f4175cb1627efce964ec` |
| Python Companion py311 ZIP | `c7ce487b9d0e44abd1a7cf7653ad98e170ee1e38bb697823b9285748950344e4` |
| 未签名来源映射 | `850c3be8018f034e84819f5b25a2523095a9314e325e8e022e79ffc01f138a4c` |

- Self-Hosted 的 2,267 个文件经两次独立导出核对。Windows 11 amd64、Docker Desktop Linux 容器、PostgreSQL 16.15、Flyway V58 通过新装、正式 v1.0.7 非空升级、备份恢复、主动回滚与失败升级自动恢复。134 张表中仅两张调度和扫描元数据表变化。Linux、macOS 和 ARM64 未获本轮资格。
- Offline Research Workbench 的独立 1.0.8 Companion 在 CPython 3.11.9 x64、NumPy 2.3.5 上离线安装通过，49 项投影、35 个安装模块及 80 条命令已核验。六对合成结果一致，严格历史复算仍为 `REPLAY_UNAVAILABLE`。本机研究测试 137 通过，CI 120 通过、17 项依赖外部证据跳过。
- 放量反转与日频风险预算研究均已关闭，评价段继续封存，新增真实市场标签与正式回测均为 0。策略盈利能力为 `NOT_ESTABLISHED`。本轮未部署或启动交易。

## V108 离线研究工作台集成

**V108_FEATURE_DEVELOPMENT = COMPLETE**。**CAPABILITY-03 = ACCEPTED / CI_GREEN**。实现及验收提交为 `065afcea868efee3b2b312bef88469c2cc566759`。[NQ CI Baseline](https://github.com/ling5477/nexus-quant/actions/runs/49771375814) 首次尝试在前端任务打包时遇到 Maven Central HTTP 429，重试后第 2 次尝试 9/9 成功。研究测试 120 项通过，17 项因外部证据未随源码分发而跳过。

**Development candidate installation qualification = PASS**。Qualified target = Windows 11 amd64 / CPython 3.11.9，NumPy 2.3.5。独立安装回执仅绑定原开发候选 `683a99fef6676a3a40fc541bb3ed42a596f4eb61` 的内部 1.0.7 包。80 条命令符合预期，覆盖封存拒绝、三种合成裁决、同环境复算和旧入口。跨运行时数值一致，严格历史复算仍为 `REPLAY_UNAVAILABLE`。

[原候选 CI](https://github.com/ling5477/nexus-quant/actions/runs/49769819963) 将验收驱动的协议冻结动词识别为历史阶段用语。修正提交统一了协议命令并补充文档参数回归。49 项源码投影与原候选一致，35 个生产文件与原 Wheel 和安装目录逐字节一致。[离线安装说明](../../research/py/INSTALL.md)

上列内部开发候选的安装记录仅保留为历史证据。1.0.8 正式版本候选的独立资格见本页发行资格记录。

## V108 统计研究设计

**CAPABILITY-02 = ACCEPTED / CI_GREEN**。实现提交和验收提交均为 `13567a44dee397d3cf2fb04f2fe8ca5240216f4d`，[NQ CI Baseline](https://github.com/ling5477/nexus-quant/actions/runs/49720708820) 第 1 次尝试 9/9 成功。

**本地实施验证。** Python Workbench 的 `DAILY_PAIRED_CAPACITY_V1` 支持事前样本量、功效与最小可检测效应计算，以及中心化日对的时间依赖、覆盖投影、联合移动块重抽和本地处置。[命令与统计解释](../../research/py/README.md#统计解释)

| 合成案例 | 观察裁决 | 退出码 | 处置与复算 |
| --- | --- | ---: | --- |
| IID | FEASIBLE | 0 | CLOSE_SYNTHETIC，复算一致 |
| 常量 | INSUFFICIENT_EVIDENCE | 3 | CLOSE_SYNTHETIC，复算一致 |
| 重叠持有 | METHOD_NOT_APPLICABLE | 4 | CLOSE_SYNTHETIC，复算一致 |

计算实现指纹为 `6c2a57b4024899b3d518b2dbaf504ac6723aac086d69b3d49cc8d910559de1f0`。修正取整边界和极端输入后，隔离复验的三组稳定结果与原结果逐字节一致。外部样本导入仅以人工统计向量和合成语料验证。FEASIBLE 只表示给定假设下的检验容量。中心化误差范围无法给出原经济均值或其置信区间。

原风险预算兼容性仅为 `SUMMARY_ONLY`，逐日复算 `UNAVAILABLE`，经济方向 `NOT_DISCLOSED`。评价窗仍封存，无新增真实研究标签或正式回测。

## V108 离线语料与研究工作区

`NQ-V108-RESEARCH-CAPABILITY-PLAN` 已接受。**CAPABILITY-01 = ACCEPTED / CI_GREEN**。实现与验收身份均为 `b5427342aa168df79e46e928a61b0adad664ae9f`，[NQ CI Baseline](https://github.com/ling5477/nexus-quant/actions/runs/49465691242) 第 1 次运行 9/9 成功。

CAPABILITY-01 在 Python Research Companion 源码中提供离线语料注册、暴露登记、日频配对协议冻结、探索切片和证据验真。[命令和数据边界](../../research/py/README.md#离线研究工作台)

**本地验证事实。** OKX SPOT BTC-USDT、ETH-USDT 每标的 26,304 根，534 个原始成员，两次注册的四份输出分别一致。全窗读取只用于质量和完整性核验。探索前缀每标的 8,784 根，与历史切片逐字节一致。评价段 UTC [2024-12-02, 2026-12-02) 继续封存。历史未知暴露仍为 `UNKNOWN_PRIOR_EXPOSURE`。

| 验真对象 | SHA-256 |
| --- | --- |
| corpusId | `80d7f80391301394fea2a2e5909e1d94b6ce0e3e5f9721cd1a5d0cea8c82a04a` |
| protocolId | `b8f51867bf09e07ac1467c63906da98ab932b0a667c3b1a07528f18af0196ad8` |
| evidenceHeadSha256 | `f4a8188766fb9bf52dcc69e8b40f95600a13421ca936a195aa284fb58a0afc42` |
| 修正候选隔离复验 evidenceHeadSha256 | `4f2ca55d9d9be1c784e42425c3038bdb06dbaf66396c07324aaddc53a94d1641` |

[原实现 CI](https://github.com/ling5477/nexus-quant/actions/runs/49464834464) 有两项失败。治理检查发现两个阶段用语，Flyway 准备依赖时遭遇 Maven Central HTTP 429。修正候选按质量标签继承暴露，并明确协议未冻结时的拒绝原因。独立目录复验沿用原注册，暴露摘要、协议、两份探索切片和日历均与原件一致。

`BYTE_AND_REFERENCE_CLOSURE` 只验证文件字节、顺序、引用与访问范围，不证明科学有效性或独立市场证据。未计算新收益、生成策略或运行正式回测。

## V108 日频风险预算研究收口

**COMPLETE / CLOSED / INSUFFICIENT_EVIDENCE**。BTC、ETH 均因统计容量不足停止晋级。市场状态覆盖投影和效用模型适用性均通过。此次只验收可检验性，探索段经济方向未披露，经济假设尚无正式历史评价结果。

`SPOT_DAILY_VOLATILITY_EXPOSURE_V1` 是离线研究身份。UTC 00:00 比较前一日的小时对数收益平方和与再往前 30 个完整日的中位数。严格高于中位数时目标敞口 35%，其余为 65%，固定对照为 50%。01:00 按开盘价差额调仓，每侧手续费、滑点各 10 bp。效用风险厌恶系数 γ=5，零假设边界 1 bp/日，设计备择 4 bp/日，单侧 α=0.025，每标的目标功效 90%，设计标准差下限 20 bp。

探索段为 UTC [2023-12-02, 2024-12-02)，每标的扣除 32 个预热日及 1 个窗尾日。评价段为 UTC [2024-12-02, 2026-12-02)，每标的最多 729 个完整日对，维持 `SEALED_FOR_NEW_RESEARCH_LABELS`。以下为冻结结果展示值。

| 指标 | BTC-USDT | ETH-USDT |
| --- | ---: | ---: |
| 探索日对 | 333 | 333 |
| 配对效用差标准差（bp/日） | 40.2211 | 48.3577 |
| 设计效应 | 1.0000 | 1.0861 |
| 所需有效日对 | 1,889 | 2,731 |
| 投影有效日对 | 729.00 | 671.18 |
| 预计统计功效 | 52.15% | 36.21% |

**三年离线语料。** `okx-spot-hourly-offline.20261209.v1` 来自 OKX_OFFICIAL_PUBLIC，SPOT BTC-USDT、ETH-USDT 1h。UTC [2023-12-02, 2026-12-02) 共 1,096 日，每标的 26,304 根，共 52,608 根。原质量报告的缺失、重复、非预期、无效及未闭合均为零。178 次可审计客户端调用含 176 个成功页及 BTC 第 66、79 页首次传输失败，原边界重试均成功。归档保留连接器响应文本，源站网络报文和底层 HTTP 次数无法独立核实。实际观察取 2026-12-09 各页回执，历史回放假设小时闭合时可见。与 V107 重叠的每标的 4,320 根原始字段一致，旧 V2 中 BTC 计价成交量的 3,888 处差异均符合八位小数舍入。保留原暴露登记及未知暴露限制。

**封存凭据。** 已核对原始文件、五个脚本、17 项通过的合成测试及两次执行回执。首次与同输入复核的两份标的统计及裁决逐字节一致，执行器两次均读取评价行情 0 根。维护者保留本地离线语料与统计工具，未写入 Java Dataset V2。下列摘要可定位原件，数据与脚本留在原证据目录。

| 文件 | SHA-256 |
| --- | --- |
| 批准规划 | `31623a293d8ac9ea0b69f749b17fb5c1949a5b9e723f617396d2d4ce170fa738` |
| 三年语料清单 | `f467d6ce999462a6de2ecb7f1c2dcd7e11fa076155f38aa1d8e5001c9959d7f6` |
| BTC-USDT 规范化 CSV | `daecffcd48d5dc557f777c6bf662ffb819b87ade68a6353fbf1af3d16e5f1b28` |
| ETH-USDT 规范化 CSV | `c8e265103883899102bd81105b93b01d640eae835256929f20015fbdc6bd86ef` |
| `research-protocol.json` | `99281dbacb0216fe8738cc1f7b87be70d89f4e210bc2cea149a0de7f37bca6a5` |
| `script-inventory.json` | `aec11b5f1d4ad4d23608d71b0632e09fd1fb90b5d82b4947c79ba16851090654` |
| `synthetic-test-results.json` | `503e15b1a6b146652e51d4c26fecfbf14676512be9e2d4a1fde62f16d3966765` |
| `data-verification.json` | `9528350a8abda5123d974dfcbefa7b565418d04aabdcf1d0e83c4e2dc7c3b3ee` |
| `window-isolation-report.json` | `fd15880e15b8ccb3cffae080a62b280d0f325641bcbd34e1e4c41dcc91d1eeb1` |
| `btc-feasibility.json` | `2273018f7b544550557900839a331994e99edc24f3845980d4860cd14eb16ff2` |
| `eth-feasibility.json` | `2ec12f55840ef8c4d85928b2cdf211386c1ae61d6d4f679d3deefc54731c1493` |
| `feasibility-decision.json` | `3a79a1c780a585f7ddfd4be2537f80aedf4aab82a3ca12eef8cb2c0514a00d70` |
| `exposure-register.json` | `ab4cf01df51fdfd4f4c6156c1be951f82b5a52bb3a8d6e11e15c38bedae9e35b` |
| `first-pass.json` | `9318814f8a0d4f25f69152277dbaa70a33499196791779c3fbc3ccd3652bd6ab` |
| `consistency-check.json` | `409a07d1c4a86ceb801f8152dbf2a1a801ecb041fda5b28c7a9ed094e11aa85d` |

**无候选处置。** 合格研究候选为 NONE，独立确认窗口和正式回测均为 0。未实现或激活策略、发布回测、启动 SIM 或进入发行准备。策略盈利能力为 `NOT_ESTABLISHED`。正式发行 v1.0.7（Release ID 471807652），正式及开发 Schema 均为 V58。v1.0.8 留给后续产品迭代。[批次处置](ROADMAP.md#v108-日频风险预算研究已关闭)

研究事实提交 `862e2248041da0e29e2a9b1458b3be61c5ea06f1` 的 CI 为 9/9 SUCCESS。前两次尝试在打包时遇到 Maven Central HTTP 429，第三次尝试通过。两项已关闭的策略研究继续封存。[研究事实 CI](https://github.com/ling5477/nexus-quant/actions/runs/49217312206)

## V108 放量急跌反转研究收口

V108-01 完成，机制裁决为 **INSUFFICIENT_EVIDENCE**。研究使用 OKX SPOT 1h 的既有暴露样本，窗口为 2026-06-05 00:00 至 2026-08-04 00:00 UTC（右端排他），每标的 1,440 根。对照为同标的、相近跌幅与波动率的普通成交量急跌。收益以单次实际买入名义金额为分母，已计入双边费用和滑点。

| 指标 | BTC-USDT | ETH-USDT |
| --- | ---: | ---: |
| 完整放量事件 | 14 | 14 |
| 有效匹配对 | 2 | 1 |
| 全部完整放量事件平均净收益 | −0.007625% | −0.181822% |
| 匹配放量事件平均净收益 | +0.251855% | −1.177659% |
| 匹配普通量事件平均净收益 | −0.546819% | +1.695980% |
| 平均配对净收益差 | +0.798674 个百分点 | −2.873639 个百分点 |

预注册要求每个标的至少 5 对，且全部完整放量事件平均净收益、平均配对净收益差均大于零。两标的均未达到配对数量和绝对收益门槛，ETH 还未达到配对差门槛。BTC 的正配对差仅覆盖两个事件。按缺证优先规则，两标的均为 `INSUFFICIENT_EVIDENCE`。结论限于这一组规则及已暴露窗口，其他反转机制仍待研究。

**冻结证据。** 下列 SHA-256 取自维护者原始文件。逐项核对了脚本清单的 10 项内容、16 项合成测试回执、两标的 8 份明细以及首次研究和复算结果的一致性。未匹配事件、排除原因与完整精度的负收益均保留在原件中。

| 文件 | SHA-256 |
| --- | --- |
| 批准规划 | `ec706774e0eb71ef7b84bce43dc0f0a391259077e7439962aa72019d7a9f0419` |
| 预注册协议 | `8a6b24955525105bf208916e438363944e4803f7417e77a4aa2bbed6d036a871` |
| 分析脚本与依赖清单 | `03185ede4a7098f22209b78251032088516c6c06be67aacb78d3711c3ca8db48` |
| 研究结果 | `a9577261a87bcbcfa1824178c51a6392a9d8f3c0af7082fe069e95f64825687a` |
| 数据暴露登记 | `0add067714ebcd6b7439353526a0ddf456bd2f73a2863024abd50284e08a48a5` |
| 合成边界测试回执 | `42fbc46fc00ad08c9d0979b9c7fd456785da722cd182772110358ef4576b2863` |
| 逐字节复算回执 | `d8104c5c90900dd6203d2904e0117b976dbffe9450a5e0f5d5992379906806c1` |

原 Dataset V2 版本为 BTC `1d0d9b16-c905-459b-aa0a-5ecf9a3ca8e5`、ETH `d6f646aa-c743-404d-b468-7b0d8d8ea1be`。研究报告 SHA-256 为 `32fb63a2767c99a800af2b2f1dfb60279594dc13b33ee7e7ca12967a5e0ade3a`。

**无候选处置。** 原计划按预定分支关闭。V108-02 为 `NOT_STARTED / NOT_REQUIRED`，V108-03 为 `CLOSED / NO_QUALIFIED_CANDIDATE`。研究实现候选为 NONE，策略实现、前向确认及 SIM 均未启动。正式回测 0 次，独立确认窗口 0 个，未登记 90 日窗口，未激活策略或发布回测。策略盈利能力为 `NOT_ESTABLISHED`。正式发行仍为 v1.0.7（Release ID 471807652），正式与开发 Schema 均为 V58。v1.0.8 保留给后续产品迭代，本次无产品功能、发行准备或发行。[研究路线](ROADMAP.md)

无候选收口的研究事实提交为 `6a5b544d960753020f4249db71254cb1245add27`，CI 9/9 SUCCESS。当时登记的下一项为 `NQ-V108-NEXT-RESEARCH-PLAN / NOT_STARTED`，用于单独规划新的研究方向。[研究事实 CI](https://github.com/ling5477/nexus-quant/actions/runs/48014265867)

## NexusQuant v1.0.7 正式发行（2026-12-07）

**RELEASED / PUBLICATION COMPLETE**。当前正式发行 Schema 为 Flyway V58，资格为 `QUALIFIED_FOR_VERIFIED_SCOPE`。GitHub Release ID `471807652`，2026-12-07 12:33:42（北京时间）公开，UTC 为 `2026-12-07T04:33:42Z`。发行状态为 `PUBLIC / LATEST`，`draft=false`，`prerelease=false`。 [正式发行](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.7)

| 引用 | 固定身份 |
| --- | --- |
| Qualified Source / Tree | `74b005a13f9572785bd3c5b6da37a23c37f607cf` / `8fe02cec1f9612069b90e1662e210e66b7814f39` |
| Source Merge | `8351c4a8e48b4dd60edc794a5f6ca3279002cb6b`，与 Qualified Source 同树 |
| Readiness Authority PR #123 HEAD / Merge | `6cc054c47ccafe4f3e7d53683a88b159b6349196` / `e33c66d73503163a9b07588e481c2dfa4ca4dfd8` |
| 正式发行分支 | `release/1.0.7` |
| 无父 Snapshot / Tree | `47b036a61accc42668e002adc9d205f34c04bba5` / `faf1a2fa7b86c8d57f3f9f4aec94de6d60dec9b6` |
| Annotated Tag `v1.0.7` 对象 / Peeled Target | `2804881140b114162e01eaaa668614087c867b34` / `47b036a61accc42668e002adc9d205f34c04bba5` |

| 检查对象 | NQ CI Baseline | 结果 |
| --- | --- | --- |
| Source PR #122 | [47274833037 attempt 1](https://github.com/ling5477/nexus-quant/actions/runs/47274833037/attempts/1) | 9/9 SUCCESS |
| Source Merge | [47278163627 attempt 1](https://github.com/ling5477/nexus-quant/actions/runs/47278163627/attempts/1) | 9/9 SUCCESS |
| Readiness Authority PR #123 | [47300969231 attempt 1](https://github.com/ling5477/nexus-quant/actions/runs/47300969231/attempts/1) | 9/9 SUCCESS |
| Readiness Authority Merge | [47304262614 attempt 1](https://github.com/ling5477/nexus-quant/actions/runs/47304262614/attempts/1) | 9/9 SUCCESS |

源码快照由 2,267 个 INCLUDE 文件和原始 `.release-source.json` 组成，共 2,268 项，父提交数为 0。本次以 GitHub Git Database API 核对每个路径、Blob ID 和模式，缺失、额外、Blob 错配和模式错配均为 0。

| 来源 | SHA-256 |
| --- | --- |
| Source Manifest | `951c433f8f08c6744c9581c393ceeac072000ef2ff99a03fc32779ca17ecf489` |
| Release Source Hash | `8ec004c9b5af6c8755c240fe811f1abae1188727a45ef5e56e56e6771a828556` |
| Snapshot Inventory | `7f02bdecae1229fe5c1b09963ad0eec81fa8e46e51716766a119f44bfbeda81b` |
| .release-source.json | `16b942955cabdfcffb286b0a2d1d4b9804b62ea123c880c6c7ddfb23cd5b155f` |
| Self-Hosted Package Manifest | `aba96c06ce91c1e3bccf38825379fc91cb7e7f9b11e70a7ac701696227282a20` |
| Companion Source Hash | `76c584359a67cc18e2770bb4d1f5bfcaad846a463723ec55ede0d3723086b170` |
| Companion Source Manifest | `0f6fc74ba87bbbe3051e8fb3db85bce4ca4c3a5cd6b2a99363adfb1af27c08e2` |
| Companion Manifest | `10fd351856d1dcab05f0430241cb67181f63dd3ba9d43eb71d6137e2fcfb2c29` |
| Companion Wheel | `bab426c4567d26225caa111f41edfb5fd56f04aee091eb46bc653e4023ca067c` |
| Release Notes | `542d0d49f97a261c5da07e412014d6b70e5673b8492516ecbe3b9dcd03bfa116` |

| 正式发行资产 | GitHub Asset ID | Bytes | SHA-256，与 GitHub Digest 一致 |
| --- | ---: | ---: | --- |
| `NexusQuant-1.0.7-windows-amd64.zip` | 843844639 | 321202017 | `700f10d63fedae26a87d6521b078669e5e8e29c7d0b349e92a1a3d0a33d11c98` |
| `NexusQuant-1.0.7-windows-amd64.zip.sha256` | 843847748 | 101 | `d06fd7a11a73a79b8fc01bfd22c994da0dcebbbea30f02c35580bad2bffed4b3` |
| `NexusQuant-Python-Research-Companion-1.0.7-windows-amd64-py311.zip` | 843847986 | 13108061 | `4f42e2a0282283c6047ffdf1dcf017ceb3c5f9f6b168e6e3a9d1fc35f95cc91e` |
| `NexusQuant-Python-Research-Companion-1.0.7-windows-amd64-py311.zip.sha256` | 843848279 | 133 | `039a4dd7dec0cfbca4d6f46e53b5fc541166d1b34df68a9a5125d3e5da480012` |
| `NexusQuant-1.0.7-provenance.json` | 843848503 | 6902 | `62e976e95b1f2ed0126bd73dabf226e93818d81f23ba345a1bb5fb8f9e1aab03` |
| `NexusQuant-1.0.7-provenance.json.sha256` | 843848745 | 99 | `989d70ebdce14abaaa7d2e5bcd9493b5162ad5065b9eb2b5ec150f2d5a090a19` |

Provenance 为 `UNSIGNED_RELEASE_SOURCE_MAPPING`。正式标签绑定六项资产和 Release Notes 摘要。发行前认证完整下载 6/6，发行后匿名完整下载 6/6。本次收口复用两轮完整下载回执，并复核远端资产 ID、大小和 Digest。

发布时两个 ZIP 的首次认证整文件传输超时。Companion 第二次整文件通过，Windows ZIP 以 307 个连续字节区间重组。匿名 REST 首次因原代理出口配额耗尽返回 403，随后直连读回公开元数据。匿名资产下载经既有代理完成，Windows ZIP 与 Companion ZIP 分别由 307 和 13 个连续区间重组，均匹配整包 SHA-256。原超时、部分下载与重试记录见维护者报告 `NQ_V107_RELEASE_PUBLICATION.md`。

正式 Self-Hosted 支持范围为 Windows 11 amd64、Docker Desktop Linux Containers、PostgreSQL 16.15、Flyway V58，覆盖 v1.0.6/V58 → v1.0.7/V58 的非空普通升级。独立 Python Companion 的资格为 Windows amd64、CPython 3.11.9、NumPy 2.3.5。Linux、macOS、ARM64 尚未取得本版正式发行资格，真实 OKX Demo 私有验证和生产部署未执行。

研究协议保持冻结，两份 Dataset V2 均已验证，98 次研究 Attempt 全部成功。SMA 与 Channel Breakout 均为 `REJECTED`，合格 SIM 候选为 0，前向 SIM 未启动，策略盈利能力为 `NOT_ESTABLISHED`。当前安全状态为 `LIVE=DISABLED`、`KILL_SWITCH=ENGAGED`。 [路线](ROADMAP.md)

v1.0.7 已完成收口。发行后收口时的 Authority work pair 绑定发行事实提交 `a7597b56ff0ec11f4f791f0d03260922fb756b55` 与 PR #124 的 CI `47961400401` attempt 1，9/9 SUCCESS。当时登记的下一项为 `NQ-V108-PLAN / NOT_STARTED`。最终 PR、合并后 CI 与清理证据见维护者报告 `NQ_V107_POST_RELEASE_CLOSEOUT.md`。 [发行事实 CI](https://github.com/ling5477/nexus-quant/actions/runs/47961400401/attempts/1)

## NexusQuant v1.0.7 发行资格

**`NQ_V107_RELEASE_READINESS_QUALIFIED / QUALIFIED_FOR_VERIFIED_SCOPE`**。Self-Hosted 的资格范围为 Windows 11 amd64、Docker Desktop Linux Containers、PostgreSQL 16.15 和 Flyway V58。已验证正式 v1.0.6/V58 到 v1.0.7/V58 的非空普通升级。独立 Python Research Companion 的资格范围为 Windows amd64、CPython 3.11.9 和 NumPy 2.3.5。Linux、macOS、ARM64 平台尚未取得本版正式发行资格。

| 发行候选身份 | 值 |
| --- | --- |
| Qualified Source / Tree | `74b005a13f9572785bd3c5b6da37a23c37f607cf` / `8fe02cec1f9612069b90e1662e210e66b7814f39` |
| Source Manifest SHA-256 | `951c433f8f08c6744c9581c393ceeac072000ef2ff99a03fc32779ca17ecf489` |
| Release Source Hash | `8ec004c9b5af6c8755c240fe811f1abae1188727a45ef5e56e56e6771a828556` |
| Source Merge | `8351c4a8e48b4dd60edc794a5f6ca3279002cb6b`，与 Qualified Source 同树 |
| Source PR / exact-head CI | [PR #122](https://github.com/ling5477/nexus-quant/pull/122) · [47274833037 attempt 1](https://github.com/ling5477/nexus-quant/actions/runs/47274833037/attempts/1) · 9/9 SUCCESS |
| 源码合并后 exact-head CI | [47278163627 attempt 1](https://github.com/ling5477/nexus-quant/actions/runs/47278163627/attempts/1) · 9/9 SUCCESS |
| Windows 候选 ZIP / Package Manifest SHA-256 | `700f10d63fedae26a87d6521b078669e5e8e29c7d0b349e92a1a3d0a33d11c98` / `aba96c06ce91c1e3bccf38825379fc91cb7e7f9b11e70a7ac701696227282a20` |
| Python Companion ZIP / Wheel SHA-256 | `4f42e2a0282283c6047ffdf1dcf017ceb3c5f9f6b168e6e3a9d1fc35f95cc91e` / `bab426c4567d26225caa111f41edfb5fd56f04aee091eb46bc653e4023ca067c` |

全新安装、非空普通升级、V58 备份恢复、主动回滚和失败更新自动恢复均通过。升级使用正式 v1.0.6 ZIP，PostgreSQL 镜像及配置摘要保持一致，58 条 Flyway 历史逐条保持。134 张表对账中，业务事实一致，差异限于调度与工作扫描游标。故障测试在 `DB_MAY_CHANGE` 阶段触发真实前端端口冲突，原更新退出码为 1，自动恢复回执为 `ROLLED_BACK / SUCCESS`，恢复到 v1.0.6/V58。

Research Decision 使用可选的 `NQ_RESEARCH_DECISION_PROTOCOL_SHA256` 和 `NQ_RESEARCH_DECISION_DATA_BINDING_SHA256`。默认未配置返回 HTTP 409 `RESEARCH_CONTRACT_NOT_CONFIGURED`。正式包的只读研究预览覆盖未配置及缺一项时的 HTTP 409、正确配置复算、协议或绑定错配时的 HTTP 400、Owner 或 Tenant 错配时的 HTTP 404。浏览器与服务器分别实测 1 MiB 和 128 KiB 限制。原隔离研究库以只读方式导出并正常关停，实测在任务副本完成。独立 Companion 通过锁哈希离线安装、双 CLI、Artifact 逐字节复现及拒绝错误哈希和缺失依赖验证。原网络及副本导入失败与复验保留于维护者报告 `NQ_V107_RELEASE_READINESS.md`。

本节记录 2026-12-04 的发行准备时点。当时正式发行仍为 v1.0.6/V58，v1.0.7 的正式 Tag、Snapshot 和 GitHub Release 尚未创建。生产部署未执行。研究结论及原功能接受身份保留。合格 SIM 候选为 `NONE`，策略盈利能力为 `NOT_ESTABLISHED`，`LIVE=DISABLED`、`KILL_SWITCH=ENGAGED`。当时下一项为 `NQ-V107-RELEASE-PUBLICATION / NOT_STARTED`。原 Readiness work pair 为 `NQ-V107-RELEASE-READINESS`，绑定 Qualified Source `74b005a13f9572785bd3c5b6da37a23c37f607cf` 与 CI `47274833037`。 [路线](ROADMAP.md)

## NexusQuant v1.0.7 功能收口

**`V107_FUNCTIONAL_SCOPE = COMPLETE`**。开发 Schema 为 Flyway V58。功能收口时登记的下一项为 `NQ-V107-RELEASE-READINESS`，当前发行阶段见上方。`LIVE=DISABLED`、`KILL_SWITCH=ENGAGED`、`AI=NOT_STARTED`、`DH_RUNTIME=NOT_INTEGRATED`、`STRATEGY_PROFITABILITY=NOT_ESTABLISHED`。 [路线](ROADMAP.md)

### V107-01 真实历史研究基线

**`NQ_V107_01_HISTORICAL_RESEARCH_BASELINE_PASS / ACCEPTED / CLOSED`**。固定 OKX SPOT BTC-USDT 与 ETH-USDT 1h 窗口为 `[2026-06-05T00:00:00Z, 2026-12-02T00:00:00Z)`，覆盖 180 个完整 UTC 日。两份 Dataset 各 4,320 根闭合 K 线，均为 `READY / OK`、缺口 0。Dataset V2 为 2/2 VERIFIED，两次独立读回逐字节相同。

| 标的 | Dataset ID | V2 ID |
| --- | --- | --- |
| BTC-USDT | `620ef07a-533d-5443-889f-49c10b2ad391` | `1d0d9b16-c905-459b-aa0a-5ecf9a3ca8e5` |
| ETH-USDT | `48c2b71f-6901-5250-bb9d-14a2cee2aced` | `d6f646aa-c743-404d-b468-7b0d8d8ea1be` |

| 标的 | Content SHA-256 | Source SHA-256 | Manifest SHA-256 |
| --- | --- | --- | --- |
| BTC-USDT | `73383a760ca6d23426f415f667384ae8046ae70652fc90b341a8ad816d8b9663` | `dcc2b41cd1d2b885da2e31de8b62908302239540a32a5c7a4caf8eb676612b13` | `479b2816b7f8e56e1a70081e2f4b38d4bc7c83205b109cded19966d9f02bfb79` |
| ETH-USDT | `53a297bf74592737aa8459c497f0c5d746d4a4814a722f6bcdef1bba762293ef` | `0a6931066be548a12e762f4392784e7311dfb43be173a16db0f413aca17bba32` | `cfc7216ebb4c2c07cd677a21a876dfe1a9b21b715d08621addb454335e151a62` |

| 冻结证据 | SHA-256 |
| --- | --- |
| 研究协议 `research-protocol.json` | `470f21984d4f5893a2085dc76b6292b3e4f48d50f5312e14fbccacb6d756cf2c` |
| 数据绑定 `data-binding-manifest.json` | `6a70f10e5a959b373a099c6381e7d52d358bae9c6a913bc36b0c355185936e49` |

OKX 公开响应的页级实际观察时点、正式接入的回环消费时点和 V2 持久化时点各自记录。回放 `availableAt=openTime+1h` 是 `CLOSED_HOURLY_BOUNDARY_V1 / EXPERIMENT_ASSUMPTION`，历史生产发布时间无证据。交易规则使用采集时观察的 `CURRENTLY_OBSERVED_PUBLIC_RULES`，研究期间逐时点规则未验证。BTC 的原始计价币成交量完整保留，3,888 根的规范化 `quoteVolume` 按既有 `numeric(38,8)` 舍入，最大绝对差 `0.000000005`。原精度检查失败与复验均保留。

原隔离 PostgreSQL 17.7 集群 `7714907466620845164` 通过正常崩溃恢复进入 ready。Flyway V58 校验 58/58，失败 0。基线准备前后核对 77 张相关表的行数和内容指纹，原失败、恢复、正式事实和关停证据保留于维护者报告 `NQ_V107_01_HISTORICAL_RESEARCH_BASELINE.md` 和任务归档 `nq-v107-01-20261203`。

### V107-02 策略研究决策

**`NQ_V107_02_STRATEGY_RESEARCH_DECISION_PASS`**、**`NQ_V107_02_PR_CI_DELIVERY_PASS / ACCEPTED / CLOSED`**。98 个逻辑 Run 与 98 次 Attempt 全部成功。两种策略的证据均充分，经济判定均为 `REJECTED`。两种策略在 BTC 上各有 1 个正收益 OOS 窗口，门槛为 2 个，最终 Holdout 净收益均为负。合格候选数为 0，选中 SIM 候选为 `NONE`，Owner 确认为 `NOT_APPLICABLE`。

| 策略 | 标的 | 三折 OOS 平均净收益 | Holdout 净收益 |
| --- | --- | ---: | ---: |
| SMA | BTC-USDT | -3.3587% | -14.1628% |
| SMA | ETH-USDT | -4.5293% | -11.0299% |
| Channel Breakout | BTC-USDT | +0.0299% | -4.1274% |
| Channel Breakout | ETH-USDT | +1.3465% | -4.5506% |

表格为展示精度，经济判定按冻结 Evaluation 完整数值。SMA 的 BTC 最终训练参数为 `window=48`，研究版本为 `sv-466a0460-f7c5-420b-bd90-f6dcabb788d5`。Channel Breakout 的最终训练参数为 `entryLookbackBars=72`、`exitLookbackBars=12`，研究版本为 `sv-2b9dbf03-ea94-404c-ab9c-c407e28fb770`。两者均以 `investedExposure=0.5` 原样用于 ETH 确认。

| 证据 | 固定身份 |
| --- | --- |
| 原执行候选文件库存 SHA-256 | `c1d94e66ae0a14f4e1e2ecd587bd0629a41288e7a54f69ec001f78368609377a`，冻结于提交前 |
| `research-decision-record-01.json` 文件 SHA-256 | `85dd0151d01931e32c99facb3d57a8077be164e7bab7af10a09a2b32e91fd7c0` |
| 评审判定 SHA-256 | `b2148980708a82ccf41384e7fc545b1eb2290a96e71c7928e01fe9e552bf3070` |
| 实现提交及 PR HEAD | `eaa3ecdb69ae498db8942e30699d9cd3eeb48164` · [PR #120](https://github.com/ling5477/nexus-quant/pull/120) |
| PR exact-head CI | 9/9 SUCCESS · [47091248990 attempt 1](https://github.com/ling5477/nexus-quant/actions/runs/47091248990/attempts/1) |
| Merge commit / Tree | `27825c3734ffb27f2b488d57023237b0d62f157b` / `fee6ba6a4019f06d5fd5c07b84a2bbbfe26ca7b1` |
| 合并后 dev exact-head CI | 9/9 SUCCESS · [47094670511 attempt 1](https://github.com/ling5477/nexus-quant/actions/runs/47094670511/attempts/1) |

冻结评审件及维护者报告 `NQ_V107_02_STRATEGY_RESEARCH_DECISION.md` 保留完整判定规则、最终训练排名、基准及压力结果。原公开规则回环失败和恢复证据、原历史暴露、77 张表对账和 98 组身份复验保留于 `nq-v107-02-20261203` 及 `NQ_V107_02_PR_CI_DELIVERY.md`。研究局限随判定保留为 `SOURCE_EXPERIMENT_ALREADY_EVALUATED_FULL_DATASET_NOT_PRISTINE`、`BTC_OOS_EVALUATES_FOLD_SELECTION`、`ETH_IS_CROSS_SYMBOL_CONFIRMATION` 和 `HOLDOUT_INFORMS_FINAL_TIE_BREAK`。本次文档交付有独立的 PR 和 CI，机器区块继续绑定原技术接受与交付身份。 [预览合同](API.md#研究决策预览)

### V107-03 无合格候选处置

**`CLOSED / NO_QUALIFIED_CANDIDATE`**。这是批准研究流程的正常结束分支。合格候选数 0，选中候选 `NONE`，Owner 确认 `NOT_APPLICABLE`。Seed capture、策略激活和 Backtest Publish 均为 `NOT_PERFORMED`，Paper Run 为 `NOT_CREATED`，Continuous SIM 与 Forward observation 为 `NOT_STARTED`。七日自然 SIM 验证未执行。

## NexusQuant v1.0.6 正式发行（2026-12-02）

**RELEASED / PUBLICATION COMPLETE**。NexusQuant v1.0.6 当时为最新正式发行，Schema 为 Flyway V58，资格为 `QUALIFIED_FOR_VERIFIED_SCOPE`。GitHub Release ID `465784571`，发布时间为 2026-12-02 11:53:02（北京时间），UTC 为 `2026-12-02T03:53:02Z`。发布时公开并标记为 Latest，`draft=false`、`prerelease=false`。 [正式 Release](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.6)

| 来源或引用 | 固定身份 |
| --- | --- |
| Qualified Source / Tree | `469f5e1ed37be4f191ce71fe2cd4cfa6e84b4b0b` / `78dbf9dcc294fe92c64e9d7f68e1713856b2f88f` |
| Source Merge | `ab99648ea34ddfdd8478f2b6f63912f700b8ae81`，与 Qualified Source 同树 |
| Readiness Authority PR #118 head / merge | `73d2e7b65cca2fc1934541632359b0ddcb0f4b1b` / `a23fba7dd489f257a2e08bab21a4a3006973ab62` |
| 正式发行分支 | `release/1.0.6` |
| 无父 Snapshot / Tree | `c784a1fea7e5a5046fbd857637d6dc15e8ac0b89` / `9a89be6681d803ea44c090c1006d6882df5688aa` |
| Annotated Tag `v1.0.6` 对象 / Peeled Target | `18c7e47c8019f0788317157809e59202afd721a4` / `c784a1fea7e5a5046fbd857637d6dc15e8ac0b89` |

| 准确检查对象 | NQ CI Baseline | 结果 |
| --- | --- | --- |
| Source PR #117 | [46353887926](https://github.com/ling5477/nexus-quant/actions/runs/46353887926) attempt 1 | 9/9 SUCCESS |
| Source Merge | [46356347714](https://github.com/ling5477/nexus-quant/actions/runs/46356347714) attempt 1 | 9/9 SUCCESS |
| Readiness Authority PR #118 | [46396253086](https://github.com/ling5477/nexus-quant/actions/runs/46396253086) attempt 1 | 9/9 SUCCESS |
| Readiness Authority Merge | [46586379356](https://github.com/ling5477/nexus-quant/actions/runs/46586379356) attempt 1 | 9/9 SUCCESS |

正式 Snapshot 包含 2,262 个 INCLUDE 文件及原始 `.release-source.json`，共 2,263 项。收口时通过只读 GitHub API 核对全部路径、原 Git Blob 及模式，缺失、额外、Blob 差异和模式差异均为 0，父提交数为 0。

| 来源摘要 | SHA256 |
| --- | --- |
| Source Manifest | `4aa5e2bc833f2b9d5259f55535037969c3ad6b8847ecca6ef0c2b79196e15ba2` |
| Release Source Hash | `28cea2edabe53875c4c57adab7b4c677d43272825bc2b5186bb0200d7ab3ece1` |
| Snapshot Inventory | `5ccd375032e158327d9d56ce1c6c1bb39a994d5d242006db5bb3725dc097e0af` |
| `.release-source.json` | `edb3ee9e9818647a5fa4a934ca769260efe8c32982d32499a3cdc5783a073c85` |
| Self-Hosted Package Manifest | `77587e93f03e0b4af99c19395261b2a9f29091c9a6dee9e11fd15a02470bd78c` |
| Companion Source Hash | `fab9c2b5b4bd9ff20ce14f5bff3fc03b61fc80bf52b32da9e0d1418c4acaa59a` |
| Companion Manifest | `8c81ee03ea50fe4dab02251e47b87b50acc520cc5eeb694c5c85aa65d4493a04` |
| Companion Source Manifest | `78dae5497841f379419f13e7bb758e754cb2071df8e555b3c76798de16f423e3` |
| Companion Wheel | `c4e385c455750e1e130276cfbb1f21480cd32f10439afd2549534c2e9bf5d5ad` |
| 正式 Release Notes | `11a2d7dfd42b076623c302188acb17ae251f5da4ffebc0b0a45f6c524fe7d054` |

| 正式资产 | GitHub Asset ID | Bytes | SHA256，与 GitHub digest 一致 |
| --- | ---: | ---: | --- |
| `NexusQuant-1.0.6-windows-amd64.zip` | 820472871 | 321155011 | `376997262c23e81607126975a0da5e127b0985d411665b387a172a369403597a` |
| `NexusQuant-1.0.6-windows-amd64.zip.sha256` | 820476047 | 101 | `585628f684680ac00c243f4506a60a1146893ccbd441cf5755dac6976ccbe192` |
| `NexusQuant-Python-Research-Companion-1.0.6-windows-amd64-py311.zip` | 820476222 | 13108193 | `179814de0494b0eaab5d97ed934d45b3c828ba59e533441920a448b15370ef91` |
| `NexusQuant-Python-Research-Companion-1.0.6-windows-amd64-py311.zip.sha256` | 820476480 | 133 | `e6aa7021cc10d193584b56dfb130b08d206c415391307f843f65514b0b520fae` |
| `NexusQuant-1.0.6-provenance.json` | 820476658 | 7559 | `15e76588c46c393ac208a073e727974b9911da2e4c644f4294d68beba5f1383e` |
| `NexusQuant-1.0.6-provenance.json.sha256` | 820476854 | 99 | `02158ec6326a7dbd24912b2e349687f22185cdaa486d62400a2ffdf26a1bd054` |

发布前认证完整下载与发布后匿名完整下载原证据均为 **6/6 PASS**。本轮只读复核资产 ID、文件名、字节数和 digest，复用原下载证据。Provenance 为 `UNSIGNED_RELEASE_SOURCE_MAPPING`，`digitalSignature=false`。原 Git HTTPS 超时、直接下载中止及 4 MiB 诊断超时保留在 `NQ_V106_RELEASE_PUBLICATION.md`。

Self-Hosted 正式支持 Windows 11 amd64、Docker Desktop Linux Containers、PostgreSQL 16.15 和 Flyway V58。已验证的直接升级路径为 v1.0.5/V52 → v1.0.6/V58。五项原 Windows 资格均为 PASS，包括全新安装、非空升级、V58 备份恢复、主动回滚至 V52、迁移后更新失败自动恢复。两次原故障更新均为 exit 1，自动恢复各自成功。首次全表比较仍保留失败，后续在登录前采样的复验按原限定范围通过。独立 Python Research Companion 资格限 Windows amd64、CPython 3.11.9、NumPy 2.3.5。

Linux、macOS、ARM64 未取得正式发行资格，其他直接升级路径和真实 OKX Demo 远端未验证。已登记的非阻断 P2 保留。生产部署未执行，稳定盈利能力未建立。`LIVE=DISABLED`，`KILL_SWITCH=ENGAGED`。

v1.0.5 原七日窗口净收益 −356.51 USDT，收益率 −3.557%，`Operational Validation=PASS`，`Strategy Profitability=NOT_ESTABLISHED`，`Research Review=RETURN_TO_RESEARCH / CLOSED`。该运营验证属于 v1.0.5 的封存历史。 [历史观察](TESTING.md)

原 `NQ-V106-RELEASE-READINESS / ACCEPTED|CI_GREEN` 的 work pair 为 Qualified Source `469f5e1ed37be4f191ce71fe2cd4cfa6e84b4b0b` 与 CI `46353887926`。本轮 Authority 的 work pair 绑定发行事实提交 `236ddb73c3a4b6587e6b0e941d67245d0e46af30` 与 PR #119 的 CI `46822023109` attempt 1，9/9 SUCCESS。最终 PR head、合并后 CI 与清理记入维护者报告 `NQ_V106_POST_RELEASE_CLOSEOUT.md`。 [发行事实 CI](https://github.com/ling5477/nexus-quant/actions/runs/46822023109/attempts/1)

## 历史记录：v1.0.6 发行准备资格（2026-11-30）

以下保留发行前收口时点，正式发行身份见上方。

**NQ_V106_RELEASE_READINESS_QUALIFIED / QUALIFIED_FOR_VERIFIED_SCOPE**。Windows 11 amd64 / Docker Desktop Linux Containers / PostgreSQL 16.15 上，固定 1.0.6/V58 正式候选通过全新安装、1.0.5/V52 非空升级、V58 备份恢复、主动回滚及迁移后故障自动恢复。当前公开版本为 v1.0.5/V52，下一项为 NQ-V106-RELEASE-PUBLICATION。LIVE 禁用，Kill Switch 为 ENGAGED。

发行源码为 `469f5e1ed37be4f191ce71fe2cd4cfa6e84b4b0b`，tree 为 `78dbf9dcc294fe92c64e9d7f68e1713856b2f88f`。PR #117 与合并提交 `ab99648ea34ddfdd8478f2b6f63912f700b8ae81` 同 tree，两轮 CI 均 9/9 SUCCESS。 [Source PR](https://github.com/ling5477/nexus-quant/pull/117) · [Source CI](https://github.com/ling5477/nexus-quant/actions/runs/46353887926) · [合并后 CI](https://github.com/ling5477/nexus-quant/actions/runs/46356347714)

| 冻结资产 | SHA256 |
| --- | --- |
| Windows Self-Hosted ZIP | `376997262c23e81607126975a0da5e127b0985d411665b387a172a369403597a` |
| Windows Package Manifest | `77587e93f03e0b4af99c19395261b2a9f29091c9a6dee9e11fd15a02470bd78c` |
| 独立 Python Companion ZIP | `179814de0494b0eaab5d97ed934d45b3c828ba59e533441920a448b15370ef91` |

Companion 资格限于 Windows amd64、CPython 3.11.9、NumPy 2.3.5 的离线安装、CLI 与合成 Artifact 复现。Linux、macOS、ARM64 正式发行资格尚未建立。真实 OKX Demo 远端验证和生产部署未执行，策略盈利能力未建立。

## V106-03 OKX Demo 余额收口（2026-11-30）

**`NQ-V106-03-OKX-DEMO-BALANCE / ACCEPTED|CI_GREEN`**。OKX Demo 账户余额只读展示已通过独立功能验收 `NQ_V106_03_FINAL_ACCEPTANCE_PASS`。源码交付结果为 `NQ_V106_03_PR_CI_DELIVERY_PASS`，状态为 `DELIVERED / CLEANUP_COMPLETE`。 [PR #115](https://github.com/ling5477/nexus-quant/pull/115)

- 服务端绑定当前认证的 Tenant、Owner、活动 OKX/SIM 账户与指定的活动 OKX API V5 凭证。OKX/SIM 映射到 venue Demo，Canonical 交易环境仍为 SIM 和 LIVE。私有出站限既有获准的 `GET /api/v5/account/config` 与 `GET /api/v5/account/balance`，受专用配置及现有安全门约束。 [API 合同](API.md)
- 读取要求有效期内的只读权限和 IP 白名单证明，JIT 凭证访问按数据库时钟复核。每个 GET 的同一截止时间覆盖连接、响应头和完整响应体。严格解析余额，拒绝不完整或无效数据。外部 Demo 余额仅供展示，与 NQ SIM Canonical Ledger、策略资金及运行估值分离。
- 前端由账户所有者手动读取，保留余额十进制字符串精度，观察满 60 秒提示过期。刷新、切换账户或凭证、结束会话均隔离旧余额。

| 证据 | 固定身份与验证范围 |
| --- | --- |
| 独立功能验收候选 | `82e8aa76c2b24354d1a7cace15534be6235998c1` |
| 原功能验证 | 修复阶段 Java 87 项通过（含隔离 PostgreSQL 17 项），另有 1 项 Chromium 条件跳过。前端 26 项及 1 项 Chromium 专项通过使用原功能轮次证据。 |
| 最终独立复核 | 隔离 PostgreSQL / HTTP 5/5，两组独立进程禁令各 3/3，13 张表指纹一致。 |
| 已批准兼容登记 | `4ba581446d6891c9bf4d06d07cfc9a85dc9f7d72`。两份合同的调用登记新增 13 条、移除 3 条。提案 SHA-256 为 `97f3baad55cda33b58cf4a1bf535fd502265141ef9cd9a681f94e54c5409560d`，登记文件 blob 为 `43c800bde7b8388de0771b0636dd24eb751e7f11`。 |
| 原 PR CI | 7 成功、1 失败、1 跳过。组件的 `keyPrefix` 与静态 i18n 源码合同不兼容。 [46328333591](https://github.com/ling5477/nexus-quant/actions/runs/46328333591/attempts/1) |
| 前端兼容整改验证 | 仅修改 `OkxDemoBalancePanel.tsx`，将全部翻译调用改为完整命名空间路径。i18n 源码合同 3/3，前端全量单测 769/769，生产构建通过，隔离 Chromium 专项 1/1 实际通过。 |
| 最终 PR HEAD / PR CI | `c997cd8204e83dda385c243a706f7c4bdca2cf87`，attempt 1，9/9 SUCCESS。 [46335810290](https://github.com/ling5477/nexus-quant/actions/runs/46335810290/attempts/1) |
| 合并 / 合并后 dev CI | `42a158e0cb19243e9c44dc62c3a2fc5d6762ce5c`，attempt 1，9/9 SUCCESS。 [46338542345](https://github.com/ling5477/nexus-quant/actions/runs/46338542345/attempts/1) |

原功能候选、最终 PR HEAD 与合并提交的 `backend` 子树均为 `efa9e2ab423f2396e9f9a5b9c2d0b1a48607aa4a`。最终 PR tree 与 merge tree 均为 `3ed782a543d406dc7a62f362a9f873e2412d38df`，最终 PR HEAD 与合并提交保留相同的登记文件 blob。本 Authority 收口沿用这些证据身份。

IR-01、IR-02、IR-03 均为 `CLOSED`。P0 = 0，P1 = 0，P2 = 3，均为非阻断 Backlog。

| Finding | 处置 |
| --- | --- |
| IR-04：60 秒新鲜度边界 | `BACKLOG` |
| IR-05：凭证撤销竞争错误分类 | `BACKLOG` |
| IR-06：JDK 有限重试文档说明 | `BACKLOG` |

V106-01、V106-02、V106-03 均已接受并收口。上述功能收口时开发 Schema 为 V58，正式发行为 v1.0.5 / V52，下一项为发行准备。后续资格结果见本页上方及[当前路线](ROADMAP.md)。

## V106-02 OKX SPOT 公开行情快照收口（2026-11-27）

**`NQ-V106-02-PUBLIC-MARKET-SNAPSHOT / ACCEPTED|CI_GREEN`**。独立审查 `PASS`，IR-01～IR-05 均为 `CLOSED`，P0 = 0，P1 = 0。两项 P2 保留为非阻断 Backlog，分别涉及 Marketdata 跟随模式的质量上下文和 K 线检查器的选择保留。[PR #113](https://github.com/ling5477/nexus-quant/pull/113)

| 证据 | 固定身份 |
| --- | --- |
| 完成功能与独立验收的候选 | `16b1ccdde981f22ba52a34d0d05090f18559f8b8` |
| 最终 PR Head / PR CI | `70359e64a78870f427154843117e77951c98b4d1`（仅追加已批准的兼容调用登记） / [45784848609](https://github.com/ling5477/nexus-quant/actions/runs/45784848609/attempts/1)，attempt 1，9/9 SUCCESS |
| 实际合并 / 合并后 dev Push CI | `ce24d3fdfdcf7968c279cd3ae191a35f39c968a3` / [45790049164](https://github.com/ling5477/nexus-quant/actions/runs/45790049164/attempts/1)，attempt 1，9/9 SUCCESS |

- Dashboard 与 Marketdata 共用 OKX SPOT 公开行情快照合同。最新公开成交价与 K 线收盘价分列，K 线按交易所确认事实标记为 `FORMING` 或 `CLOSED`。
- 「跟随最新」在页面可见且在线时每 30 秒刷新。页面隐藏、离线或切换到固定历史区间时，停止对应的跟随自动请求。快照失败时，本地可信历史在跟随模式下继续独立刷新。
- 本地可信历史接管同时间桶的闭合展示。闭合来源冲突时标记差异并保留来源。公开出站受进程与 Spring 配置的双重禁令约束，HTTP 429 与交易所业务限流共享冷却时间。

公开交易所访问使用本地模拟上游验证，真实 OKX 长期运行未验证。开发 Schema 为 `V58 / DEVELOPMENT`，正式发行仍为 `v1.0.5 / V52`，服务器部署为 `NOT_PERFORMED`。策略稳定盈利能力为 `NOT_ESTABLISHED`，仓库安全状态为 `LIVE=DISABLED`、`KILL_SWITCH=ENGAGED`。V106-02 收口时登记的下一项为 `NQ-V106-03-IMPLEMENTATION`，当时尚未开始。 [当前路线](ROADMAP.md)

## V106-01 有界 Continuous SIM 收口（2026-11-25）

**`NQ-V106-01-BOUNDED-CONTINUOUS-SIM / ACCEPTED|CI_GREEN`**。独立验收 `NQ_V106_01_FINAL_ACCEPTANCE_PASS`，P0 = 0，P1 = 0。PR #111 已合并，开发 Schema 为 `V58 / DEVELOPMENT`，公开发行仍为 `v1.0.5 / V52`。服务器部署为 `NOT_PERFORMED`。 [PR #111](https://github.com/ling5477/nexus-quant/pull/111)

| 证据 | 固定身份 |
| --- | --- |
| 完成功能与独立验收的候选 | `f842c1a221e2a12b60d464b6c35d568877d442a5` |
| 最终 PR Head / PR CI | `dd2cfcc495fa9b2e13d1a16534758e25ca461a23`（仅追加 CI 超时配置及指纹更新） / [45562655075](https://github.com/ling5477/nexus-quant/actions/runs/45562655075/attempts/1)，attempt 1，9/9 SUCCESS |
| 实际合并 / 合并后 dev Push CI | `87cd096dc6e9a9ef56d570461160d8f521de3046` / [45567052543](https://github.com/ling5477/nexus-quant/actions/runs/45567052543/attempts/1)，attempt 1，9/9 SUCCESS |

有界 Run 具有不可变 UTC 截止时间。数据库在截止后关闭新订单准入，截止前已受理的订单沿原 Canonical 路径收敛，模拟成交及费用按实际发生时间分窗。JVM 重启后恢复原游标、订单和行情证据，行情不完整或发现修订时保留核验阻断。人工 END 具有幂等回执和 Run 级唯一终止意图。终态核对 Canonical 账务一致性，授权 OWNER 可按已证明的首次 END 恢复派生投影。

无法证明首次 END 关联的历史记录保持自动恢复阻断。V106-01 的证据覆盖功能验收和源码交付，新版本正式发行资格及策略盈利能力仍未建立。安全状态为 `LIVE=DISABLED`、`KILL_SWITCH=ENGAGED`。V106-01 收口时登记的下一项为 `NQ-V106-02-IMPLEMENTATION`，当时尚未开始。 [当前路线](ROADMAP.md)

## v1.0.5 正式发行（2026-11-23）

**v1.0.5 / RELEASED**，Release ID `454867217`，`draft=false`、`prerelease=false`。发布时间为 2026-11-23 08:51:51（北京时间，UTC `2026-11-23T00:51:51Z`）。发布 Schema 为 Flyway V52。 [GitHub Release](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.5)

| 身份 | 固定值 |
| --- | --- |
| Qualified Source / Tree | `eb323eddbf5a81416e623b6ece083026b7dd5f67` / `4f224e7ee9de35b128b27eed34a0d1ca43fd6830` |
| Source PR / CI | #108 / `44046457785` attempt 1，9/9 SUCCESS |
| Source Merge / CI | `dc9e6bcae1c3e4f25d2285ce65bca0fc7c8a3631` / `44050203113` attempt 1，9/9 SUCCESS |
| Readiness 文档收口 PR / Merge / CI | #109 / `a6f4fe1f602ae5ba67ae2fe6d2cf00430177dd37` / `44066919771` attempt 2，9/9 SUCCESS。PR head `68caf21768a3c27e22d673a964c202d37a5e7f50` 的 CI 为 `44061461203` attempt 2，9/9 SUCCESS |
| Release Branch / Snapshot Commit | `release/1.0.5` → `d64e8810dde605ca56c0c770e8b41eb4b7100667`，无父提交 |
| Snapshot Tree | `a4cd3ab5510d5c3d005d4cce1b34ff9777f68904`，2237 个白名单文件与 `.release-source.json`，合计 2238 个 blob |
| Annotated Tag Object / Peeled Target | `42e0b4f54a0e960cff0511b604f9db6ab058ae47` / `d64e8810dde605ca56c0c770e8b41eb4b7100667` |
| Source Manifest SHA256 | `f2bc531550121a619a7358d7ab18da9d3c8a695c0cea1fe59be896a1bd2e70e7` |
| Release Source Hash | `73681b3d02a8affc4f182a089427f11ffea2e80bb6267f63630da65e816dd038` |
| Self-Hosted Package Manifest SHA256 | `2c2d17e4b41767b00e16c267e072a3b219925858ec5a578952c5d9f1aa682572` |
| Companion Manifest SHA256 | `9697b1b6487d3b57f3f4e02797c6330e27a587fd2f56f0de2a34fb8fbf2340f8` |

| 正式资产 | GitHub ID | 字节 | GitHub Digest |
| --- | ---: | ---: | --- |
| NexusQuant-1.0.5-windows-amd64.zip | 780992369 | 321001153 | `sha256:ebc70939723432dd8ebf08c8b7f4a16a94f1ce374472c126dde816df6969b8a4` |
| NexusQuant-1.0.5-windows-amd64.zip.sha256 | 780995552 | 101 | `sha256:331441b4e0a11fe3da9400572cff12abe1c2ce8b65572d4693bd251964a13f04` |
| NexusQuant-Python-Research-Companion-1.0.5-windows-amd64-py311.zip | 780995705 | 13108157 | `sha256:78c0ae843905f22090bc1b3a0c13c508b07ce0ec3ad9eb80ae1bed7b4c28f7a9` |
| NexusQuant-Python-Research-Companion-1.0.5-windows-amd64-py311.zip.sha256 | 780995971 | 133 | `sha256:e9c9b856eacc898d7893194afd8bd9842142d3cd336c487708777cfcfeaed5c2` |
| NexusQuant-1.0.5-provenance.json | 780996158 | 5956 | `sha256:1ca340db05fc0f565768bd1c59b770f12a6f048ac61637af17bb2d79e3c99339` |
| NexusQuant-1.0.5-provenance.json.sha256 | 780996365 | 99 | `sha256:f8c8e68f29335d1aae95ef0becdd1433c26f2b13964ca511348661f6e952d1d5` |

发布前认证完整下载与发布后匿名完整下载均为 6/6 PASS。本轮通过只读 GitHub API 重新核对六资产的 ID、名称、大小和 digest，以及 Annotated Tag、Peeled Target 和远端 Snapshot 的全部 2238 个 blob。来源映射类型为 `UNSIGNED_RELEASE_SOURCE_MAPPING`。 [正式资产与来源映射](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.5)

Self-Hosted 资格覆盖 Windows 11 amd64、Docker Desktop Linux Containers、PostgreSQL 16.15、Flyway V52。普通升级资格仅覆盖 **v1.0.4 / V52 → v1.0.5 / V52**。独立离线 Python Research Companion 资格覆盖 Windows amd64、CPython 3.11.9 和 NumPy 2.3.5。Linux 正式发行资格为 `NOT_QUALIFIED`，阿里云七日运行仅提供 `SCOPED_OPERATIONAL_EVIDENCE`。

原工作批次 `NQ-V105-RELEASE-READINESS / ACCEPTED|CI_GREEN` 的记录为 Qualified Source `eb323eddbf5a81416e623b6ece083026b7dd5f67` 与 CI `44046457785`。当时的功能接受批次为 `NQ-V105-02-TRUSTED-FORWARD-VALUATION`。该次发行后收口的 work pair 指向发行事实文档提交 `9ca936725d035758badfe0bcdf46271986096409` 与 PR #110 的 CI `45096425164` attempt 1，9/9 SUCCESS。最终 PR head 与合并后 CI 另由维护者交付报告 `NQ_V105_POST_RELEASE_CLOSEOUT.md` 登记。

发行后收口当时登记的规划入口为 `NQ-V106-PLAN / NOT_STARTED`。该次已封存的运营状态为 `LIVE=DISABLED`、`KILL_SWITCH=ENGAGED`、`Continuous SIM=STOPPED`、`CONTINUOUS_SIM_POLL=DISABLED`、`PAPER_MATCHING=DISABLED`。

## 历史记录：v1.0.5功能收口与候选资格（2026-11-17）

下节保留正式发行前的候选资格记录。时间相关状态以本页上方的正式发行记录及机器区块为准。

当前正式Release仍v1.0.4；GateZ固定身份及以下全部已发布和历史接受记录保留。V105-01/02功能已接受，最新功能accepted pair绑定V105-02真实候选/CI；本次固定源码已通过一次有界独立检查、准确Source/merge CI与下述包级资格；运营证据、源码CI和正式发行身份分别记录。尚未创建v1.0.5 Tag或GitHub Release。

| 功能接受 | 准确身份 |
| --- | --- |
| V105-01：运营可见性、UTC Daily Evidence | PR106；candidate eeee18987b4f2113ac320de8b39cc5de18ebbb94 / PR CI41573371353；merge dfbf14f57ab04e03368f0b25a2f709c9a73a12b5 / push CI41574653869，均9/9 SUCCESS |
| V105-02：Trusted Closed-Bar Valuation与同窗Cash/Buy & Hold | PR107；candidate f8505f02186a980958fb785bb24ae77c678f5172 / PR CI41586151641；merge 78078b18e5a2c37f83d92e0bdb63f2203b14f974 / push CI41588992852，均9/9 SUCCESS |
| V105-03：七日自然运营 | 原云端Source=78078b18…；2026-11-04T09:00:00Z～2026-11-11T09:00:00Z；168小时/169边界，缺失0/执行异常0，窗内62成交、窗后41单独保留；SCOPED_OPERATIONAL_EVIDENCE，不是新功能CI或Linux发行资格 |

原Observation=430705bc-a42a-4fc9-91e7-c43ac98e8061；PaperRun=ptr-110a8e6e-0e62-429c-87f7-1d1b27805577；Publish=pub-2e4959d4-464d-4e2e-bdf8-3fa86d36a734；StrategyVersion=sv-faa06fdd-c4af-4e6c-90b0-a0f48d36bf8f。固定AsOf=2026-11-17T02:06:08.364922Z，Checksum=4abbad501649860d571c34e330356f53e80a6af58ab7b30dbf0b23fd37d9bf43；净收益-356.51 USDT/-3.557%，最大小时回撤4.899%。Operational Validation=PASS，Strategy Profitability=NOT_ESTABLISHED。

Review=24436335-b57d-41dd-8683-26f76b48bf44 / OWNER1 / RETURN_TO_RESEARCH / CLOSED / revision1；原Continuous SIM=STOPPED，CONTINUOUS_SIM_POLL与PAPER_MATCHING均DISABLED/version2，其他七项不变，未终态订单0。父PaperRun仍RUNNING，不混同连续运行生命周期。完整运营证据及原始失败在维护者外部报告NQ_V105_03_FINAL_CLOSEOUT.md保留，不进入发行源码闭包，不重新采集/创建实验或观察。

1.0.5源码与限定候选资格已完成，具体身份见下文；Linux发行NOT_QUALIFIED，GitHub Release NOT_PUBLISHED。七日负收益、到期不自动暂停、实时K线订阅缺口、Demo凭据不等于余额同步/交易授权，以及旧Forward CI根因UNRESOLVED全部保留。LIVE=DISABLED，Kill Switch=ENGAGED。下一任务为发行准备后的正式发布，须有相应指令，本轮不执行部署、Tag或Release。

### v1.0.5限定发行资格

NQ_V105_RELEASE_READINESS_QUALIFIED / QUALIFIED_FOR_VERIFIED_SCOPE。固定Source=eb323eddbf5a81416e623b6ece083026b7dd5f67，Tree=4f224e7ee9de35b128b27eed34a0d1ca43fd6830；PR108，Source CI44046457785与merge dc9e6bcae1c3e4f25d2285ce65bca0fc7c8a3631 / CI44050203113，均准确head、9/9 SUCCESS，Source/merge同tree。机器work pair绑定该固定源码及其CI，后续current文档提交不替换发行Source，且这四份文档在发行投影外。

Self-Hosted RC1 ZIP SHA256=ebc70939723432dd8ebf08c8b7f4a16a94f1ce374472c126dde816df6969b8a4，Manifest=2c2d17e4b41767b00e16c267e072a3b219925858ec5a578952c5d9f1aa682572；独立Companion ZIP=78c0ae843905f22090bc1b3a0c13c508b07ce0ec3ad9eb80ae1bed7b4c28f7a9，Wheel=0849f510bf89cd18b4a17f647e97605e24ccfbf1d5ccb7b67929fc40376cfcae。两资产同Source/1.0.5，Java交易运行时不依赖Python；原52份migration和研究算法保持。

Windows11 amd64 / Docker Desktop Linux Containers / PG16.15 / V52：新安装、初始登录与改密门禁、角色/RLS、核心正式包页面、Continuous STOPPED只读接口、旧V1目标对新估值方法409拒绝、非空正式v1.0.4→1.0.5普通升级、备份恢复、主动回滚均PASS。唯一一次真实端口故障在DB_MAY_CHANGE/V52后发生，transaction=20261117T095411683Z-7f2ee738；原update exit1 / FAILED保留，原安装器自动恢复1.0.4/V52、pending清除。恢复与主动回滚独立证明；132表历史行、schema及稳定控制保持，canonical32完全匹配。两运行表的预列时间字段允许推进，raw DIFFERENT原样保留，不称物理库或全部raw一致。任务实例结束后停止，DB/备份/候选/证据保留。

独立Companion在Windows amd64 / CPython3.11.9 / NumPy2.3.5完成全新venv离线hash安装、pip check、CLI、721根既有合成兼容向量三因子及完整Artifact字节复现、坏hash与缺依赖拒绝；仅兼容研究证明，不作为真实市场或盈利验证。

三个原资格driver FAILED分别为错误GET路径405、restore进程启动前Windows日志路径非法、驱动重复登录新增auth_sessions；原脚本/合同/FAILED均保留。新REMAINING_QUALIFICATION_04复用同一冻结候选的有效子范围，登录在UI测量前完成，并完成剩余UI/主动回滚/自动恢复，不追认前三轮全量PASS。初Source CI44044745109因ubuntu-latest变26.04不被锁定Playwright1.58.2支持而FAILED；只将原frontend job固定ubuntu-24.04及同条目digest重绑定，增量独立检查已接受，不跳过验证。历史PR101 CI根因仍UNRESOLVED；PG既存浏览器条件测试1 SKIP不计PASS。

七日策略收益为负，稳定盈利能力未建立；观察到期不自动暂停Continuous SIM；父Paper Run RUNNING与Continuous STOPPED为独立生命周期；首页/行情无真正实时K线订阅；OKX Demo凭据保存不代表余额同步或交易授权。服务制品仍0.1.0-SNAPSHOT，安装包身份为1.0.5，二者分别展示。Linux云端仅SCOPED_OPERATIONAL_EVIDENCE，不声明正式Linux发行资格。当前正式Release仍v1.0.4，下一任务NQ-V105-RELEASE-PUBLICATION；不自动发行、部署或启动SIM。

## 已发布v1.0.4固定身份与下一规划入口

v1.0.0、v1.0.1、v1.0.2、v1.0.3、v1.0.4均为 **RELEASED**。最新[v1.0.4 / Release431438991](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.4)于2026-11-02T12:37:58Z（北京时间20:37:58）公开，draft=false、prerelease=false，Schema V52。本次仅同步开发文档，不重建或替换发行资产。

| 固定身份层 | 已发布事实 |
| --- | --- |
| Qualified Source Commit / Tree | f5a24b5d9ac5c89dc7fbf6a53361f5d2b1a31bd0 / f23c233c6c29d1ce37fe4f687d8b5a4255a32d46 |
| Source CI | [41374718081](https://github.com/ling5477/nexus-quant/actions/runs/41374718081)，pull_request、准确Source、completed/success、9/9 SUCCESS |
| Source Merge / Merge CI | 13c487057c7d810129bcc53240515a5d1d724cfb / [41376688035](https://github.com/ling5477/nexus-quant/actions/runs/41376688035)，push、准确merge、9/9 SUCCESS；与Source同tree |
| 无父Snapshot Commit / Tree | 2c5cc6d1d90ce9e1112c1968b0b1fade6518ada4 / ccef37c3a006b4d97f33f9aa45f7a7f8c8c6c672；parents=[]；2230文件（2229 INCLUDE + 原.release-source.json） |
| Release Branch / Annotated Tag Object | release/1.0.4指向上述Snapshot；v1.0.4 / 92cd23fa5d44e96cba240d13be13c6228e10fabd；peeled target为同一Snapshot |
| Snapshot CI / 本次文档CI | Snapshot CI=NOT_RUN（无触发run）；本次文档commit/PR/merge的准确CI另列，不替代Qualified Source或功能接受pair |

Self-Hosted Source Manifest SHA256=65f48a72b55696ddb2a328a95ffb83a90f0ae4e53ef33c19cef9ab42fa931735；Release Source Hash=9dd98ccfd265c237d368639d7ee93bfb6bf79918e3a8ea4146f14367c83bd6f0；Package Manifest=075ca48be9e2567832d208df4a04ec0bf76568953f9b8e32896fbfb436946119。Companion同源但独立39路径投影，Source Manifest=e8a4277075436b6b5d3fd0823b7c23db50fa64e97f03a3b8c7ec4320900fef27；Source Hash=34d00135996001db43590a4ad9cdc59174508c592b3b1fe476d93c6f0bdde48c；Wheel=51b44f0c528e0dd631cde894286f0840c892a69857c0806131d0d0849e3ef8a9；Dependency Manifest=990f0ad9141d3e9c1889c0f893ab749ee25b37b62c11e6c7c0a3253a7a422b39。Python不进入Self-Hosted Snapshot或Java交易运行时。

| 正式资产 | GitHub ID | Bytes | SHA256 |
| --- | --- | ---: | --- |
| NexusQuant-1.0.4-windows-amd64.zip | 701697855 | 320972431 | a600f4ead0f88aa8580ab46c8cb7f24450546353d10ce3cb061929c94b6973d4 |
| NexusQuant-1.0.4-windows-amd64.zip.sha256 | 701701227 | 101 | 17a3d15cb5051ca2d7eb1608658a05fdc85259d17c4ccbbf0c74f84c41d6613f |
| NexusQuant-Python-Research-Companion-1.0.4-windows-amd64-py311.zip | 701701537 | 13108186 | 96570df41f087c3fec649732c3cc93308161d81443c068316351a7c487176135 |
| NexusQuant-Python-Research-Companion-1.0.4-windows-amd64-py311.zip.sha256 | 701701828 | 133 | 99b01b55c1be8ebeecf0f7f1f0e4b9959f1c79cf3485fb35ae49626aeb324dde |
| NexusQuant-1.0.4-provenance.json | 701702048 | 5317 | 505dbc72dee4eba6887cd8be6fb81302d5e4209d7b050c2842f46b4af51e51e9 |
| NexusQuant-1.0.4-provenance.json.sha256 | 701702349 | 99 | 233416ef84445e843752e66c9f9fe36232ff650b83de1aae84d1ab5230a22b7b |

六项均uploaded，GitHub Asset Digest、本地原件、发布前认证完整下载及发布后正式URL匿名完整下载的大小/SHA256一致（6/6、6/6）；本轮核对同一Release及原证据，不重复下载大包或运行资格。Self-Hosted外层正式文件名去掉rc1，内部根仍NexusQuant-1.0.4-rc1-windows-amd64，ZIP原字节不变。公开[provenance](https://github.com/ling5477/nexus-quant/releases/download/v1.0.4/NexusQuant-1.0.4-provenance.json)类型为UNSIGNED_RELEASE_SOURCE_MAPPING，不是数字签名。

原发行工具失败分别保留：认证下载TLS握手超时，随后有界只读重试成功；公开后首个匿名driver误用Draft缓存untagged URL，三次404/FAILED，刷新实际published URL后同六Asset ID完整下载全部PASS，没有重传、替换或再次Publish。原失败driver不追认为PASS。

资格只覆盖Self-Hosted Windows11 amd64 / 已运行Docker Desktop Linux Containers / PostgreSQL16.15 / Flyway V52，以及独立Companion Windows amd64 / CPython3.11 x64（实际3.11.9）/ NumPy2.3.5。正式普通升级仅v1.0.3/V52→v1.0.4/V52，新安装、备份恢复、主动回滚及一次真实失败自动恢复按原范围复用；没有新migration。Linux/macOS/ARM64、其他Python、Public Demo、其他升级和长期稳定性未获资格。

Original Failed Drivers=RETAINED：第一轮因13728行超过10000行测量预算FAILED；第二轮完成升级/页面/主动回滚，但恢复控制器在Popen前FAILED、注入0次。RECOVERY_QUALIFICATION_03独立冻结后进行唯一实际故障，原安装器恢复1.0.3/V52及旧资产、pending清除；Original Failed Update=EXIT 1 / RETAINED。Canonical32完全匹配，132表历史业务与稳定控制受保护，Operational Raw Difference=DIFFERENT / RETAINED；两运行表各一行变化受限于scheduler三个时间字段集合和cursor.updated_at，紧凑证据不能区分scheduler三字段实际变化子集，不称全部raw或物理库相同。

Historical CI Root Cause=UNRESOLVED：PR101首次41317985113 attempt1/job124881994141，expected UNAVAILABLE/actual NOT_COMPARABLE；同候选重跑、新Source/merge CI及固定包证据支持限定范围NON_BLOCKING，不称根因已修复或确认基础设施原因。Original Forward Target=NOT_COMPARABLE / OBSERVATION_BOUNDARY_MARK_UNAVAILABLE，checksum481c32bc6d7277e47310bd60061c6aa35f911c690639e003f0fb6c9c0046215e，asOf=2026-11-01T09:15:05.667317Z。24/24自然小时仅验证原[2026-10-31T09:00:00Z,2026-11-01T09:00:00Z)窗口/owner，不证明长期稳定或盈利；事件诊断AVAILABLE不替代目标整窗收益。历史C4 NOT_ACCEPTED/EVIDENCE_GAPS、owner例外、72h WAIVED及其他旧失败均不改写。

维护者本地原报告仅作内容身份引用，不将本地目录当公开下载链接：E:/Project/NQ_V104_RELEASE_PUBLICATION.md SHA256=77c75e49957ae74d8bb3f05d8db30c29643b41f9f558ee344d780be257d613e9；Final Admission=4cb26fb94e0445449331ad6cfe49b6fea5e48a56a0d2ca0aa060123e8bb81d62；Readiness=1fa5c352c0338b721bb47b187e0c8b0983bea809c76997e0f7461526adebd473；Final Notes=badf9e9a321d0c56880629fe04047208b77af260b3f5fc7d8d7be891015ca2f8。原机器证据、失败、正式包和运行资源保留，不归档数据库、配置或凭据到源码。

GateZ冻结和最近功能接受pair保持：NQ-V104-03 / 46159c1e687d4ec1089b8d10cac61f532897f512 / CI41317985113。该发行后收口当时仅登记NQ-V105-PLANNING / NOT_STARTED；后续实际阶段已由上方v1.0.5记录与机器区块更新。LIVE=DISABLED、Kill Switch=ENGAGED，Java仍是唯一canonical交易authority，Python无交易权限。

本次五项文档校验、准确文档commit/PR/merge/CI与精确清理结果单列于仓库外E:/Project/NQ_V104_POST_RELEASE_CLOSEOUT.md，不预填未来CI/合并，也不替代正式Source身份。

## 历史记录：v1.0.4功能接受与发行准备

以下保留发行准备形成时点，不覆盖上方已发布事实或机器authority。

V104_FUNCTIONAL_CLOSEOUT_ACCEPTED；功能范围COMPLETE，开发Schema V52。本轮V104_RELEASE_READINESS_QUALIFIED：Self-Hosted与独立Python Companion仅在实际Windows范围QUALIFIED_FOR_VERIFIED_SCOPE。机器work pair绑定被接受的固定Source f5a24b5d9ac5c89dc7fbf6a53361f5d2b1a31bd0 / Source CI41374718081（pull_request、exact head、9/9 SUCCESS），不是自指本轮治理文档提交。Source Tree=f23c233c6c29d1ce37fe4f687d8b5a4255a32d46；PR103 merge=13c487057c7d810129bcc53240515a5d1d724cfb / post-merge CI41376688035（push、exact merge、9/9 SUCCESS），tree与Source相同。后续治理文档CI另行绑定，不能替代源码或历史功能CI。

Self-Hosted RC1 Manifest SHA256=075ca48be9e2567832d208df4a04ec0bf76568953f9b8e32896fbfb436946119，ZIP SHA256=a600f4ead0f88aa8580ab46c8cb7f24450546353d10ce3cb061929c94b6973d4；Companion ZIP SHA256=96570df41f087c3fec649732c3cc93308161d81443c068316351a7c487176135，Wheel SHA256=51b44f0c528e0dd631cde894286f0840c892a69857c0806131d0d0849e3ef8a9。两资产同源、独立投影；V1～V52原字节不变，无新migration、Java业务或Python数学变化。

实际范围：Windows11 amd64 / Docker Desktop Linux Containers / PostgreSQL16.15 / V52；Companion Windows amd64 / CPython3.11.9 / NumPy2.3.5。新安装、实际ZIP离线安装及CLI/完整字节复现、包级备份恢复、非空正式v1.0.3/V52→v1.0.4/V52普通升级、正式包只读诊断/研究交接、主动回滚及一次真实失败更新自动恢复均有独立范围证据。原24h观察/固定asOf/NOT_COMPARABLE/经济事实及3003对封存文件均保持，不重复自然观察。

首个取证driver因历史sim_pnl_snapshots的13728行超过10000行测量预算而FAILED；UPGRADE_QUALIFICATION_02完整读取132表并完成升级/页面/主动回滚，但其恢复控制器在启动更新前因输出目录缺失而FAILED、实际注入0次。两轮原FAILED保留，不改脚本追认为PASS。RECOVERY_QUALIFICATION_03以执行前冻结的新身份完成唯一一次实际故障：原update仍exit1，原安装器自动恢复1.0.3/V52，pending清除，132表历史行及稳定控制一致，canonical32完全匹配；两张运行表仅预先列出的时间字段推进，raw DIFFERENT保留，不宣称物理库或全部raw相同。

资格资源为任务本地隔离实例，已在验证后正常停止并保留DB/配置/备份/包/证据。整体决定是对已验证范围的资格收口，不把两个失败driver或原失败更新改判PASS。准确证据与原始限制见仓库外E:/Project/NQ_V104_RELEASE_READINESS.md及NQ_V104_RELEASE_NOTES_CANDIDATE.md。

唯一下一任务NQ-V104-RELEASE-FINAL-ADMISSION / NOT_STARTED。最新正式发行仍v1.0.3；未创建v1.0.4 Git Snapshot、Tag或Release，Publication Authorization=NOT_GRANTED。Linux/macOS/ARM64、其他Python、Public Demo、生产部署与真实资金均未获本轮资格/授权，LIVE=DISABLED、Kill Switch=ENGAGED。

| 阶段 | 实际接受身份及范围 |
| --- | --- |
| V104-01 | LOCAL NATURAL-TIME ACCEPTED；实际运行v1.0.3 Source 5f770f60e2b6f11b376535b865a60ef5976db3c1；[2026-10-31T09:00:00Z,2026-11-01T09:00:00Z)真实公开24/24小时，Canonical事实一致、一次原进程重启后推进。无该阶段源码提交，不编造CI。仅此窗口/记录owner，不证明长期盈利或全故障恢复 |
| V104-02 | candidate 66f345c4f048f0bb7009b2502eb27c65e60f80a9；PR100；merge 272421ffee8dfcede912083f1b793b372bfef991；post-merge CI41307607932，exact merge / push / 9/9 SUCCESS。事件诊断只读，原目标NOT_COMPARABLE及精确asOf保留 |
| V104-03 | candidate 46159c1e687d4ec1089b8d10cac61f532897f512；PR101；merge fee19f76e6a30da1a80227275389e0aca98341bf；post-merge CI41321924996，exact merge / push / 9/9 SUCCESS。独立Companion离线交接；固定输入/参数/时间/数值运行时可完整复现；Java只核验身份/格式/摘要 |

历史V103-03接受pair仍为fe206edffd937c871323278891532b694a47f3ab / CI41048377808，不能被本轮文档CI替代。机器最新accepted pair绑定V104-03候选及其最终PR CI；合并CI另列，GateZ冻结身份不变。

V104-03 PR CI41317985113 attempt1 / job124881994141在ForwardSimEvaluationPostgresIntegrationTest:259预期UNAVAILABLE、实际NOT_COMPARABLE，失败原记录保留；同候选一次失败job重跑及merge新CI成功，根因UNRESOLVED。不能声称已修复或确认基础设施原因；本轮发行影响以新候选准确CI和包级证据另行裁定。

原目标checksum 481c32bc6d7277e47310bd60061c6aa35f911c690639e003f0fb6c9c0046215e、asOf=2026-11-01T09:15:05.667317Z、原26决策/1Order/1Trade/6Ledger/1Position及封存证据不变；研究观察OPEN与continuous STOPPED/两jobs OFF分别保留。功能及发行准备报告位于仓库外E:/Project/NQ_V104_FUNCTIONAL_CLOSEOUT.md和NQ_V104_RELEASE_READINESS.md，后者只有实际完成后才形成资格结论。

## 已发布v1.0.3固定身份与历史下一阶段

NQ v1.0.0、v1.0.1、v1.0.2、v1.0.3均为 **RELEASED**。v1.0.3已正式发布，三个业务阶段、功能收口、限定范围发行准备与最终准入均完成；本次只是发行事实和当前文档同步，不重新资格化、不增加功能或审查阶段。

| 发行身份层 | 固定事实 |
| --- | --- |
| Qualified Source Commit / Source Tree | 5f770f60e2b6f11b376535b865a60ef5976db3c1 / bf7ad89766deb01ccd468d6c39dc7c0b672a6f64 |
| Qualified Source CI | [41078509409](https://github.com/ling5477/nexus-quant/actions/runs/41078509409)，准确Source head、pull_request、completed/success、9/9 SUCCESS |
| Development Merge / Merge CI | 1badf22e976efef4e2582885046eb64fa678e40c / [41082190021](https://github.com/ling5477/nexus-quant/actions/runs/41082190021)，准确merge head、push、9/9 SUCCESS；tree与Source相同 |
| 无父Release Snapshot / Tree | 29677025572536bcab0ce2bf77ac46fe766cf844 / 294085f526528afb780d4ee152f1abc0333d732a，2228文件、parents=[] |
| Annotated Tag / Object / Peeled | v1.0.3 / 03da66b14beeda90152758d06e9d215431407696 / 29677025572536bcab0ce2bf77ac46fe766cf844 |
| Release / Published | [v1.0.3 / 429746750](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.3) / 2026-10-31T06:00:01Z（北京时间14:00:01），draft=false、prerelease=false |
| Snapshot CI / Post-release Documentation CI | Snapshot CI=NOT_RUN；发行后文档CI单独绑定本次文档commit/PR/merge，不替代正式Source或业务接受pair |

Self-Hosted Source Manifest SHA256=9400efd78ebb0d0b38b4a5593a68b199636f226344e96275e7c65a2fe86d7484；Release Source Hash=82cfa1be500dad60fd24bf34a76d4efd8639366def0234866c08b3d9a41cec2e；Package Manifest=d985d38099f11beca3f3ef98bf4f320e93f4c54d54b5b400473d7e89e8f47734；images-amd64.tar=b6bcb3318900ac9ab807cd6320b68f205f70be0504247eae45b37cc3a5aacfc1。

Companion Source Manifest SHA256=0235f0455f73785e1033020454a4a313ca8673c1a4c0fb8a4b9f9ad651f5e1cc；Source Hash=676ac7a89edb6ecb30cfef9f181855e38e6bc280ba3a42b99730112d213e9bad；Companion Manifest=286493b957a20316e1b4c57480762cf09c89a2fbdb0fe07ed48e212a867aaaae；Wheel=32f0af7fcea903349dd4f3b7ccbd1a6bb5fe8882d0c60b5641afd2d371edf499；Dependency Manifest=990f0ad9141d3e9c1889c0f893ab749ee25b37b62c11e6c7c0a3253a7a422b39；NumPy Wheel=a414504bef8945eae5f2d7cb7be2d4af77c5d1cb5e20b296c2c25b61dff2900c。完整公开映射见[provenance](https://github.com/ling5477/nexus-quant/releases/download/v1.0.3/NexusQuant-1.0.3-provenance.json)，类型UNSIGNED_RELEASE_SOURCE_MAPPING，不是数字签名。

### 六项已发布资产

| 正式资产 | GitHub ID | Bytes | SHA256 |
| --- | --- | ---: | --- |
| NexusQuant-1.0.3-windows-amd64.zip | 694496626 | 320966803 | fa743eaeb202abfbfef820ff17900a42692318242b6309b4b712a5b493679e61 |
| NexusQuant-1.0.3-windows-amd64.zip.sha256 | 694494770 | 101 | f05b7f8b5c09166e7e181549343e7f6cc9a04d46426ee3dc3ba670ffc0388cbe |
| NexusQuant-Python-Research-Companion-1.0.3-windows-amd64-py311.zip | 694496245 | 13107099 | bfd099adbe85c82781e8f00fd07ec51feb9b8b71cc8dbcf495b2386952edcb0b |
| NexusQuant-Python-Research-Companion-1.0.3-windows-amd64-py311.zip.sha256 | 694495179 | 133 | d321839f21724a5abc3f96cf883bceb3c7bc276305320fcfed3bec33ae6a74f0 |
| NexusQuant-1.0.3-provenance.json | 694495620 | 17062 | 76fd5f9f6180c173fc140120bb1a19dbd8959a69b4108425b9864eb0bdaffada |
| NexusQuant-1.0.3-provenance.json.sha256 | 694494510 | 99 | 1cee3662b39d4bf413f2d7356a68e77340e167277a647098d0edf260803c192b |

六项均为uploaded；正式发布阶段已逐项做匿名完整下载/大小/SHA256核验，未用Range替代完整文件。发行后本轮只读复核GitHub固定身份与本地原件摘要，不重新下载全部大包或运行安装/升级测试。两ZIP原字节、正式Snapshot/Tag/资产和历史资格证据保持不变。

正式范围仅Self-Hosted Windows 11 amd64 / 已安装且运行的Docker Desktop Linux Containers / PostgreSQL 16（本包16.15）/ Flyway V52，以及独立Python Companion Windows amd64 / CPython 3.11 x64（实际3.11.9）/ NumPy 2.3.5离线安装。两个组件同源、各有独立ZIP/来源hash；Companion不进入Java运行时、Compose或Self-Hosted Snapshot，不拥有交易权限。普通直接升级仅正式v1.0.2/V49→v1.0.3/V52。

原Whole-run=FAILED / RETAINED，原Update Exit=1 / RETAINED，Raw Comparison=DIFFERENT / RETAINED。后续RECOVERY_RECONCILIATION_02只使Recovery=QUALIFIED_FOR_HISTORICAL_DATA_AND_STABLE_CONTROLS：同一实际故障的历史业务/经济事实与稳定控制恢复正确；scheduled_job_controls及tenant_work_scan_cursors两行后续核对只有四个运行时间字段推进。首次/后续采样不同，不宣称全部raw、全部时间戳或物理库相同，不把原FAILED改为PASS。

保留历史C4 NOT_ACCEPTED / EVIDENCE_GAPS、owner ACCEPT_WITH_EVIDENCE_EXCEPTION与72小时WAIVED；180天不是多年研究或长期策略优势，回放availableAt为实验假设且留出已暴露，Forward合成时钟不等于自然长期观察，Python探索统计不证明可持续盈利。Linux/macOS/ARM64、其他Python及Public Demo未取得本版正式资格，旧Linux低内存600秒仅SCOPED_PASS、长期NOT_VERIFIED；旧research/py安装提示和本地128项工具failure1/skip1保留。LIVE=DISABLED、Kill Switch=ENGAGED，不开放真实资金自动交易。

最近业务接受pair继续为NQ-V103-03 / fe206edffd937c871323278891532b694a47f3ab / CI41048377808；GateZ冻结身份不变。该次发行后文档同步当时仅登记NQ-V104-PLANNING / NOT_STARTED；该历史入口已由顶部机器区和v1.0.4接受索引推进，不作为当前待办。

[TESTING](TESTING.md)与[WORKLOG](WORKLOG.md)仅追加本次事实。实际文档commit、PR、merge、各自准确CI与清理记录在仓库外 E:/Project/NQ_V103_POST_RELEASE_CLOSEOUT.md；新文档提交永远不替代上述正式Source Commit。

## 历史记录：v1.0.2发行与v1.0.3候选准备

以下保留既有原文的形成时点，包括旧“当前”、NOT_RUN及下一任务描述；它们不覆盖本页顶部机器authority和上述已发布1.0.3事实。

NQ-V103-FUNCTIONAL-CLOSEOUT 已于2026-10-30接受，三个业务阶段功能范围COMPLETE，开发Schema V52。当前执行 NQ-V103-RELEASE-READINESS：版本/正式白名单与独立Python Companion交付准备；顶部accepted pair继续记录最近已接受业务候选，不提前绑定新的源码CI或包资格。v1.0.3未创建Tag/Release，安装/升级/恢复与离线Wheel资格以仓库外准确候选报告为准。用户明确授权本轮Git交付与隔离发行资格，不授予生产或真实交易权限。

NQ v1.0.0、v1.0.1、v1.0.2 均为 RELEASED。v1.0.2 已于 2026-10-29T10:15:34Z 正式发布：[NexusQuant v1.0.2](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.2)，Release ID=`427705563`，draft=false、prerelease=false。本次发行后文档同步不改变任何已发布身份。

| 身份 | 固定值 |
| --- | --- |
| v1.0.2 Source Commit / 包 SOURCE_SHA | `e4eca0b23c769602999043b3b95b8777a33bd285` |
| Source Tree | `cfab9f904dbefdca4dbe6eefd1bc88d568646451` |
| Source CI | [40720379547](https://github.com/ling5477/nexus-quant/actions/runs/40720379547) / exact source head / 9 of 9 SUCCESS |
| 无父 Release Snapshot / Tree | `6b5ddcfac9f9ac02e343975ffe2d061df9785318` / `67c74aed5613c3769ed6621a404fe186c488e873`（2211 文件） |
| Annotated Tag / Tag Object | `v1.0.2` / `f078dad1e4122eba55179c5bb426a1134df60924`，peeled target 为上述 Snapshot |
| 发行分支 / schema | `release/1.0.2` / V49 |
| RC3 ZIP SHA256 | `158b7ccc42fb333f4031ceae12fc756ea1f340603ca9aef2f92a63946c67c048` |
| Package Manifest SHA256 | `74406593acccdc452004067a5877a080d7dff596d9417f0af60e54aceb200d5f` |

V102-01～05 已完成；顶部 accepted_batch 记录最新开发功能的实施与接受 CI，不替换上述固定发行身份。固定 RC3 已取得正式准入：Windows 新安装、v1.0.1/V47→v1.0.2/V49 普通升级、历史数据保留、包级备份恢复、主动回滚、真实失败更新自动恢复均 PASS。原 update 失败返回 exit1，原安装器自动恢复 V47 及原资产，122 张旧表/32 张业务表恢复检查点一致，pending 清除、成功回执、健康和登录通过；不是用主动 rollback 替代自动恢复。证据索引及适用范围见 [TESTING](TESTING.md) 的 2026-10-29 发行收尾追加记录。

正式范围仅 Self-Hosted / Windows 11 amd64 / Docker Desktop Linux Containers / PostgreSQL 16（本包 16.15）/ V49；支持 v1.0.1 普通更新，不支持 v1.0.0 直接普通更新到 v1.0.2。四项公开资产大小及完整 SHA256 已复核；provenance 为 UNSIGNED_RELEASE_SOURCE_MAPPING，不是独立数字签名。Snapshot CI=NOT_RUN；上述 9/9 是 Source CI，本次开发文档 CI 另行绑定实际提交。

保留限制：Linux 低内存实际安装、一次重启和 600 秒运行仅 SCOPED_PASS，正式 Linux 支持 NOT_QUALIFIED、长期稳定性 NOT_VERIFIED。低于 4 GiB 为警告→LIGHT→继续（768m/512m/128m），不保证长期稳定性；既存 3.99 GiB 硬拒绝断言为有证据的非阻断旧预期，原失败保留，后续可定向修正测试，本轮不改测试。历史 C4 原审查 NOT_ACCEPTED / EVIDENCE_GAPS、所有者例外及 72 小时重跑豁免均保留。Public Demo 不包含在本次正式发行中，LIVE=DISABLED、Kill Switch=ENGAGED，不开放真实资金自动交易。

v1.0.2 开发与产品发布主线已完成。NQ-V103-01 有界长历史研究的功能候选 `68d757748f2958fef501996a0bf0d3dac24df869` 已通过 [CI 41004482332](https://github.com/ling5477/nexus-quant/actions/runs/41004482332) 的 9/9 必要检查：OKX SPOT BTC/ETH 1h 的 1～180 UTC 日、最多4320根、V2不可变冻结引用、原正式回测/实验和90/180日预设WF。开发 schema 为 V51，正式发行仍为 V49。旧720输入与Continuous SIM边界保持，未自动激活、发布或下单；详见[实施证据](evidence/NQ_V103_01_HISTORICAL_RESEARCH_EXPANSION.md)。

NQ-V103-01 已由 PR #94 交付，当前02的开发基线为 `96e011cb3b7edbba3e62dd85ad0b7fc2469a74b7`。NQ-V103-02 前向 SIM 评价与人工复盘已实现：功能接受 head=`f8fd3a45385708e72436c4ac57c3565b8f7e627d`，准确 [CI 41029376114](https://github.com/ling5477/nexus-quant/actions/runs/41029376114) 为9/9 SUCCESS。原 canonical 分析增加有界1～90日UTC/asOf观察、覆盖与逐项指标状态；V52只持久化研究目标及追加人工复盘，STOP不影响SIM执行。真实隔离PG、Chrome闭环、历史研究/SIM边界回归及一次独立定向审查均通过；合成时间推进不代表真实长期观察。开发schema为V52，正式v1.0.2/V49不变，详见[02实施证据](evidence/NQ_V103_02_FORWARD_SIM_EVALUATION.md)。

02已由PR #95合并，03起始dev基线为 `df2d8057afc0e6ce7f742ccbacfe30ac2a99db46`。NQ-V103-03离线Python因子研究已完成：功能接受head=`fe206edffd937c871323278891532b694a47f3ab`，[准确CI 41048377808](https://github.com/ling5477/nexus-quant/actions/runs/41048377808)为9/9 SUCCESS，Python3.11质量门禁通过。原V2冻结只读导出、三个因子、purged时间切分/块Bootstrap、独立诊断Artifact及原研究页只读预览形成闭环；真实隔离PG/Chrome BTC4320和ETH2160往返、54表零差异及一次独立审查PASS。没有新表或交易事实，开发schema仍V52，正式v1.0.2/V49不变，见[实施证据](evidence/NQ_V103_03_PYTHON_FACTOR_RESEARCH.md)。同一[PR #96](https://github.com/ling5477/nexus-quant/pull/96)的最终文档head、merge与post-merge CI另行绑定，不能用功能接受pair替代。下一任务仅 `NQ-V103-FUNCTIONAL-CLOSEOUT`，机器next_action的PLAN后缀表达待后续指令，不自动执行closeout、构包或发布v1.0.3。以下旧阶段文字只表示对应历史时点，不覆盖当前正式发行及开发状态。

以下发布准备文字为2026-10-20历史记录，不重新触发发布审计，也不覆盖当前迭代。历史 Gate、C4 原审查与例外决定不变，LIVE保持关闭。

## 历史 V1 Release 准备

截至 2026-10-20，dev 集成源码为 `565764cce5862ecc02ca7d1ce18d56fc382d8841`，tree=`39d472ade2d678e0e053875fcd425611f991614f`；PR #64 已合并，同一 head 的 CI `39373837941` 为 completed/success、9/9 SUCCESS。该CI只绑定集成基线，新文档与Snapshot提交的远端CI必须单独获得。

C1/C2/C3 已完成；下一阶段是解决 Release 发布门槛，再进入版本迭代。C4 的实际原始终态为 **72小时观察完成 / NOT_ACCEPTED / EVIDENCE_GAPS / SAFE_STOP_CONFIRMED**：候选 `064b6801f08486943c6e4691537de641dcd25c4d`、release=`nq-064b6801f084-04b6ffbe6403e926`，缺 T+12/18/36/60h 定点 UI 证据。当前候选的撮合、记账、调度与 schema 差异已按正式白名单逐项绑定已有集成/CI证据及39项定向PG/HTTP/跨JVM证明；原C4不承担新增代码的正确性证明。旧 V58 不作为新 V34 的运行升级来源，正式安装仍要求空库。用户随后明确决定：`C4_OWNER_DECISION=ACCEPT_WITH_EVIDENCE_EXCEPTION`、`C4_72H_RERUN=WAIVED`，接受历史定点 UI 证据缺口并豁免72小时重跑；原审查仍为 `NOT_ACCEPTED / EVIDENCE_GAPS`，没有后续独立改判报告。这是单独的 owner 决定，不追认缺失证据、不改写历史审查；新增运行路径另由本次定向证据证明。

本次用户已授权Release Admission裁定；现有合同不禁止在保留原审查的前提下单列历史证据例外。历史定点UI缺口按 `ADMITTED_WITH_DOCUMENTED_EXCEPTION` 准入，新增行为由独立定向审查与上述证据覆盖，未降低或修改validator。`C4_REVIEW=NOT_ACCEPTED/EVIDENCE_GAPS`、`C4_72H_RERUN=WAIVED` 均保留。新文档提交及独立Release Snapshot仍须完成其准确SHA的远端CI，不能用565764cc旧CI代替；本地包冻结与公开发布分开记录。

保留技术接受身份：C1=`02536d050bdca953ddda54388735744bc15050c7 / CI 36705151215`（PR #61）；C2=`354c03415e2eb1fc40c289361d352301d2b555a5 / CI 37414767478`（PR #62）；C3=`07958d143bf05d7e37fd9aacf270244bc0ae5451 / CI 37418672434`（[原始证据](evidence/NQ_V1_C3_PRODUCT_UX_CLOSURE.md)）。以上均为各自9/9接受 pair，不由 dev 集成或本轮文档身份替代。

本地包 `C:/nq-v1-final-20261020-565764cc/package-amd64-final` 的 Release ID 为 `53dc4bd18e2797cfb1327a1c04c3ce374d7565d7db7c5b03d90b517b608f1949`，Windows 11 amd64 / 已运行 Docker Desktop 的隔离全新安装、PG16.15/V34、备份恢复和恢复后重启已通过，范围为 `QUALIFIED_LOCAL_SCOPED`，不等于公开发布或 C4 接受。运行入口 http://127.0.0.1:18580；保持 Web 请求/回执人工交接，不授予 Web 宿主执行权限。严格更新版本条件不满足，保留 `UPGRADE_NOT_VERIFIED`。

保留四项外部数据限制：`ACCOUNT-PERFORMANCE` 普通账户缺可信权益来源时不编造收益；`ACCOUNT-FEE-SOURCE` 不编造真实手续费；`PRICE-EVENTS` 不从 OHLC 编造实际发生时点；`LEGACY-VALUATION` 不更改旧 Paper 未知币种权益。`LIVE=DISABLED`、kill=`ENGAGED`，真实 provider/client/交易所写入关闭。

清理结果为 `NQ_V1_LOCAL_CLEANUP_PARTIAL / EXACT_RETAINED_RESOURCES`，不是全部完成。以 `E:/nq-v1-cleanup-20261020-565764cc/NQ_V1_FINAL_CLEANUP_REPORT.md` 为准；18580、18099 Demo、正式包、必要备份、C4与恢复证据保留。本轮未清理资产。

本轮正式清单内产品文档随新的本地开发提交、独立白名单Snapshot和新目录发行包共同冻结；来源及最终摘要见 `C:/nq-v1-freeze-20261020-565764cc/NQ_V1_FINAL_RELEASE_ADMISSION_AND_PACKAGE_FREEZE_REPORT.md`。旧包不修改、不复用旧摘要代表新内容。开发文档不进入Release，精确白名单不扩大。当前机器work batch指向尚未公开发布的新候选；远端exact-head CI未经执行，不声明已通过。

- C4 原始终态（本地证据，非Git文件）：`E:/Project/nexus-quant/artifacts/runtime/v1-c4-064b6801-20261006/attempt-02/evidence/final-rc-report.md`；JSON、final-evidence-index、controlled-restart 与 final-facts-review-confirmed 在同目录，均为只读历史。
- 本地发行：`C:/nq-v1-final-20261020-565764cc/NQ_V1_FINAL_LOCAL_RELEASE_REPORT.md`。
- 清理：`E:/nq-v1-cleanup-20261020-565764cc/NQ_V1_FINAL_CLEANUP_REPORT.md`。
- 本轮闭包/文档报告：`E:/nq-v1-release-closure-20261020-565764cc/` 下两份 NQ_V1_*_REPORT.md；机器证据在其 evidence 目录，独立 Git-blob 快照为 release-source-565764cc。

## 冻结 Gate 与历史接受索引

下文保留历史身份；其中生产 runtime stopped、旧 schema 和旧 next action 仅属于对应历史时点，不覆盖以上 V1 本地运行事实。`production_soak=COMPLETED` 是原 Gate 机器字段，不等于本次 C4 接受。

## 1. 当前阶段

- GateY：`FROZEN / ACCEPTED / TAGGED`（已冻结 / 已接受 / 已打 tag）；strict archive 为 [../gates/gate-y/README.md](../gates/gate-y/README.md)，freeze commit=`72fbf5e78f217a02b572a54fadb17dea204b594f`，annotated tag=`nq-gatey-freeze`，tag object=`c84f412e1da652e85158c5478997945d3065e575`，peeled commit 与 freeze commit 一致。
- GateAUDIT：`FROZEN / ACCEPTED / TAGGED`；freeze commit=`a4cf8516382b47112852fc3f8dd9e5a65a80f993`，tree=`557bb3fa6549732cc5bdf2d40251c31a963f83a0`，annotated tag=`nq-gateaudit-freeze`，tag object=`4ee65d68471c5e25874ab6a08c3e9fc420f667b7`，peeled commit=`a4cf8516382b47112852fc3f8dd9e5a65a80f993`。`dev` exact-head CI=`35840126216 / push / completed / success / 9 of 9`；release checker 与 release-mode archive checker 均 `PASS / errors=0`。13-role archive 保持 pre-tag snapshot 语义；post-tag freeze 由 Git tag 与本 current authority 表达。Phase7-E 与 Phase7-F authority synchronization 已完成；post-GateAUDIT Git cleanup 按用户接受的 disposition 为 `COMPLETE`，保留的历史本地分支及 worktree 属于非阻断残余。
- GateZ：`FROZEN / ACCEPTED / TAGGED`。13-role strict archive 见 [GateZ archive](../gates/gate-z/README.md)；freeze commit=`d106775b6c8a9e17cddb6b99e96c9420fa46df63`、tree=`1bf0f4734b02cbc7f2b4a48ce308c9f492f26e98`、annotated tag=`nq-gatez-freeze`、tag object=`05f3f31975394aa787745adf5414ad8467b8c17b`，本地与远端 peeled commit 均为 freeze commit。`dev` exact-head push CI=`36540779142 / completed / success / 9 of 9`；release 与 strict archive 检查 errors=0。归档中的 `PRETAG / TAG_PENDING` 保持历史快照原义；post-tag current authority 由本机器区块表达。V1 planning 交付动作以顶部机器区块为准。
- GateZ 账户差异根因检查：技术 PR #42 合并于 `f7a5faa782e55a87f263f7fefba4b717599396d9`，其 `dev` exact-head CI `36302559099` 为 9/9 SUCCESS；release `nq-f7a5faa782e5-20670623964ad074` 已普通 install/activate，PG16/V54 只读 validate 通过，migration 执行数 0。本轮唯一新 OKX 观察的 typed 结果为 `UNKNOWN / BALANCE_SEMANTIC_MISMATCH`：本地账户快照无 SIM/LIVE 环境语义，不能与 OKX 余额同口径比较。确认 7 种外部正余额资产、其中 5 种无本地快照行；BTC 为正且低于当次公开最小数量；本地 BTC/USDT 快照为 2026-08-26，时间因果未证明。正式采集器因空 `expiresAt` 触发 `AttributeError`，原始验收为 `QUALIFICATION_BLOCKED_COLLECTOR_ATTRIBUTEERROR`，不追认 PASS，也不标记 `ACCOUNT_DIVERGENCE=EXPLAINED`。10 次固定 GET、交易 mutation 0、五类 canonical 交易事实内容未变；终态 Java/MainPID=0、LIVE=DISABLED、kill=ENGAGED。先解决快照余额的 LIVE/SIM 语义与新鲜度来源，再决定是否有精确金额差；详见[本轮只读根因检查证据](../archive/gate-z/evidence/gate-z/OKX_ACCOUNT_DIVERGENCE_READONLY_ROOT_CAUSE.md)。
- GateZ 账户快照 provenance：技术 PR #44 的 `dev=5197b128131aa21be7705ee6cf3619db3cec00bb / exact-head CI 36314244328 / 9 of 9 SUCCESS` 已接受。PG16/V54 的 canonical backup 与隔离恢复通过后，生产仅执行 V55，Flyway validate 为 V55/pending=0/failed=0；两条历史快照的新 provenance 字段仍全为 NULL，旧字段指纹不变。`nq-5197b128131a-39f54b083d7e0571` 已普通 install/activate，`/current` 与 activation head/journal 一致，终态无 Java 进程、LIVE=DISABLED、kill=ENGAGED。没有新的 OKX private observation；collector 原正式源码未找回，状态为 `COLLECTOR_SOURCE_UNAVAILABLE / DEFERRED_NON_BLOCKING_FOR_SNAPSHOT_SEMANTICS`。既有 divergence 仍为 UNKNOWN，不追认 `ACCOUNT_DIVERGENCE=EXPLAINED`。详见[生产 V55 与 release 证据](../archive/gate-z/evidence/gate-z/ACCOUNT_SNAPSHOT_PROVENANCE_PRODUCTION_V55.md)。
- GateZ 账户只读对账模型修复：技术 PR #46 已合并，`dev=dc0b01e5653d6718a00b0d667bc2440c47b49b55 / exact-head CI 36326961228 / 9 of 9 SUCCESS`。`WHOLE_VENUE_BALANCE_RETIRED_FROM_MANAGED_DIVERGENCE`、`EXTERNAL_ACCOUNT_CONTEXT_SEPARATED`、`NQ_MANAGED_RECONCILIATION_SEMANTICS_ACCEPTED`：全账户余额、未归属资产/订单、BTC dust、非现货仓位仅作上下文；托管聚合限已证明归属且同义、新鲜的 NQ LIVE 活跃 OKX 订单，结果为 `MATCH / DIVERGED / UNKNOWN / NOT_APPLICABLE`。隔离 PG16/V55 的 26 项集成测试与 27 项单元测试通过，完整 backend Maven 通过；独立 correctness 审查及受影响复审最终 P0/P1/P2/P3=`0/0/0/0`。本次无 migration、OKX 请求、凭证读取、交易 mutation 或生产部署。历史 `REAL_ACCOUNT_READONLY_FACTS_QUALIFIED`、当时的 DIVERGED 与 `UNKNOWN / BALANCE_SEMANTIC_MISMATCH`、采集器失败均保持原结果；本次代码/CI 不构成新的真实账户观察。`LIVE=DISABLED`、kill=`ENGAGED`。
- GateZ 公开市场全窗口 SIM 回放：`NQ-GATEZ-PUBLIC-MARKET-FULL-WINDOW-SIM-REPLAY` 已由技术 PR #48 合并，`dev=1ace052903b6bf70af41f1cf77c72b5157e3c6c8 / exact-head CI 36370231759 / 9 of 9 SUCCESS`。既有冻结 OKX SPOT / BTC-USDT / 1h 公开响应的 72 根已收盘 bar 在隔离 PostgreSQL 16 / V55 中逐根消费，A/B 两次独立重算的决策、canonical Order/Trade/Ledger 和资金、仓位、PnL 语义轨迹相等；第三次独立反事实回放验证未来 bar 变异不改变先前信号及已发生经济事件。同一 logical run 重复推进不增添经济事实，缺失/重复/乱序/未收盘 bar 与 dataset、策略、成本、规则身份漂移均拒绝。实际每次 22 Order、22 Trade、90 Ledger entries；最终 cash=`100.96886500`、position=`0E-8`、PnL=`0.968865000`。本地 PG 定向测试 12/12、完整 backend Maven 与独立只读审查 P0/P1/P2/P3=`0/0/0/0`；`FULL_WINDOW_SIM_DECISION_STABILITY_P2=CLOSED`。公开规则是采集时观察的冻结回放假设，费用和滑点是非零实验假设；无 migration、OKX 调用、凭证读取、生产部署或真实交易 mutation，LIVE=`DISABLED`、kill=`ENGAGED`。
- GateY-6F：`ACCEPTED / CI GREEN / MINIMAL LIVE PILOT VERIFIED`（已接受 / CI 已通过 / 最小实盘 pilot 已验证）；production pilot release=`8e3dd0cf6104eb85f36a0e434ca51ea9d903705a`，CI run=`32978280738 / completed / success / 10 jobs`。
- GateY-FREEZE：`ACCEPTED / CI GREEN / TAGGED`（已接受 / CI 已通过 / 已打 tag）；exact-head CI run=`33037514013 / completed / success / 11 jobs / bad=0`，archive/release post-tag checker errors=0。
- GateAUDIT-0C-R3-DOC-LINK-LINUX-REMEDIATION：`ACCEPTED / CI GREEN`（已接受 / CI 已通过）；immutable acceptance pair=`40e1077e1fe735a3d250f094caaa24e437e8ea3f / 33306024232`，blocking jobs=`11/11 SUCCESS`。Linux CI 已关闭 P1-01 authority fixture、P1-02 Java verifier 与 doc-link hidden-root portability finding；P0=0、P1=0。
- GateAUDIT Phase 3：`COMPLETE / READY_FOR_PHASE4`；正式 findings=`P0 0 / P1 4 / P2 8 / P3 1`。Tier A F-001～F-004 均已接受；剩余 capability gaps 已进入 Phase4 closeout disposition，不把 Phase5/Phase6 后置能力写成当前已实现。
- GateAUDIT-PHASE4-L3-PROOF-FOUNDATION：`ACCEPTED / CI_GREEN`；immutable acceptance pair=`95b859ee61a8e7f0a725e29877e7303ea4453b1a / 33347091147`，exact-head CI=`11/11 SUCCESS`。F-001 不在本任务重新 Review。
- GateAUDIT-PHASE4-F004-TRADE-LEDGER-CONVERGENCE：`ACCEPTED / CI_GREEN`；immutable acceptance pair=`18efc06c380d2b411ba7d5f651e7e441247a1b96 / 33358364678`，exact-head CI=`11/11 SUCCESS`。
- GateAUDIT-PHASE4-F002-RESTART-PROOF-FOUNDATION：`ACCEPTED / CI_GREEN`；immutable acceptance pair=`0651a7365d1a6afe453d75c8abd3975d458e0b7a / 33387882472`。R1/R2 forked-JVM proof 与 CI datasource binding remediation 已由 exact-head CI 接受，且不等于 Phase6 full L4 qualification。
- GateAUDIT-PHASE4-F003-ORDER-EXECUTION-IDENTITY-CONVERGENCE：`ACCEPTED / CI_GREEN`；immutable acceptance pair=`327c2229e89c076eace60046b79ec02c622a7fe4 / 33399190770`，exact-head CI=`11/11 SUCCESS`。ordinary Order 是唯一 execution fact，ExecutionIntent 只编排已存在 Order 的外部动作。
- GateAUDIT-PHASE4-REMAINING-DISPOSITION-AND-CONSOLIDATION：`COMPLETE / ACCEPTED / CI_GREEN`；immutable acceptance pair=`7ca1fc92f8900e3e9d19184fccd40569f233823f / 33405549149`，exact-head CI=`11/11 SUCCESS`，blocking P0/P1=`0/0`。该 pair 是 Phase4 capability acceptance authority，不由后续 current-fact synchronization commit/CI替代。
- GateAUDIT Phase5A：`ACCEPTED / CI_GREEN`；immutable acceptance pair=`d1d20f4087cd337e0b21037b38b377bcbe25499f / 33505000903`，exact-head CI=`completed / success / 9 of 9`，blocking P0/P1=`0/0`。P5-F001=`ACCEPTED / CLOSED`（local baseline与后续remote enforcement均已接受）；P5-F004与P5-F006=`ACCEPTED / CLOSED`；P5-F005=`INTERNAL_SBOM_PROVENANCE_ACCEPTED`，platform attestation仍为`DEFERRED_UNTIL_EXPLICIT_AUTHORIZATION / id-token NOT_GRANTED`。`IMAGE_DIGEST_RUNTIME_PULL_PENDING_EXACT_HEAD_CI`与`CRITICAL_E2E_ADMISSION_PENDING_FIXTURE_REPAIR`已由该exact-head CI关闭；remote required checks现已由ruleset `22381941`在`refs/heads/dev`生效并接受，effective checks=9/9。
- GateAUDIT Phase5B：`ACCEPTED / CI_GREEN`；immutable technical pair=`a12ec821fee9dcadaa11428f1db0a065614fb58b / 33615809848`，tree=`40421839abdb44ebd5e934add03fba85d78feab6`，exact-head CI=`9/9 SUCCESS / failed 0 / skipped 0`。Canonical release=`nq-a12ec821fee9-a9a98236663bba0b / COMMITTED_CLEAN / deployable=true / authorizationEligible=true`，build→external admission→verify→install→activate→active verification全部成功；该历史Phase5B pair的PostgreSQL 16.15 schema restore至V46、pending=0、backup integrity、Flyway validate、repository/app-context smoke均通过，PG17 wrong-major提前拒绝。Critical E2E current baseline=`5 specs / 27 cases`（loopback=`25/25`、real-backend=`2/2`），Idempotency-Key fail-closed实际执行并通过。P5-F002与P5-F003=`ACCEPTED / CLOSED`；P5-F008=`ACCEPTED / CLOSED`；P5-F007为`ACCEPTED / CLOSED`，P5-F009为`ACCEPTED / CLOSED`。remote enforcement现为`APPLIED / VERIFIED / ACCEPTED`（ruleset `22381941`，`refs/heads/dev`），platform attestation仍`DEFERRED`。

- GateAUDIT Phase5 F008：`ACCEPTED / CLOSED`（已接受 / 已关闭）；Final Closure Review=`PASS / P0_0 / P1_0`，implementation commit=`716199a7cb836a5eaf43a88b0de6db0f47a75e91`，immutable technical acceptance pair=`614359fc7f25227f736fbb1c11c7d584da1f0627 / 33978394774`，exact-head CI=`completed / success / 9 of 9 / failed 0 / skipped 0`。`614359fc7f25227f736fbb1c11c7d584da1f0627`属于`accepted CI test-harness compatibility remediation`，不构成新的F008 implementation finding。Mandatory Maven与YAML semantic validator通过，mutations=`135 REJECTED / 0 ACCEPTED`，R06/R09/R10均拒绝；本轮只接受已有review/CI证据，不重跑技术测试。详见[post-CI acceptance evidence](../audit/evidence/GATEAUDIT_PHASE5_F008_POST_CI_AUTHORITY_ACCEPTANCE.md)。历史失败与remediation attempts保留在原evidence和append-only ledgers。

- GateAUDIT Phase5 F007：`ACCEPTED / CLOSED`（已接受 / 已关闭）；implementation与accepted technical head均为`0e2efdeb236c185dbace67bb22f94c6af64a563a`，immutable technical acceptance pair=`0e2efdeb236c185dbace67bb22f94c6af64a563a / 34009290836`，exact-head CI=`completed / success / 9 of 9 / failed 0 / skipped 0`，P0=0、P1=0。Scheduler/worker、reconciliation、ledger recovery与critical alert最小观测均已具备；既有observability测试10/10通过，Full Maven=1783 tests、0 failures/errors、53 conditional test skips；53是测试条件跳过，不是CI job skip。高基数metric tags=0、业务副作用语义变化=0；本轮仅接受既有技术与CI证据，不重跑qualification。详见[post-CI acceptance evidence](../audit/evidence/GATEAUDIT_PHASE5_F007_POST_CI_AUTHORITY_ACCEPTANCE.md)。本轮docs-only authority commit不替代该technical pair。

- GateAUDIT Phase5 F009：`ACCEPTED / CLOSED`（已接受 / 已关闭），local review=`CLOSED / PASS / P0_0 / P1_0`，P1-1/P1-2/P1-3均CLOSED。首次delivery=`85d11984d0c65b464ffe4858fe7fd1da51885f12`、failed CI=`34024011663`保留为失败历史；remediation/accepted technical head=`dbb8b9c6a2319338f5ca90b566ad494142a55e20`、CI=`34024427455 / completed / success / 9 of 9 / failed 0 / skipped 0 / cancelled 0`。本次authority同步不替换technical pair；详见[F009 post-CI acceptance evidence](../audit/evidence/GATEAUDIT_PHASE5_F009_POST_CI_AUTHORITY_ACCEPTANCE.md)。
- GateAUDIT Phase5 F001：`ACCEPTED / CLOSED`（已接受 / 已关闭）；remote enforcement事件为ruleset `22381941`创建，目标=`refs/heads/dev`，required checks=9；本轮只读重新验证ACTIVE、effective=YES、missing/unexpected/duplicate=0/0/0、GitHub Actions app=15368，P0=0、P1=0。正式authority acceptance与此前remote mutation分层，详见[F001 post-remote acceptance evidence](../audit/evidence/GATEAUDIT_PHASE5_F001_POST_REMOTE_AUTHORITY_ACCEPTANCE.md)。
- Phase5=`ACCEPTED / CLOSED`：total=9，accepted/closed=8（F001/F002/F003/F004/F006/F007/F008/F009），open/unclosed=1（仅F005 deferred/non-blocking），blocked=0、remaining blocking=0；非延期open=0。F005 internal SBOM/provenance已接受，platform attestation继续`DEFERRED / NON_BLOCKING / DEFERRED_UNTIL_EXPLICIT_AUTHORIZATION`，不伪装成CLOSED。既有ROADMAP闭合条件已满足，machine lifecycle无必须关闭全部deferred项的额外条件。
- GateAUDIT Phase6=`ACCEPTED / COMPLETE`；Phase6 L4=`ACCEPTED`，B0–B5=`ACCEPTED`，B6=`AGGREGATE_ACCEPTED / AGGREGATE_QUALIFICATION_ACCEPTED`。最终 technical SHA=`3d103cea2072b3c2d9d1009cc5841c18a958ee80`，exact-head CI=`34501806297 / 9 of 9 SUCCESS`；current eligible matrix=`28/28 ACCEPTED / missing=0 / invalid=0`，L4范围P0=0、P1=0。完整接受事实见[B6 aggregate evidence](../audit/evidence/GATEAUDIT_PHASE6_L4_B6_AGGREGATE_QUALIFICATION_ACCEPTANCE.md)。本次docs-only authority同步不替代该technical pair，Phase6 L5、L6-A、L6-B及L6均已接受，mandatory remaining=0；在该 Phase6 final acceptance 时，GateAUDIT 尚未冻结；后续 Phase7-A 至 Phase7-F 状态见当前 authority 与路线图。完整矩阵与各技术身份见[Phase6 final acceptance](../audit/evidence/GATEAUDIT_PHASE6_L5_L6_FINAL_ACCEPTANCE.md)。

## 2. Accepted pilot facts

- Scope：单账户、单 credential、OKX Spot、BTC-USDT、BUY LIMIT、pilot cap `<= 10 USDT`、人工受控。
- Execution：PLACE=1、PLACE retry=0、CANCEL=0、Attempt-02=`NOT_CREATED`、second PLACE=`NOT_EXECUTED`。
- Reconciliation：Order=`FILLED/LIVE`、Intent=`RECONCILED`、Receipt=`QUERY_CONFIRMED`、Trade=1、Ledger entries=4。
- Terminal：Lease=`CLOSED`、activeLease=0、Session=`LIVE_RECONCILED`、Authority=`CLOSED`、kill=`ENGAGED`、LIVE=false、runtime stopped、Transfer=0、Withdraw=0。
- Residual：`P2 / ORDER_VENUE_IDENTITY_MODEL_CONSISTENCY_RESIDUAL`；`Order.externalOrderId=NULL`，不阻断 freeze，本轮不得修改生产事实或代码清零。

## 3. Archive Compatibility Verification

以下字段只供最近已冻结 Gate 的 archive checker 校验，不属于 `nq-current-authority` schema：

```text
current_gate_status=FROZEN|ACCEPTED|TAGGED
current_gate_tag=nq-gatez-freeze
updated_commit=d106775b6c8a9e17cddb6b99e96c9420fa46df63
```

## 4. 安全与运行边界

- LIVE=`DISABLED`，kill switch=`ENGAGED`，activeLease=0，runtime stopped。
- 禁止再次 pilot、PLACE、CANCEL、第二订单、transfer、withdraw 或重新 DISENGAGE kill。
- 禁止修改生产订单、Trade/Ledger、lease/session/authority、生产数据库业务事实、credential、OKX 权限或重新部署 pilot runtime。
- Shadow trading 未启用；AI、DH runtime 与 Integration runtime 未开始。NQ-only 任务不声明 DH current authority。

## 5. 下一允许动作

- Phase6 L4/L5/L6=`ACCEPTED`，Phase6=`ACCEPTED / COMPLETE`。Frontend localization / Error UX / Error Catalog / stable error identity 前置工作包保持 `COMPLETED / ACCEPTED / CI_GREEN`，technical pair=`1b4c87129f2a79e13e379aa56501042ddd5bd42f / 35684433673`。NQ Console Visual System V3=`ACCEPTED / CI_GREEN`，固定 technical pair=`07453f8b16e798bd580070a3727aa9eb7e88a193 / 35720426791`。Phase7-A final baseline inventory=`ACCEPTED / CI_GREEN`，immutable pair=`baa01f0f0034bb46a24f9fe8f62acf60bb56e3f6 / 35729125034`，9/9 SUCCESS；21 行 acceptance owner、17 组 technical/CI binding、ancestry、17 行 residual、projection handoff 与 release boundary 均已收敛，P0/P1=`0/0`。完整 inventory 见[Phase7-A evidence](../audit/evidence/GATEAUDIT_PHASE7_A_FINAL_BASELINE_INVENTORY.md)。本次 authority sync commit 不替代该 pair。
- Phase7 B～F taxonomy normalization=`ACCEPTED / CI_GREEN`，pair=`8868edb248b614e360377317c9c17e8f1d7d8404 / 35734048380 / 9 of 9 SUCCESS`。B～F 分别唯一分类为 `IMPLEMENTATION / AUDIT / IMPLEMENTATION / RELEASE / IMPLEMENTATION`，且 predecessor-compatible；governance contract/lib/checker delta=`0/0/0`，UNKNOWN/AMBIGUOUS 继续 fail-closed。
- Phase7-B historical projection baseline verification=`ACCEPTED / CI_GREEN`，immutable pair=`fea0f1ce228ac7079a7873393daba2d1294fec58 / 35748394188 / 9 of 9 SUCCESS`；PG16 offline restore、source-only Decimal oracle、Position 与 latest Snapshot exact comparison、独立 `REVIEW_ONLY` 均通过。`HISTORICAL_PROJECTION_REPAIR_REQUIRED` 已精确 disposition 为 `CLOSED_BY_BASELINE_VERIFICATION / REPAIR_NOT_REQUIRED`，mandatory before/after=`1/0`，17 行 residual 保留、其余 16 行重分类=`0`，P0/P1=`0/0`。完整结果见[Phase7-B evidence](../audit/evidence/GATEAUDIT_PHASE7_B_HISTORICAL_PROJECTION_BASELINE_VERIFICATION.md)；该 pair 是 Phase7-C 的 immutable input，不覆盖当前 next action。
- Phase7-C readiness repository audit=`ACCEPTED / CI_GREEN`，immutable pair=`82f1afc43664a327eea2fcfd7046bcef099e621b / 35761394744 / 9 of 9 SUCCESS`；结论=`PASS / GATEAUDIT_FREEZE_READY / PRETAG_ARCHIVE_AUTHORIZED`，P0/P1=`0/0`。完整结果见[Phase7-C readiness evidence](../audit/evidence/GATEAUDIT_FREEZE_READINESS_REVIEW.md)。
- Phase7-D canonical archive and closeout=`ACCEPTED / CI_GREEN`，immutable pair=`4800ab1d9407eeb527182328263c0bae9e6c3087 / 35803472376 / 9 of 9 SUCCESS`；[strict canonical archive](../gates/gate-audit/README.md) 包含 8 mandatory + 5 conditional roles，pre-tag validation errors=`0`。archive 中的 `PRETAG / TAG_PENDING` 是冻结前生成时的历史语义，原位保留；Phase7-E 随后完成同一 SHA 的 `dev` fast-forward、push CI 与 annotated tag，Phase7-F 将结果同步到 current authority。
- Logging sensitive-data protection pair=`48c1b1cd4c84e1429be82093e460984b6d1c805c / 35817828506`，修复前 13/13 synthetic 泄漏和修复后 0/13 证明原位保留；SQL ownership audit pair=`0e200e807a1347e5ec6acd24975fa3531a31c90d / 35828020513`，初审 FAIL、修订后 delta PASS 均见[独立复核](../audit/evidence/GATEAUDIT_SQL_OWNERSHIP_REPOSITORY_INDEPENDENT_REVIEW.md)。[Original Scope reconciliation](../audit/evidence/GATEAUDIT_ORIGINAL_SCOPE_TRACEABILITY_RECONCILIATION.md) 最新为 TOTAL=39 / UNCLASSIFIED=0 / REMAINING_GAPS=0；17-row canonical residual 未重分类。
- Pre-tag delta rebind/archive refresh=`ACCEPTED / CI_GREEN`，进入点=`6bc3fa75def9ffe31710d006359e0991d1a60bc1`，最终 implementation pair=`c91f26487caf92f963fab36486efa2aebe666ccb / 35832860696 / 9 of 9 SUCCESS`。[13-role archive](../gates/gate-audit/README.md) 纳入 Phase7-D 后 7 个提交，唯一 runtime delta 是已接受的 logging 修复；21-row capability matrix 和 17-row residual 原位保留。首次 refresh 提交 `5bf244b8f4dbf4d857cc6d2f45eeb23ead21f3fc / 35831845804` 的 secret scan 失败（8/9）保留在 [closeout](../gates/gate-audit/GATEAUDIT_FREEZE_CLOSEOUT.md)，后续仅修正文档排版，未修改规则。`POST_PHASE7D_DELTA_RECONCILED=true / ARCHIVE_REFRESHED=true / PRETAG_CANDIDATE_REBOUND=true / P0=0 / P1=0`。Phase7-E 已完成；freeze commit 与 tag identity 见本 STATUS 当前 GateAUDIT 条目。
- L4历史technical pair保持`3d103cea2072b3c2d9d1009cc5841c18a958ee80 / 34501806297`；Phase6 aggregate pair=`dbf9662add09388cd77ca7552de276bb019f0f74 / 35043157675`及全部历史 owner identity 不变。GateZ-1 实现提交=`9ada1f76151e3f9f7ec6fe732004a4ce7af04b7d`，CI 修复提交=`a3f9f58de872a55ca0bda1a989ec1e69794c6dad`，PR #24 merge/exact-head pair=`09b7e1cd9c68033b54b75cf361cdda70b584f3a4 / 36111701008 / 9 of 9 SUCCESS` 保持历史接受身份。当前公开行情回放切片实现=`1dafcbdf36774c3febfc7ac0499149ec8566afd9`，测试修复=`91ba50d95a8bc68dd4d4e0b43974e89b13fd1391`，PR #27 merge/exact-head pair=`b253dc19124d26cd8b2aab5685d773adc03e3687 / 36141910575 / attempt 2 / 9 of 9 SUCCESS`；首轮 PostgreSQL restore 的一次性容器启动时序失败保留在同一 run 历史，不替换已接受的最终结果。独立只读审查 P0/P1=`0/0`；在该历史 smoke 验收时，全部 72 根的 SIM 决策稳定性仍是 P2。本轮 full-window 验收已关闭该 P2，见当前 GateZ 全窗口条目。GateAUDIT pre-tag refresh technical pair=`c91f26487caf92f963fab36486efa2aebe666ccb / 35832860696`仍保留为历史接受身份。
- 当前 repository schema=`V58`，仅表示已合并代码及隔离 PostgreSQL/CI 的迁移事实，不推断生产 schema；历史 migration 与接受身份保持不变。
- P2 ordinary concurrent INSERT loser、P3 wildcard-import residual均为`OPEN / NON_BLOCKING`；不以L4 P0/P1=0宣称全部问题清零。其他历史非阻断残余不在本次重评，原记录保留于[pre-B0 evidence](../audit/evidence/GATEAUDIT_PHASE6_PRE_B0_CI_SAFETY_CURRENT_AUTHORITY_REMEDIATION.md)。
- P1-1/PB1=`RETIRED_COMPATIBILITY_ONLY`，PB2=`DORMANT_NO_CURRENT_ENTRYPOINT`；14个历史inactive scenario与其他future obligations不计PASS。仅在路径重新canonical时重新评估reachability，不为覆盖率复活入口，详见[B6 aggregate evidence](../audit/evidence/GATEAUDIT_PHASE6_L4_B6_AGGREGATE_QUALIFICATION_ACCEPTANCE.md)。
- Phase7-F post-tag authority sync 已将 GateAUDIT 冻结；其最后一个 immutable technical accepted pair 为 pre-tag refresh `c91f26487caf92f963fab36486efa2aebe666ccb / 35832860696`，freeze commit `a4cf8516382b47112852fc3f8dd9e5a65a80f993` 不伪装成新 technical pair。GateZ-1 与公开行情回放切片均已合并并通过各自合并后 `dev` exact-head CI；LIVE=`DISABLED`、kill switch=`ENGAGED`，未发生真实交易或生产部署。

## 6. F009 acceptance provenance

- 已接受本地review与三项P1 closure，不追加review或技术测试。Reviewed fingerprint=`4f5ff0565f44f6aed7fe1b3288f1273a0284b163185cc6eea78a86fc68fef826`；protected fingerprint=`0c4cb19699c5bf914d8e675f60fc37a4869b15ba4ee18ea3bac65e82c9740099`，均仅为历史precommit证据标识，不冒充当前authority candidate fingerprint。
- Failed delivery pair=`85d11984d0c65b464ffe4858fe7fd1da51885f12 / 34024011663`；根因是precommit ROADMAP authority delta导致stage-asset exception digest stale。最小remediation为`dbb8b9c6a2319338f5ca90b566ad494142a55e20`，只同步当时ROADMAP exception hash。
- 固定technical acceptance pair=`dbb8b9c6a2319338f5ca90b566ad494142a55e20 / 34024427455`；后续governance-only authority commit与此pair分层记录，不能成为新的technical acceptance head。完整记录见[F009 post-CI acceptance evidence](../audit/evidence/GATEAUDIT_PHASE5_F009_POST_CI_AUTHORITY_ACCEPTANCE.md)。

- C1 delivery remediation仅机械同步三项授权protected hashes：contract count=18、member topology=105、approved caller topology=1559 edges均不变；new compatibility caller=0、enforcement semantic change=0。F009仍`ACCEPTED / CLOSED`，不是新F009实现。

- Engineering discipline历史整改与来源保留于[原证据](evidence/instruction-system/NQ-CODEX-ENGINEERING-DISCIPLINE-COMPLETENESS.attempt-01.md)；其历史待审阶段不再作为当前work batch或next action。
