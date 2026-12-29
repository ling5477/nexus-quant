# 1.0.9 — 2026-12-29 公开发行

[v1.0.9 正式发行页](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.9)列出两包摘要和资格范围。Windows 11 amd64 已验证 Self-Hosted 全新安装、非空普通升级、备份恢复、主动回滚与升级失败自动恢复。独立 Companion 在 CPython 3.11.9 x64、PowerShell 7.4.13、NumPy 2.3.5 下完成离线新装，双入口检查 96/96 通过。

- 个人事前设计可在无行情输入时估算最小可检出差异、日历容量与功效，独立保存摘要后可在新会话复核。
- 合成工作区提供 IID、常量和重叠样例，区分容量可行、证据不足与方法不适用。单次观察后只能关闭合成研究，支持验真与同环境严格复算。
- Companion 提供两种离线命令入口，安装验收按目标提交、版本、Wheel 与实际安装元数据核对。Self-Hosted 保持 V58，普通升级来源限定为正式 v1.0.8/V58。

# 1.0.8 — Offline Research Workbench

NexusQuant Python Research Companion 1.0.8 将离线研究工作台带入独立 Windows 安装包。Java 主系统继续负责正式回测、交易、风险控制和账本。Python 只在本地处理显式提供的数据，不自动下单。

- 注册和验证多年度离线语料，在本地工作空间登记历史暴露、冻结研究协议，并按日历边界读取探索切片。全窗质量检查不授予评价段研究权限。
- 在观察前计算样本量、功效与最小可检测效应（MDE）。按协议计算 HAC、周聚类与有效样本量，使用联合移动块 Bootstrap 评估依赖，控制多重检验预算。
- 记录研究处置并核验证据。合成案例可在相同实现和运行时复算。跨环境数值比较不赋予历史严格复算资格。
- 放量反转和日频风险预算研究均无合格新策略。策略盈利能力为 `NOT_ESTABLISHED`。原风险预算兼容范围为 `SUMMARY_ONLY`，原逐日复算为 `UNAVAILABLE`。历史评价段保持 `SEALED`，新增正式回测 0 次。已有数据不构成独立盲样。
- Self-Hosted 维持 PostgreSQL 16.15 / Flyway V58。Windows 普通升级来源为正式 v1.0.7/V58。工作台安装方法见独立 Companion 包内的 INSTALL.md。未新增 AI 自主交易或真实交易所私有交易能力。

# 1.0.7 — 发行候选

- 使用冻结研究协议和数据绑定复算跨实验研究决策，可在实验页只读预览。原 SMA 和 Channel Breakout 均为 `REJECTED`，合格 SIM 候选为 0。
- Self-Hosted 安装配置支持可选的研究合同摘要，缺少合同配置时预览保持禁用。数据库仍为 Flyway V58，无新增迁移。
- Windows Self-Hosted 和独立 Python Research Companion 1.0.7 处于 `PENDING_CANDIDATE_QUALIFICATION`。

# 1.0.6 — 发行候选

- 有界 Continuous SIM 在运行详情中展示生命周期和终止状态。无法证明首次 END 意图的历史运行保留自动恢复阻断。
- 首页与行情页展示公开行情快照、数据时间与读取失败状态。
- 账户所有者可手动查看 OKX Demo 余额。该只读结果与本地 SIM 账务独立。
- Self-Hosted 数据库目标由 V52 升至 V58。Windows 包与独立 Python Research Companion 1.0.6 的资格状态为 `PENDING_CANDIDATE_QUALIFICATION`。

# 1.0.5 — 已发布

v1.0.5 使用 Flyway V52。Windows Self-Hosted 与独立 Python Research Companion 的资产摘要和升级范围见[正式发行记录](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.5)。

