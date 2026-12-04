# Current API

## 研究决策预览

`POST /api/research-decisions/preview` 接收 `application/json`，沿用 Self-Hosted POST 的 `ADMIN` 或 `OPERATOR` 角色门禁。Java 使用当前认证的 `LOCAL` Tenant 与 Owner，并核对冻结数据绑定中的相同身份。请求体包含原协议与原绑定的 UTF-8 文本 `protocolJson`、`dataBindingJson`，以及 `sma`、`channel` 两组验证身份。每组的 `btcValidationId`、`ethValidationId` 为可空 UUID，缺少验证身份会作为缺证处理。服务端复用正式 Dataset V2、策略版本、实验、Trial、Attempt、Run、Evaluation，核对窗口、成本与适用性，并在超时 30 秒的只读 `REPEATABLE_READ` 事务中重新计算判定。

HTTP 200 返回 `{decisionSha256, decision}`。`decision` 包含两种策略各自的证据、逐项规则及判定 `ACCEPTED_FOR_SIM`、`REJECTED` 或 `INSUFFICIENT_EVIDENCE`，以及候选计数、选中身份、Owner 确认状态和研究局限。浏览器在本地读取最多 1 MiB 的评审件，只向服务端发送其 `request`，并在返回的正式判定摘要与文件声明不同时拒绝显示。SHA-256 用于对照判定身份，显示内容来自服务端复算。

服务端配置 `nq.research-decision.protocol-sha256` 和 `nq.research-decision.data-binding-sha256` 必须同时为有效的 64 位小写十六进制 SHA-256。请求体上限为 128 KiB（131,072 字节），采用有界读入。Controller 对外层 JSON 及验证身份对象拒绝重复键、未知字段、错误格式和尾随 JSON。错误沿用统一 `ApiErrorResponse`，下表中的原因由控制器或服务作为消息提供。

| HTTP | 响应或触发条件 |
| --- | --- |
| 400 | 解析失败 `RESEARCH_DECISION_REQUEST_INVALID`，原协议或绑定文本摘要不符 `RESEARCH_CONTRACT_DIGEST_MISMATCH`，或固定合同 schema/交叉绑定不符 `RESEARCH_CONTRACT_SCHEMA_MISMATCH`。 |
| 404 | 非 `LOCAL` Tenant、绑定的 Owner 或 Tenant 与认证身份不符，或引用的验证/事实当前不可见。 |
| 409 | 两项配置中任一缺失或无效，`RESEARCH_CONTRACT_NOT_CONFIGURED`。 |
| 413 | JSON 请求体超过 128 KiB，`RESEARCH_DECISION_BYTE_LIMIT`。 |