- Continuous SIM运营可见性、UTC Daily Evidence、可信闭合小时估值、同窗Cash与Buy & Hold基准复用Canonical事实；Java保持唯一交易authority，Python Companion继续独立离线发行。
- 七日自然时间运营验证PASS：2026-11-04T09:00:00Z～2026-11-11T09:00:00Z，168小时/169估值边界，缺失与执行异常0，窗口内62笔成交。固定AsOf=2026-11-17T02:06:08.364922Z，评价Checksum=4abbad501649860d571c34e330356f53e80a6af58ab7b30dbf0b23fd37d9bf43。窗后41笔成交单独保留。
- 净收益-356.51 USDT、收益率-3.557%、最大小时回撤4.899%；稳定盈利能力NOT_ESTABLISHED。OWNER决定RETURN_TO_RESEARCH，原观察CLOSED/revision=1。该运营证据不是功能CI或策略盈利证明；阿里云Ubuntu24.04仅SCOPED_OPERATIONAL_EVIDENCE，不授予Linux发行资格。

已知限制保留：观察到期不会自动暂停Continuous SIM；父Paper Run RUNNING与Continuous SIM STOPPED是不同生命周期；首页及行情页不具备真正实时K线订阅；保存OKX Demo凭据不表示余额同步或交易授权。原Forward CI根因UNRESOLVED及全部原失败/差异/跳过结果继续保留，不因后续成功改判。LIVE保持DISABLED、Kill Switch保持ENGAGED；本次准备不新增策略、SIM或观察。

# 1.0.4 — 已发布 / Released

Release Date: 2026-11-02 (UTC)

[Release431438991](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.4)，published_at=2026-11-02T12:37:58Z，draft=false/prerelease=false。Qualified Source=f5a24b5d9ac5c89dc7fbf6a53361f5d2b1a31bd0 / Tree f23c233c6c29d1ce37fe4f687d8b5a4255a32d46；Source CI41374718081及merge CI41376688035各9/9。无父Snapshot=2c5cc6d1d90ce9e1112c1968b0b1fade6518ada4 / Tree ccef37c3a006b4d97f33f9aa45f7a7f8c8c6c672（2230文件）；annotated v1.0.4 object=92cd23fa5d44e96cba240d13be13c6228e10fabd。本次文档提交不替代正式Source，已发布Notes和资产不改写。

- 原v1.0.3完成真实OKX BTC-USDT 1h单个24小时自然观察，24/24覆盖、游标/原重启后推进及Canonical事实一致；仅该窗口，不证明长期盈利。
- 原Forward SIM面板提供只读事件诊断及精确asOf导航，目标仍NOT_COMPARABLE，子区间AVAILABLE不替代整窗收益或原review。
- 原research页改善独立Companion安装指引、Dataset/Version文件身份、完整固定参数/时间命令和覆盖防护；Python仍离线手动运行，Java仅只读核验。
- Windows11 amd64/Docker Linux Containers/PG16.15/V52 Self-Hosted及独立Windows CPython3.11.9/NumPy2.3.5 Companion限定资格；正式普通升级仅v1.0.3/V52→v1.0.4/V52，无新migration。
- 六正式资产认证完整下载6/6、匿名正式URL完整下载6/6均匹配；ZIP原字节不变，UNSIGNED_RELEASE_SOURCE_MAPPING不是数字签名。全部大小/SHA256见[正式发行说明](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.4)。
- 原预算不足driver FAILED、第二轮恢复控制器注入前FAILED、故障update exit1、两运行表raw DIFFERENT及历史CI根因UNRESOLVED分别保留；第三轮实际故障恢复只QUALIFIED_FOR_HISTORICAL_DATA_AND_STABLE_CONTROLS。发布工具TLS超时与Draft缓存URL三次404原失败保留，纠正后同六资产核验通过，不追认失败为PASS。
- 历史长时运行原审查/owner例外/72h豁免、未资格平台/Python及长期稳定限制不变。LIVE=DISABLED、Kill Switch=ENGAGED，无生产部署或真实交易授权。

# 1.0.3 — 已发布 / Released

Release Date: 2026-10-31 (UTC)

Release URL: https://github.com/ling5477/nexus-quant/releases/tag/v1.0.3