该入口仅预览已配置合同下的正式研究事实。服务端请求不接收文件路径或外部经济结果，不写入审批记录，不授予策略激活、发布或交易权限。 [实现交付](https://github.com/ling5477/nexus-quant/pull/120)

## 公开现货行情快照

`GET /api/marketdata/public-snapshot` 沿用 Self-Hosted 已认证 GET 的角色与租户范围，并返回 `Cache-Control: no-store`。查询参数为 `exchangeCode=OKX`、`marketType=SPOT`、可见目录中的启用现货 `symbol` 及 `interval`（`1m`、`5m`、`15m`、`1h`、`4h`、`1d`）。不支持的组合返回 400 和 `PUBLIC_MARKET_SNAPSHOT_UNSUPPORTED`。

| 响应字段 | 含义 |
| --- | --- |
| `exchangeCode`、`marketType`、`symbol`、`interval` | 请求的市场和周期身份 |
| `lastPrice`、`lastPriceObservedAt`、`lastPriceReceivedAt`、`lastPriceSource` | OKX ticker 的成交价、交易所 ticker 时间、服务端收到该响应的时间和 `OKX_PUBLIC_TICKER` 来源 |
| `bars`、`barsObservedAt`、`source` | 最多 100 根按 `openTime` 升序排列的近期 K 线、该响应的接收时间和 `OKX_PUBLIC_CANDLES` 来源 |
| `observedAt`、`freshness` | 本次两部分中最后成功的接收时间，以及 `FRESH`、`STALE`、`PARTIAL` 或 `UNAVAILABLE` |
| `tickerStatus`、`barsStatus`、`tickerFreshness`、`barsFreshness`、`retryAt` | 各部分的读取结果与新鲜度，以及限流后的最早读取时间 |

每根 K 线包含 `openTime`、`closeTime`、`openPrice`、`highPrice`、`lowPrice`、`closePrice`、`volume` 和 `status`。时间为 UTC Instant，`closeTime` 是周期末最后一毫秒，OKX `1D` 按 UTC+8 零点分桶。所有价格和成交量以十进制字符串传输。仅 OKX `confirm=0` 产生 `FORMING`，仅 `confirm=1` 产生 `CLOSED`。ticker 来源时间或接收时间超过 90 秒即过期。形成中 K 线越过所属桶或最近接收超过 90 秒即过期。

固定历史 K 线查询保留原有记录和来源字段。历史响应的 `venueCloseConfirmed` 仅在 OKX SPOT 正式历史入库行的存档报文明确确认闭合，且开盘时间、周期边界及按数据库列精度核对的 OHLCV 与入库行一致时为 true。跟随最新仅用同一市场和时间桶内符合该证明的历史 K 线接管公开行情；未证实的重叠行保留公开 K 线并显示差异。可见且在线时，支持标的的本地历史每 30 秒独立更新。

上游失败通过 HTTP 200 的部分状态表达，可用部分仍返回本次事实。状态包括 `AVAILABLE`、`DISABLED`、`DENIED`、`RATE_LIMITED`、`TIMEOUT`、`SOURCE_UNAVAILABLE`、`INVALID_RESPONSE`、`INCOMPLETE_RESPONSE` 和 `BUSY`。不可用 ticker 的金额与时间为 null，不可用 K 线为 `[]`。现有手动公开出站 profile、开关和 no-outbound／CI 守卫共同控制实际读取，默认返回 `DISABLED`。网络端点限于经现有 policy 审核的 OKX 公开 ticker 和 candles GET。该接口只供展示，历史入库、运行行情、策略、订单、成交、账务与估值均在其调用链之外。

## 离线 Python 因子研究

`GET /api/marketdata/datasets/{datasetId}/factor-research/input` 仅对当前认证本地owner读取已冻结V2；返回 `frozen-research-export.v1` 的原Dataset引用、Manifest与全部有序分块规范字符串。支持OKX SPOT BTC/ETH 1h、721～4320根，最多8MiB；未冻结、越权或损坏返回404，不创建版本、不查询可变行情。实际sourceObservedAt与回放availableAt/EXPERIMENT_ASSUMPTION分别保留。

`POST .../factor-research/preview` 继承既有ADMIN/OPERATOR写方法角色门禁，但业务行为只读；只接收最多16MiB的 `python-factor-research-artifact.v1` JSON，不接收服务器路径。核对当前owner的原V2、Content/Source/Manifest、Artifact摘要与3因子格式/时间/数量/统计窗口。非法或摘要/身份不一致400、超字节413、不可读取冻结输入404。无持久化、无Python进程、无策略或交易授权；Java不重新计算本地Python统计，界面披露该信任边界。完整字段、规范编码、因子与统计定义见 [Python README](../../research/py/README.md) 和[实施证据](evidence/NQ_V103_03_PYTHON_FACTOR_RESEARCH.md)。旧评价Artifact与正式交易绩效接口不变。

## Tenant 基础身份

`GET /api/auth/tenant` 只返回当前认证用户经数据库验证的 `tenantId`、`tenantCode`、`tenantKind` 和 `userId`；不接收租户选择。无认证返回 401，失效/缺失/歧义的成员关系不能建立认证身份；传入 `X-Tenant-ID` 或 tenantId/tenant_id 查询参数返回 403。PLATFORM_ADMIN 无业务 Tenant，此接口返回 403。

Tenant Foundation 期间，DEMO_USER 与 PLATFORM_ADMIN 仅允许 `GET /api/auth/me`、`GET /api/auth/tenant`（有 Tenant 时），以及本人 POST renew/logout/change-password。所有其他业务和管理路径默认拒绝，包含此前 authenticated GET、HEAD、混合本地角色和未迁移别名；新角色必须使用数据库会话，不能使用旧无 sid 兼容令牌。`/api/auth/me` 对新身份不读取默认账户。

Self-Hosted 的 ADMIN/OPERATOR/VIEWER 仍由原 user_roles 授权，认证上下文来自 NQ_LOCAL Membership，旧本地 JWT/Session/续期/注销合同保留。没有注册、邮箱验证、租户切换、成员管理或公共平台管理 API。Tenant Foundation 不表示业务 Tenant 隔离完成，Public Demo 仍为 NOT_READY，LIVE 边界不变。

## 评估与发布结果服务端分页

`GET /api/evaluations/page` 与 `GET /api/publishes/page` 返回 `{items,total,limit,offset}`。`limit` 默认20、范围1—100，`offset` 默认0、非负int；ID过滤最长128，状态最长32，原始控制字符拒绝。状态只接受真实 `SUCCEEDED/FAILED`（可忽略大小写），未知状态返回既有400错误DTO。

评估页参数 `researchConfigId/backtestConfigId` 沿原接口精确匹配，`backtestRunId` 保留原页面的不区分大小写普通子串含义。发布页的 `researchConfigId/backtestConfigId/sourceStrategyId` 为普通子串，`strategyVersionId` 沿原接口精确匹配。子串里的 `% _ !` 按字面量处理。评估按 `evaluated_at DESC NULLS LAST,created_at DESC,eval_report_id DESC`，发布按 `updated_at DESC,publish_record_id DESC` 排序。无匹配父过滤仍为空结果，不改变旧结果列表合同，也不因配置已归档而隐藏已有历史结果。

COUNT与页记录共用原冻结运行的费用来源可见范围，在5秒只读REPEATABLE_READ事务内读取。响应沿用完整评估/发布DTO，不重新计算指标或重放发布；金额保持正式十进制，前端评估解析继续保留数值词法精度。旧数组、详情、重新评估和发布写入口兼容保留；其他旧数组消费者/选择器的分页迁移仍待完成。

## 回测配置服务端分页

`GET /api/backtest-configs/page` 返回 `{items,total,limit,offset}`。可选 `researchConfigId` 精确匹配；`backtestConfigId`、`name` 为不区分大小写的普通文本子串，`% _ !` 按字面值处理。ID最长128、名称最长255；拒绝控制字符。`limit` 默认20、范围1—100；`offset` 默认0、非负int。同一只读REPEATABLE_READ快照内，COUNT和页记录复用既有费用来源所有者隔离及非ARCHIVED范围；DISABLED仍可见，排序为 `created_at DESC,backtest_config_id DESC`。指定研究父对象不存在时保留404。

旧 `GET /api/backtest-configs` 数组合同保留，未静默截断；研究配置选择器、回测运行选择器及其他旧数组消费者仍待分页迁移。新接口复用原配置响应和金额精度，不创建配置、绑定、运行、评估或发布，不改变这些动作的前提。

## 研究配置分页读取

`GET /api/research-configs/page` 使用现有登录认证和研究配置可见性，返回 `{items,total,limit,offset}`。`sourceStrategyId` 为可选精确过滤，`researchConfigId` 和 `name` 为不区分大小写的普通子串过滤；百分号、下划线、感叹号不解释为SQL通配符。默认排除归档，停用配置仍可见，按 `created_at DESC,research_config_id DESC` 稳定排序。

`limit` 默认20，范围1—100；`offset` 为非负32位整数。ID过滤最长128、名称255，拒绝控制字符；非法参数返回既有400错误DTO。总数与页面在同一只读REPEATABLE READ事务中取得，读取超时5秒，分页请求不改变研究或交易事实。

研究工作台的查询、筛选和页码消费本接口，用户身份、全部过滤条件、窗口和查询版本进入缓存键，读取可取消且离开的页不保留缓存。原 `GET /api/research-configs` 数组接口保留兼容，没有静默截断；旧选择器及其他业务列表的无界读取仍是待迁移项，不能据本接口声明全站查询边界已完成。详情和创建接口保持原合同。

统一错误协议继续使用 `ApiErrorResponse`，保留 `timestamp/status/error/code/message/path/traceId/fieldErrors`，为已登记错误增加可省略的 `errorKey/errorId`。订单准备阶段 CAS 冲突保持 HTTP 409 / `code=STATE_CONFLICT`，附加 `errorKey=ORDER_VERSION_CONFLICT` / `errorId=NQ-TRD-1001`；其他旧错误 code 与未编号 JSON 形状保持原有契约。机器身份与本地化 UX 分离，字段原始诊断保留；完整兼容说明、真实调用路径和目录 ownership 见[错误目录](../error-catalog/README.md)。

当前 API 事实以代码中的 controller 与 DTO 为准。下方分类描述现有接口能力；按 Gate 编号排列的段落保留实施时的范围和验收记录，其中的“当时状态”不表示当前接口尚未交付。当前运行与交易授权边界以 [STATUS.md](STATUS.md) 为准。

## OKX Demo 余额

`GET /api/exchange-accounts/{accountId}/credentials/{credentialId}/demo-balances` 由 Self-Hosted 账户所有者手动触发，响应使用 `Cache-Control: no-store`。服务端从认证上下文取 tenant 和 owner，核验该所有者的活动 OKX/SIM 账户、精确绑定的活动 `OKX_API_V5` 凭证、近期只读权限及已验证 IP 白名单。缺失账户和他人账户共用 404 与 `ACCOUNT_NOT_FOUND`。HEAD 无私有出站。

专用装配要求 profile `okx-demo-balance-readonly`、`nq.okx.demo-balance.enabled=true`，以及 `nq.okx.demo-balance.expected-ip` 设置为预期出口 IP 字面量。该 profile 与两种既有私有诊断 profile 互斥。进程和 Spring 配置的 CI／禁止出站信号、LIVE／真实 provider 安全开关及已持久化的全局 kill switch 均在本次读取时校验。kill switch 须为 `ENGAGED`，版本变化会阻断后续读取或结果披露。余额请求在同一个临时凭证会话内顺序执行 `GET /api/v5/account/config` 与 `GET /api/v5/account/balance`，固定 Demo 请求头 `x-simulated-trading: 1`。每次 OKX 请求最多 5 秒，单进程同时只允许一个余额观察，完成后冷却 1 秒，无自动重试。

首次验证可在同一专用配置下另行开启 `nq.okx.demo-balance.permission-probe.enabled=true`。用现有 `POST .../credentials/{credentialId}/permission-probe` 人工提交 `mode=READ_ONLY_DIAGNOSTIC`、`dryRun=true`、`paperSafetyConfirmed=true` 和原因。该操作只读取 Demo 的 `account/config`，并沿用凭证权限摘要与审计写回；余额 GET 只读取已验证事实和外部余额。

响应包含 `exchangeAccountId`、`exchangeCode=OKX`、`tradeEnv=SIM`、`venueEnvironment=DEMO`、`source=OKX_DEMO_ACCOUNT_BALANCE`、`status`、`observedAt`、`balances` 和 `reason`。每行返回 `currency`、`total`（OKX `cashBal`）、`available`、`frozen` 以及 `providerUpdatedAt`。三个金额字段均为十进制字符串。交易所明确给出的零保留；缺失、重复或异常余额整批返回 `UNKNOWN`，`balances=[]`，`observedAt=null`。

完整观察为 `AVAILABLE`。环境或授权拒绝为 `DENIED`，上游调用失败为 `ERROR`，未装配专用读取能力为 `DISABLED`。这些状态通过稳定原因码说明，例如 `PRIVATE_OUTBOUND_DENIED`、`REMOTE_PERMISSION_NOT_READ_ONLY`、`HTTP_UNAUTHORIZED`、`HTTP_FORBIDDEN`、`HTTP_RATE_LIMITED`、`NETWORK_TIMEOUT` 和 `INCOMPLETE_RESPONSE`。账户页面在 60 秒后标记快照过期，刷新、切换账户或凭证、结束会话时丢弃旧余额。余额数据只用于外部账户展示，Canonical SIM 账本、策略资金与运行估值继续由原数据源提供。

## 手动只读账户事实观察

`POST /api/exchange-accounts/{accountId}/credentials/{credentialId}/account-facts/observe` 仅在显式 `okx-private-readonly-diagnostics` 或 `scoped-okx-private-readonly` 单一 profile、只读功能开关及全部环境安全开关满足时注册；两者同时启用时拒绝装配。请求经 `/api/**` 身份认证，服务端将当前用户、OKX LIVE account 与指定 ACTIVE credential reference 精确绑定；kill switch 必须保持 ENGAGED。前者要求近期验证的远端 READ_ONLY 权限；后者仅为使用服务器现有 TRADE 凭证执行固定只读 GET，要求近期验证的 READ 与 TRADE、禁用 WITHDRAW，以及匹配的预期 IP。两种模式都先核对已存脱敏权限元数据，再以 `GET /api/v5/account/config` 确认当前远端权限；元数据过期时需先经既有只读 permission probe 刷新。默认启动、健康检查和前端轮询均不触发此入口。

每次人工调用通过既有 JIT credential 生命周期执行固定 private GET，返回非持久化的脱敏 `AccountFactsSnapshot`：账户模式、已证明的读取权限、币种 total/available/frozen、BTC-USDT SPOT 实际账户费率、全 SPOT 未完成订单计数、typed 仓位集合、公开服务器时间、当前公开 instrument rule 身份，以及与本地 canonical 状态的只读偏差分类。每项保留状态、观察时间、来源及适用时的有效期限；缺失或无法确认的事实保持 UNKNOWN，不推断为零。响应不包含原始 credential、签名或私有响应，不写 Order、Trade、Ledger 或 SIM 账本。实际服务器观察的接受状态以 [STATUS.md](STATUS.md) 及其引用的当次证据为准；LIVE 与交易 mutation 仍关闭。

`AccountFactsSnapshot` 保留原有观察字段，并新增 `accessStatus`、`externalAccountContext`、`managedReconciliation` 三个语义区。`divergence` 兼容字段与 `divergenceReport.aggregate` 均表达托管对账状态 `MATCH / DIVERGED / UNKNOWN / NOT_APPLICABLE`；报告明细增加 `role`，托管聚合只消费 `MANAGED_RECONCILIATION`。完整且新鲜的 NQ 管理 LIVE 活跃 OKX 订单与同义 provider 订单精确一致才为 MATCH；无合格托管维度为 NOT_APPLICABLE。账户访问权限与模式属于访问状态；全账户余额、额外资产、BTC dust、未归属外部订单、非现货仓位属于外部上下文，费用与公开规则属于执行上下文，不改变托管聚合。旧 `BALANCE_SEMANTIC_MISMATCH` 等分类保留历史兼容，但当前路径不再以全 OKX 余额比较 NQ managed ledger projection。报告不持久化，也不执行同步或修复；摘要不含凭证和原始 provider 响应，账户金额仍只在已认证 owner 的原有观察响应中出现。

`positions` 由 `Fact<String>` 改为 `Fact<List<OkxPrivatePositionFact>>`，JSON 的 `value` 为对象数组；消费方须按 `status` 判断，不能继续按字符串解析。对象字段为 `instrumentType / instrumentId / marginMode / positionSide / positionQuantity / positionCurrency / marginCurrency / providerUpdatedAt`。模式 1 保持 NOT_APPLICABLE，且不发送 positions GET；模式 2 经固定无参 `GET /api/v5/account/positions` 获取完整集合，空集或全部零仓位为 OBSERVED / NO_ACTIVE_POSITION。上限 100 条，超限、畸形、重复或内部矛盾均保持 UNKNOWN，禁止截断；模式 3/4 保持 UNKNOWN / ACCOUNT_MODE_NOT_YET_QUALIFIED。

模式 2 的非零 MARGIN / SWAP / FUTURES / OPTION 仓位保留为 `EXTERNAL_NON_SPOT_EXPOSURE` 上下文，不加入 `spotBtcExposure`，也不直接构成托管 DIVERGED。托管订单资格限同账户、LIVE、OKX、活跃状态；仅以 `clientOrderId` 或可靠 `exchangeOrderId` 证明归属，不按交易对、数量或价格猜测。身份确定后比较标的、方向、类型、原始与已成交数量、限价单价格和显式状态类；过渡态、身份冲突、部分或过期订单响应为 UNKNOWN，完整新鲜响应中缺失已证明的托管订单为 DIVERGED。SIM 与未归属外部订单均不参与托管比较。观察完整性 `status` 独立于托管结果；完整账户事实即使托管结果为 NOT_APPLICABLE 仍可为 OBSERVED。JDBC 比较后再次检查 freshness 与 kill identity。

当前公开规则仅在人工 observation 中通过无凭证固定 `GET /api/v5/public/instruments?instType=SPOT&instId=BTC-USDT` 读取，不在启动期间请求，也不写 instrument catalog。沿用 canonical parser、rule contract 和 checksum，返回 `OKX:BTC-USDT:<sha256>`、source=`OKX_PUBLIC_INSTRUMENTS`、reason=`CURRENTLY_OBSERVED_PUBLIC_RULE` 及 24h 有效期。该身份不代表历史回放窗口的规则；失败、过期或不完整不回退到旧规则。所有外联保持固定 host、超时、响应大小和单并发边界，无自动重试。

## 手动公开行情冻结入口

`POST /api/marketdata/public-captures` 仅在 `public-marketdata-manual` profile 且 `nq.public-marketdata.outbound.enabled=true` 时装配，并沿用 `/api/**` 的 ADMIN/OPERATOR 鉴权。请求体为 `start`、`end` UTC 整点；服务端固定 OKX SPOT / BTC-USDT / 1h，单次窗口 1–100 根已收盘 bar。响应给出 dataset ID、请求窗口、实际 `observedAt`、`CLOSED_HOURLY_BOUNDARY_V1` 回放可见时间假设、原始/规范化/实际消费 SHA-256，以及当前公开 instrument rule 的观察时间与身份。捕获及 dataset 不可变；再次采集产生新身份。公开规则仅表示采集时观察到的状态，费用与滑点须由后续回测配置显式给出非零实验假设。该入口不授予 LIVE 或真实交易权限。

### 公开历史捕获的稳定请求与原结果恢复

`POST /api/marketdata/public-captures/{captureId}` 接受客户端非零 UUID 及 `{start,end}`，当前有效 ADMIN/OPERATOR 才可提交；`GET /api/marketdata/public-captures/{captureId}` 仅原 owner 用户 ID 可读，其他用户返回404。请求在来源读取前独立提交登记；同号必须保持原 owner、actor 与完整 UTC 小时窗口，1—100小时且结束至少早于当前1小时。响应包括 `captureId/state/start/end/createdAt/completedAt/result/failureCode`；状态为 `PENDING/SUCCEEDED/FAILED`，PENDING不能显示成成功。

同号同输入的终态直接重放原回执，PENDING须由用户明确按原编号继续。数据集、原捕获事实及成功回执在同一事务提交；未知数据库失败回滚这些事实、保留PENDING，不伪装成确定来源失败。来源确认失败冻结有界原因码。行锁等待上限3秒、单JVM最多2次执行、事务65秒上限；公开响应完整正文期限8秒、最大256000字节。`nq.marketdata.public-capture.base-url` 默认OKX公开源站，每次外联仍要求现有manual profile、enabled、no-outbound及CI守卫；不授予私有接入或真实交易。

原不带编号的POST兼容入口保留。正式页面改用稳定编号：提交前持久化原编号和原窗口，刷新只读，查询404不推断未执行；必须查明终态并明确确认阅读才能释放本机原请求。后端14项、独立PG42项及传输7项、前端405项单测通过；UI修正后type/build及10文件格式AST/稳定性再次通过。相同R2候选已取得正式Servlet/PG同号并发与真实锁等待、进程中断后第二JVM恢复、中文桌面1536/英文手机390/当前VIEWER，以及关闭来源后的原回执读取/重放证据。桌面完整场景与后续手机/只读补验属于两份明确范围的复用证据，早期夹具失败保留，不追认为全运行通过。来源数据为本机OKX协议夹具；另一次真实OKX正式Java尝试冻结为PUBLIC_MARKET_TRANSPORT_FAILURE，独立DNS探测gaierror/11004；未创建数据集，不声明真实OKX捕获成功。V25已在隔离PG执行并冻结，禁止就地修改。


## 隔离策略 SIM 接口（默认关闭）

开启服务端 `nq.strategy-sim.enabled=true` 后，`/api/paper-trading/strategy-sim/runs` 提供创建、`/{paperRunId}/start`、`/stop`、`/advance`、`/decisions` 和 `/facts`。创建仅接受已成功发布的 `publishId` 与隔离预算；方向和数量来自冻结策略及服务端 sizing。`advance` 每次保存一个可解释决策，已接受订单仍经过 canonical Risk / Execution；`facts` 返回关联的订单、成交、账本、现金、持仓及按最近已处理事件可见价格标记的 PnL。标准生产前端构建默认保留策略 SIM 与连续 SIM 入口；可用 `VITE_STRATEGY_SIM_ENABLED=false`、`VITE_CONTINUOUS_SIM_ENABLED=false` 分别显式关闭，开发模式则需显式设置为 `true`。构建开关仅决定入口呈现，连续命令仍要求服务端能力可用及操作角色；它们不会启用后台驱动、自动决策或授予 LIVE、真实交易权限。

## API 分类

- Auth API：登录、当前用户、token 相关接口。
- Account API：用户账户、交易账户、默认账户上下文、凭证写侧接口。
- Trading API：订单、成交、持仓、交易工作台相关接口。
- Strategy API：策略配置、策略查询与策略运行前置数据。
- Schedule API：调度配置与调度状态。
- Run API：运行记录、执行状态、运行详情。
- Research API：研究配置与研究任务。
- Backtest API：回测配置、回测执行、回测结果。
- Evaluation API：评估任务、评估结果。
- Publish API：发布候选、发布状态。
- Instrument API：交易标的、交易所、市场类型、symbol catalog。
- Marketdata API：行情基础 ingest/query 能力。
- Marketdata Data Quality Center API：只读聚合本地 bars、dataset coverage 与 ingestion facts，用于数据质量诊断。
- Trading Preflight API：只读聚合单交易所账户、credential metadata、permission probe 状态、Data Quality diagnostic 和风险前置阻断原因，用于解释真实交易为什么仍被阻断。
- Strategy Evaluation Gate API：只读聚合 strategy version、dataset quality、evaluation、publish trace 与 SIM Paper evidence，用于判断研究与评估证据是否足以进入 Shadow review。
- Paper Shadow Comparison API：只读聚合 strategy version、dataset quality、evaluation、publish trace、SIM Paper evidence 与 Shadow 对照状态，用于判断 Paper vs Shadow 对照证据准备度。
- Shadow Live No-side-effect Preview API：只读聚合 策略评估准入与 Paper/Shadow 对照结果，用于判断是否能生成 Shadow Live no-side-effect 预览计划。
- Shadow Run Read-only API：只读查询本地 Shadow Run list、detail、events、snapshots 与 latest consistency report，供前端 list/detail/replay view 使用。
- Shadow Run Overview API：只读聚合本地 Shadow Run overview、latest run、latest consistency、divergence severity、blockers / warnings / nextSteps 和 evidence anchors，形成只读总览模型。
- Paper Shadow Consistency Drilldown API：围绕单个 `shadowRunId` 只读聚合 Shadow Run 主事实、latest consistency report、snapshot / event 摘要、blockers / warnings / nextSteps、evidence anchors 和安全边界 flags，形成只读明细模型。
- Strategy Validation Overview API：只读聚合 strategy version、evaluation、publish、SIM Paper、Shadow Run 与 consistency evidence 的本地事实，供策略验证总览查看 validation-only 决策状态；不表示交易授权。
- Incident Replay Overview API：只读聚合 Shadow / consistency / Paper alert / recovery / trade replay 本地诊断证据，形成事件回放只读总览；不表示交易授权、LIVE ready 或真实 incident runtime。
- Shadow Validation Workflow API：只读聚合 本地验证事实并派生 Shadow Validation Workflow operator items，形成只读工作流模型；operator items 为 derived / deterministic，不持久化，不表示交易授权。
- Incident Replay Review Workflow API：只读聚合 事件回放、验证工作流与一致性证据的本地诊断事实并派生 Incident / Replay review items，形成只读复核模型；review items 为 derived / deterministic，不持久化，不表示自动处置、真实 incident 已关闭或交易授权。
- Python Evaluation Artifact Preview API：只读返回 无文件只读总览，供策略验证操作预览 Python offline EvaluationArtifact binding readiness；不读取 artifact 文件、不执行 Python、不导入 DB、不表示 ML ready、live execution ready 或交易授权。
- Python Evaluation Artifact Binding Preview API：只读校验 request body 中的 Python offline evaluation artifact，用于生成 Java fact source binding preview，不导入、不上传、不写库。
- Adapter Readiness API：只读查询 OKX / Binance / Noop 各能力当前 readiness（no-real / fail-closed），供前端展示当前不可实盘及原因。
- Runtime Operational Readiness API：只读查询运行边界与禁用能力摘要（LIVE / AI / DH / real provider / startup / profile / config / log）。
- Actuator / Health：Spring Boot actuator、健康检查。

## 当前边界

- 正式 HTTP API 统一使用 `/api/**`。
- 旧 `/__gated/**` 只允许出现在历史文档说明和归档证据中，不属于当前可执行 API；旧验收调用与阻断 stub 已退役；正式 capability 接口以本文 `/api/**` 契约为准。
- AI 自动交易 API 当前不存在，也不允许在本次任务新增。
<!-- nq-stage-history:start -->

- 以下按 Gate 编号记录各接口最初实施时的范围；它们是历史范围说明，不能作为当前能力缺失或交易授权的依据。
- GateH-1 只收口 Trading Workspace，不新增行情接入、dataset 绑定或 AI 自动交易接口。
- GateH-2 只新增 OKX / Binance SPOT 历史 OHLCV K 线接入、接入任务与运行记录 API；不新增 dataset/backtest 绑定接口，不新增 AI 接口。
- GateH-3 新增 marketdata dataset、quality refresh、backtest config dataset binding 与 backtest run dataset snapshot API；不新增 AI 接口。
- GateI-1 新增策略版本与发布版本绑定 API；不接 AI。
- GateI-2 增强 backtest config、backtest run 和 evaluation report 追溯 API；不进入 GateI-3/4，不接 AI。
- GateM-5A 新增只读 adapter readiness status API；只读静态 readiness 决策，no-real / fail-closed，不接 AI、不接真实交易所、不读 credential、不启用 LIVE。
- GateM-6B 新增只读 runtime operational readiness summary API；仅返回安全 DTO 摘要，不读取 raw env/config，不触发 adapter / permission probe / external exchange call，不启用 LIVE / AI / DH runtime / real provider。
- GateP Batch 2 新增只读 Marketdata Data Quality Center overview API；只读取现有本地 DB 事实，不新增 migration，不改 ingestion 行为，不接 `DataOrigin.PUBLIC_OUTBOUND` runtime provider，不表示 trading authorization。

<!-- nq-stage-history:end -->
- NQ-DH-I1-NQ-LIMITED-RUNTIME-CLIENT-IMPLEMENTATION 已实现 NQ 内部 isolated limited dry-run client，但不新增 NQ API / Controller / OpenAPI / JSON Schema / contracts / golden_cases / fixture JSON。DH endpoint `POST /api/ai/decision-dry-runs` 属 DH-only inbound limited dry-run；当前 NQ API 文档不把它写成 NQ 已实现 HTTP API，也不表示 real HTTP、real provider、Integration-1 runtime 或 LIVE 已启动。
- NQ-DH-I1-INTEGRATION1-MOCK-RUNTIME-CLOSE-REVIEW 已 `PASS / CLOSED / ACCEPTED / REVIEW_ONLY`；该关闭只代表 mock runtime / test-only 里程碑可进入 PR preparation，不新增 NQ API / Controller / OpenAPI / JSON Schema / contracts / golden_cases / fixture JSON，不表示 real HTTP、real provider、Integration-1 runtime 或 LIVE 已启动。

## NQ-DH Integration-1 Runtime Client API Boundary

`NQ-DH-I1-NQ-LIMITED-RUNTIME-CLIENT-CLOSE-REVIEW` 已 `PASS / CLOSED / ACCEPTED / REVIEW_ONLY / NO_REAL_HTTP / NO_PROVIDER / NO_LIVE`。`NQ-DH-I1-JOINT-RUNTIME-DRYRUN-TEST-WO` 已 `CLOSED / ACCEPTED / WORK_ORDER_ONLY / NO_TEST_IMPLEMENTATION / NO_REAL_DH_CALL / NO_REAL_HTTP / NO_PROVIDER / NO_LIVE`。`NQ-DH-I1-JOINT-RUNTIME-DRYRUN-TEST-IMPLEMENTATION` 已新增 test-only / fake-transport / MockMvc / in-memory 级别测试证据；`NQ-DH-I1-JOINT-RUNTIME-DRYRUN-TEST-BLOCKER-FIX` 已将 HMAC source signing / verification 统一为 wire-level canonical value `NQ_DRYRUN`，并将 NQ `DEFAULT_SCHEMA_VERSION` 对齐 DH endpoint 实际返回值 `1.0.0`。`NQ-DH-I1-JOINT-RUNTIME-DRYRUN-TEST-CLOSE-REVIEW` 已 `PASS / CLOSED / ACCEPTED / REVIEW_ONLY / NO_REAL_DH_CALL / NO_REAL_HTTP / NO_PROVIDER / NO_LIVE`。`NQ-DH-I1-INTEGRATION1-MOCK-RUNTIME-CLOSE-REVIEW` 已 `PASS / CLOSED / ACCEPTED / REVIEW_ONLY / MOCK_RUNTIME_MILESTONE_CLOSED / NO_REAL_DH_CALL / NO_REAL_HTTP / NO_PROVIDER / NO_LIVE`。`NQ-DH-I1-MOCK-RUNTIME-PR-PREP` 已 `READY / PR_PREP_ONLY / ALLOW_PR_CREATE / NO_MERGE`，只准备 NQ PR title/body、diff review、security boundary 与 validation summary；不新增 NQ endpoint、NQ Controller、真实 HTTP client、schema、OpenAPI、contracts、golden_cases、fixture JSON 或 migration。当前证据不表示 real HTTP、real provider、Integration-1 runtime 或 LIVE 已启动。

当前 internal client 的唯一允许方向仍是：

```text
NQ limited dry-run client -> DH POST /api/ai/decision-dry-runs
```

该方向仍必须默认关闭、dev/test only、production disabled、kill switch fail-closed，并保持：

```text
NQ limited runtime client implementation: IMPLEMENTED / DEFAULT_DISABLED / FAKE_TRANSPORT_ONLY
NQ limited runtime client close review: PASS / CLOSED / ACCEPTED
real outbound HTTP now: NO
real provider: NO
contracts/OpenAPI/schema/golden_cases formalization now: NO
Integration-1 runtime: NOT STARTED
DH runtime integrated: NO
LIVE: DISABLED
```

`LONG_BIAS / SHORT_BIAS` 只能作为 readonly bias 记录，不得映射为 `BUY / SELL`，不得进入 order / execution / risk / ledger / paper / live 链路。invalid schemaVersion、invalid signature、source alias / lowercase source、`BUY / SELL / PLACE_ORDER / CANCEL_ORDER` response 仍 fail-closed；real DH call、real HTTP、real provider、schema/contracts/golden_cases formalization 均仍需另起任务且当前不允许。
<!-- nq-stage-history:start -->

- GateP Batch 4 新增只读 Trading Preflight readiness API；只读取 account / credential summary 与 Data Quality overview，不读取 credential material，不调用 permission probe port / adapter / RiskGate / OrderCommandService，不写库，不触发真实交易所请求，不表示 trading authorization。
- GateQ-1 新增只读 Strategy Evaluation Gate API；只读取 strategy version、dataset、evaluation、publish 与 SIM Paper 既有事实，不启动 Shadow Live runner，不启动 Paper run，不写数据库，不调用真实交易所，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable 或 strategy live-ready。
- GateQ-2 新增只读 Paper Shadow Comparison API；只读取 strategy version、dataset、evaluation、publish 与 SIM Paper 既有事实，并把 Shadow runner / Shadow run 当前建模为 `NOT_IMPLEMENTED`（未实现）/ `BLOCKED_SHADOW_NOT_IMPLEMENTED`（Shadow 未实现阻断）/ `NOT_AVAILABLE`（不可用）。该接口不启动 Shadow runner，不创建 shadow run，不启动 Paper run，不写数据库，不调用真实交易所，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable 或 Shadow Live ready。
- GateQ-3 新增只读 Shadow Live no-side-effect preview API；只调用 GateQ-1 / GateQ-2 只读 service 聚合既有事实，不新增 repository、SQL、migration 或 scheduler，不启动真实 Shadow runner，不创建 shadow run，不写数据库，不外联，不读取 credential material，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable 或 Shadow Live execution ready。
- GateQ-4 新增只读 Python Evaluation Artifact Binding Preview API；只校验 request body 中的 artifact JSON，不读取本地路径，不新增 import/upload endpoint，不把 Python artifact 写成 Java fact，不写数据库，不触发 strategy publish / Paper run / Shadow run，不调用真实交易所，不启用 LIVE / AI / DH runtime，不表示 strategy approved、trading authorization、ML ready 或 live execution ready。
- GateR-6 新增 Shadow Run read-only API；只读取本地 `shadow_runs`、`shadow_run_events`、`shadow_run_snapshots` 与 `shadow_consistency_reports` 事实，不新增 migration，不新增写接口，不创建 / 启动 / 停止 / 取消 / 重跑 / 执行 Shadow runner，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable、trade approval 或 Shadow Live ready。
- GateR-8 新增 Shadow Run read-only list API；只读取本地 `shadow_runs` 与已脱敏本地 result summary，用于前端列表入口和 detail 跳转，不新增 migration，不新增写接口，不启动 runner，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable、trade approval 或 Shadow Live ready。
- GateS-1 新增 `GET /api/shadow-runs/overview` 最小后端 read model API；只读取 `shadow_runs`、`shadow_run_events`、`shadow_run_snapshots`、`shadow_consistency_reports` 本地事实，不新增 migration，不新增 POST / PUT / PATCH / DELETE，不启动 runner / scheduler，不深聚合 Paper / Strategy / MarketData / Risk / Incident，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable、trade approval 或 Shadow Live ready。
- GateS-2 新增 `GET /api/paper-shadow/consistency/drilldown?shadowRunId={shadowRunId}` 最小后端 drilldown API；只读取 `shadow_runs`、`shadow_run_events`、`shadow_run_snapshots`、`shadow_consistency_reports` 本地事实，不新增 migration，不新增 POST / PUT / PATCH / DELETE，不启动 runner / scheduler，不创建 consistency report，不深聚合 Paper / Strategy / MarketData / Risk / Incident，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable、trade approval 或 Shadow Live ready。
- GateS-3 新增 `GET /api/strategy-validation/overview` 最小后端 Strategy Evaluation Gate runtime baseline read model；只读取 `strategy_versions`、`backtest_runs`、`backtest_eval_reports`、`backtest_publish_records`、`paper_trading_runs`、`shadow_runs`、`shadow_consistency_reports` 本地事实，不新增 migration，不新增 POST / PUT / PATCH / DELETE，不启动 evaluation / publish / Paper / Shadow run，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable、trade approval 或 strategy 实盘就绪。
- GateS-6 新增 `GET /api/incidents/replay/overview` 最小后端 Incident / Replay read model；只读取 `shadow_run_events`、`shadow_consistency_reports`、`paper_run_alerts`、`paper_run_recovery_events`、`trade_replay_records` 本地诊断事实，不新增 migration，不新增 POST / PUT / PATCH / DELETE，不创建 incident / alert / recovery / replay，不启动 runner / scheduler，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable、trade approval、LIVE ready 或真实 incident runtime。
- GateT-1 新增 `GET /api/shadow-validation/workflow/overview` 最小后端 Shadow Validation Workflow read model；只读取 `strategy_versions`、`backtest_runs`、`backtest_eval_reports`、`backtest_publish_records`、`paper_trading_runs`、`shadow_runs`、`shadow_run_events`、`shadow_consistency_reports`、`paper_run_alerts`、`paper_run_recovery_events`、`trade_replay_records` 本地事实，不新增 migration，不新增 POST / PUT / PATCH / DELETE，不创建 operator item / review / acknowledge / incident / alert / replay / paper run / shadow run，不启动 runner / scheduler，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不启用 LIVE / AI / DH runtime，不表示 trading authorization、live enable、trade approval、LIVE ready 或 Shadow trading enabled。
- GateT-2 新增 `GET /api/paper-shadow/consistency/evidence/overview` 最小后端 Consistency Evidence overview read model；只读取 `shadow_consistency_reports`、`shadow_runs`、`shadow_run_snapshots`、`shadow_run_events` 本地事实，不新增 migration，不新增 POST / PUT / PATCH / DELETE，不创建 consistency report / snapshot / event / paper run / shadow run，不启动 runner / scheduler，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不启用 LIVE / AI / DH runtime，不表示 trading authorization、trade approval、LIVE ready 或 Shadow trading enabled。
- GateT-3 新增 `GET /api/incidents/replay/review/overview` 最小后端 Incident / Replay Review Workflow read model；只读取 `shadow_run_events`、`shadow_consistency_reports`、`shadow_runs`、`paper_run_alerts`、`paper_run_recovery_events`、`trade_replay_records` 本地诊断事实，不新增 migration，不新增 POST / PUT / PATCH / DELETE，不创建 review / acknowledge / escalation / closeout / incident / alert / replay 记录，不启动 runner / scheduler，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不启用 LIVE / AI / DH runtime，不表示 trading authorization、trade approval、LIVE ready、真实 incident closure 或自动处置。
- GateT-4 新增 `GET /api/strategy-validation/evaluation-artifacts/preview/overview` 最小后端 Python Evaluation Artifact preview No-file baseline read model；不读取 artifact 文件、manifest、任意路径、上传文件、网络资源或 DB artifact catalog，不执行 Python subprocess，不新增 migration，不新增 POST / PUT / PATCH / DELETE，不接受 request body 或 file path query，不创建 Paper / Shadow / LIVE run，不启动 backtest / runner / scheduler，不调用真实交易所，不读取 credential material，不修改 account / ledger / order，不表示 ML ready、live execution ready、trading authorization、trade approval 或 LIVE ready。

<!-- nq-stage-history:end -->

<!-- nq-stage-history:start -->

## 历史实施记录（按验收身份编排）

本节按接口最初实施时的验收身份编排，保留当时的范围限制和状态记录；它们不是当前阶段状态。当前可用路由与响应合同以代码为准，运行和交易授权以 [STATUS.md](STATUS.md) 为准。

## GateR-6 / GateR-8 Shadow Run Read-only API

NQ-GATER-6-SHADOW-RUN-READ-ONLY-API-IMPLEMENTATION 当前状态：`IMPLEMENTED`（已实现）/ `PUSHED`（已推送）/ `CI SUCCESS`（CI 成功）。NQ-GATER-8-SHADOW-RUN-LIST-AND-ENTRYPOINT-IMPLEMENTATION 当前状态：`IMPLEMENTED` / `PUSHED` / `CI SUCCESS`。GateR 当前状态为 `FROZEN / ACCEPTED / TAGGED`（已冻结 / 已接受 / 已打 tag），release tag 为 `nq-gater-freeze`。该状态只覆盖 Shadow Run 只读 API、DTO、Controller、query service、前端只读列表入口与测试，不代表 Shadow Run scheduler、后台 runner、LIVE、AI/DH runtime、RealClient、real provider、private trading adapter 或 real permission probe 已启动。

- `GET /api/shadow-runs`：读取本地 Shadow Run list。
  - Query：`status` 可选；`strategyVersionId` 可选；`datasetId` 可选；`paperRunId` 可选；`limit` 默认 50、最大 100；`offset` 默认 0。
  - Response：`items / limit / offset / total`；item 含 `id / status / strategyVersionId / datasetId / paperRunId / authorizationBoundary / traceId / createdAt / updatedAt / startedAt / completedAt / blockersCount / warningsCount / nextStepsCount / noOrderSubmission / noCredentialAccess / noPrivateEndpoint / noLedgerMutation / noAccountMutation`。
  - 语义：只读 diagnostic only，用于列表查看和进入 detail / replay 页面；`authorizationBoundary` 与 no-side-effect flags 只表达诊断边界，不表达交易授权。
- `GET /api/shadow-runs/{id}`：读取本地 Shadow Run detail。
  - Response：`id / strategyVersionId / datasetId / evaluationId / publishId / paperRunId / status / windowStart / windowEnd / authorizationBoundary / sideEffectFlags / blockers / warnings / nextSteps / requestId / traceId / createdAt / updatedAt / startedAt / stoppedAt / completedAt`。
  - `authorizationBoundary` 只表达边界说明，固定不得解释为交易授权；`sideEffectFlags` 只表达 no-order-submission、no-credential-access、no-private-endpoint、no-ledger-mutation、no-account-mutation、no-external-private-io 等只读诊断边界。
- `GET /api/shadow-runs/{id}/events`：读取本地 Shadow Run lifecycle / audit events。
  - Response item：`eventType / fromStatus / toStatus / reasonCode / message / metadata / requestId / traceId / createdAt`。
  - `metadata` 在 domain 写入和 DTO 映射阶段均复用 sensitive guard，不允许原样返回敏感字段。
- `GET /api/shadow-runs/{id}/snapshots`：读取本地 Shadow Run snapshots。
  - Response item：`snapshotType / sequenceNo / source / schemaVersion / checksum / payload / capturedAt / traceId`。
  - `payload` 只用于本地 replay / diagnostic 展示，必须保持脱敏，不得包含 private endpoint payload、credential material、real account/order/position facts 或交易放行字段。
- `GET /api/shadow-runs/{id}/consistency-report/latest`：读取本地 latest Paper vs Shadow consistency report。
  - Response：`id / shadowRunId / paperRunId / comparisonStatus / metricDelta / divergenceReasons / limitations / generatedAt / traceId`。
  - `comparisonStatus` 仅表达 `CONSISTENT / DIVERGED / NOT_COMPARABLE / PARTIAL / FAILED` 等诊断结果，不代表 approval、authorization、LIVE ready 或 trade approved。
- Not found：Shadow Run 不存在，或 latest consistency report 不存在，返回项目统一 not found 语义（HTTP 404 / `RESOURCE_NOT_FOUND`）。
- 固定禁止：本 API 不提供 `POST /api/shadow-runs`、`start`、`stop`、`cancel`、`rerun`、`execute`、`trade`、`placeOrder`、`cancelOrder`、`withdraw`、`transfer` 或任何写侧 / 交易动作 endpoint。
- Response 禁止字段：`apiKey`、`secret`、`passphrase`、`token`、`privateKey`、`credentialMaterial`、`decryptedPayload`、`encryptedPayload` 真实值、`rawPrivateRequest`、`rawPrivateResponse`、private endpoint payload、`realOrderId`、`realAccountBalance`、`realPosition`、`tradingReady`、`liveReady`、`authorizedForTrading`、`tradeApproved`、order execution command、private adapter reference。

## GateS-1 Shadow Run Overview Read-only API

NQ-GATES-1-READ-MODEL-IMPLEMENTATION 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可提交前复核）。该状态只覆盖最小后端 read model、GET-only Controller/DTO、core query service / query port、JDBC SELECT-only adapter 和后端测试；不代表 GateS-1 `FROZEN`（已冻结）或 `ACCEPTED`（已接受），不代表 frontend page、GateS 全域 overview、Strategy Validation runtime、LIVE、AI/DH runtime、RealClient、real provider、private trading adapter 或真实 permission probe 已启动。

- `GET /api/shadow-runs/overview`：只读聚合本地 Shadow Run overview。
  - Query：无请求参数；不接受 request body。
  - Response：`generatedAt / evidenceMetadata / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated / totalRuns / runningRuns / blockedRuns / failedRuns / completedRuns / staleRuns / latestRun / latestConsistency / divergenceSeverity / blockers / warnings / nextSteps / evidenceAnchors / traceId`。
  - `evidenceMetadata`：统一只读证据元数据，字段为 `source / availability / lastCalculatedAt / freshnessStatus / ageSeconds / staleAfterSeconds / staleReason / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled`。本 endpoint 的 `source=LOCAL_DB_SHADOW_FACTS`；当前没有权威 stale threshold，因此即使存在真实 `lastCalculatedAt / ageSeconds`，`freshnessStatus` 仍为 `UNKNOWN`（无法判断），不得伪造为 `FRESH`（新鲜）。
  - `latestRun`：`shadowRunId / strategyVersionId / datasetId / paperRunId / status / authorizationBoundary / noOrderSubmission / noCredentialAccess / noPrivateEndpoint / noLedgerMutation / noAccountMutation / noExternalPrivateIo / createdAt / updatedAt / startedAt / completedAt`。
  - `latestConsistency`：`reportId / shadowRunId / paperRunId / comparisonStatus / metricDelta / divergenceReasons / limitations / generatedAt / traceId`。
  - `divergenceSeverity`：`NONE / LOW / MEDIUM / HIGH / CRITICAL / UNKNOWN`，由 latest consistency report 派生；无 report 时为 `UNKNOWN`（未知）。该字段只用于诊断排序，不回写 `shadow_runs.status`。
  - `comparisonStatus` 只表达证据层状态：`CONSISTENT / DIVERGED / PARTIAL / NOT_COMPARABLE / FAILED`；`STALE_EVIDENCE`（证据过期）当前只作为 read model warning code，不新增表字段。
  - 固定 boundary flags：`diagnosticOnly=true`、`noSideEffect=true`、`notTradingAuthorization=true`、`liveDisabled=true`、`realProviderImplemented=false`、`privateTradingImplemented=false`、`aiDhRuntimeIntegrated=false`。
  - 固定 blockers / warnings 至少包含：`LIVE_DISABLED`、`REAL_PROVIDER_NOT_IMPLEMENTED`、`PRIVATE_TRADING_NOT_IMPLEMENTED`、`SHADOW_RUN_DIAGNOSTIC_ONLY`；缺 report 时返回 `CONSISTENCY_REPORT_MISSING` warning；存在 run 但缺 snapshot 或 report 时返回 `STALE_EVIDENCE` warning。
  - `nextSteps` 仅允许 review / inspect / compare / investigate / implement_frontend_readonly_overview 等诊断动作，不提供交易、批准、放行、执行、下单、撤单、转账或提现动作。
  - `evidenceAnchors` 只引用 `SHADOW_RUN`、`SHADOW_EVENT`、`SHADOW_SNAPSHOT`、`SHADOW_CONSISTENCY_REPORT` 以及 `PAPER_RUN` / `STRATEGY_VERSION` / `DATASET` id anchor；不读取 Paper / Strategy / MarketData / Risk / Incident 域做深聚合。
- 数据来源：仅 `shadow_runs`、`shadow_run_events`、`shadow_run_snapshots`、`shadow_consistency_reports`。
- No-side-effect：Controller 只有 GET；service/repository 只做 SELECT；不 INSERT / UPDATE / DELETE；不 create shadow run；不 append event / snapshot / report；不启动 runner / scheduler；不调用 adapter、risk write side、order/account/ledger 服务。
- 固定禁止：不提供 `POST /api/shadow-runs/overview`、`PUT`、`PATCH`、`DELETE`、`start`、`stop`、`cancel`、`rerun`、`execute`、`trade`、`placeOrder`、`cancelOrder`、`withdraw`、`transfer` 或任何写侧 / 交易动作 endpoint。
- Response 禁止字段：`apiKey`、`secret`、`passphrase`、`token`、`privateKey`、`rawSignature`、`rawPrivateRequest`、`rawPrivateResponse`、`credentialMaterial`、`decryptedPayload`、`encryptedPayload` 真实值、private endpoint 原始载荷、`realOrderId`、`realAccountBalance`、`realPosition`、`withdrawAddress`、`transferTarget`、`tradeApproved`、`tradingReady`、`liveReady`、`authorizedForTrading`。
- GateS-1 frontend overview 已另行实现；`GET /api/gates/s/overview`、`GET /api/validation/overview`、`GET /api/validation/strategies/{strategyVersionId}`、`GET /api/risk/preflight/blockers`、`GET /api/incidents/replay` 均未实现。

## GateS-2 Paper Shadow Consistency Drilldown API

NQ-GATES-2-PAPER-SHADOW-CONSISTENCY-DRILLDOWN-IMPLEMENTATION 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可进入提交前复核）。该状态只覆盖最小后端 GET-only drilldown endpoint、DTO、core query service / query port、JDBC SELECT-only adapter 和后端测试；不代表 GateS-2 `FROZEN`（已冻结）或 `ACCEPTED`（已接受），不代表前端页面、Dashboard v2、Shadow runner、scheduler、LIVE、AI/DH runtime、RealClient、real provider、private trading adapter 或真实 permission probe 已启动。

- `GET /api/paper-shadow/consistency/drilldown?shadowRunId={shadowRunId}`：只读聚合单个 Shadow Run 的 Paper vs Shadow consistency drilldown。
  - Query：`shadowRunId` 必填，类型为 UUID；不接受 request body。
  - Response：`generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated / shadowRun / latestConsistency / comparisonStatus / divergenceSeverity / metricDelta / divergenceReasons / limitations / snapshotSummary / eventSummary / blockers / warnings / nextSteps / evidenceAnchors / traceId`。
  - `shadowRun`：`shadowRunId / strategyVersionId / datasetId / evaluationId / publishId / paperRunId / status / authorizationBoundary / noOrderSubmission / noCredentialAccess / noPrivateEndpoint / noLedgerMutation / noAccountMutation / noExternalPrivateIo / createdAt / updatedAt / startedAt / completedAt`。
  - `latestConsistency`：`reportId / shadowRunId / paperRunId / comparisonStatus / metricDelta / divergenceReasons / limitations / generatedAt / traceId`；无本地 report 时为 `null`。
  - `comparisonStatus` 只表达证据层状态：`CONSISTENT / DIVERGED / PARTIAL / NOT_COMPARABLE / FAILED / STALE_EVIDENCE / NO_REPORT`；当前无 report 时返回 `NO_REPORT`（无报告），snapshot 缺失通过 `INCOMPLETE_SNAPSHOT_EVIDENCE` warning 表达，不伪造一致性。
  - `divergenceSeverity`：`NONE / LOW / MEDIUM / HIGH / CRITICAL / UNKNOWN`；映射规则为 `CONSISTENT -> NONE`、`PARTIAL -> LOW/MEDIUM`、`NOT_COMPARABLE -> MEDIUM`、`DIVERGED -> HIGH`、`FAILED -> CRITICAL`、无 report -> `UNKNOWN`（未知）。
  - `snapshotSummary` 只返回 `totalSnapshots / inputMarketdataSnapshots / strategyDecisionSnapshots / riskPreflightSnapshots / orderIntentPreviewSnapshots / latestSnapshotAt / latestSnapshotTypes`，不返回 snapshot payload。
  - `eventSummary` 只返回 `totalEvents / latestEventAt / latestEventType / latestReasonCode`，不追加 event。
  - 固定 boundary flags：`diagnosticOnly=true`、`noSideEffect=true`、`notTradingAuthorization=true`、`liveDisabled=true`、`realProviderImplemented=false`、`privateTradingImplemented=false`、`aiDhRuntimeIntegrated=false`。
  - 固定 blockers 至少包含：`LIVE_DISABLED`、`REAL_PROVIDER_NOT_IMPLEMENTED`、`PRIVATE_TRADING_NOT_IMPLEMENTED`、`SHADOW_RUN_DIAGNOSTIC_ONLY`、`NOT_TRADING_AUTHORIZATION`。
  - 无 consistency report 时返回 `NO_CONSISTENCY_REPORT` warning，并给出 `Generate or inspect consistency report in future GateS batch` nextStep；本接口不会自动生成 report。
  - snapshot 证据不完整时返回 `INCOMPLETE_SNAPSHOT_EVIDENCE` warning，并给出 `Inspect shadow snapshots` nextStep；本接口不会自动创建 snapshot。
  - `evidenceAnchors` 只引用 `SHADOW_RUN`、`SHADOW_CONSISTENCY_REPORT`、`SHADOW_EVENT`、`SHADOW_SNAPSHOT` 以及 `PAPER_RUN` / `STRATEGY_VERSION` / `DATASET` / `EVALUATION` / `PUBLISH` id anchor；不读取 Paper / Strategy / MarketData / Risk / Incident 域做深聚合。
- Not found：`shadowRunId` 不存在时返回项目统一 not found 语义（HTTP 404 / `RESOURCE_NOT_FOUND`），不能 500。
- 数据来源：仅 `shadow_runs`、`shadow_run_events`、`shadow_run_snapshots`、`shadow_consistency_reports`。
- No-side-effect：Controller 只有 GET；service / repository 只做 SELECT；不 INSERT / UPDATE / DELETE；不 create shadow run；不 append event / snapshot / report；不启动 runner / scheduler；不调用 adapter、risk write side、order/account/ledger 服务。
- 固定禁止：不提供 `POST`、`PUT`、`PATCH`、`DELETE`、`start`、`stop`、`cancel`、`rerun`、`execute`、`trade`、`placeOrder`、`cancelOrder`、`withdraw`、`transfer` 或任何写侧 / 交易动作 endpoint。
- Response 禁止字段：`apiKey`、`secret`、`passphrase`、`token`、`privateKey`、`rawSignature`、`rawPrivateRequest`、`rawPrivateResponse`、`credentialMaterial`、`decryptedPayload`、`encryptedPayload` 真实值、private endpoint payload、`realOrderId`、`realAccountBalance`、`realPosition`、`withdrawAddress`、`transferTarget`、`tradeApproved`、`tradingReady`、`liveReady`、`authorizedForTrading`。

## GateS-3 Strategy Validation Overview Read-only API

NQ-GATES-3-STRATEGY-EVALUATION-GATE-RUNTIME-BASELINE 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可进入提交前复核）。该状态只覆盖最小后端 GET-only overview endpoint、DTO、core query service / query port、JDBC SELECT-only adapter 和后端测试；不代表 GateS-3 `FROZEN`（已冻结）或 `ACCEPTED`（已接受），不代表前端页面、Dashboard v2、scheduler、runner、LIVE、AI/DH runtime、RealClient、real provider、private trading adapter 或真实 permission probe 已启动。

- `GET /api/strategy-validation/overview`：只读聚合 Strategy Evaluation Gate runtime baseline 概览。
  - Query：无请求参数；不接受 request body。
  - Response：`generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated / totalStrategyVersions / evaluatedStrategyVersions / approvedForValidation / rejectedForValidation / needsReview / blocked / latestDecision / blockers / warnings / nextSteps / evidenceAnchors / traceId`。
  - `latestDecision`：`strategyVersionId / datasetId / evaluationReportId / publishId / paperRunId / shadowRunId / decision / decisionReasons / limitations / generatedAt / traceId`；无任何 strategy version 或 evaluation evidence 时为 `null`。
  - `decision` 仅表达 validation evidence 状态：`APPROVED`（验证层通过）、`REJECTED`（验证层拒绝）、`NEEDS_REVIEW`（需要人工复核）、`BLOCKED`（证据阻断）、`NO_EVIDENCE`（无证据）、`STALE_EVIDENCE`（证据不完整或过期）。`APPROVED` 只表示 validation 层 evidence 暂时满足后续 review，不表示 trading authorization、LIVE enable、strategy 实盘就绪或 trade approval。
  - 固定 boundary flags：`diagnosticOnly=true`、`noSideEffect=true`、`notTradingAuthorization=true`、`liveDisabled=true`、`realProviderImplemented=false`、`privateTradingImplemented=false`、`aiDhRuntimeIntegrated=false`。
  - `blockers` 只表达证据阻断，例如缺 strategy version、evaluation failed、Shadow evidence failed；`warnings` 固定包含 `LIVE_DISABLED`、`REAL_PROVIDER_NOT_IMPLEMENTED`、`PRIVATE_TRADING_NOT_IMPLEMENTED`、`VALIDATION_IS_NOT_TRADING_AUTHORIZATION`，避免把 validation 状态误读成交易准入。
  - `nextSteps` 仅允许 inspect / review / investigate / collect evidence / compare consistency 等诊断动作；不提供交易、放行、执行、下单、撤单、转账或提现动作。
  - `evidenceAnchors` 只引用 `STRATEGY_VERSION`、`DATASET`、`EVALUATION_REPORT`、`PUBLISH_RECORD`、`PAPER_RUN`、`SHADOW_RUN`、`SHADOW_CONSISTENCY_REPORT` 本地 id anchor；不返回 payload，不读取 credential、account、order、ledger 或 private provider facts。
- 数据来源：仅 `strategy_versions`、`backtest_runs`、`backtest_eval_reports`、`backtest_publish_records`、`paper_trading_runs`、`shadow_runs`、`shadow_consistency_reports`。
- No-side-effect：Controller 只有 GET；service 标记 read-only；repository 只做 SELECT；不 INSERT / UPDATE / DELETE；不 create evaluation / publish / Paper run / Shadow run；不 append event / snapshot / report；不启动 runner / scheduler；不调用 adapter、risk write side、order/account/ledger 服务。
- 固定禁止：不提供 `POST`、`PUT`、`PATCH`、`DELETE` 或任何写侧 / 交易动作 endpoint。
- Response 禁止字段：`canTrade`、`tradeApproved`、`tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`passphrase`、`token`、`privateKey`、`rawSignature`、`rawPrivateRequest`、`rawPrivateResponse`、`credentialMaterial`、`decryptedPayload`、`encryptedPayload` 真实值、private endpoint payload、`realOrderId`、`realAccountBalance`、`realPosition`、`withdrawAddress`、`transferTarget`。

## GateS-6 Incident Replay Overview Read-only API

NQ-GATES-6-INCIDENT-REPLAY-READ-MODEL-IMPLEMENTATION 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可进入提交前复核）。该状态只覆盖最小后端 GET-only overview endpoint、DTO、core query service / query port、JDBC SELECT-only adapter 和后端测试；不代表 GateS-6 `FROZEN`（已冻结）或 `ACCEPTED`（已接受），不代表前端页面、Dashboard v2、scheduler、runner、LIVE、AI/DH runtime、RealClient、real provider、private trading adapter 或真实 permission probe 已启动。

- `GET /api/incidents/replay/overview`：只读聚合 Incident / Replay 诊断概览。
  - Query：无请求参数；不接受 request body。
  - Response：`generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated / totalEvidenceItems / shadowEventCount / consistencyDivergenceCount / paperAlertCount / recoveryEventCount / replayEventCount / latestEvidence / incidentSeverity / blockers / warnings / nextSteps / evidenceAnchors / traceId`。
  - `latestEvidence`：`source / sourceId / severity / status / summary / occurredAt / traceId`；summary 只返回规则化诊断摘要，不返回 raw payload、credential、account、order、ledger 或 private provider facts。
  - `incidentSeverity` 仅表达诊断排序：`NONE / INFO / WARNING / HIGH / CRITICAL / UNKNOWN`。`CRITICAL` 或 `HIGH` 只表示本地诊断证据需要排查，不表示交易授权、LIVE enable、真实 incident runtime 或自动处置。
  - 固定 boundary flags：`diagnosticOnly=true`、`noSideEffect=true`、`notTradingAuthorization=true`、`liveDisabled=true`、`realProviderImplemented=false`、`privateTradingImplemented=false`、`aiDhRuntimeIntegrated=false`。
  - `blockers` 固定包含 `LIVE_DISABLED`、`REAL_PROVIDER_NOT_IMPLEMENTED`、`PRIVATE_TRADING_NOT_IMPLEMENTED`、`NOT_TRADING_AUTHORIZATION`。
  - `warnings` 至少包含 `INCIDENT_REPLAY_DIAGNOSTIC_ONLY`；由于当前没有独立 incident 表和 runtime readiness incident fact table，还会返回 `SOURCE_NOT_AVAILABLE` warning，避免把本地 replay 证据误写成真实 incident runtime。
  - `nextSteps` 仅允许 review / inspect / keep read model GET-only / implement dedicated incident source later 等诊断动作；不提供交易、放行、执行、下单、撤单、转账或提现动作。
  - `evidenceAnchors` 只引用 `SHADOW_EVENT`、`SHADOW_CONSISTENCY_REPORT`、`PAPER_RUN_ALERT`、`PAPER_RUN_RECOVERY_EVENT`、`TRADE_REPLAY_RECORD` 本地 id anchor；不返回 raw JSON payload。
- 数据来源：仅 `shadow_run_events`、`shadow_consistency_reports`、`paper_run_alerts`、`paper_run_recovery_events`、`trade_replay_records`。
- No-side-effect：Controller 只有 GET；service 标记 read-only；repository 只做 SELECT；不 INSERT / UPDATE / DELETE；不 create incident / alert / recovery / replay；不 append event / snapshot / report；不启动 runner / scheduler；不调用 adapter、risk write side、order/account/ledger 服务。
- 固定禁止：不提供 `POST`、`PUT`、`PATCH`、`DELETE` 或任何写侧 / 交易动作 endpoint。
- Response 禁止字段：`canTrade`、`tradeApproved`、`tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`passphrase`、`token`、`privateKey`、`rawSignature`、`rawPrivateRequest`、`rawPrivateResponse`、`credentialMaterial`、`decryptedPayload`、`encryptedPayload` 真实值、private endpoint payload、`realOrderId`、`realAccountBalance`、`realPosition`、`withdrawAddress`、`transferTarget`。

## GateT-1 Shadow Validation Workflow Overview Read-only API

NQ-GATET-1-SHADOW-VALIDATION-WORKFLOW-READ-MODEL-IMPLEMENTATION 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可进入提交前复核）。该状态只覆盖最小后端 GET-only overview endpoint、DTO、core query service / query port、JDBC SELECT-only adapter 和后端测试；不代表 GateT `FROZEN`（已冻结）或 `ACCEPTED`（已接受），不代表前端 workbench、operator review 写侧、scheduler readiness、Python binding、LIVE、AI/DH runtime、RealClient、real provider、private trading adapter 或真实 permission probe 已启动。

- `GET /api/shadow-validation/workflow/overview`：只读聚合 GateS 本地 facts 并派生 Shadow Validation Workflow operator items。
  - Query：无请求参数；不接受 request body。
  - Response：`generatedAt / evidenceMetadata / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated / totalOperatorItems / intakeCount / evidenceReviewCount / needsEvidenceCount / readyForOperatorReviewCount / blockedCount / closedRecommendationCount / latestOperatorItem / operatorItems / blockers / warnings / nextSteps / evidenceAnchors / traceId`。
  - `evidenceMetadata`：统一只读证据元数据，字段为 `source / availability / lastCalculatedAt / freshnessStatus / ageSeconds / staleAfterSeconds / staleReason / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled`。本 endpoint 的 `source=LOCAL_DB_VALIDATION_WORKFLOW`，复用既有 7 天 stale policy；无事实时间戳时返回 `UNKNOWN`（无法判断），空事实时 `availability=UNAVAILABLE`（不可用），不会把 `generatedAt` 伪装成 `lastCalculatedAt`。
  - `operatorItems`：`operatorItemId / sourceType / sourceId / strategyVersionId / datasetId / evaluationReportId / paperRunId / shadowRunId / consistencyReportId / incidentEvidenceId / workflowState / validationDecision / severity / evidenceFreshness / blockers / warnings / nextSteps / evidenceAnchors / traceId / generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated`。
  - `workflowState` 当前取值：`INTAKE`（进入初始诊断）、`EVIDENCE_REVIEW`（需要证据审查）、`NEEDS_EVIDENCE`（需要补充证据）、`READY_FOR_OPERATOR_REVIEW`（可人工复核）、`BLOCKED`（被本地诊断事实阻断）、`CLOSED_RECOMMENDATION`（诊断闭环建议）。
  - `validationDecision` 当前取值：`NO_DECISION`（无验证决策）、`VALIDATION_READY`（验证材料可进入人工复核）、`NEEDS_REVIEW`（需要复核）、`REJECTED`（验证材料拒绝）、`BLOCKED`（阻断）、`STALE_EVIDENCE`（证据过旧）。
  - `severity` 当前取值：`NONE`（无优先级）、`INFO`（信息）、`WARNING`（警告）、`HIGH`（高优先级）、`CRITICAL`（严重）、`UNKNOWN`（未知）。severity 只表示诊断优先级，不表示交易风险已处理。
  - `VALIDATION_READY` 只表示材料可进入人工复核，不表示交易授权；`READY_FOR_OPERATOR_REVIEW` 只表示可人工复核，不表示可交易；`CLOSED_RECOMMENDATION` 只表示诊断闭环建议，不表示自动处置完成。
  - 固定 boundary flags：`diagnosticOnly=true`、`noSideEffect=true`、`notTradingAuthorization=true`、`liveDisabled=true`、`realProviderImplemented=false`、`privateTradingImplemented=false`、`aiDhRuntimeIntegrated=false`。
- 数据来源：仅允许读取 `strategy_versions`、`backtest_runs`、`backtest_eval_reports`、`backtest_publish_records`、`paper_trading_runs`、`shadow_runs`、`shadow_run_events`、`shadow_consistency_reports`、`paper_run_alerts`、`paper_run_recovery_events`、`trade_replay_records`。
- No-side-effect：Controller 只有 GET；service 标记 read-only；repository 只做 SELECT；不 INSERT / UPDATE / DELETE；不持久化 operator item、review 或 acknowledge；不创建 incident、alert、replay、Paper run 或 Shadow run；不 append event / snapshot / report；不启动 runner / scheduler；不调用 adapter、risk write side、order/account/ledger 服务。
- 固定禁止：不提供 `POST`、`PUT`、`PATCH`、`DELETE` 或任何写侧 / 交易动作 endpoint。
- Response 禁止字段：`canTrade`、`tradeApproved`、`tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`passphrase`、`token`、`privateKey`、`credentialMaterial`、`decryptedPayload`、`encryptedPayload` 真实值、private endpoint payload、`realOrderId`、`realAccountBalance`、`realPosition`、`withdrawAddress`、`transferTarget`。

## GateT-2 Consistency Evidence Overview Read-only API

NQ-GATET-2-CONSISTENCY-EVIDENCE-REFINEMENT-IMPLEMENTATION 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可进入提交前复核）。该状态只覆盖最小后端 GET-only overview endpoint、DTO、core query service / query port、JDBC SELECT-only adapter 和后端测试；不代表 GateT `FROZEN`（已冻结）或 `ACCEPTED`（已接受），不代表 frontend workbench、evidence review / acknowledge 写侧、scheduler readiness、Python binding、LIVE、AI/DH runtime、RealClient、real provider、private trading adapter 或真实 permission probe 已启动。

- `GET /api/paper-shadow/consistency/evidence/overview`：只读聚合 Paper vs Shadow consistency evidence overview。
  - Query：无请求参数；不接受 request body。
  - Response：`generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated / totalEvidenceItems / consistentCount / divergedCount / partialCount / notComparableCount / failedCount / staleEvidenceCount / highSeverityCount / criticalSeverityCount / latestEvidenceItem / evidenceItems / severityBuckets / freshnessSummary / metricDeltaSummary / blockers / warnings / nextSteps / evidenceAnchors / traceId`。
  - `evidenceItems`：`evidenceItemId / shadowRunId / paperRunId / consistencyReportId / strategyVersionId / datasetId / comparisonStatus / divergenceSeverity / evidenceFreshness / metricDelta / divergenceReasons / limitations / evidenceAnchors / traceId / generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated`。
  - `comparisonStatus` 当前取值：`CONSISTENT`（一致）、`DIVERGED`（证据不一致）、`PARTIAL`（部分可比）、`NOT_COMPARABLE`（不可比较）、`FAILED`（比较失败）、`NO_REPORT`（无报告）、`UNKNOWN`（未知）。`CONSISTENT` 不表示可交易，`DIVERGED` 不表示交易风险已处理或自动处置。
  - `divergenceSeverity` 当前取值：`NONE`（无偏离）、`LOW`（低）、`MEDIUM`（中）、`HIGH`（高）、`CRITICAL`（严重）、`UNKNOWN`（未知）。`HIGH / CRITICAL` 只表示诊断优先级，不表示自动处置或交易授权。
  - `evidenceFreshness` 当前取值：`FRESH`（新鲜）、`STALE`（过期）、`MISSING`（缺失）、`UNKNOWN`（未知）；当前 freshness window 为 7 天。
  - `metricDelta` / `metricDeltaSummary` 只返回 `metricCount / comparableMetricCount / nonComparableMetricCount / topDeltaMetrics / limitationCodes / sensitiveFieldFilteredCount / rawMetricDeltaExposed=false / profitConclusionInferred=false / tradingSignalInferred=false`；不返回 raw JSONB，不伪造收益结论，不生成交易建议。
  - 固定 boundary flags：`diagnosticOnly=true`、`noSideEffect=true`、`notTradingAuthorization=true`、`liveDisabled=true`、`realProviderImplemented=false`、`privateTradingImplemented=false`、`aiDhRuntimeIntegrated=false`。
- 数据来源：仅允许读取 `shadow_consistency_reports`、`shadow_runs`、`shadow_run_snapshots`、`shadow_run_events`。
- No-side-effect：Controller 只有 GET；service 标记 read-only；repository 只做 SELECT；不 INSERT / UPDATE / DELETE；不持久化 evidence item；不创建 consistency report、snapshot、event、Paper run 或 Shadow run；不启动 runner / scheduler；不调用 adapter、risk write side、order/account/ledger 服务。
- 固定禁止：不提供 `POST`、`PUT`、`PATCH`、`DELETE` 或任何 review / acknowledge / approve / reject / create report / 写侧 / 交易动作 endpoint。
- Response 禁止字段：`canTrade`、`tradeApproved`、`tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`passphrase`、`token`、`privateKey`、`credentialMaterial`、`decryptedPayload`、`encryptedPayload` 真实值、private endpoint payload、`realOrderId`、`realAccountBalance`、`realPosition`、`withdrawAddress`、`transferTarget`。

## GateT-3 Incident Replay Review Workflow Overview Read-only API

NQ-GATET-3-INCIDENT-REPLAY-REVIEW-WORKFLOW-IMPLEMENTATION 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可进入提交前复核）。该状态只覆盖最小后端 GET-only overview endpoint、DTO、core query service / query port、JDBC SELECT-only adapter 和后端测试；不代表 GateT `FROZEN`（已冻结）或 `ACCEPTED`（已接受），不代表 frontend workbench、review / acknowledge / escalation / closeout 写侧、scheduler readiness、Python binding、LIVE、AI/DH runtime、RealClient、real provider、private trading adapter 或真实 permission probe 已启动。

- `GET /api/incidents/replay/review/overview`：只读聚合 GateS-6、GateT-1、GateT-2 相关本地诊断事实，并派生 Incident / Replay Review Workflow overview。
  - Query：无请求参数；不接受 request body。
  - Response：`generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated / totalReviewItems / intakeCount / evidenceReviewCount / needsOperatorReviewCount / acknowledgedRecommendationCount / escalatedRecommendationCount / closedRecommendationCount / blockedCount / latestReviewItem / reviewItems / severityBuckets / freshnessSummary / blockers / warnings / nextSteps / evidenceAnchors / traceId`。
  - `reviewItems`：`reviewItemId / sourceType / sourceId / incidentEvidenceId / replayRecordId / shadowRunId / paperRunId / consistencyReportId / operatorItemId / reviewState / reviewDecision / severity / evidenceFreshness / summary / limitations / blockers / warnings / nextSteps / evidenceAnchors / traceId / generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization`。
  - `reviewState` 当前取值：`INTAKE`（进入诊断复核）、`EVIDENCE_REVIEW`（证据复核）、`NEEDS_OPERATOR_REVIEW`（需要人工复核）、`ACKNOWLEDGED_RECOMMENDATION`（建议人工确认诊断事实）、`ESCALATED_RECOMMENDATION`（建议人工升级复核）、`CLOSED_RECOMMENDATION`（诊断闭环建议）、`BLOCKED`（阻断）。
  - `reviewDecision` 当前取值：`NO_DECISION`（无决策）、`REVIEW_NEEDED`（需要复核）、`ACKNOWLEDGE_RECOMMENDED`（建议人工确认）、`ESCALATE_RECOMMENDED`（建议人工升级）、`CLOSEOUT_RECOMMENDED`（建议形成诊断闭环）、`BLOCKED`（阻断）、`STALE_EVIDENCE`（证据过期）。
  - `severity` 当前取值：`NONE`（无优先级）、`INFO`（信息）、`WARNING`（警告）、`HIGH`（高优先级）、`CRITICAL`（严重）、`UNKNOWN`（未知）。`HIGH / CRITICAL` 只表示诊断优先级，不表示交易风险已处理。
  - `evidenceFreshness` 当前取值：`FRESH`（新鲜）、`STALE`（过期）、`MISSING`（缺失）、`UNKNOWN`（未知）；当前 freshness window 为 7 天。
  - `ACKNOWLEDGE_RECOMMENDED` 只表示建议人工确认诊断事实，不表示自动处置；`ESCALATE_RECOMMENDED` 只表示建议人工升级复核，不表示系统已执行升级；`CLOSEOUT_RECOMMENDED` / `CLOSED_RECOMMENDATION` 只表示诊断闭环建议，不表示真实 incident 已关闭。
  - 固定 boundary flags：`diagnosticOnly=true`、`noSideEffect=true`、`notTradingAuthorization=true`、`liveDisabled=true`、`realProviderImplemented=false`、`privateTradingImplemented=false`、`aiDhRuntimeIntegrated=false`。
- 数据来源：仅允许读取 `shadow_run_events`、`shadow_consistency_reports`、`shadow_runs`、`paper_run_alerts`、`paper_run_recovery_events`、`trade_replay_records`。
- Query design：review item 为 derived / deterministic / not persisted；`reviewItemId` 由 source type、source id、shadowRunId、paperRunId、consistencyReportId 稳定派生；`operatorItemId` 和 evidence anchors 只用于本地只读关联，不写回 GateT-1 / GateT-2 / GateS-6 facts。
- No-side-effect：Controller 只有 GET；service 标记 read-only；repository 只做 SELECT；不 INSERT / UPDATE / DELETE；不持久化 review item；不创建 review / acknowledge / escalation / closeout / incident / alert / replay；不 append event / snapshot / report；不启动 runner / scheduler；不调用 adapter、risk write side、order/account/ledger 服务。
- 固定禁止：不提供 `POST`、`PUT`、`PATCH`、`DELETE` 或任何 review / acknowledge / escalate / closeout / approve / reject / 写侧 / 交易动作 endpoint。
- Response 禁止字段：`canTrade`、`tradeApproved`、`tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`passphrase`、`token`、`privateKey`、`credentialMaterial`、`decryptedPayload`、`encryptedPayload` 真实值、private endpoint payload、`realOrderId`、`realAccountBalance`、`realPosition`、`withdrawAddress`、`transferTarget`。

## GateT-4 Python Evaluation Artifact Preview No-file Baseline API

NQ-GATET-4-PYTHON-EVALUATION-ARTIFACT-BINDING-PREVIEW-IMPLEMENTATION 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可进入提交前复核）。该状态只覆盖最小后端 GET-only No-file baseline overview endpoint、DTO、core read model / query service 和后端测试；不代表 GateT `FROZEN`（已冻结）或 `ACCEPTED`（已接受），不代表 Manifest-only reader、artifact import、frontend workbench、scheduler readiness、Python runtime、LIVE、AI/DH runtime、RealClient、real provider、private trading adapter 或真实 permission probe 已启动。

- `GET /api/strategy-validation/evaluation-artifacts/preview/overview`：返回 Python Evaluation Artifact binding preview 的安全空基线。
  - Query：无请求参数；不接受 request body；不接受 file path query；不提供 upload / import / bind / execute / validate-file 写侧入口。
  - Response：`generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization / liveDisabled / realProviderImplemented / privateTradingImplemented / aiDhRuntimeIntegrated / pythonMlReady / pythonLiveExecutionReady / totalArtifactPreviews / validArtifactCount / invalidArtifactCount / staleArtifactCount / checksumFailedCount / latestArtifactPreview / artifactPreviews / schemaVersionSummary / checksumSummary / metricSummaryCoverage / blockers / warnings / nextSteps / evidenceAnchors / traceId`。
  - No-file baseline 当前固定 `totalArtifactPreviews=0`、`artifactPreviews=[]`、`latestArtifactPreview=null`、`pythonMlReady=false`、`pythonLiveExecutionReady=false`，并返回 `NO_ARTIFACT_SOURCE_CONFIGURED` warning。
  - `PythonEvaluationArtifactPreviewItem` 字段已在 DTO / read model 预留：`artifactPreviewId / artifactId / experimentId / strategyId / strategyVersion / strategyVersionId / datasetId / datasetVersion / parameterSetId / schemaVersion / source / checksumStatus / artifactFreshness / metricSummaryStatus / costAssumptionsStatus / slippageAssumptionsStatus / validationWarnings / limitations / evidenceAnchors / traceId / generatedAt / diagnosticOnly / noSideEffect / notTradingAuthorization / liveExecutionReady / pythonMlReady / pythonLiveExecutionReady`。GateT-4 No-file baseline 不生成 item。
  - `checksumStatus` 当前取值：`VALID / INVALID / MISSING / NOT_CHECKED / UNKNOWN`；No-file baseline summary 使用 `NOT_CHECKED=1`。未来 `VALID` checksum 只表示 payload 与 checksum 自洽，不表示策略有效或交易授权。
  - `artifactFreshness` 当前取值：`FRESH / STALE / MISSING / UNKNOWN`；No-file baseline 不读取 source，因此没有 fresh artifact item。
  - `metricSummaryStatus` 当前取值：`PRESENT / INCOMPLETE / FAKE_FIXTURE_ONLY / MISSING / UNKNOWN`；No-file baseline summary 使用 `UNKNOWN=1`。`metricSummary` 只表示离线指标摘要，不表示真实收益；`FAKE_FIXTURE_ONLY` 必须保持 fixture-only 语义，不是真实策略表现。
  - `nextSteps` 只允许保留 No-file baseline、另起 Manifest-only / schema review、保持 not trading authorization；不得把本 endpoint 扩展为 path query、upload、import、Python execution、network fetch、DB import、Paper / Shadow / LIVE run trigger 或交易授权。
- 数据来源：无 artifact source。Service 只基于固定安全边界和 UTC clock 生成 derived overview；不读取 artifact JSON 文件、manifest、任意路径、用户目录、上传文件、外部网络或 DB artifact catalog。
- No-side-effect：Controller 只有 GET；service 标记 read-only；不 INSERT / UPDATE / DELETE；不新增 repository SQL；不创建 artifact catalog、import record、strategy validation record、operator item、consistency report、review item、Paper run、Shadow run 或 LIVE run；不启动 backtest、runner、scheduler；不调用 adapter、risk write side、order/account/ledger 服务。
- 固定 boundary flags：`diagnosticOnly=true`、`noSideEffect=true`、`notTradingAuthorization=true`、`liveDisabled=true`、`realProviderImplemented=false`、`privateTradingImplemented=false`、`aiDhRuntimeIntegrated=false`、`pythonMlReady=false`、`pythonLiveExecutionReady=false`。
- 固定禁止：不提供 `POST`、`PUT`、`PATCH`、`DELETE` 或任何 upload / import / bind / execute / validate-file / write-side / 交易动作 endpoint。
- Response 禁止字段：`canTrade`、`tradeApproved`、`tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`passphrase`、`token`、`privateKey`、`credentialMaterial`、`decryptedPayload`、`encryptedPayload` 真实值、private endpoint payload、`realOrderId`、`realAccountBalance`、`realPosition`、`withdrawAddress`、`transferTarget`。

## GateQ-1 Strategy Evaluation Gate Read-only API

NQ-GATEQ-1-STRATEGY-EVALUATION-GATE-READONLY-BASELINE 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可提交前复核）。该状态只覆盖本轮后端只读 baseline，不代表 GateQ 整体已实现、冻结或接受。

- `GET /api/strategies/evaluation-gate`：按当前本地 facts 聚合 strategy version、dataset quality、evaluation report、publish trace 与 SIM Paper evidence。该接口只读，不写库，不创建或启动 backtest / evaluation / publish / Paper / Shadow run，不调用 adapter，不访问外部网络，不读取 credential material，不启用 LIVE / AI / DH runtime。
  - Query：`strategyId` 可选，仅用于 scope 校验和回显；`strategyVersionId` 为核心查询字段，缺失时 fail-closed；`datasetId` 可选但缺失或不存在会阻断；`evaluationId`、`publishId`、`paperRunId` 均可选，repository 只在本地表中按 strategyVersion/publish/evaluation 尝试解析既有事实。
  - Response：`scope / strategyId / strategyVersionId / datasetId / evaluationId / publishId / paperRunId / gateStatus / gateDecision / evaluationStatus / datasetQualityStatus / paperEvidenceStatus / publishTraceStatus / requiredEvidence / missingEvidence / blockers / warnings / nextSteps / generatedAt`。
  - `gateStatus` 当前语义：`READY_FOR_SHADOW_REVIEW`（可进入后续 Shadow review）、`BLOCKED_MISSING_STRATEGY_VERSION`（缺少或找不到策略版本）、`BLOCKED_MISSING_DATASET`（缺少 dataset）、`BLOCKED_MISSING_EVALUATION`（缺少 evaluation）、`BLOCKED_EVALUATION_FAILED`（evaluation 失败）、`BLOCKED_DATA_QUALITY`（数据质量不足）、`BLOCKED_MISSING_PAPER_EVIDENCE`（缺少 Paper evidence）、`BLOCKED_NOT_PUBLISHED`（缺少成功 publish trace）、`UNKNOWN`（未知）、`NOT_AVAILABLE`（不可用）。
  - `gateDecision` 当前语义：`RESEARCH_EVALUATION_READY_FOR_SHADOW_REVIEW`（研究评估证据可进入后续 review）、`RESEARCH_EVALUATION_BLOCKED`（研究评估证据阻断）、`RESEARCH_EVALUATION_UNKNOWN`（研究评估未知）、`RESEARCH_EVALUATION_NOT_AVAILABLE`（研究评估不可用）。
  - Fail-closed 规则：`strategyVersionId` 缺失、strategy version 不存在或不为 `ACTIVE`、strategyId 归属不匹配、dataset 缺失、dataset 非 `READY/OK` 或 coverage 有缺口/异常、evaluation 缺失、evaluation 非 `SUCCEEDED`、publish trace 缺失或非 `SUCCEEDED`、SIM Paper evidence 缺失或不足，均返回阻断状态，不伪造 ready。
  - `READY_FOR_SHADOW_REVIEW` 仅表示“研究与评估证据可进入后续 Shadow review”。它不代表交易授权、不代表 LIVE enable、不代表 strategy live-ready、不允许启动 Shadow Live runner，也不允许真实下单、撤单、转账或提现。
  - Response 不得包含 `tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`token`、`passphrase`、`private key`、`encrypted_payload`、`decrypted_payload` 或 raw provider payload；也不得返回 `LIVE_READY`、`TRADE_APPROVED` 或 `AUTHORIZED` 放行语义。

## GateQ-2 Paper Shadow Comparison Read-only API

NQ-GATEQ-2-PAPER-SHADOW-RUN-READONLY-MODEL-AND-DTO 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可提交前复核）。该状态只覆盖本轮后端只读 baseline，不代表 GateQ 整体已实现、冻结或接受。

- `GET /api/strategies/paper-shadow/comparison`：按当前本地 facts 聚合 strategy version、dataset quality、evaluation report、publish trace、SIM Paper evidence 与 Shadow 未实现状态。该接口只读，不写库，不创建或启动 backtest / evaluation / publish / Paper / Shadow run，不调用 adapter，不访问外部网络，不读取 credential material，不启用 LIVE / AI / DH runtime。
  - Query：`strategyId` 可选，仅用于 scope 校验和回显；`strategyVersionId` 为核心查询字段，缺失时 fail-closed；`datasetId`、`evaluationId`、`publishId`、`paperRunId`、`shadowRunId` 均可选，repository 只在现有本地表中按 strategyVersion / publish / evaluation 解析既有 facts。该接口最初实施时尚无 shadow run 表或 shadow runner，生产 repository 固定返回 Shadow fact source `NOT_IMPLEMENTED`。
  - Response：`scope / strategyId / strategyVersionId / datasetId / evaluationId / publishId / paperRunId / shadowRunId / paperRunStatus / shadowRunStatus / comparisonStatus / evaluationGateStatus / paperEvidenceStatus / shadowEvidenceStatus / dataQualityStatus / comparable / requiredEvidence / missingEvidence / blockers / warnings / nextSteps / generatedAt`。
  - `comparisonStatus` 当前语义：`READY_FOR_COMPARISON`（只读对照证据可查看）、`BLOCKED_MISSING_STRATEGY_VERSION`（缺少或找不到策略版本）、`BLOCKED_EVALUATION_GATE`（evaluation gate 阻断）、`BLOCKED_MISSING_PAPER_RUN`（缺少可比较 Paper run）、`BLOCKED_SHADOW_NOT_IMPLEMENTED`（Shadow runner / fact source 未实现）、`BLOCKED_MISSING_SHADOW_RUN`（Shadow fact source 存在后缺少 Shadow run）、`BLOCKED_DATA_QUALITY`（数据质量不足）、`BLOCKED_TRACE_INCOMPLETE`（追溯链不完整）、`UNKNOWN`（未知）、`NOT_AVAILABLE`（不可用）、`NOT_IMPLEMENTED`（未实现）。
  - Fail-closed 规则：`strategyVersionId` 缺失、strategy version 不存在或不为 `ACTIVE`、strategyId 归属不匹配、dataset 缺失、dataset 非 `READY/OK` 或 coverage 有缺口/异常、evaluation 缺失或非 `SUCCEEDED`、publish trace 缺失或非 `SUCCEEDED`、SIM Paper run 缺失或不可比较、Shadow runner 未实现、Shadow run 缺失、trace chain 不完整，均返回阻断状态，不伪造 ready。
  - `READY_FOR_COMPARISON` 仅表示“Paper / Shadow 只读对照证据可查看”。它不代表交易授权、不代表 LIVE enable、不代表 Shadow Live ready、不允许启动 Shadow runner，也不允许真实下单、撤单、转账或提现。
  - 该接口最初实施时的行为：即使 strategy version / dataset / evaluation / publish / SIM Paper evidence 均满足，因 Shadow runner / Shadow fact source 未实现，仍返回 `BLOCKED_SHADOW_NOT_IMPLEMENTED`，`shadowRunStatus=NOT_IMPLEMENTED`，`shadowEvidenceStatus=NOT_IMPLEMENTED`，`comparable=false`。
  - Response 不得包含 `tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`token`、`passphrase`、`private key`、`encrypted_payload`、`decrypted_payload` 或 raw provider payload；也不得返回 `LIVE_READY`、`TRADE_APPROVED` 或 `AUTHORIZED` 放行语义。

## GateQ-3 Shadow Live No-side-effect Preview API

NQ-GATEQ-3-SHADOW-LIVE-NO-SIDE-EFFECT-RUNNER-SKELETON 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可提交前复核）。该状态只覆盖本轮 Shadow Live no-side-effect runner skeleton 与只读 preview API，不代表 GateQ 整体已冻结或接受，不代表真实 Shadow Live runner 已启动。

- `GET /api/strategies/shadow-live/preview`：按当前本地 facts 聚合 GateQ-1 Strategy Evaluation Gate 与 GateQ-2 Paper Shadow Comparison 的只读结果，返回 validation、readiness、trace preview、blocked reason、side-effect policy 和 next steps。该接口只读，不写库，不新增 shadow facts，不创建或启动 backtest / evaluation / publish / Paper / Shadow run，不执行策略，不生成真实订单，不调用 adapter，不访问外部网络，不读取 credential material，不启用 LIVE / AI / DH runtime。
  - Query：`strategyId` 可选，仅用于 scope 校验和回显；`strategyVersionId` 为核心查询字段，缺失时 fail-closed；`datasetId`、`evaluationId`、`publishId`、`paperRunId`、`shadowRunId` 均可选，service 只把它们传递给 GateQ-1 / GateQ-2 只读聚合，不创建任何新事实。
  - Response：`scope / strategyId / strategyVersionId / datasetId / evaluationId / publishId / paperRunId / shadowRunId / runnerStatus / previewStatus / evaluationGateStatus / paperShadowComparisonStatus / sideEffectPolicy / inputFactStatus / traceStatus / orderIntentPreviewStatus / riskPreflightPreviewStatus / requiredEvidence / missingEvidence / blockers / warnings / nextSteps / generatedAt`。
  - `runnerStatus` 当前固定为 `SKELETON_AVAILABLE`（骨架可用）；含义仅是 no-side-effect preview skeleton 可返回诊断，不代表真实 runner、真实 Shadow Live 执行或交易路径可用。
  - `previewStatus` 当前语义：`READY_FOR_NO_SIDE_EFFECT_PREVIEW`（可生成只读预览）、`PREVIEW_BLOCKED_EVALUATION_GATE`（evaluation gate 阻断）、`PREVIEW_BLOCKED_PAPER_SHADOW_COMPARISON`（Paper/Shadow comparison 阻断）、`PREVIEW_BLOCKED_MISSING_STRATEGY_VERSION`（缺少或找不到 strategy version）、`PREVIEW_BLOCKED_DATA_QUALITY`（数据质量不足）、`PREVIEW_BLOCKED_MISSING_PAPER_EVIDENCE`（缺少 Paper evidence）、`PREVIEW_BLOCKED_SHADOW_FACTS_NOT_AVAILABLE`（Shadow facts 不可用）、`PREVIEW_BLOCKED_TRACE_CHAIN_INCOMPLETE`（追溯链不完整）、`UNKNOWN`（未知）、`NOT_AVAILABLE`（不可用）。
  - `READY_FOR_NO_SIDE_EFFECT_PREVIEW` 仅代表“已有事实最多允许生成只读预览计划”。它不代表交易授权、不代表实盘放行、不代表 Shadow Live 交易启用、不允许启动 Shadow runner，也不允许下单、撤单、转账或提现。
  - `sideEffectPolicy` 当前固定全部 `FORBIDDEN`，包含 `NO_DB_WRITE / NO_EXTERNAL_IO / NO_CREDENTIAL_ACCESS / NO_PRIVATE_ENDPOINT / NO_ORDER_SUBMISSION / NO_LEDGER_MUTATION / NO_ACCOUNT_MUTATION`。
  - `orderIntentPreviewStatus` 当前固定为 `NOT_EXECUTED`；`riskPreflightPreviewStatus` 仅在 ready 时可为 `PREVIEW_ONLY`，否则为 `NOT_EXECUTED`。本轮不生成真实策略信号、真实执行建议、真实 order intent 或 buy/sell/market order 级别建议。
  - Fail-closed 规则：缺少或无法解析 `strategyVersionId`、evaluation gate 未通过、Paper/Shadow comparison 阻断、dataset 不存在或数据质量不足、publish trace 不存在、Paper run 不存在或不可比较、Shadow facts 不存在、trace chain 不完整、任一 side-effect policy 不能证明 forbidden，均返回阻断或不可用状态，不伪造 ready。
  - Response 不得包含 `tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`token`、`passphrase`、`private key`、`encrypted_payload`、`decrypted_payload` 或 raw provider payload；也不得返回 `LIVE_READY`、`TRADE_APPROVED` 或 `AUTHORIZED` 放行语义。

## Python Evaluation Artifact Binding Preview API

NQ-GATEQ-4-PYTHON-EVALUATION-ARTIFACT-JAVA-BINDING-CONTRACT 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可提交前复核）。该状态只覆盖 Python offline evaluation artifact 到 Java fact source 的只读绑定预览契约 baseline，不代表 GateQ 整体冻结或接受。

- `POST /api/research/evaluation-artifacts/binding-preview`：只校验 request body 中的 Python offline evaluation artifact JSON 与 Java expected anchors，返回 binding preview。该接口只读 / dry-run / preview，不读取磁盘文件或真实路径，不新增 upload/import/persist endpoint，不写数据库，不把 artifact 转成 backtest_eval_reports、strategy evaluation、publish record 或 Paper evidence，不启动策略发布、Paper run 或 Shadow run，不外联，不读取 credential material，不启用 LIVE / AI / DH runtime。
  - Request body：`artifact / expectedDatasetId / expectedStrategyVersionId / expectedStrategyVersion / expectedEvaluationVersion / expectedChecksum / expectedParametersHash / source / dryRun`。`artifact` 必须是 JSON object；`source` 允许 `PYTHON_OFFLINE`（Python 离线来源）；`dryRun=false` 会 fail-closed，`dryRun` 缺失按 preview endpoint 固有 dry-run 处理。
  - Response：`scope / bindingStatus / validationStatus / artifactType / runMode / datasetId / strategyVersion / evaluationVersion / parametersHash / checksumStatus / schemaStatus / metricsStatus / offlineBoundaryStatus / traceabilityStatus / requiredEvidence / missingEvidence / blockers / warnings / nextSteps / generatedAt`。
  - `bindingStatus` / `validationStatus` 当前语义：`VALID_FOR_BINDING_PREVIEW`（仅表示 artifact 可进入只读绑定预览）、`BLOCKED_SCHEMA_INVALID`（schema 无效阻断）、`BLOCKED_UNSUPPORTED_SCHEMA_VERSION`（schemaVersion 不支持阻断）、`BLOCKED_RUN_MODE_NOT_OFFLINE`（runMode 非 OFFLINE 阻断）、`BLOCKED_DATASET_MISMATCH`（dataset 不一致阻断）、`BLOCKED_STRATEGY_VERSION_MISMATCH`（strategyVersion 不一致阻断）、`BLOCKED_CHECKSUM_MISMATCH`（checksum 不一致阻断）、`BLOCKED_PARAMETERS_HASH_MISMATCH`（parametersHash 不一致阻断）、`BLOCKED_METRICS_INCOMPLETE`（metrics 不完整阻断）、`BLOCKED_TRACEABILITY_INCOMPLETE`（traceability 不完整阻断）、`BLOCKED_BOUNDARY_VIOLATION`（offline boundary 或敏感/runtime 字段违规阻断）、`UNKNOWN`（未知）、`NOT_AVAILABLE`（不可用）。
  - Fail-closed 规则：artifact 为空或非 JSON object、`schemaVersion` 缺失或非 `python-evaluation-artifact.v1`、`runMode` 非 `OFFLINE`、`datasetId` / `strategyVersion` / `evaluationVersion` / `checksum` / `parametersHash` 缺失或与 expected anchors 不一致、required metrics 不完整、`startTime` / `endTime` / `barCount` 缺失、offline boundary 缺失或不完整、traceability fields 不完整、出现 `liveExecution` / `realOrder` / `credential` / `privateEndpoint` / `brokerAccount` / path-like 字段或 credential-like 字段，均返回阻断状态，不伪造 ready。
  - `VALID_FOR_BINDING_PREVIEW` 仅代表“可生成只读绑定预览”。它不代表 Java fact 已写入，不代表 artifact 已导入，不代表策略已批准或可发布，不代表 Paper run / Shadow run 可启动，不代表交易授权，不代表 Python ML ready 或 live execution ready。
  - Response 不得包含 `tradingReady`、`liveReady`、`authorizedForTrading`、`apiKey`、`secret`、`token`、`passphrase`、`private key`、`encrypted_payload`、`decrypted_payload` 或 raw provider payload；也不得返回 `LIVE_READY`、`TRADE_APPROVED`、`AUTHORIZED` 或 `ML_READY` 放行语义。

## Adapter Readiness API

GateM-5A 新增的只读 adapter readiness 状态查询入口：

- `GET /api/adapters/readiness`：只读返回当前各 venue × capability 的 readiness 快照，供前端展示 OKX / Binance / Noop 当前不可实盘及原因。需要认证（bearerAuth），归属 `/api/**` 受保护路由。
  - 响应：`{ generatedAt, items[] }`；每个 item 含 `venue / capability / status / allowed / liveAuthorized / reasons[] / message`。
  - 覆盖 venue：`NOOP / PAPER / SIM / OKX / BINANCE`；覆盖 capability：`PUBLIC_MARKETDATA / SUBSCRIBE_BARS / SUBSCRIBE_TRADES / SUBSCRIBE_ORDERBOOK / PLACE_ORDER / CANCEL_ORDER / QUERY_ORDER / ACCOUNT_BALANCE / PERMISSION_PROBE`（5 × 9 = 45 条）。
  - 当前 baseline（no-real / LIVE disabled）行为：NOOP/PAPER/SIM → `status=NO_REAL`；OKX/BINANCE → `status=NOT_READY`；所有条目 `allowed=false`、`liveAuthorized=false`，无 `READY`；PLACE_ORDER/CANCEL_ORDER 带 `LIVE_DISABLED` 原因，PERMISSION_PROBE 带 `REAL_PROVIDER_NOT_IMPLEMENTED` 原因。
  - 边界：只读静态 readiness 决策；不触达 adapter delegate、不发起 HTTP/socket、不读取 env/credential、不触发下单/撤单/行情订阅；响应不含 secret/apiKey/token/signature/passphrase 或 raw payload。

## Runtime Operational Readiness API

GateM-6B 新增的只读运行边界与禁用能力摘要入口：

- `GET /api/runtime/operational-readiness`：只读返回当前 runtime disabled capability / startup boundary summary。需要认证（bearerAuth），归属 `/api/**` 受保护路由。
  - 响应：`{ generatedAt, liveStatus, aiStatus, dhRuntimeStatus, realProviderStatus, credentialExposureStatus, externalExchangeCallStatus, permissionProbeStatus, startupBoundaryStatus, profileBoundaryStatus, configDiagnosticsStatus, logDiagnosticsStatus }`。
  - 每个 status item 含 `status / ready / reasonCode / reason`；当前 baseline 全部 `ready=false`，不得解释为 real-ready 或 LIVE authorization。
  - 当前 baseline：`liveStatus=DISABLED`、`aiStatus=NOT_STARTED`、`dhRuntimeStatus=NOT_INTEGRATED`、`realProviderStatus=NOT_IMPLEMENTED`、`credentialExposureStatus=NOT_EXPOSED`、`externalExchangeCallStatus=DISABLED`、`permissionProbeStatus=SKIPPED`、`startupBoundaryStatus=SAFE_BY_DEFAULT`、`profileBoundaryStatus=SAFE_SUMMARY_ONLY`、`configDiagnosticsStatus=SAFE_SUMMARY_ONLY`、`logDiagnosticsStatus=SAFE_SUMMARY_ONLY`。
  - 边界：safe DTO only；不返回 raw env / full config / credential material / provider payload；不触达 adapter、permission probe、HTTP client、DB、file、external exchange；不改变 actuator、adapter readiness、MarketData readiness、Trading、Paper Trading 或 scheduler 行为。

## Account Credential API

当前已实现的账户凭证写侧与生命周期入口：

- `GET /api/exchange-accounts/{accountId}/credentials/active`：读取当前 active credential 摘要，支持可选查询参数 `credentialType` 显式选择 `OKX_API_V5 / BINANCE_HMAC / BINANCE_ED25519`；未指定 `credentialType` 且同一 account 存在多个 ACTIVE credential type 时返回 `409 STATE_CONFLICT`，不再按更新时间静默选择。响应只包含 `credentialId`、`exchangeAccountId`、`credentialType`、`maskedAccessKey`、`credentialStatus`、`verificationStatus`、`isActive`、`revokedAt`、`rotatedFromCredentialId`、`rotatedAt`、`lastVerifiedAt`、`lastVerificationError`、`updatedAt` 等非敏感字段。
- `POST /api/exchange-accounts/{accountId}/credentials`：新增 credential 版本；旧 active 版本仅写为 `credential_status='ROTATED'` 且 `is_active=false`，不再把轮换旧版本混同为不可恢复 `REVOKED`。
- `POST /api/exchange-accounts/{accountId}/credentials/{credentialId}/rotate`：显式轮换指定 ACTIVE credential；`credentialType` 从旧 credential 派生，请求体必须包含新 credential material 和 rotate reason；同事务内旧 credential 标记 `ROTATED`、新 credential 创建为 `ACTIVE`，并追加旧 `ROTATED` / 新 `CREATED` audit log。
- `POST /api/exchange-accounts/{accountId}/credentials/verify`：对当前 active credential 做结构性校验，支持可选查询参数 `credentialType` 显式选择；未指定 `credentialType` 且同一 account 存在多个 ACTIVE credential type 时返回 `409 STATE_CONFLICT`。该接口只处理 `credential_status='ACTIVE'` 且 `is_active=true` 的 active material。
- `POST /api/exchange-accounts/{accountId}/credentials/{credentialId}/revoke`：不可恢复撤销 credential，写入 `credential_status='REVOKED'`、`revokedAt` 和 append-only `credential_audit_logs` 事件；重复 revoke 幂等返回当前摘要。
- `POST /api/exchange-accounts/{accountId}/credentials/{credentialId}/disable`：临时禁用 credential，写入 `credential_status='DISABLED'` 和 append-only audit 事件。
- `POST /api/exchange-accounts/{accountId}/credentials/{credentialId}/enable`：重新启用临时禁用的 credential；只允许 `credential_status='DISABLED' AND is_active=false` 的 credential 经本地结构性校验后恢复为 `ACTIVE`，拒绝 `ACTIVE / REVOKED / ROTATED / EXPIRED`，同事务内检查同 account + credentialType 无其他 ACTIVE，写入 `ENABLED` audit log。请求体只包含必填 `reason`，`credentialType` 从 credentialId 派生；不调用真实交易所，不返回或记录敏感材料。
- `POST /api/exchange-accounts/{accountId}/credentials/{credentialId}/permission-probe`：触发最小 permission probe 编排；请求体只允许 `reason / dryRun / mode / paperSafetyConfirmed` 等非敏感字段，拒绝 `apiKey / secret / signature / headers` 等未知字段；`credentialType` 与 actor 均由服务端派生。Service 先做 owner/account/credential、ACTIVE、Paper safety、LIVE disabled、`withdraw_enabled=false` 和 IN_PROGRESS gate，再调用独立 `ExchangeCredentialPermissionProbePort`。本轮默认 port 为 no-real-exchange fake，只返回脱敏 `SKIPPED`，不访问真实交易所。
- `GET /api/exchange-accounts/{accountId}/credentials/{credentialId}/permission-probe/latest`：读取 latest permission probe summary；只读 `permission_probe_status / permission_scope / ip_allowlist_probe_status / failed_auth_count / last_permission_probe_at / last_permission_probe_error` 等脱敏字段，不触发 adapter，不读取 credential material。
- `POST /api/exchange-accounts/{accountId}/credentials/{credentialId}/expire`：标记 credential 过期，写入 `credential_status='EXPIRED'` 和 append-only audit 事件。

Credential API 固定边界：

- API response 不返回 `encryptedPayload`、`decryptedPayloadJson`、`apiKey`、`secretKey`、`token`、`privateKeyPem`、`passphrase` 或任何明文 credential material。
- Permission probe response 只返回 `accountId`、`credentialId`、`credentialType`、`exchange`、`permissionProbeStatus`、`permissionScope`、`withdrawEnabled`、`ipAllowlistProbeStatus`、`failedAuthCount`、`lastPermissionProbeAt`、`sanitizedErrorCategory`、`requestId`、`traceId`；不返回 raw response、headers、signature、request body、encrypted/decrypted payload、API key、secret、private key 或 passphrase。
- Permission probe `requestId` 与 `traceId` 是两类不同审计字段：`requestId` 标识本次 probe result，`traceId` 标识调用链路。默认 NoReal port 使用本地脱敏 requestId，不复用 traceId，也不包含 credential material。
- revoke / disable / expire lifecycle command request body 只接收 `reason`；enable command request body 只接收必填 `reason`；rotate command request body 接收新 credential material 和必填 `reason`。应用层限制 reason 长度并拒绝明显包含 token、API key、secret、private key、password、助记词、密钥等敏感材料的原因。
- `DISABLED / REVOKED / EXPIRED / ROTATED` 均不会进入 active material 查询；`REVOKED / ROTATED` 不允许通过本轮接口改写为 `DISABLED / EXPIRED`。
- Batch 5-E-B 后，active summary / active material 无 `credentialType` 路径只在候选唯一时返回；多 ACTIVE credential type 必须显式选择或返回 409。`permission_scope=NULL` 仍表示权限尚未由代码确认，enable 不把 `permission_scope=NULL` 解释为 `TRADE`，本轮不把 `permission_scope` 作为交易权限判断。
- 当前 no-real-exchange permission probe 后端编排已冻结为 guarded baseline；默认 port 仍为 `NoRealExchangeCredentialPermissionProbePort -> SKIPPED / REAL_EXCHANGE_PROBE_DISABLED`。未接真实 OKX/Binance/Bybit/Gate adapter，未新增 AI / DH / Agent credential 调用、LIVE 交易或真实下单路径；future real adapter 必须另起任务并重新安全审查。

## GateH-1 Trading Workspace API

当前已实现的 GateH-1 交易工作台读写入口：

- `GET /api/trading/orders`：按正式 `exchangeAccountId` 账户上下文查询订单列表，支持 `orderId`、`symbol`、`status`、`environment`、分页筛选。
- `GET /api/trading/orders/{orderId}`：查询单笔订单详情。
- `GET /api/trading/orders/{orderId}/trade`：查询订单最近一笔成交事实。
- `GET /api/trading/accounts/{accountId}`：查询账户余额快照；`accountId` 仍由后端兼容映射到 legacy trading account。每个币种取最新已提交的投影发布记录；`ts` 保留源成交观察时间，不用于判断当前余额的新旧。base 币种按同账户的相关持仓汇总，其他币种沿用现有 Ledger 余额口径。
- `GET /api/trading/positions/{accountId}/{symbol}`：查询账户和交易对维度持仓快照。
- `POST /api/trading/orders`：触发既有下单编排，仍走服务端风控与状态机。
  - ordinary `venue` 由 application 的 `TradingVenue.parse` 统一解析：去除首尾空白、忽略大小写，当前只支持 `OKX / BINANCE / PAPER`。新 Order 保存大写 canonical 值；空白或未知值在 Order/authority/event 创建和 adapter 调用前拒绝。此身份校验不授予 adapter readiness 或真实交易权限。
  - 撤单提供 `venue` 时使用同一规则；reconcile/recovery 仅省略 venue 时默认 `OKX`，显式空白或未知值拒绝。历史非 canonical Order 不自动改写、不补发 PLACE，缺 authority 的旧单维持 query/manual-resolution 语义。
- `POST /api/trading/orders/cancel`：触发既有撤单编排。
- `POST /api/trading/reconciliation/run-once`：触发既有对账维护动作。
- `POST /api/trading/recovery/run-once`：触发既有恢复维护动作。

GateH-1 不新增历史行情抓取、marketdata ingestion、dataset 绑定、AI 下单或策略自动交易接口。

## GateH-2 Marketdata Ingestion API

当前已实现的 GateH-2 行情接入入口：

- `GET /api/marketdata/bars`：按 `exchangeCode`、`marketType`、`symbol`、`interval`、`startTime`、`endTime`、`page`、`size` 查询 `marketdata_bars`。
- `POST /api/marketdata/ingestion-jobs`：创建 SPOT 历史 K 线接入任务。
- `GET /api/marketdata/ingestion-jobs`：查询最近接入任务列表。
- `GET /api/marketdata/ingestion-jobs/{jobId}`：查询接入任务详情。
- `GET /api/marketdata/ingestion-jobs/{jobId}/runs`：查询任务运行记录。
- `POST /api/marketdata/ingestion-jobs/{jobId}/run-once`：执行一次接入任务，返回 `runId`、`status`、`fetchedBars`、`insertedBars`、`updatedBars`、`skippedBars`、`startedAt`、`finishedAt`、`errorMessage`。

GateH-2 固定范围：

- `exchangeCode`：`OKX`、`BINANCE`。
- `marketType`：仅 `SPOT`。
- `symbol`：`BTC-USDT`、`ETH-USDT`、`SOL-USDT`。
- `interval`：`1m`、`5m`、`15m`、`1h`、`4h`、`1d`。
- 数据类型：OHLCV K 线。

GateH-2 不新增 AI 自动交易、AI 信号接入、dataset/backtest 绑定、合约全量接入、资金费率、深度、逐笔成交、美股/A 股适配或复杂因子平台 API。

## GateM-2E / GateO O-3E Marketdata Readiness API Frozen Baseline

GateM-2E 新增只读 MarketData readiness 后端 MVP；GateO O-3B 在不新增重复 endpoint 的前提下扩展同一个 read model：

GateO O-3E freeze review（2026-07-03）结论：`PASS`（通过）/ `ACCEPTED`（已接受）/ `FROZEN`（已冻结）。冻结对象为 commit `7a42ca03 feat(marketdata): extend readiness API read model` 中既有 `GET /api/marketdata/readiness` read-only response baseline；GateO stage 仍 `NOT COMPLETED`（未完成），O-4 / O-5 / O-FREEZE 仍 `NOT STARTED`（未开始）。

- `GET /api/marketdata/readiness`：按本地 DB 既有 MarketData facts 聚合 source health / freshness / gap / qualityStatus summary。该接口只读，不触发采集，不调用 adapter，不访问外部网络，不读取 credential，不启用 LIVE，不接 AI / DH runtime。
  - Query：`exchangeCode` 必填；`marketType` 可选，默认 `SPOT`；`symbol` 或 `instrumentId` 至少提供一个，二者同时提供时必须一致；`interval` 必填；`from` / `to` 可选，使用 ISO-8601 instant。O-3B 未新增 query 参数。
  - Response 保留既有字段：`exchangeCode / marketType / instrumentId / symbol / interval / status / freshnessStatus / sourceHealthStatus / sourceHealthReason / qualityStatusSummary / barCount / firstBarTime / lastBarTime / expectedBarCount / gapCount / unknownQualityCount / lastSuccessAt / lastFailureAt / backendSupportLevel / generatedAt`。
  - O-3B 追加字段：`exchange / timeframe / sourceCode / dataOrigin / sourceStatus / sourceHealth / gapStatus / missingFrom / missingTo / lastObservedAt / latencyMs / errorRate / errorCategory / staleAfterSeconds / degradedReason / disabledReason / traceId / requestId / updatedAt`。
  - Alias 兼容：`exchange` 是 `exchangeCode` 的展示别名；`timeframe` 是 `interval` 的展示别名。二者不表示真实 provider、LIVE 或 permission probe readiness。
  - `qualityStatusSummary` 包含 `okCount / gapSignalCount / invalidCount / unknownQualityCount / statuses`。
  - Status set：`status` / `freshnessStatus` / `sourceHealthStatus` 为 `FRESH / STALE / VERY_STALE / GAP / ERROR / DISABLED / UNKNOWN / NO_DATA`；`sourceStatus` 为 `ENABLED / DISABLED / DEGRADED / ERROR / RATE_LIMITED`；`sourceHealth` 为 `HEALTHY / DEGRADED / RATE_LIMITED / TIMEOUT / ERROR / UNKNOWN`；`gapStatus` 为 `NONE / PARTIAL / GAP / UNKNOWN`；`errorCategory` 为 `NONE / DISABLED / POLICY_DENIED / RATE_LIMITED / TIMEOUT / TEMPORARY_FAILURE / INVALID_RESPONSE / STALE / GAP / TRANSPORT_ERROR / UNKNOWN`。`NO_DATA`、`UNKNOWN`、`STALE`、`VERY_STALE`、`GAP`、`ERROR`、`DISABLED` 均不得解释成 ready。
  - `dataOrigin` 当前由本地 facts 映射为 `LOCAL_DB`；允许枚举仍只用于诊断表达：`LOCAL_DB / FIXTURE / FAKE_SERVER / PUBLIC_CANDIDATE / UNKNOWN`。O-3B 不把 `PUBLIC_OUTBOUND` 写成已执行事实。
  - `errorRate`、`missingFrom`、`missingTo`、`traceId`、`requestId` 在没有稳定本地事实时返回 `null`，不得伪造窗口错误率、缺口区间或追踪 ID。
  - `backendSupportLevel=NO_MIGRATION_MVP` 表示本轮仅基于 `marketdata_bars` 与 `marketdata_ingestion_jobs/runs` 的本地聚合，不代表真实交易所 source health 已完成。
  - Gap 只基于本地 bars 序列和 `quality_status` 证据估算；不猜测真实交易所状态，不伪造 OKX / Binance health。
  - Response 不得包含 `tradingAuthorized`、`liveReady`、`privateTradingReady`、`permissionGranted`、`realProviderReady`、`apiKey`、`secret`、`passphrase`、`credentialRef`、`rawRequest`、`rawResponse`、`rawHeaders`、`fullQueryString`、`encrypted_payload`、`decrypted_payload`。

## GateP Batch 2 Marketdata Data Quality Center Read-only API

NQ-GATEP-BATCH-2-MARKET-DATA-DATA-QUALITY-CENTER-BACKEND-READONLY-SLICE 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可提交前复核）。该状态只覆盖本轮后端只读切片，不代表 GateP 已实现、已冻结或已接受。

- `GET /api/marketdata/quality/overview`：按本地 `marketdata_bars`、`marketdata_datasets`、`marketdata_dataset_coverage`、`marketdata_ingestion_jobs/runs` 聚合 Data Quality overview。该接口只读，不写库，不触发采集，不调用 adapter，不访问外部网络，不读取 credential，不启用 LIVE，不接 AI / DH runtime。
  - Query：`exchangeCode` 或别名 `exchange` 可选，二者同时提供时必须一致；`marketType` 可选，默认 `SPOT`；`symbol`、`interval`、`sourceType`、`dataOrigin`、`datasetId`、`from`、`to` 均可选；`interval` 使用既有 `1m / 5m / 15m / 1h / 4h / 1d`；`from/to` 使用 ISO-8601 instant。
  - Response：`scope / totalBars / expectedBars / gapCount / duplicateCount / outOfOrderCount / staleCount / latestBarTime / earliestBarTime / lastSuccessAt / lastFailureAt / lastIngestionRunId / sourceHealth / freshnessStatus / qualityStatus / dataOriginSummary / datasetCoverageSummary / topIssues / generatedAt`。
  - `duplicateCount` 仅在现有 dataset coverage 存在 `duplicate_bars` 事实时返回 `AVAILABLE`；否则返回 `NOT_AVAILABLE` 并说明原因。`outOfOrderCount` 当前 schema 未持久化跨 scope out-of-order 诊断，固定返回 `NOT_AVAILABLE`，不得伪造为 0。
  - `dataOriginSummary.requestedDataOrigin` 只回显请求维度；`effectiveDataOrigin` 当前固定为 `LOCAL_DB`，`supportLevel=LOCAL_DB_ONLY_READ_MODEL`。即使请求传入 `PUBLIC_OUTBOUND`，也不表示 `DataOrigin.PUBLIC_OUTBOUND` runtime provider 已实现或 public outbound 已默认启用。
  - `datasetCoverageSummary` 复用最新 dataset coverage 的 `expectedBars / actualBars / missingBars / duplicateBars / invalidBars / latestDatasetId / latestCoverageAt`；接口不会触发 `refresh-quality`，不会新增 coverage。
  - `topIssues` 仅来自本地聚合结果，例如 `NO_DATA / INGESTION_FAILURE / GAP_DETECTED / STALE_DATA / INVALID_BARS`；不包含 provider raw response、headers、credential、URL 或交易建议。
  - Response 不得包含 `tradingReady`、`liveReady`、`authorizedForTrading`、`privateTradingReady`、`permissionGranted`、`realProviderReady`、`apiKey`、`secret`、`passphrase`、`credential`、`rawRequest`、`rawResponse`、`rawHeaders`、`fullQueryString`、`encrypted_payload`、`decrypted_payload`。

## GateP Batch 4 Trading Preflight Readiness Read-only API

NQ-GATEP-BATCH-4-SINGLE-VENUE-ACCOUNT-PERMISSION-AND-RISK-PREFLIGHT-READONLY-BASELINE 实施时记录的状态：`IMPLEMENTED`（已实现）/ `SELF-REVIEWED`（已自审）/ `READY TO COMMIT`（可提交前复核）。该状态只覆盖本轮后端只读基线，不代表 GateP 已实现、已冻结或已接受。

- `GET /api/trading/preflight/readiness`：按当前认证用户聚合单交易所 account metadata、active credential metadata、permission probe latest summary、Data Quality diagnostic 和风险前置阻断原因。该接口只读，不写库，不触发下单 / 撤单 / 转账 / 提现，不调用 adapter，不调用真实 permission probe，不访问外部网络，不读取 credential material，不启用 LIVE，不接 AI / DH runtime。
  - Query：`exchangeCode` 可选，默认 `OKX`；`accountId` 可选，传入时必须为正数；`marketType` 可选，默认 `SPOT`；`symbol`、`strategyId` 可选，仅作为诊断 scope 回显或 Data Quality 查询维度，不触发策略读取或执行。
  - Response：`scope / exchangeCode / accountId / marketType / symbol / liveStatus / realProviderStatus / privateTradingStatus / permissionProbeStatus / credentialConfigured / credentialStatus / credentialTypeSummary / accountConfigured / accountStatus / dataQualityStatus / riskPreflightStatus / blockers / warnings / requiredNextSteps / generatedAt`。
  - 当前 fail-closed 基线：`liveStatus=LIVE_DISABLED`、`realProviderStatus=REAL_PROVIDER_NOT_IMPLEMENTED`、`privateTradingStatus=PRIVATE_TRADING_NOT_IMPLEMENTED`、`riskPreflightStatus=RISK_PREFLIGHT_BLOCKED`。只要真实 permission probe、real provider、private trading 和 LIVE 未完成独立授权，该接口不会返回交易放行语义。
  - `credentialTypeSummary` 仅返回 `credentialId / credentialType / credentialStatus / verificationStatus / active / permissionProbeStatus / permissionScope / ipAllowlistProbeStatus / failedAuthCount / lastVerifiedAt / lastPermissionProbeAt` 等 metadata；不返回 `maskedAccessKey` 或任何 credential material。
  - `blockers` 当前至少覆盖 `LIVE_DISABLED`、`REAL_PROVIDER_NOT_IMPLEMENTED`、`PRIVATE_TRADING_NOT_IMPLEMENTED`、`PERMISSION_PROBE_NOT_IMPLEMENTED`；账号或凭证缺失时追加 `ACCOUNT_UNCONFIGURED` / `CREDENTIAL_UNCONFIGURED`；Data Quality 非 OK 时追加 `DATA_QUALITY_NOT_OK`。
  - `warnings` 固定说明 `DATA_QUALITY_DIAGNOSTIC_ONLY` 和 `RISK_PREFLIGHT_READONLY`：data quality 与 risk preflight 均是诊断，不代表交易授权、真实 provider readiness 或 LIVE readiness。
  - Response 不得包含 `tradingReady`、`liveReady`、`authorizedForTrading`、`privateTradingReady`、`permissionGranted`、`realProviderReady`、`apiKey`、`secret`、`token`、`passphrase`、`privateKey`、`encrypted_payload`、`decrypted_payload`、`rawRequest`、`rawResponse`、`rawHeaders` 或 provider payload。

## GateH-3 Dataset and Backtest Binding API

当前已实现的 GateH-3 数据集与回测绑定入口：

- `GET /api/marketdata/datasets`：查询 marketdata dataset 列表，支持按 `exchangeCode`、`marketType`、`symbol`、`interval` 过滤。
- `POST /api/marketdata/datasets`：创建 dataset，并立即基于 `marketdata_bars` 计算覆盖范围与质量状态。
- `GET /api/marketdata/datasets/{datasetId}`：查询 dataset 详情。
- `POST /api/marketdata/datasets/{datasetId}/refresh-quality`：重新计算 dataset 覆盖率、缺口数、异常 bar 数和质量状态。
- `PATCH /api/backtest-configs/{configId}/dataset`：把 dataset 绑定到 backtest config，并保存 `dataset_snapshot_json`。
- `GET /api/backtest-configs/{configId}`：返回 `datasetId` 和 `datasetSnapshotJson`。
- `GET /api/backtest-runs/{runId}`：返回 run 创建时固化的 `datasetSnapshotJson`。

GateH-3 固定范围：dataset 来源仅为 GateH-2 的 `marketdata_bars`；仅支持 `OKX` / `BINANCE`、`SPOT`、`BTC-USDT` / `ETH-USDT` / `SOL-USDT`、`1m` / `5m` / `15m` / `1h` / `4h` / `1d`。

GateH-3 不新增 AI 自动交易、AI 信号接入、合约全量接入、资金费率、深度、逐笔成交、美股/A 股适配、复杂因子平台或高频交易 API。

## GateI-1 Strategy Version and Publish API

当前已实现的 GateI-1 策略版本与发布链路入口：

- `GET /api/strategies/{strategyCode}`：按 `strategyCode` 查询策略定义详情。
- `PATCH /api/strategies/{strategyCode}/status`：按 `strategyCode` 启用或停用策略定义。
- `GET /api/strategies/{strategyCode}/versions`：查询策略版本列表。
- `POST /api/strategies/{strategyCode}/versions`：创建策略版本，固化 `paramSnapshotJson`、`configSnapshotJson`、`sourceSnapshotJson` 和 `checksum`。
- `GET /api/strategies/{strategyCode}/versions/{versionId}`：查询策略版本详情，并校验版本归属策略编码。
- `GET /api/publishes`：查询发布记录列表，可按 `strategyVersionId` 过滤。
- `GET /api/publishes/{publishId}`：查询发布记录详情。
- `POST /api/publishes?backtestRunId={runId}`：发布回测结果，可选绑定 `strategyVersionId`。
- `POST /api/backtest-runs/{runId}/publish`：兼容既有发布入口，可选传入 `strategyVersionId`。
- `GET /api/backtest-runs/{runId}/publish`：返回发布结果，并包含策略版本绑定与 `versionSnapshotJson`。

GateI-1 固定范围：

- 策略版本状态：`DRAFT`、`ACTIVE`、`ARCHIVED`。
- 发布绑定只接受存在且 `ACTIVE` 的策略版本。
- 发布时固化 `versionSnapshotJson`，后续策略版本变化不会改写历史发布记录。
- 不修改策略核心算法，不启动回测，不进入 Paper Trading。

GateI-1 不新增 AI API，不新增 AI 自动交易接口，不新增美股/A 股、合约全量、高频或复杂因子平台接口。

## GateI-2 Backtest Traceability and Evaluation API

当前已实现的 GateI-2 回测配置、运行追溯与评估报告入口：

- `GET /api/research-configs`：返回默认业务可见的研究配置列表；Batch 4-A 后默认不包含 `status=ARCHIVED`，`status=DISABLED` 仍可见。
- `GET /api/research-configs/{configId}`：返回单条研究配置详情；允许读取 `status=ARCHIVED` 的配置，用于历史追溯。
- `POST /api/research-configs/{configId}/archive`：把研究配置标记为 `ARCHIVED`，写入 `archivedAt / archivedBy / archiveReason / updatedAt`；请求体 `archiveReason` 可空，不得包含密钥、token、API secret、私钥、助记词等敏感信息；重复归档幂等返回当前详情。
- `GET /api/backtest-configs`：返回回测配置列表，包含 `strategyVersionId`、`strategyVersionSnapshotJson`、`paramSnapshotJson`、`configSnapshotJson`、`datasetId`、`datasetSnapshotJson`。
- `POST /api/backtest-configs`：创建回测配置，并初始化参数快照、配置快照；不启动回测。
- `GET /api/backtest-configs/{configId}`：返回单条回测配置详情，包含 strategy version、dataset、参数和配置快照。
- `POST /api/backtest-configs/{configId}/archive`：把回测配置标记为 `ARCHIVED`，写入 `archivedAt / archivedBy / archiveReason / updatedAt`；请求体 `archiveReason` 可空，不得包含密钥、token、API secret、私钥、助记词等敏感信息；重复归档幂等返回当前详情。
- `PATCH /api/backtest-configs/{configId}/strategy-version`：绑定已存在的 strategy version，后端从 `strategy_versions` 读取并固化版本快照和参数快照；请求体只允许传 `strategyVersionId`。
- `PATCH /api/backtest-configs/{configId}/dataset`：复用 GateH-3 dataset 绑定入口，后端固化 dataset snapshot。
- `POST /api/backtest-runs`：根据回测配置创建 run，创建时固化 `strategyVersionId`、`strategyVersionSnapshotJson`、`datasetSnapshotJson`、`paramSnapshotJson`、`configSnapshotJson`。
- `GET /api/backtest-runs/{runId}`：返回 run 详情和完整追溯快照；后续配置重新绑定不会改写历史 run。
- `GET /api/evaluations`：查询已生成评估报告列表，返回 total return、annualized return、max drawdown、win rate、profit/loss ratio、trade count、Sharpe、metrics JSON 等核心指标。
- `GET /api/evaluations/{evaluationId}`：按 `evalReportId` 查询评估报告详情。
- `GET /api/backtest-runs/{runId}/evaluation`：返回该 run 的评估报告。
- `GET /api/backtest-runs/{runId}/sim-orders`：返回 run 模拟订单事实列表（GateF-3 sim facts）。
- `GET /api/backtest-runs/{runId}/sim-trades`：返回 run 模拟成交事实列表。
- `GET /api/backtest-runs/{runId}/sim-positions`：返回 run 模拟持仓事实列表。
- `GET /api/backtest-runs/{runId}/pnl-snapshots`：返回 run 权益/PnL 快照序列（来源表 `sim_pnl_snapshots`，按 `snapshot_time` 升序：`equity / cashBalance / positionMarketValue / realizedPnl / unrealizedPnl / totalFee / totalSlippage / netPnl`）。**回测权益/回撤曲线的时间序列来源即此既有端点。**

> 上述 run-fact 端点(sim-orders / sim-trades / sim-positions / pnl-snapshots)早已在 `BacktestRunController` 实现,此前 `API.md` 漏记,本轮补记为事实。回测权益/回撤曲线后端契约与前端对接历史计划见 [BACKTEST_EQUITY_DRAWDOWN_SERIES_API_PLAN.md](../archive/current-cleanup/post-gateq/research-backtest-plans/BACKTEST_EQUITY_DRAWDOWN_SERIES_API_PLAN.md):`pnl-snapshots` 端点与 `sim_pnl_snapshots` 表已存在,**无需新增后端 API / 表 / migration**;前端消费(B1.1,equity 曲线 + 派生 drawdown)为 **planning,尚未实现**。

GateI-2 固定范围：

- 只增强现有 backtest / evaluation 链路。
- 归档命令是配置生命周期命令，不是删除接口；不会删除或隐藏已经产生的 backtest runs、evaluations 或 publish records。
- 不新增 `includeArchived` HTTP 查询参数；默认列表隐藏 `ARCHIVED`，详情按 ID 仍可读取。
- 不修改回测核心算法，不修改策略核心算法，不修改交易核心状态机。
- 不做 SIM/Paper Trading 运行闭环，不进入 GateI-3/4。
- 不接 AI，不新增 AI 分析报告、AI 信号、AI 自动交易或 AI Paper Trading。
- 不新增美股/A 股、合约全量、高频或复杂因子平台 API。

## GateI Planning Entry

GateI API 规划入口为 [GATEI_API_PLAN.md](../gates/gate-i/GATEI_API_PLAN.md)。本轮只做规划，不实现接口。

GateI 规划 API 分类：

- Strategy Version API。
- Publish Version API。
- Backtest Config Enhanced API。
- Evaluation Report API。
- Paper Trading Run API。
- Risk Result API。
- Equity Curve API。
- Position Curve API。
- Trade Replay API。
- Emergency Stop API。

GateI 后续规划不改变当前事实：AI、AI 信号、AI 自动交易和 AI Paper Trading 仍未开始。

## GateI-3 Paper Trading Run API

当前已实现的 GateI-3 SIM/Paper Trading 运行闭环入口：

- `GET /api/paper-trading/runs`：查询 Paper Trading run 列表，可按 `publishId`、`status` 过滤。
- `POST /api/paper-trading/runs`：基于 `publishId` 创建 Paper Trading run，固化 publish/strategy version/dataset/param/config 快照。
- `GET /api/paper-trading/runs/{paperRunId}`：查询 Paper Trading run 详情。
- `GET /api/paper-trading/runs/{paperRunId}/summary`：只读聚合该 Paper run 的运行结果复盘、异常原因诊断、运行事件时间线与关键计数（counts/latest/resultReview/diagnoses/timeline/safety），供前端详情区优先消费；不触发任何状态机或外部调用，environment 固定 SIM/PAPER、LIVE 未开启。
- `GET /api/paper-trading/portfolio/summary`：跨多个 Paper run 只读聚合组合看板（overview/strategyGroups/publishGroups/highlights/dataQuality/safety/portfolioCurve）：组合总资产/总 PnL/累计收益率/最大回撤、按 strategyVersionId 与 publishId 的收益排行（strategyGroups/publishGroups 每组含组内精确风险计数 `noTradeCount`/`dataInsufficientCount`/`comparableRunCount`/`runningCount`/`stoppedCount`/`failedCount`/`cancelledCount`/`createdCount`，基于完整 bounded runs、向后兼容新增；并含订单/成交执行计数 `orderCount`/`tradeCount` 与执行进度三态 run 计数 `noOrderCount`/`orderNoFillCount`/`filledRunCount`，其中 `noOrderCount + orderNoFillCount == noTradeCount`，向后兼容新增）、overview 同步新增 `noOrderRunCount`/`orderNoFillRunCount`/`filledRunCount`（把「无交易」拆为「无订单」「有订单无成交」并显式「有成交」，三者互斥穷尽 totalRuns，向后兼容新增）、Run 排行 run 引用新增 `orderCount` 与执行进度标记 `noOrder`/`orderNoFill`/`hasFill`（向后兼容新增）、Run 排行（收益最高/回撤最大/风险最高/最近活跃/无交易/风控拦截）、数据质量提示与组合级 equity/drawdown 时间序列（`portfolioCurve`：points/latestEquity/peakEquity/currentDrawdown/maxDrawdown/pointCount/coverage，向后兼容新增，数据不足时 points 为空、指标为 null）；仅基于已有 run/equity/日报/风控/告警/成交事实，不触发任何状态机或外部调用，数据不足时不伪造收益率，environment 固定 SIM/PAPER、LIVE 未开启。
- `GET /api/paper-trading/legacy-analysis`：research域历史Paper只读快照，主体来自正式认证，不接受页面传owner。先选`canonical_account_id IS NULL AND trade_env=SIM`并应用真实费用owner/public可见范围，再按`updated_at DESC,paper_run_id DESC`限201条；200条参与统计，额外一条仅用于`hasMore`。返回`source=LEGACY_PAPER`、`valuationStatus=UNIT_NOT_RECORDED`、`maxRuns=200`、`includedRuns`、`hasMore`、`generatedAt`以及同窗`portfolio`、完整`runs`、`diagnostics`、`evaluations`、`reviews`。旧权益和日报未记录币种，创建也不保证统一计价单位，因此新快照不计算跨运行金额合计、资金加权收益/收益偏差、金额winner或组合资金曲线；无法判定的盈利/亏损策略计数为null，单运行原始金额/收益率/回撤/执行风险及无量纲样本均值保留。真实计价来源能力仍未实现，不能按symbol或当前主数据追填历史。重点`runReviews`最多50条，与完整200运行窗口区分。窗口及批量经济事实、发布与评估都处于同一只读REPEATABLE_READ、10秒事务；发布和最多200个distinct回测评估均有界参数化IN批量读取，200来源实测1条评估SELECT，与逐项投影值相同且沿用相同feeScope；空/重复不放大，201拒绝，不返回费用原文或配置。匿名401、GET-only；失败/超时不表示成功空态；真实空源200空结构。`generatedAt`仅为读取时间；服务端原始规则正文保留中文，前端对已知完整文案与确定模板按当前语言显示，未知文案原样保留。接口不触发监控/调度/交易/账务写入或外呼；旧默认聚合保留原合同，新界面不消费其混合来源结果。独立SIM仍按单实例读取canonical事实，不合计为顶部账户可用资金。
- `GET /api/paper-trading/execution-diagnostics`：跨多个 bounded Paper run 只读聚合执行诊断（GateK K1），对每个 run 做规则化归因，回答「为什么无订单/有订单无成交/成交亏损/风控拦截/数据不足/高回撤/异常终态」。响应含 `overview`（`totalRuns`/`noOrderRunCount`/`orderNoFillRunCount`/`filledRunCount`/`filledLossRunCount`/`riskBlockedRunCount`/`dataInsufficientRunCount`/`highDrawdownRunCount`/`failedRunCount`/`runningRunCount`，按事实独立计数、桶可重叠）、`causeDistribution`（按 primaryCause 聚合 `cause`/`count`/`severity`/`confidence`/`description`）、`runDiagnostics`（单 run：`primaryCause`/`secondaryCauses`/`severity`/`causeConfidence`/`explanation`/`suggestedAction` 等）、`strategyDiagnostics`/`publishDiagnostics`（按 strategyVersionId/publishId 聚合 `primaryCause`/`topCauses` 与各 cause 计数）、`safety`。`cause` 取值 `NO_ORDER`/`ORDER_NO_FILL`/`FILLED_LOSS`/`RISK_BLOCKED`/`DATA_INSUFFICIENT`/`HIGH_DRAWDOWN`/`FAILED_RUN`/`RUNNING_NO_RESULT`/`HEALTHY`/`UNKNOWN`，primaryCause 按该顺序优先级取最紧急者；`severity` ∈ `INFO`/`WARNING`/`CRITICAL`，`causeConfidence` ∈ `HIGH`/`MEDIUM`/`LOW`；高回撤阈值首版固定 -10%。复用组合看板同一批量只读事实，不引入 per-run 查询放大，无 run 时返回稳定空结构；不触发任何状态机或外部调用，environment 固定 SIM/PAPER、LIVE 未开启，诊断结论为 Paper-only 规则化归因、不构成真实投资建议。
- `GET /api/paper-trading/strategy-evaluations`：跨多个 bounded Paper run 只读聚合策略评估（GateK K3），从 strategyVersionId / publishId 维度评估 Paper 模拟表现、Paper vs Backtest 偏差、样本充足性与风险调整评分。响应含 `overview`（`strategyCount`/`publishCount`/`evaluatedRunCount`/`comparableRunCount`/`sampleInsufficientStrategyCount`/`profitableStrategyCount`/`lossStrategyCount`/`highRiskStrategyCount`/`backtestDeviationStrategyCount`/`topCompositeScore`/`worstCompositeScore`）、`strategyEvaluations`（每 strategyVersionId 含 run/收益/回撤/胜率聚合 + 评分 `sampleScore`/`riskScore`/`returnScore`/`executionScore`/`backtestDeviationScore`/`compositeScore` + `ratingLabel`/`evaluationConfidence`/`primaryWeakness`/`warnings` + `backtestDeviation`）、`publishEvaluations`（publishId 维度同类字段）、`rankings`（topComposite/worstComposite/topReturn/worstDrawdown/sampleInsufficient/highDeviation/highRisk 的 key 列表）、`safety`。评分为 0~100 Paper 内部启发式分（returnScore 30% / riskScore 25% / executionScore 20% / sampleScore 15% / backtestDeviationScore 10%，缺 backtest 时按剩余权重归一），`ratingLabel` ∈ `STRONG_PAPER_PERFORMER`/`WATCHLIST`/`HIGH_RISK`/`SAMPLE_INSUFFICIENT`/`DATA_INSUFFICIENT`/`EXECUTION_PROBLEM`/`UNKNOWN`，`evaluationConfidence` ∈ `HIGH`/`MEDIUM`/`LOW`，`deviationLevel` ∈ `LOW`/`MEDIUM`/`HIGH`/`UNAVAILABLE`。复用组合看板批量只读事实并 join publish/backtest 评估投影，不引入 per-run 查询放大；Backtest 缺失时偏差为 null 并在 warnings/confidence 降级、不伪造；无 run 时返回稳定空结构；不触发任何状态机或外部调用，environment 固定 SIM/PAPER、LIVE 未开启，评分为 Paper 内部启发式分、非真实投资评级、不构成投资建议。
- `GET /api/paper-trading/auto-reviews`：跨多个 bounded Paper run 只读聚合规则化自动复盘（GateK K4），复用 K1 执行诊断与 K3 策略评估，把组合 / 重点 run / 策略 / 发布事实归纳为结构化复盘摘要并按问题类型确定性聚类。响应含 `overview`（`totalRuns`/`reviewedRunCount`/`issueRunCount`/`healthyRunCount`/`criticalIssueCount`/`warningIssueCount`/`strategyReviewedCount`/`publishReviewedCount`/`topIssueCause`/`topWeakness`/`generatedAt`）、`portfolioReview`（`headline`/`summary`/`keyFindings`/`riskHighlights`/`executionHighlights`/`strategyHighlights`/`backtestDeviationHighlights`/`suggestedNextActions`/`limitations`，headline 按「关键问题 > 显著偏差 > 整体稳定 > 无数据」优先级生成）、`runReviews`（重点 run：`primaryCause`/`severity`/`confidence`/`reviewHeadline`/`reviewSummary`/`keyFacts`/`likelyReasons`/`suggestedActions`/`tags`）、`strategyReviews`/`publishReviews`（`ratingLabel`/`compositeScore`/`evaluationConfidence`/`primaryWeakness`/`reviewSummary`/`strengths`/`weaknesses`/`warnings`/`suggestedActions`）、`issueClusters`（按 `EXECUTION_NO_ORDER`/`EXECUTION_ORDER_NO_FILL`/`EXECUTION_FILLED_LOSS`/`RISK_BLOCKED`/`DATA_INSUFFICIENT`/`HIGH_DRAWDOWN`/`BACKTEST_DEVIATION_HIGH`/`SAMPLE_INSUFFICIENT`/`FAILED_RUN` 聚类，含 `count`/`affectedRunIds`/`affectedStrategyVersionIds`/`affectedPublishIds`/`summary`/`suggestedAction`）与 `safety`（`paperOnly`/`rulesBased`/`noInvestmentAdvice`/`noLiveTrading`/`noAiRuntime` 恒为 true）。复盘由 if/else + enum mapping + 字符串模板规则化生成，suggestedActions 一律为工程排查动作、不含买入/卖出/加仓/减仓/做多/做空/实盘等投资动作；复用诊断/评估的批量只读事实，不引入 per-run 查询放大，无 run / 无策略时返回稳定空结构；不触发任何状态机或外部调用，不接 AI / DH runtime，environment 固定 SIM/PAPER、LIVE 未开启，结论为 Paper-only 规则化摘要、不构成真实投资建议。
- `POST /api/paper-trading/runs/{paperRunId}/start`：启动 Paper run（CREATED → RUNNING）。
- `POST /api/paper-trading/runs/{paperRunId}/stop`：停止 Paper run（RUNNING → STOPPED）。
- `GET /api/paper-trading/runs/{paperRunId}/orders`：查询 Paper run 订单事实列表。
- `GET /api/paper-trading/runs/{paperRunId}/trades`：查询 Paper run 成交事实列表。
- `GET /api/paper-trading/runs/{paperRunId}/positions`：查询 Paper run 持仓事实列表。

GateI-3 固定范围：

- 只做 SIM/Paper，不接 LIVE 自动交易。
- 不接 AI、AI 信号、AI Paper Trading。
- 不改交易核心状态机、策略核心算法、回测核心算法。
- 不新增美股/A 股、合约全量、高频或复杂因子平台 API。
- Paper run 状态流转：CREATED → RUNNING → STOPPED；CREATED/RUNNING → FAILED。
- Paper run 创建时固化 publish snapshot、strategy version snapshot、dataset snapshot、param snapshot、config snapshot。
- 第一版 orders/trades/positions 为空列表，由后续 GateI-4 风控回写和撮合填充。

## GateV-2 Operator Review Lifecycle API

GateV-2 仅查询和操作已存在的本地 durable review case，不提供 create/materialize、delete、reopen、approve、authorize、execute 或 trade endpoint。所有 endpoint 均要求既有 authenticated user context；tenant 固定由服务端提供为 `NQ_LOCAL`，客户端不能提交或覆盖 tenant、actor、owner、requestId 或 traceId。

### Query endpoints

- `GET /api/validation-review-cases`：支持 `state`、`severity`、`ownerId`、`limit`、`offset`。`limit` 默认 50、最大 100，`offset` 最大 10000；排序固定为 `updated_at DESC, id DESC`。OPERATOR 只能查询自己的 owner scope 且不得提交 `ownerId`，ADMIN 可在同 tenant 内按 owner 筛选。
- `GET /api/validation-review-cases/{caseId}`：OPERATOR 仅可见自己的 case，ADMIN 仅可见同 tenant case；越权、跨 tenant 与不存在统一 fail-closed 为 404。
- `GET /api/validation-review-cases/{caseId}/events`：返回最多 100 条 event，排序固定为 `created_at ASC, id ASC`。不暴露 request hash、idempotency key 或 raw metadata。

所有 GET 都是 read-only：不会修改 case、追加 lifecycle event 或记录 transition audit。

### Lifecycle endpoints

- `POST /api/validation-review-cases/{caseId}/acknowledge`
- `POST /api/validation-review-cases/{caseId}/escalate`
- `POST /api/validation-review-cases/{caseId}/resolve`
- `POST /api/validation-review-cases/{caseId}/close`

请求使用既有 `Idempotency-Key` header，body 只允许 `expectedVersion`、`reason` 与可选 JSON object `metadata`。服务端以 UTF-8、递归 JSON key 排序、固定换行规范和 SHA-256 生成 canonical request hash；hash 不包含 requestId/traceId，也不依赖 Map 遍历、默认 locale 或系统时区。reason/metadata 在写入 event 前执行敏感 marker/字段递归检查。

合法流转只复用 GateV-1 状态机：`OPEN -> ACKNOWLEDGED`、`OPEN/ACKNOWLEDGED -> ESCALATED`、`ACKNOWLEDGED/ESCALATED -> RESOLVED`、`RESOLVED -> CLOSED`。accepted case update、单条 lifecycle event 与最小 operational audit 同事务；幂等 replay 不追加第二条 event 或 accepted audit，并返回首次 event 对应 snapshot。

### Response 与错误

Case response 包含 owner、evidence type/source、severity/state、title/summary、version、时间与 lifecycle actor/time，并固定返回 `diagnosticOnly=true`、`noSideEffect=true`、`notTradingAuthorization=true`、`liveDisabled=true`。不暴露 evidence anchor、credential/private payload、real account/order 或 trading authorization 字段。

错误继续使用既有 `ApiErrorResponse` envelope：scope 不可见为 404，无 review 权限角色为 403，version conflict、非法/terminal transition 与 idempotency key reuse 为 409，请求字段、bounded pagination 或敏感数据不合法为 400。拒绝类 audit 只允许 `caseId/action/fromState/toState/actorId/requestId/traceId/errorCode`，不记录 reason、metadata、完整 body 或 header。

## GateI-4 Paper Trading Monitor API

当前已实现的 GateI-4 风控回写、资金曲线、持仓曲线、交易复盘与异常停机入口：

- `GET /api/paper-trading/runs/{paperRunId}/risk-results`：查询 Paper run 风控检查结果列表。
- `POST /api/paper-trading/runs/{paperRunId}/risk-results/run-once`：触发一次最小 BASIC_HEALTH_CHECK 风控检查并写入结果。
- `GET /api/paper-trading/runs/{paperRunId}/equity-curve`：查询 Paper run 资金曲线快照列表（按时间倒序）。
- `GET /api/paper-trading/runs/{paperRunId}/position-curve`：查询 Paper run 持仓曲线快照列表（按时间倒序）。
- `GET /api/paper-trading/runs/{paperRunId}/replay`：查询 Paper run 交易复盘事件记录列表（按时间倒序）。
- `POST /api/paper-trading/runs/{paperRunId}/emergency-stop`：触发异常停机；当 run 处于 RUNNING 时调用 stop 状态机并返回 APPLIED，否则返回 FAILED 并记录原因。
- `GET /api/paper-trading/runs/{paperRunId}/emergency-stops`：查询 Paper run 异常停机事件列表。

GateI-4 固定范围：

- 只做 SIM/Paper Trading 监控与异常停机，不接 LIVE 自动交易。
- 不接 AI、AI 信号、AI Paper Trading。
- 不改交易核心状态机、策略核心算法、回测核心算法。
- 风控检查第一版仅写入最小 BASIC_HEALTH_CHECK；具体规则与撮合回写在后续 Gate 实现。
- 异常停机仅复用既有 PaperTradingRunService.stop，不引入额外状态。

## GateJ Planning Entry

GateJ API 历史规划入口为 [GATEJ_API_PLAN.md](../gates/gate-j/GATEJ_API_PLAN.md)。该链接仅用于历史追溯，不决定当前 Gate。

GateJ 规划 API 分类：

- Paper Run Schedule API（调度计划 CRUD + run-once）。
- Paper Run Heartbeat API（心跳记录 + run-once）。
- Paper Run Daily Report API（日报生成 + 查询）。
- Paper Run Alert API（告警查询 + 确认）。
- Paper Run Recovery API（恢复 + 重试）。
- GateJ Stability Acceptance API（稳定性验收生成 + 查询）。

GateJ 后续规划不改变当前事实：AI、AI 信号、AI 自动交易和 AI Paper Trading 仍未开始。GateJ 不是 AI 阶段。

## GateJ-1 Paper Run Schedule and Heartbeat API

当前已实现的 GateJ-1 调度计划、触发记录与心跳入口：

- `GET /api/paper-trading/schedules`：查询调度计划列表，可按 `paperRunId`、`status` 过滤。
- `POST /api/paper-trading/schedules`：创建调度计划，默认 ENABLED 状态。
- `GET /api/paper-trading/schedules/{scheduleId}`：查询调度计划详情。
- `PATCH /api/paper-trading/schedules/{scheduleId}/status`：更新调度状态（ENABLED / DISABLED / PAUSED）。
- `POST /api/paper-trading/schedules/{scheduleId}/run-once`：手动触发一次调度，写入 fire 记录。
- `GET /api/paper-trading/schedules/{scheduleId}/fires`：查询调度触发记录列表。
- `GET /api/paper-trading/runs/{paperRunId}/heartbeats`：查询 Paper run 心跳记录列表。
- `POST /api/paper-trading/runs/{paperRunId}/heartbeats/run-once`：手动生成一次心跳记录。

GateJ-1 固定范围：

- 只做调度计划、触发记录和心跳。
- 不做日报、告警、恢复、稳定性验收（GateJ-2/3）。
- 不做后台常驻调度器自动触发（第一版只支持 run-once 手动触发）。
- 不接 AI、AI 信号、AI Paper Trading。
- 不改交易核心状态机、策略核心算法、回测核心算法。

## GateJ-2 Paper Run Daily Report and Alert API

当前已实现的 GateJ-2 日报与告警入口：

- `GET /api/paper-trading/runs/{paperRunId}/daily-reports`：查询 Paper run 日报列表（按 report_date 倒序）。
- `POST /api/paper-trading/runs/{paperRunId}/daily-reports/generate`：生成 Paper run 日报；请求体 `reportDate` 可空，空时使用当前 UTC 日期；按 (paper_run_id, report_date) 幂等。
- `GET /api/paper-trading/runs/{paperRunId}/daily-reports/{reportId}`：查询日报详情。
- `GET /api/paper-trading/runs/{paperRunId}/alerts`：查询 Paper run 告警列表（按 created_at 倒序），可按 `status`、`severity` 过滤。
- `POST /api/paper-trading/runs/{paperRunId}/alerts`：创建一条告警事件；severity 必须为 LOW / MEDIUM / HIGH / CRITICAL；状态固定 OPEN。
- `PATCH /api/paper-trading/runs/{paperRunId}/alerts/{alertId}/ack`：确认告警；OPEN → ACKED；幂等；RESOLVED 状态返回 409。
- `PATCH /api/paper-trading/runs/{paperRunId}/alerts/{alertId}/resolve`：解决告警；任意非 RESOLVED → RESOLVED；幂等。

GateJ-2 固定范围：

- 只做日报与告警。
- 不做恢复、稳定性验收（GateJ-3）。
- 不做外部通知（邮件、Slack、钉钉）。
- 不引入图表库。
- 不接 AI、AI 信号、AI Paper Trading。
- 不改交易核心状态机、策略核心算法、回测核心算法。

## GateJ-3 Paper Run Recovery and Stability API

当前已实现的 GateJ-3 恢复、重试、稳定性验收、监控守护入口：

- `GET /api/paper-trading/runs/{paperRunId}/recovery-events`：查询 Paper run 恢复事件列表（按 created_at 倒序），可按 `recoveryType`、`status` 过滤。
- `POST /api/paper-trading/runs/{paperRunId}/recover`：触发一次手动恢复（MANUAL_RECOVER）；请求体 `reason / requestJson` 可选；不调用真实交易所下单接口。
- `POST /api/paper-trading/runs/{paperRunId}/retry-failed-step`：触发一次失败步骤重试（RETRY_FAILED_STEP）；请求体 `failedStep / reason / requestJson` 可选；不调用真实交易所下单接口。
- `GET /api/paper-trading/runs/{paperRunId}/stability-checks`：查询稳定性验收列表（按 created_at 倒序），可按 `status` 过滤。
- `POST /api/paper-trading/runs/{paperRunId}/stability-checks/generate`：生成 Paper run 稳定性验收；请求体 `checkWindowStart / checkWindowEnd` 必填；按 (paper_run_id, check_window_start, check_window_end) 幂等。
- `GET /api/paper-trading/runs/{paperRunId}/stability-checks/{stabilityCheckId}`：查询稳定性验收详情。
- `POST /api/paper-trading/runs/{paperRunId}/monitor/run-once`：执行一次监控守护；检查 heartbeat lag（默认阈值 300s）并落库 HEARTBEAT_LAG 告警；检查最近 5 分钟内 schedule fire failed 并落库 SCHEDULE_FIRE_FAILED 告警；同一类型在 5 分钟去重窗口内不重复创建；第一版只落库，不外发通知。

GateJ-3 recovery event 状态流转：

- `STARTED → SUCCEEDED / FAILED / SKIPPED`。
- 第一版根据 Paper run 状态映射：RUNNING/CREATED → SUCCEEDED，STOPPED → SKIPPED。
- 每次恢复/重试产生新记录，不幂等（每次产生新的 recovery_event_id）。

GateJ-3 stability check 第一版口径：

- `PASSED`：窗口内 heartbeat_count > 0，且无 CRITICAL 未处理告警，且 failed_fire_count = 0。
- `PARTIAL`：窗口内有心跳但存在普通告警或恢复事件。
- `FAILED`：窗口内无心跳，或存在 CRITICAL 未处理告警，或 failed_fire_count > 0。
- 第一版 `uptime_ratio` 按粗略判定（PASSED=1.0、PARTIAL=0.9、FAILED 有心跳=0.5/无心跳=0）。
- 第一版口径不等于 GateJ-FREEZE 的 1h/24h/7d 最终验收。

GateJ-3 自动告警口径：

- `HEARTBEAT_LAG`：监控守护检测到最近 heartbeat 不存在或 lag_seconds ≥ 300，且 Paper run 状态为 RUNNING；severity = HIGH；source = MONITOR。
- `SCHEDULE_FIRE_FAILED`：监控守护检测到最近 5 分钟内存在 paper_run_schedule_fires.status = FAILED 记录；severity = MEDIUM；source = SCHEDULE。
- 第一版去重：每种 alert_type 在 5 分钟内最多创建 1 条；不做更复杂的策略去重。
- 第一版只落库 paper_run_alerts，不外发通知（邮件 / Slack / 钉钉 / 短信 / Webhook 均不接入）。

GateJ-3 固定范围：

- 只做恢复、重试、稳定性验收、HEARTBEAT_LAG / SCHEDULE_FIRE_FAILED 自动告警最小落库。
- 不做 1h/24h/7d 正式验收归档（GateJ-FREEZE）。
- 不做外部通知（邮件、Slack、钉钉、企业微信、Telegram、Webhook、短信）。
- 不做自动恢复策略引擎。
- 不接 AI、AI 信号、AI Paper Trading。
- 不改交易核心状态机、策略核心算法、回测核心算法。
- 不调用真实交易所下单接口。
# Strategy durable execution：V51 候选契约

`POST /api/strategy-schedules/scan-once` 保持响应结构。strategy/account/schedule/dueAt 定义逻辑窗口；并发输家返回 `SKIPPED_DEDUP / duplicate_admission` 和原 run ID。新 admission 原子提交 run、不可变请求工作和 `lastTriggeredAt=dueAt`。每次扫描每个 schedule 最多消费一个按 dueAt 排序的积压窗口；旧 scan-now 水位与已有 V50 最大 due 取较大者。未到期返回 `not_due`，活动 run 仍阻止下一次 admission。

手动 trigger 的 HTTP 请求结构不变；原始 quantity/price 意图保存到原 run 的 typed work。重试须复用首次 requestId，相同账户/client 和相同意图返回原 run；不同意图冲突。丢失响应且未保留 requestId/runId 的新客户端请求不能声称 exactly-once。策略 Order 只能通过 durable run 执行入口创建，generic Order command 不接受 strategyRunId override。

ordinary OKX 的 lot/tick/min 校验及规范化由 adapter 单一实现负责，在事务 B 前读取 instruments。B 一次冻结 effective quantity/price，并与唯一 Order、DISPATCHING、RiskGate 和初始 V49 同事务提交；原始意图不覆盖，审计保留 requested/effective/delta。确定规范化无效（如取整为零或低于 min）则同事务保存拒绝并将原 run 置 FAILED，不创建 Order、V49 或 PLACE。已有有效决定在恢复时直接读取，不根据最新策略配置或 venue metadata 改写。adapter 发送时校验当前规则并逐值发送 durable Order 参数；规则变化使冻结参数不再合法时明确拒绝，不能静默取整或换单。直接调用 OKX 下单边界的兼容性变化：未规范化参数返回 `OKX_EFFECTIVE_PARAMETERS_CHANGED`（或具体无效值拒绝），不再自动改变 wire 数量/价格。

run 状态为 `CREATED / DISPATCHING / RUNNING / SUCCEEDED / FAILED`。`SUCCEEDED` 表示唯一原 Order 为 FILLED 且有效唯一 durable fills 累计量严格等于该 Order 的 effective quantity；例如 requested=10.0005、effective=10、executed=10 是完整成交，不产生 0.0005 虚假残量。它不代表 Ledger 全部完成。`FAILED` 包含确定规范化/风险/下单拒绝、V49 no-send 及已证明最终取消，可能已有部分成交。cancel ACK、超时和 MAY 未决不构成终态。旧二进制的 enum reader 不能与新增 SUCCEEDED 混跑。

恢复按最多 50 条的持久循环游标检查三个非终态，与计划 enabled/window/due 独立。启用 trading-components 且 `spring.task.scheduling.enabled` 非 false 时，启动及每个独立恢复 tick 执行一次；`nq.strategy.recovery.fixed-delay-ms` 默认 5000，范围 1000–60000。自动 resume-dispatch 只覆盖 ordinary OKX，始终经过原 Risk/Kill/V49 边界。legacy 无完整 work 不猜参数，已有唯一 Order 可按真实终结事实收敛；未决保留查询/人工处置责任。

本节描述已实现、待独立正确性审查的 V51 工作树候选，不表示 B5 qualification、部署或真实交易授权已完成。

<!-- nq-stage-history:end -->
# 行情数据集有界目录

`GET /api/marketdata/datasets/page` 沿用已登录用户的共享行情目录读取范围，返回 `{items,total,limit,offset}`，单行仍为原数据集响应。`limit` 默认为 20、范围 1—100，`offset` 为非负整数。总数与页记录在同一个只读 REPEATABLE READ、5 秒超时事务中读取，按 `updated_at DESC, dataset_id DESC` 稳定排序。

`datasetId` 为精确 UUID；`datasetName` 是不区分大小写的字面子串，`%`、`_`、`!` 不作为通配符。`exchangeCode`、`marketType`、`symbol`、`interval`、`status`、`qualityStatus`、`source` 精确匹配；交易所、市场、交易对及状态统一大写。`maximumGapCount` 为可选非负 long 上界。筛选控制字符、超长字段和无效窗口返回原错误 DTO，不静默截断或回退无过滤查询。

优惠资产换算的选择界面使用原条件：所选交易所、SPOT、BNB-USDT、1m、READY、OK、`source=marketdata_bars`、`maximumGapCount=0`；服务端绑定及费用冻结继续独立校验。目录筛选不代表已经具备回测、换算或交易资格。旧 `GET /api/marketdata/datasets`、精确详情和所有写入合同保持兼容。

# 策略版本有界目录

`GET /api/strategies/{strategyCode}/versions/page` 始终精确限定父策略，沿用已登录用户的版本读取范围。返回 `{items,total,limit,offset}`，单行包含版本 ID、父策略编码、版本号、名称、状态、摘要、创建人和创建/更新时间，不包含三份 JSON 快照。总数与记录在同一只读 REPEATABLE READ、5 秒事务读取，按 `version DESC, created_at DESC, strategy_version_id DESC` 稳定排序。`limit` 默认 20、范围 1—100，`offset` 为非负 int。

`strategyVersionId` 精确匹配；`versionName` 是不区分大小写的字面子串，`%`、`_`、`!` 作为普通文字；`version` 是可选正 int；`status` 可选 DRAFT、ACTIVE、ARCHIVED，大小写不敏感。控制字符、超长字段和无效窗口使用原错误 DTO 返回 400，不静默截断。未知父编码与旧列表保持相同空结果行为。

完整快照继续由 `GET /api/strategies/{strategyCode}/versions/{strategyVersionId}` 精确读取。列表分页不改变旧数组端点、版本创建、回测绑定或执行前提；DRAFT/ACTIVE/ARCHIVED 都能按原元数据绑定合同选择，状态不表示策略正在运行，也不授予 LIVE 权限。


版本创建、回测配置及版本绑定、账户费用准备与运行冻结、执行事实假设和评估费用校验使用独立精确 JSON 读取器，原生 JSON 小数不先经过 double，字符串与数组类型保持原合同。共享解析器、金额舍入规则、费用来源摘要及研究事实一致性校验不变；原历史快照不回写。该专项已在合成回环费用来源的正、零、负情形验证配置保存、运行冻结、实际执行、Buy & Hold 和评估，不表示真实私有来源或 LIVE 已获授权。


# 策略运行历史有界查询

`GET /api/strategy-runs/page`要求`strategyId`或`scheduleId`恰好填写一项，沿用原运行读取范围，不提供无范围全局列表。两种身份按完整值精确比较；控制字符或超过128字符拒绝。`status`可选CREATED、DISPATCHING、RUNNING、SUCCEEDED、FAILED；`triggerType`可选MANUAL、SCHEDULED（仅历史请求推导）、SCHEDULER（正式准入）、RECOVERY，枚举大小写不敏感。状态和触发筛选在分页前完成。

返回`{items,total,limit,offset}`，`limit`默认20、范围1—100，`offset`非负int。总数和摘要在同一只读REPEATABLE_READ、5秒事务中读取，按`started_at DESC,strategy_run_id DESC`排序。单行保留原运行摘要字段，不包含配置JSON、订单或成交数组；无匹配范围返回真实空页，非法查询返回既有错误DTO与traceId。

计划关系优先取`admission_schedule_id`，否则按原请求格式与标记顺序推导；精确详情读取同一字段。正式准入记录保留原触发类型，不因请求文本被标为历史SCHEDULED。旧数组仍返回最近20条；所有写入与执行前提不变。分页和状态展示不代表交易完成、账务完成或执行授权。运行详情关联子列表的有界化与金额传输精度不属于本次分页完成结论。


# 策略运行概览与有界关联明细

所属查询面为strategy模块，订单和成交owner仍为canonical交易域。三个新增GET沿用正式运行读取权限，不包含创建、下单、撤单或资金写入，不赋予执行授权：

- `/api/strategy-runs/{runId}/overview`返回`{run,orderCount,tradeCount,traceId,unavailableRelationships,relationshipScopes}`，不包含无界子数组或配置JSON。`run`保持正式摘要字段与准入计划优先关系。当前`relationshipScopes`明确risk为ORDER_EVENTS、ledger为TRADE_POSTINGS、events为CANONICAL_BUSINESS_EVENTS；`unavailableRelationships`仅保留UNSCOPED_SYSTEM_EVENTS，表示缺乏确定运行身份的系统消息不纳入，不是零业务事实。
- `/api/strategy-runs/{runId}/orders/page`返回`{strategyRunId,items,total,limit,offset}`，单行包含orderId/clientOrderId/exchangeOrderId/orderStatus/symbol/side/orderType/price/quantity/createdAt/updatedAt。price可null，其他金额为普通十进制字符串。当前canonical约束每个运行至多关联一个Order，不建立第二套订单模型或事实源。
- `/api/strategy-runs/{runId}/trades/page`返回相同窗口，单行包含tradeId/orderId/exchangeTradeId/exchangeOrderId/symbol/price/quantity/fee/feeCurrency/tradeTs。price/quantity/fee以原生十进制字符串传输，fee保留正/零/负及null，feeCurrency保留原记录，不换汇或倒算。

子页按已持久化strategy_run_id精确读取，订单按created_at/order_id升序，成交按ts/trade_id升序；不按trace、请求前缀或名称猜测归属。limit默认20、范围1—100，offset非负int；存在性、总数和页记录在只读REPEATABLE_READ、5秒事务中读取。runId拒绝空白、控制字符及超过64字符。非法窗口或身份400、无认证401、未知运行404/RESOURCE_NOT_FOUND；已存在但没有关联事实则200空页。失败均沿用正式错误DTO与trace。只读查询不引入幂等写入合同，显式刷新允许重新读取。旧`GET /api/strategy-runs/{id}`公开聚合详情保持兼容，已迁移前端不再消费其无界数组。


# 策略运行订单风险与成交分录读取

此节补充前述运行概览与子页合同。`overview.relationshipScopes`返回`{risk:ORDER_EVENTS,ledger:TRADE_POSTINGS,events:CANONICAL_BUSINESS_EVENTS}`，`unavailableRelationships`仅保留`UNSCOPED_SYSTEM_EVENTS`。旧聚合详情说明保留兼容；新界面使用概览能力及以下新增接口，不把旧文本当作新增查询的权限或完整性依据。

- `GET /api/strategy-runs/{runId}/risk-events/page`：窗口`{strategyRunId,items,total,limit,offset}`，单行riskEventId/orderId/ruleId/decision/reason/severity/traceId/createdAt。ruleId/reason/severity可null。只显示与运行所属订单精确关联的ORDER事件，不能据空页宣称账户或全局没有风险。
- `GET /api/strategy-runs/{runId}/ledger-entries/page`：相同窗口，单行entryId/tradeId/orderId/accountId/currency/delta/balanceAfter/direction/refType/idempotencyKey/traceId/occurredAt。账户ID和金额保留普通字符串，balanceAfter及idempotencyKey可null。只显示正式TRADE引用且账户相符的分录，现金和对手腿分别显示，不合计为账户现金流，balanceAfter不是当前资产。

两个端点的owner由GatewayAuthFacade/CurrentUserProfileService解析，必须为正数，不接受客户端owner字段。普通账户owner与账户/交易所/环境相符；独立PAPER SIM按创建者或源策略owner再叠加发布回测私有费用来源范围，排除普通账户旁路，不设ADMIN越权。共享运行元信息的可读性不代表这些账户关联可读。无认证401、非法窗口/运行身份400、未知或不可见运行404/RESOURCE_NOT_FOUND，真实拥有者空页200；沿用现有错误DTO/trace。limit默认20、1—100，offset非负int；存在性/总数/items同次只读REPEATABLE_READ/5秒事务。风险按created_at/risk_event_id，分录按ts/entry_id升序。只读操作不修改业务状态，不授予执行或资金写入权限。


# 策略调度计划分页读取

`GET /api/strategy-schedules/page`沿用原策略计划读取权限，strategyId必填；可选scheduleId为精确值，status为ENABLED/DISABLED（由enabled派生）。可选scheduleType为CRON/INTERVAL/MANUAL的读取筛选，大小写规范化；后两者只保留历史配置读取，不因此增加创建或执行能力。筛选拒绝控制字符及超过128字符，状态规范为大写，非法窗口/枚举/缺少范围400。limit默认20、1—100，offset非负int。返回`{items,total,limit,offset}`，COUNT和items同次只读REPEATABLE_READ/5秒事务，按created_at/schedule_job_id倒序。

列表行包含scheduleJobId/strategyId/scheduleType/cronExpr/timezone/enabled/status/exchangeCode/accountId/tradeEnv/lastTriggeredAt/createdAt/updatedAt，accountId为可空字符串；不携带windowConfig，详情仍由旧`GET /api/strategy-schedules/{id}`读取原始窗口JSON与dedupScope。lastTriggeredAt沿用持久化旧游标与正式admission_due_at最大值的较晚者，不据此推断运行成功。未知策略按旧列表合同返回200空页。旧数组、精确详情、POST创建和PATCH状态合同兼容，内部扫描listAll没有分页截断。

现有状态PATCH只设置目标enabled，仍需ADMIN/OPERATOR；查看者403。新增页面不自动重发状态命令，不把超时/丢回执显示成功；显式重读仅证明当前状态，不证明原命令回执。创建POST当前仍缺客户端稳定创建身份/原结果恢复合同，新增创建界面尚待该能力补齐，不以状态PATCH的可重读性代替创建幂等性。


### 策略调度计划的稳定创建身份与原回执

`POST /api/strategy-schedule-creations`接收`{creationId: UUID, request: {strategyId,scheduleType,cronExpr,timezone,enabled,windowConfig,dedupScope}}`。创建编号非零，scheduleType目前仅CRON；Cron按Spring六段表达式或正式宏校验，时区为有效ZoneId。windowConfig保留trim后的原字符串，最大8 KiB的UTF-8 JSON对象；不重排或经double回写。每日窗口支持时分秒、跨午夜和相等时间表示全天；非空星期限制需完整时段。原`POST /api/strategy-schedules`保持兼容。

新请求先解析当前数据库主体与ADMIN/OPERATOR角色，再委托原StrategyScheduleService创建；没有增加策略账户owner前提，也没有改变既有共享计划权限或交易准入。`GET /api/strategy-schedule-creations/{creationId}`只读取当前creator的原回执，其他OPERATOR/ADMIN均404，VIEWER对新POST/GET均403。主体不从请求body读取。原创建回执的owner与共享计划读取/创建权限是不同边界。

响应`{creationId,status:"COMPLETED",requestVersion:1,request,result,traceId,completedAt}`中的request是原规范化输入，result是创建时的正式计划快照，accountId始终为可空字符串。后续启停不改原回执，同号重放不会重置当前计划。只有计划、原回执与`STRATEGY_SCHEDULE_CREATION_COMPLETED`审计同一事务全部提交，才返回成功；没有持久STARTING状态。审计不保存原窗口明文。

同编号、同creator、同完整规范化输入返回原结果；字段的长度前缀UTF-8 SHA-256包含原窗口字符串，内部空格变化也属于不同输入。不同输入或owner为409/`STRATEGY_SCHEDULE_CREATION_ID_CONFLICT`；事务锁忙为409/`STRATEGY_SCHEDULE_CREATION_BUSY`。原子创建使用REQUIRES_NEW/READ_COMMITTED/10秒和不等待的PG advisory xact lock。GET404可能发生在原事务未提交时，不能据此证明原请求没执行；客户端先查询，再明确选择是否用原编号、原输入继续，不能自动换号或盲重试。

前端发送前必须成功持久保存本主体的原编号与完整输入，并取得浏览器跨标签锁；存储或锁不可用则不发POST。未知请求跨刷新保留，不可修改原输入或释放未知编号；已确认回执保留至用户查看当前计划或继续新建。所有409、网络/5xx、身份变化与异常回执保持未知，恢复时的拒绝不能当作原请求从未执行。时间控件Enter只确认时间，不隐式提交创建。时区自动采用浏览器，创建时冻结。

V23新增不可变的strategy_schedule_creations回执及一致性约束；本地隔离迁移已执行并冻结，后续修正只允许forward migration。V1—V22不变。该接口不调用扫描、创建运行或发交易，不授予LIVE、真实私有联网或安装发布权限。

### 运行正式业务事件分页

`GET /api/strategy-runs/{runId}/business-events/page?limit=20&offset=0`沿用关联读取的当前用户、运行/账户及私有费用来源可见性交集，不接受客户端指定owner。不存在和不可见均404；可见运行无匹配事件返回200空页。窗口为`{strategyRunId,items,total,limit,offset}`，limit为1—100、offset为非负int；存在性、总数和记录在同一只读REPEATABLE_READ、5秒事务读取。按`event_store.created_at,event_id`升序，跨次请求不承诺冻结历史窗口。

单行仅返回`eventId,orderId,tradeId,accountId,eventType,topic,source,association,status,decision,result,rejectCode,occurredAt,publishedAt,recordedAt,traceId`。accountId为字符串；不返回原始payload、任意reason或私有费用载荷。发生、发布、写入时间分开；历史时间无效时保留null，不用写入时间推造发生时间。所有回报仅为历史快照，不能替代当前订单/记账/运行状态，命令记录不代表执行成功。

当前schema_version=1的正式producer范围：

- 订单身份：PlaceOrderCommand、CancelOrderCommand、OrderCreated、OrderSubmitted、OrderStatusChangedPayload、RiskPassed、RiskRejected。
- 成交身份：TradeExecuted、LedgerPosted、LedgerPostFailed。
- 风险作用域：RiskEventRaised的ORDER/LEDGER，沿已确定订单或成交归属。
- 账户＋venue＋客户端订单身份：OrderAck、OrderReject、CancelAck、CancelReject。客户端号缺省时，仅当账户＋venue＋外部订单号能在全局canonical orders唯一定位时关联；存在但冲突的客户端号不能回退到外部号。
- PositionUpdated仅接受nq-ledger.trade-posting来源、canonical orderId键及匹配账户/交易对；这是运行订单触发的账户整体持仓快照，不是该运行专有持仓。

事件envelope与表列的event_id/type/version/trace/key必须相符，canonical run/order/trade的账户、环境及交易所也须一致。不按共享trace猜测归属，不纳入未知版本、未知类型及缺乏确定业务身份的AuditRecorded/系统消息。

状态投影由事件合同决定：status仅用于OrderCreated/OrderSubmitted/OrderStatusChangedPayload/OrderAck/CancelAck；decision仅用于RiskPassed/RiskRejected/RiskEventRaised；result仅用于LedgerPosted/LedgerPostFailed；rejectCode仅用于OrderReject/CancelReject。其他同名附加字段不投影成执行结果。

此节更新前述概览能力合同：`relationshipScopes`现为`{risk:ORDER_EVENTS,ledger:TRADE_POSTINGS,events:CANONICAL_BUSINESS_EVENTS}`，`unavailableRelationships`仅为`UNSCOPED_SYSTEM_EVENTS`。这一区分明确业务事件可确定的范围，不把“未关联的系统消息”当作已实现的完整运行日志。原聚合详情兼容合同保持。

V24只新增五个有界partial expression indexes；不改事件、订单、成交或账务内容。已在隔离PostgreSQL执行的V1—V24保持冻结，后续修正使用forward-only迁移。


### 历史行情采集的稳定编号与原结果恢复

该专项扩展原marketdata模块，继续使用marketdata_ingestion_jobs和marketdata_ingestion_runs正式事实，不新增平行任务表或migration。

| 接口 | 输入与结果 | 权限及范围 |
| --- | --- | --- |
| POST /api/marketdata/ingestion-jobs/{jobId} | 路径UUID由客户端在提交前保存；body沿用交易所、SPOT、交易对、周期、开始/结束UTC时间。首次创建；原编号、同创建者、同冻结输入重放只返回原任务。 | 当前有效ADMIN/OPERATOR；createdBy取正式认证用户名；不同创建者或输入复用编号409，原任务不变。 |
| GET /api/marketdata/ingestion-jobs/{jobId}/creation-result | 查询原创建者已提交的任务。当前状态可变化，创建输入不变。 | 已认证的原创建者；其他创建者和未读到已提交结果均404。不把404当作原请求从未执行的证明。 |
| POST /api/marketdata/ingestion-jobs/{jobId}/runs/{runId} | 以两个路径UUID执行一次；同runId返回原结果，包括已持久化FAILED，不自动再次访问来源。用户明确发起另一次执行才使用新runId。 | 当前有效ADMIN/OPERATOR；沿用原共享行情任务的操作范围，不增加交易权限；运行编号不能跨任务复用，冲突409。 |
| GET /api/marketdata/ingestion-jobs/{jobId}/runs/{runId} | 两身份同时匹配才返回原运行。 | 沿用共享行情任务的已认证只读范围；未提交或身份不匹配404，不能因此生成新编号重试。 |

创建窗口须严格开始早于结束，时间规范到PostgreSQL微秒精度后冻结；交易所/交易对/周期仍按现有服务与具体适配器支持范围校验，不因该接口扩展交易品种或权限。旧无客户端编号的创建/run-once入口继续可用，但正式新UI应使用稳定编号入口。旧普通任务详情的既有错误合同保持。

同任务在真实数据库事务中持有行锁，断点和写入串行；锁竞争最长三秒。事务提交前，其他连接可能尚读不到RUNNING及原结果；网络/事务异常后保留原编号查询，不能假称已执行或未执行。正常失败结果重放不触发外部读取；仅在原结果尚未记录时明确继续原编号。原运行统计来自数据库规范化后的事实，不从界面列表倒算。

历史closeTime是包含最后一毫秒的闭区间，下一段从其后一毫秒开始，避免多加一个周期跳过紧邻K线。该修复不宣称会补齐旧任务已经跳过的历史缺段，缺段仍须正式质量检查和重新采集。

历史适配器分发在任何请求前检查既有公开外联开关：需public-marketdata-manual、公开读取enabled、no-outbound=false且CI=false；仅当前local/prod/manual profile组合可进入。关闭或测试/未知profile返回PUBLIC_HISTORY_OUTBOUND_DISABLED，不能通过旧采集入口绕开。该开关只允许公开行情读取，不授予私有联网、凭据、LIVE、PLACE/CANCEL或发布权限。

后端23目标测试包含真实PG16/V24、Spring事务代理、观察到的行锁等待、唯一约束、回滚、失败重读和新上下文重读；来源为明确合成/Mock边界。随后生产UI已消费上述稳定编号接口，并完成真实可执行prod JAR、生产前端、隔离PG与第二新JVM的作者定向证明。该次来源为本机协议源；后续新增真源证明范围见下节。全站集中独立复核、全站及发行资格仍待。


采集页面在提交前按当前userId保存原编号、原用户名、规范化输入与确认状态，并以浏览器跨窗口互斥避免生成并行新请求。刷新不自动发写请求；成功响应丢失后查询原结果；明确GET404后才允许按原编号继续，不从404推断“从未执行”。确认后的本地记录只用于恢复与提示，不是服务端权威。确认阅读结果后才能提交下一项操作；运行FAILED也是已确认的原结果，不能自动重试为成功。当前只读用户可查询和确认自己的原结果，创建/执行/继续仍需当前操作员权限。

目录与运行各保留原最多100项窗口，并区分窗口数量与全库总数；当前userId进入读取query key，读取携带取消信号，离开页面/来源取消读取。所选jobId/runId及页码进入URL；非法身份、越界页码、读取失败和真实空窗口分别表达。桌面表格、手机列表、详情和技术跟踪使用同一正式身份，任务当前状态与所选历史运行结果分别呈现。选项取正式目录有效现货与实际适配器支持交集，未给OKX增加BNB采集能力。


### Binance 公开目录的有界完整读取与真实来源验证

公开exchangeInfo请求增加showPermissionSets=false，只省略未参与规则解析的权限集合，仍读取全部交易对、状态和原有filters。仅无签名GET /api/v3/exchangeInfo使用gzip传输与完整网络正文期限；传输最多8MiB、解压后最多24MiB，超时取消原读取，超大、截断、损坏压缩及未知编码均拒绝，不接受部分规则，不自动重试。该期限覆盖完整网络正文；解压和JSON解析由字节边界约束，不承诺单独的CPU耗时期限。签名及订单mutation传输保持原行为。

后端27目标测试和独立审查的13个新探针分别记录，原先响应头返回后仍读取超时正文的失败反例保留。前端仅删除已无消费者的四个旧采集API包装及两个query-key定义，服务端兼容入口保留；此前368单测/type/build和未变界面的合成协议源GUI按各自精确范围复用，不冒充新的真源验证。

随后以官方公开行情域名data-api.binance.vision、真实prod可执行JAR、正式初始化/登录/改密、正式目录同步、稳定任务/运行接口、隔离PG和生产前端完成有界真源证明。BTC-USDT/1m三根已收盘K线的OHLC、volume与quoteVolume使用Decimal与独立公开GET精确比较；实际返回范围所建数据集质量OK、gap0。原候选在真源中额外取得请求边界的一根K线，正式服务跳过该根并记录PARTIAL（fetched4/inserted3/skipped1），没有改为SUCCEEDED，也没有据实际返回范围的数据集宣称原请求范围全量完成。

真实中文1536桌面与英文390手机GUI读取原job/run、K线和成交量、数据集列表；修改开始时间再查询由三根变为两根。第二新JVM使用同配置同库、不reset/reseed，job/run/bar/dataset指纹及正式API结果精确保持。浏览器读取没有行情或交易mutation；经济权威表均零。成功随机库清理，临时进程停止，失败库及原网络超时、选择器失败记录保留。该证明没有覆盖所有交易对/周期、其他交易所、私有来源、LIVE、发行安装或全站验收。


### 历史完整K线窗口与采集提示

当前Binance历史适配器按正式的整根K线范围换算请求：开盘不早于startTime、收盘不晚于endTime。Binance筛选的是开盘毫秒闭区间，因此原生startTime为客户端开始时间向上取整到毫秒，原生endTime为客户端结束时间向下取整到毫秒后减去周期毫秒数再加1。1m/5m/15m/1h/4h/1d沿用UTC固定分桶，不平移时间事实；显示仍自动跟随浏览器时区。结束恰好等于收盘最后一毫秒时包含该根，少一毫秒时不包含。窗口不足以容纳完整K线则返回空结果且不请求交易所，逆序窗口在外联前拒绝。真实返回的越界或无效数据仍交由既有正式质量校验，跳过计数和PARTIAL语义保持，不静默过滤成成功。

本次只影响后续新读取，不修改旧任务、运行、K线、数据集及冻结回测来源。旧PARTIAL原结果继续按原编号返回，不能因适配器修复改为SUCCEEDED。前述原候选的真源边界PARTIAL记录和截图均保留。

页面以正式status决定结果提示：PARTIAL为校验警告，FAILED为失败，外联禁用保留专门原因；没有原始错误文字的FAILED仍显示失败。原始原因、跳过数量、请求与实际范围继续保留在详情。空结果只说明没有可入库的完整K线，不推断一定已访问来源或已完整覆盖。K线/成交量时间轴按自定义日期和时分标签长度预留刻度宽度，保持日期、完整详情时间、自动时区、全部数据及既有缩放交互。

修复前11个协议边界测试中10个失败，原日志保留。修复后38个适配器目标与2个分发目标通过；372前端单测、类型检查和生产构建通过。两Java及六前端文件的局部格式化AST等价并稳定，最终全任务格式化仍待。新prod JAR通过官方公开源正式采集BTC-USDT/1m的三分钟窗口，fetched3/inserted3/updated0/skipped0、状态SUCCEEDED，逐项Decimal对照OHLC与成交量，数据集实际范围quality OK/gap0。中文1536和英文390生产页面、两新JVM同库配置重读及指纹保持均已验证；两个视口的PARTIAL/FAILED提示另外使用只读响应夹具，只证明呈现，不作为真实业务结果。无行情/交易mutation来自GUI，经济权威表均零，成功临时库和进程已清理。全站及发行资格仍未完成，未安装、未提交。


### 数据集创建与质量刷新的稳定原请求

| 接口 | 正式合同 | 权限 |
| --- | --- | --- |
| POST /api/marketdata/datasets/{datasetId}/creation | 创建编号同时为operationId和datasetId；body沿用名称、交易所、SPOT、品种、周期、起止时间。同编号、原用户ID、同规范输入返回原回执。 | 当前有效ADMIN/OPERATOR。 |
| POST /api/marketdata/datasets/{datasetId}/quality-refreshes/{operationId} | body为空对象；独立刷新编号绑定目标数据集，原次覆盖记录coverageId=operationId。 | 当前有效ADMIN/OPERATOR；公开捕获数据集保持不可变。 |
| GET /api/marketdata/dataset-operations/{operationId} | 返回原请求与PENDING/SUCCEEDED/FAILED，成功结果包含原次dataset/coverage快照。当前最新数据集不得替代原回执。 | 当前有效原owner用户ID；用户名变化不改归属，当前VIEWER可查询自己的回执，其他用户或未提交回执404。 |

旧创建与refresh-quality入口继续兼容。新UI在POST前可靠保存原编号和输入；刷新、返回与换标签仅查询。PENDING或明确未找到本机原编号后，只能由用户明确继续同号同输入；查询错误不等于未执行，不生成另一编号重试。正式终态经阅读确认后才释放本机原请求，存储不可用不冒充没有待确认操作。原次操作完成不代表数据质量合格，数据不足仍显示INVALID/INCOMPLETE。

创建沿用两交易所、四品种（含BNB）和六周期的实际后端能力；界面品种还须存在于有效SPOT目录。名称必填且不超过255字符，起始严格早于结束，拒绝无法按PostgreSQL微秒精度往返的非零亚微秒输入。客户端规范化保留微秒，不能用毫秒截断把不同请求视为相同。

V26增加marketdata_dataset_operations原请求回执。先用独立登记事务保存PENDING；正式数据集、原次覆盖、主质量状态和成功回执共用执行事务。未知SQL或并发错误回滚并保持PENDING；确定拒绝仅DATASET_ID_OCCUPIED、DATASET_NOT_FOUND、PUBLIC_CAPTURE_DATASET_IMMUTABLE。终态与原身份不可修改或删除。同JVM最多四执行，执行30秒、登记10秒、读取5秒、操作锁等待3秒。质量写入沿用准入状态锁后数据集行锁的顺序；内部写入器要求原线程、回调有效期和同一DataSource事务资源，不能在同线程REQUIRES_NEW中借用原锁。

已在真实隔离PG验证V25旧数据升级至V26、原子失败、原结果、同号及异号锁并发、state-first锁序和新上下文恢复。独立审查原发现DQ-IR-001已通过事务资源身份修复及真实PG独立补审关闭；原反例保留。正式生产JAR/Servlet/JWT还验证了失败回滚、真实同号锁等待及第一JVM中断后第二JVM同库继续；中文1536、英文390和当前VIEWER生产页面完成有界恢复验证。GUI目录为明确SQL元数据夹具，行情表为空，结果如实为数据不足，不构成真源或质量合格证明。原失败整轮仍保留，仅复用其中已完成的分项，另有成功补验。436前端单测、类型与生产构建通过；该专项局部格式化AST一致，全部开发完成后的全任务格式门槛仍待。未替换18128/R9或18280/V22，未提交或发布。


### 历史Paper规则说明与原始输出呈现

诊断、评估与复盘继续读取同一正式legacy-analysis快照，不新增接口、经济事实或写权限。156条当前引擎完整文案与明确的动态计数/评分模板提供中英文展示；未知模板保留原文，不翻译业务对象ID、不重算评分、不把精确比例转浮点或改成百分数。聚类summary和suggestedAction是自由正文，已修复误经状态枚举翻译后显示未知值的问题。当前窗口缺失策略版本/发布的装配器占位名称可本地化；真实匹配的对象身份及跳转仍保留，原键在title及原始输出可查。

各区域底部“原始规则输出”由当前已认证响应按需展开，不额外请求；保留服务端原始说明、机器码和解析后的精确数值，关闭时不序列化整个窗口。它不是原始HTTP字节归档。键盘可展开并聚焦原输出，内容有界滚动。历史计价币种缺口及UNIT_NOT_RECORDED保护继续存在，不因翻译恢复无单位金额合计或冒充来源已补齐。

当前446前端单测/type/build通过，十文件局部格式化AST一致且稳定。生产包配合未变V26正式JAR/Servlet及隔离PG，在中英文各1536/390完成三类说明、聚类原文与动作、原输出等值/键盘/溢出验证，并在新候选补验缺失版本标签。夹具仅含明确历史元数据，订单/成交/权益/余额/账务未手工填入，正式业务请求全部GET，元数据指纹保持；这只证明呈现和真实读取集成，不是历史交易执行或估值来源资格。临时成功库及进程清理，18128/R9与18280/V22未替换，Git NONE，最终全任务格式化及全站验收仍待。


### 统一币种基础与旧Paper来源决定（2026-10-16）

用户明确决定旧Paper历史来源为UNVERIFIED：保留全部原金额、时间与source，不推断USDT、不覆盖历史，不进入需要统一计价单位的账户汇总；该历史调查非阻断且不重复索取未经证实的来源。V27新增可扩展currency_definitions和权益快照六项估值元数据，V26→V27迁移/validate证明原11列指纹不变、币种NULL及UNKNOWN。已执行V27冻结，不修改V1—V26或就地重写V27。

新增只读GET /api/reference/currencies（需认证），首批USDT、USDC、USD、BTC、ETH、CNY。valuationSupported仅表示该币种可作为权益统一计价目标：当前只有USDT；不表示目录内其他原币资产有来源时不能折成USDT。注册不授予交易或结算能力。displayConversionSupported当前全部false；CNY只预留展示用途，无人民币结算或无来源切换。不同币种永不默认固定1:1。

账户表现推荐使用valuationCurrency参数与响应属性；原quoteCurrency参数/属性保留兼容，其原含义就是账户权益计价单位，不是交易对报价币。双参数冲突返回400，不支持的目标返回400，无权账户仍404。正式采样复用同一余额投影与canonical资金分录，保存原币金额、源bar身份、观察/可见时间、转换价格与来源；未来、过期或缺失价格不生成完整金额。数量已含仓位，不重复加持仓。精确乘积在最终总额按16位HALF_UP舍入一次；比例仍无币种单位。sourceJson追加估值时间、来源、方法、状态、逐资产换算及精度依据。账户资金流不完整仍不输出收益。新Paper继续使用既有canonical SIM的持久化决策、成交和账务重建表现，新增明确计价属性、原价时间与决策来源，不在GET中复制或创建账务。

独立审查实际复现旧Paper仓储的伪造VERIFIED来源及numeric分别舍入破坏分项合计两个反例。由于旧表没有已证实的正式producer，已移除新增的声明式验证/插入能力：该旧insert接口现在一律在SQL/连接前拒绝，机器码LEGACY_PAPER_EQUITY_PRODUCER_UNVERIFIED。旧记录单条/批量读取继续正常；新metadata SQL往返只以明确PARTIAL夹具测试，不能当可信生成链。两个finding经独立定向补审关闭，原反例库保留。旧Paper可信新采样器仍未实现，不能把关闭风险写成该能力完成。

该专项30后端目标测试（含真实隔离PG/完整AppContext/Servlet/JWT）、449前端单测/type/build通过，局部20 Java及12前端文件格式化AST一致且稳定。生产包与正式JAR/Servlet配合随机隔离PG，在中英文各1536/390验证六币能力、键盘展开/关闭、账户明确计价、空金额不作0、旧Paper保护及无横溢出；控制台/pageerror为0。GUI夹具只有历史元数据，经济表全0，不代表交易或新权益生成验收。临时GUI进程停止、成功库删除。18128/R9与18280/V22未替换，Git NONE；最终全任务统一格式化及全站验收仍待。

完整mvn -B -ntp test已在预迁移V27的随机owned PG15442库执行，未改测试列表或削弱断言；首次因PaperRunCanonicalProjectionTest未先提供新只读存在性校验所需run夹具而失败，其他后续模块SKIPPED，不报Full Maven通过。该轮960报告测试、13条件跳过、1错误；收集器长路径失败已单独回收报告，原失败与库保留。后续按真实失败修复夹具并重新执行完整命令。


### 新canonical SIM计价上下文的复验（2026-10-16）

`GET /api/paper-trading/strategy-sim/analysis/runs/{id}/performance` 保留quoteCurrency并返回valuationCurrency；每点带valuationTime、valuationMethod、valuationSource、valuationStatus及markObservedAt/markVisibleAt。当前正式USDT资金链返回USDT，来源为对应持久化strategy_sim_decisions身份。实际新建72点/22成交/90账务的正式HTTP、PG及两JVM重读证明相等，GET不采样、不写旧权益表。输入为明确录制公共协议夹具和冻结实验费用，不是私有源或旧Paper新producer资格。中英文桌面/手机显示金额币种与无单位收益比例；共享权益时间刻度分行并隐藏碰撞，完整秒仍在Tooltip/明细。

最新完整Maven为本地PASS（2854报告测试、350原条件跳过、0失败/错误），450前端单测及新生产包type/build通过。证据见外部full-maven-remediation与equity-axis的resolution.json；未安装或发布，旧历史币种未知和全站未完成状态不变。


### 对象搜索与窗口外canonical订单定位复验（2026-10-16）

`GET /api/search?q=...&kind=...&offset=...` 保持2—80字模糊匹配与原分页上限；短账户编号需改用有效名称文本，合法的多个部分命中按各自正式身份区分。ACCOUNT/STRATEGY/VERSION/RUN/SIM/ORDER六类实际新链读取及另一身份无命中已验证。`GET /api/paper-trading/strategy-sim/runs/{paperRunId}/orders/{orderId}` 不依赖facts的500条窗口，正式生成且窗口外的原订单可精确读取，另一身份或不存在订单仍404。500条额外REJECTED元数据仅用于分页证明，不计作真实交易。

生产前端已修复搜索关闭与新详情抽屉的焦点交接；成功定位不再把焦点抢回顶栏，普通取消仍恢复搜索入口。中英文桌面/手机12次定位、窗口外原订单刷新、Esc与焦点返回实际通过，无业务写请求。普通账户订单定位的另一分支尚待；未安装或发布。


### 普通账户订单精度、人工提交与搜索定位（2026-10-16）

普通交易五个GET保留原JSON十进制词法，金额/价格/数量/费用用精确文本展示，空费用、零和负返佣不混淆；账户ID及计数仍为整数。人工委托价格和数量采用stringMode，正式POST继续由原DTO、Risk及Execution校验。真实页面发现并修复查询/下单表单控件ID重复，以及未填策略运行ID被传成空串而遭策略入口guard拒绝；现在只省略空白身份，真实非空身份仍保留并受正式策略入口限制。

新执行453前端单测、type/build及局部格式AST等价验证。正式生产JAR/Servlet、随机PG及两实际JVM核对价格9007199254740993.12345678和数量12345678.12345678完整保持，同客户端ID仅一条订单。中英文1536/390四组合从普通ORDER搜索进入临时账户，精确详情/刷新、唯一标签关联及实际字符串表单POST通过。最终5单均为RISK_REJECTED，0成交/账务，默认账户和kill switch未变；这不是成功成交、账务或全站资格。独立原审及实质请求映射补审均PASS、0 findings。前两类GUI脚本/标签问题和原400响应分别保留，不追认历史失败通过。

证据：E:\Project\nq-production-reconstruction-output\ordinary-trading-precision-59b496848d8a4066b25d6ed234c4f1bd\resolution.json。旧Paper来源仍未知，可信新采样器未实现；只读检查与正式下单命名、拒绝反馈、手机排版及其他工作台功能继续处理。18128/R9及18280/V22未替换，Git NONE；全站ACTIVE_PARTIAL，最终全部新增修改代码统一格式化/短类型及中文注释检查仍待。


### 工作台只读检查、真实分页及拒绝反馈（2026-10-16）

“下单前检查”现在单独读取既有GET /api/trading/preflight/readiness，明确本地诊断、主要真实交易阻断范围及不授予交易权限；刷新也是GET。“下单/提交委托”继续POST原正式接口。回执按唯一已知状态展示：RISK_REJECTED/REJECTED为拒绝，FAILED为失败，部分成交与全部成交分开；未知或歧义状态不推断成功，原始detail、action与trace可展开核对。当前人工请求映射及后端/JAR未变。

订单列表接回正式分页，筛选使用当前15个正式状态及可理解的中英文名称，去除不存在的CREATED；翻页沿用已提交筛选。原订单深链接可用正式订单交易对读取持仓；缺失仍明确为空。手机输入和详情改为单列/响应式，完整大数价格及小数保留；内部账户兼容身份收进详情，业务账户范围在主区说明。

R3全量458单测/70文件通过；R4只增加焦点容器，另新跑8个相关目标测试及type/build，原未变测试覆盖复用。10文件及焦点修复1文件局部格式AST等价且稳定。正式JAR/Servlet、随机PG和两实际JVM，25条正式Risk拒绝订单验证第二页及orderId/symbol/status筛选、重置；中英文1536/390四组验证只读检查GET、刷新、明确503响应夹具后正式GET重试、拒绝警示、原回执、精确输入、详情刷新和无横溢出。共29条订单仍为RISK_REJECTED，0成交/账务，默认账户及kill switch未变；不证明成功撮合或其他写动作。503为前端响应夹具，不宣称真实后端故障。先前实际焦点掉到BODY导致Esc失效，已以持久容器只接回丢失焦点；四组失败状态和恢复成功后的Esc均实际通过。原失败及脚本loading点击竞争分别保留。

证据：E:\Project\nq-production-reconstruction-output\ordinary-workbench-5804fa3e230d45e69b8b641cc306c227\resolution.json、ui-r4-candidate.json。原精度/请求映射独立审查按未变范围保留，该专项不冒充全页独立接受。普通委托未知结果恢复、其他交易动作/角色及全站收尾继续；旧Paper来源未知与可信新采样器缺口不变。18128/R9及18280/V22未替换，Git NONE；全任务最终统一格式化、中文注释与显式import/短类型复查仍未关闭。


### 普通交易归属与原客户端身份查询（2026-10-16）

普通交易列表、详情、成交、账户与持仓读取以及下单/撤单入口，使用正式认证主体和账户owner过滤，订单按真实legacy桥接、交易所与SIM/LIVE范围校验；不存在和无权均404。缺少legacy桥接时拒绝，不把相同数字当作映射。新增只读GET /api/trading/orders/by-client?accountId&clientOrderId：accountId是当前用户规范账户；client身份逐字匹配，不裁剪或改大小写，404不能解释成未执行。

两种撤单locator先解析并共同检查目标归属、LIVE禁写与可选请求账户范围，再将稳定orderId及已验证account/venue/symbol传给原canonical命令，禁止命令按无范围组合键重选目标。全局维护接口、风险执行路径与账务未改。该专项51目标测试通过；正式Servlet/JWT/完整V27隔离PG及双JVM验证跨owner拒绝、VIEWER自有读取/写入403、三个同client不同账户/用户原订单，以及重启后的精确金额和经济指纹。两条明确SQL合成异常LIVE/错venue存量行在两种locator和读取均404；不声称正常API会产生它们。0成交/账务，默认账户和kill switch未变。

独立R1确认OWNERSHIP-001并拒绝，原报告与反例保留；R2仅两文件修复经38独立检查补审通过、0新finding，44项未变原检查按范围复用，未实际执行取消或私有gateway。九文件初始及两文件R2局部格式AST等价稳定。证据：E:\Project\nq-production-reconstruction-output\ordinary-order-recovery-eb2b7967558c4664b07f1f9325dd65f9\ownership-resolution.json。普通前端自动编号/未知结果恢复尚待实现，成功取消、其他动作/角色、全站验收及最终全任务格式化仍待；当前源码全量Maven待重新验证，旧全量通过不覆盖新增权限代码。18128/R9和18280/V22未替换，Git NONE。旧Paper来源未核实、币种UNKNOWN、禁止无依据回填及可信新采样器缺口保持。


### 人工委托自动身份与未知结果恢复（2026-10-16）

人工表单只要求交易对、方向、限价/市价、价格和数量，当前规范账户提供账户/venue，系统生成稳定manual身份；不再要求填写内部订单、账户和策略运行ID，策略委托仍从策略运行进入。普通金额写入前按numeric(38,8)校验，stringMode/JSON文本保留精度；市价省略遗留隐藏价格。每主体最多保留一份原请求，以Web Locks协调标签页，POST前保存并读回owner、canonical/legacy映射、venue、精确输入及原client；存储或协调不可用时不发送。正式账户再查归属映射/启用及SIM。回执文本不作成功事实，正式GET原账户/原client返回的订单须逐项身份/精确数值一致才确认。

响应不明保留UNKNOWN；刷新/重进不自动GET或POST，不能换号。404不能证明未执行；只在本会话原账户查询404后，由用户在确认弹窗明确继续原编号、原输入。原订单确认后可查看正式详情，明确已查看后才释放本地记录允许下一笔；确认记录存在不代表成交。切用户、账户和同用户重登录后的迟到响应均不能确认或污染另一记录。正式响应允许Jackson真实的1E-8、1.0E-7等有界精确展开；手工输入规则不变，不使用Number金额或静默舍入。未知/拒绝/记录存在与成交区分。

R2全量509单测/71文件通过，本模块51条；R3仅一条已确认后隐藏旧404说明的呈现条件，金融与请求源码字节未变，复用R2单测，新执行R3 type/build及完整GUI。7文件三版局部格式AST等价稳定。独立R1发现SUBMISSION-001并拒绝，原反例保留；R2对修复168断言补审通过，0新finding，64项未变正常guard按范围复用。正式Servlet/JWT/完整V27隔离PG、实际生产bundle和两JVM验证中英1536/390四组、共8笔人工委托：四次正式POST落库后运输响应丢失，四次发送前abort、正式GET404后用户明确原号继续；每原身份恰好一单，刷新没有自动写入，确认框取消不POST，大额和最小价格/小额数量精确读取，旧404说明确认后消失，所有8次抽屉焦点inside=true/tag=DIV且Esc可关闭。0未预期页面/控制台错误，无横向溢出；真实缺失资源404及8次运输abort分开记录。

数据库共9单（1正式种子＋8GUI）：5 RISK_REJECTED、4 SENT，0成交/账务；SENT是real/outbound provider禁用时的canonical记录状态，不证明真实私有发送或成交。重启后身份、精确数值、状态与经济指纹一致，默认账户/kill switch未变。成功随机库已删，临时进程停止；原失败库和证据保留。证据：E:\Project\nq-production-reconstruction-output\ordinary-order-submission-8ffdd505e8c340598dd2cb8924521425\resolution.json及ui-r3-candidate.json。

其他结果、成功取消/外部gateway、剩余角色/故障及全站验收待完成；当前Java增量后的全量Maven仍待，旧通过保留原候选身份。旧Paper来源未知/币种UNKNOWN与可信新producer缺口不变。18128/R9及18280/V22未替换，未执行Git或发布；最终全部新增修改代码的统一格式化、中文注释与显式import/短类型复查仍未关闭。