Release ID429746750，published_at=2026-10-31T06:00:01Z，draft=false/prerelease=false。三个功能阶段及限定范围最终准入均完成；Windows11 amd64/Docker Linux Containers/PG16.15/V52 Self-Hosted与独立Windows CPython3.11/NumPy2.3.5 Companion已正式交付。

正式Source=5f770f60e2b6f11b376535b865a60ef5976db3c1 / Source CI41078509409（9/9）；无父Snapshot=29677025572536bcab0ce2bf77ac46fe766cf844 / Tree294085f526528afb780d4ee152f1abc0333d732a；Annotated Tag Object=03da66b14beeda90152758d06e9d215431407696。六资产与来源映射见[正式发行说明](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.3)，发行后文档CI单独记录，来源映射未签名。

## Features

- Historical Research：OKX SPOT BTC/ETH 1h、1～180完整UTC日/4320根，V2不可变分块与引用，旧V1冻结兼容；长回测/最多4候选实验及90/180日WF预设，不扩大Continuous SIM720/500边界。
- Forward SIM Evaluation：原canonical UTC/asOf观察、覆盖与逐项样本/期间指标、风险执行解释和追加人工复盘；STOP仅关闭研究记录。
- Python Factor Research：原V2只读导出、Momentum/Realized Volatility/Volume Anomaly、purged时序验证/块Bootstrap、离线Artifact与原research页只读预览，不持久化本地产物。
- 独立Python Research Companion1.0.3：已验证Windows amd64/CPython3.11 x64，Wheel和NumPy2.3.5依赖随包，以hash锁和--no-index离线安装；不进入Java/Compose运行时。

## Upgrade and limitations

- 已验证正式v1.0.2/V49→V50→V51→V52普通升级、新安装、备份恢复及主动回滚；历史migration和PG immutable image/config合同不变。原整轮FAILED、原update exit1、两表raw DIFFERENT保留，后续自动恢复仅QUALIFIED_FOR_HISTORICAL_DATA_AND_STABLE_CONTROLS，不宣称全部raw MATCH；旧数据库与绑定资产一起恢复。
- LIVE=DISABLED、Kill Switch=ENGAGED；无真实交易或Python交易权限。180日不证明多年历史能力；回放时间、已暴露留出、短样本与Bootstrap假设披露；合成时间不代表长期真实观察。
- Linux/macOS/ARM64、其他Python版本、Public Demo不因构包获得资格。历史长时运行原审查及owner例外/72小时豁免保留，v1.0.2发行历史不改写。

# 1.0.2 — 已发布 / Released

Release Date: 2026-10-29 (UTC)

Release URL: https://github.com/ling5477/nexus-quant/releases/tag/v1.0.2

以下候选准备说明保留其构包时点；最终Windows资格与限制以该版本Release Notes为准。

## Features

- Dataset：OKX Spot BTC/ETH 1h 历史接入、最多30个完整UTC日的有界续传、质量检查与内容冻结，正式回测消费同一输入身份。
- Strategy Version：保留单均线目标敞口，增加收盘确认的现货通道突破；默认20/10根，排除当前bar，HOLD不再平衡。
- Experiment：沿用正式版本、回测、评价和调度器，持久保存有界参数候选、尝试历史、失败、显式重试、取消及只读比较。
- Walk-Forward：时间顺序训练选优、三折独立FLAT测试、最终留出、正式执行器成本压力重算和参数稳定性说明；已观察样本及短窗口限制明确披露。
- Comparison：只读关联训练/OOS/留出、正式发布和真实Continuous SIM；沿用原绩效与Canonical事实，权限、冻结身份和不可比原因由服务端核验。

## Breaking Changes

- Schema V47→V48→V49 仅正向迁移。恢复旧应用必须恢复更新前完整数据库及绑定资产，不能让旧应用直接接管V49。

## Known Issues

- 仅准备 NQ_SELF_HOSTED / Windows 11 amd64 / Docker Desktop Linux Containers / PostgreSQL 16；新候选安装、正式包升级及包级恢复尚未执行。
- 普通v1.0.1更新要求可信目标Manifest、版本递增、Schema单调及同一PG16 config digest；实际包仍待准确提交与不可变导出后验证。
- 不支持声明v1.0.0直接升级；Public Demo公网、Linux/macOS、ARM64、真实交易和自动策略发布均不在本候选范围。
- LIVE关闭；研究收益不代表盈利或长期稳健性。缺失的经济事实保持UNAVAILABLE，不补造零值。

# 1.0.1 — 已发布 / Released

Release Date: 2026-10-25 (UTC)

Release URL: https://github.com/ling5477/nexus-quant/releases/tag/v1.0.1

正式发行物为 Self-Hosted，Windows 11 amd64 / Docker Desktop Linux Containers / PostgreSQL 16.15 / V47。原始资格、不可变来源与 Bridge 限制以该 Release Notes 为准；Public Demo 未包含在发行中。v1.0.0→v1.0.1 需要独立可信实例授权的 Legacy Upgrade Bridge，不能直接普通更新。历史资格不自动赋予 v1.0.2。

## Features

- 多租户隔离、受限数据库运行角色、Canonical SIM 事实保护与版本/更新说明。
- Demo 注册、邮箱验证、租户初始化及平台管理属于独立开发能力，尚未取得公网部署资格。

## Known Issues

- LIVE 禁用；真实权益、手续费、OHLC 事件时点及旧 Paper 未知币种权益限制保留。
- 历史长时运行观察原审查为 NOT_ACCEPTED / EVIDENCE_GAPS，所有者例外和72小时重跑豁免独立保留。

# 1.0.0 — 已发布 / Released

Release Date: 2026-10-20 (UTC)

Release URL: https://github.com/ling5477/nexus-quant/releases/tag/v1.0.0

首次产品版本，已正式发布（非 draft、非 prerelease）。

## Features

- OKX Spot 公开行情、数据集、策略研究、回测与发布。
- Continuous SIM、Paper matching、风险、订单/成交/账务及运行监控。
- Docker / PostgreSQL 16 产品运行时与 Windows、macOS、Linux 安装入口。
- 首次管理员创建、强制改密、持久化认证代际及旧令牌失效。
- Docker 官方发行 bootstrap、daemon 启动等待、host preflight 与确定性 Runtime 资源档位。
- 本地启动、停止、重启、status/doctor、备份、完整数据库恢复与保留数据卸载；purge 需要二次确认。
- 可信 manifest/digest 检查、只提示的 check-update、用户确认更新、失败恢复、已知 receipt 回滚；不执行自动更新。
- LIVE 自动执行、期货/杠杆、Binance 生产、AI 交易、HFT 不在本版本范围内。

许可证已确定为 Apache-2.0，参见 LICENSE；第三方声明和双语风险声明保留。

Windows 11 amd64 / 已运行 Docker Desktop 的隔离全新安装、PG16.15/V34、备份恢复及恢复后重启已验证。升级仍为 `UPGRADE_NOT_VERIFIED`；长时运行观察 已完成72小时观察，原审查因定点 UI 证据缺失未接受；用户已作 `ACCEPT_WITH_EVIDENCE_EXCEPTION` 决定并豁免72小时重跑，原结论保留。历史UI缺口按 `ADMITTED_WITH_DOCUMENTED_EXCEPTION` 单列准入，当前运行差异另经定向验证覆盖；新包使用新源码身份和摘要。公开正式发布已完成，其他平台仍未取得正式资格。

保留普通账户收益来源、真实手续费来源、OHLC 实际事件时点和旧 Paper 未知币种权益四项限制。LIVE 仍禁用。

## Improvements

- Docker daemon 启动等待、host preflight 和明确的 Runtime 资源档位。

## Bug Fixes

- 首次改密、持久化认证代际与旧令牌失效保护。

## Breaking Changes

- 首次产品版本，无产品版本间升级声明。

## Known Issues

- 其他平台尚未取得正式资格；LIVE 禁用。上述外部数据与历史观察限制保留。
