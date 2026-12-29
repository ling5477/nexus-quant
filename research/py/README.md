# NexusQuant Research Python

Python Research Companion 1.0.9 已在[v1.0.9 正式发行页](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.9)提供独立下载。按[安装说明](INSTALL.md)核对 ZIP 和来源提交。已验证 Windows 11 amd64、CPython 3.11.9 x64、PowerShell 7.4.13 与 NumPy 2.3.5。原包内的候选措辞和资格字段保留构建时状态，实际范围见发行页。

当前定位：

- 只处理本地研究数据、特征实验、批量实验与离线回测辅助。
- 不接入 live trading / auth / recovery / ledger 主链。
- 不作为 Java / Python runtime bridge。
- 开发源码位于 `src/nq_research/`，通过 `python -m nq_research` 或安装后的 `nq-research` script 运行。
- 未安装时从本目录运行 `python -m nq_research`，由顶层 `nq_research/__main__.py` 兼容启动器转到同一个 CLI。

当前结构：

- `src/nq_research/data/`
- `src/nq_research/dataset/`：本地 CSV 的 dataset manifest 与稳定身份。
- `src/nq_research/strategy/`
- `src/nq_research/evaluation/`：离线指标、参数集合与诊断 artifact。
- `src/nq_research/experiment/`：实验元数据与参数身份。
- `src/nq_research/reporting/`：离线运行摘要。
- `src/nq_research/workbench/` 负责离线归档注册、协议冻结、探索切片与证据验真。

## 使用已安装的环境

先按 ZIP 根目录 INSTALL.md 安装。以下个人事前设计与独立合成示例适用于正式 v1.0.9，无需维护者历史资料。v1.0.8 不含这两个入口。退出后仍从含 venv 的父目录打开 PowerShell 7.4，选择 console 或 module。输入一个已存在的本地空目录作为研究目录，必须在包、解释器和仓库外。复核时选原研究目录。每个会话的命令、退出码、原始输出和错误单独保存在安装父目录的 session 子目录中。不要把含个人假设的回执公开。

IID 的 `FEASIBLE`（0）仅表示在假设下未来样本容量足够。Constant 的 `INSUFFICIENT_EVIDENCE`（3）和 Overlap 的 `METHOD_NOT_APPLICABLE`（4）都是有效观察裁决。三例均按 `CLOSE_SYNTHETIC` 关闭，保留原裁决。结果不能证明真实市场有效性或策略盈利，也不授予交易权限。

<!-- offline:session -->
```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$env:PYTHONHOME = $env:PYTHONPATH = $null
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONUTF8 = '1'
$Python = (Resolve-Path -LiteralPath ./venv/Scripts/python.exe).Path
$Console = (Resolve-Path -LiteralPath ./venv/Scripts/nq-research.exe).Path
$Entry = Read-Host 'console 或 module'
if ($Entry -cnotin 'console','module') { throw '入口错误' }
$Journal = (New-Item -ItemType Directory -Path ("session-" + [guid]::NewGuid())).FullName
$utf8 = [Text.UTF8Encoding]::new($false)
Set-Location -LiteralPath (Read-Host '研究目录完整路径')
function Invoke-Installed([string[]]$Command) {
    $file = Join-Path $Journal ([guid]::NewGuid().ToString())
    $exe, $opts = $Console, @('workbench')
    if ($Entry -ceq 'module') { $exe, $opts = $Python, @('-I','-m','nq_research','workbench') }
    $opts += $Command
    & $exe @opts 1> "$file.out" 2> "$file.err"
    $rc = $LASTEXITCODE
    $record = @{ executable=$exe; arguments=$opts; exitCode=$rc }
    $record | ConvertTo-Json | Set-Content -LiteralPath "$file.json" -Encoding utf8NoBOM
    if ($rc -notin 0,3,4 -or (Get-Item "$file.err").Length) { throw "命令失败 $rc，检查 $file.err" }
    $reply = Get-Content -Raw -Encoding utf8 "$file.out" | ConvertFrom-Json -AsHashtable
    if ($reply.schemaVersion -cne 'workbench-response.v1' -or
        $reply.operation -cne ($Command[0] + '.' + $Command[1])) { throw '工作台响应错误' }
    return $rc, $reply
}
```

源码开发者才需要后面的开发环境、可编辑安装或源码命令。安装用户只用上面解析出的完整路径。使用源码版时可在独立开发 venv 安装项目后，按同样的目录布局运行以下示例。

## 开发版新增 · 用自己的假设估算样本量

无需网络、注册、暴露原件或市场数据。先加载上面的会话代码。

复制下例，先编辑 JSON。这里的数值全是人为假设，没有隐含默认值。研究单个日频配对差，做单侧检验。每个 UTC 可用日只计一次，先扣除预热、缺失和其他不可用日，不能按标的累加。费用口径和依赖强度由你申报，程序不会从描述中推算参数。

<!-- offline:preflight -->
```powershell
$json = @'
{
  "schemaVersion": "research-design-input.v1",
  "hypothesis": "在相同费用口径下，候选规则相对基准的平均日净差高于一个基点",
  "primaryEndpoint": "按 UTC 日期配对的候选减基准日净差",
  "unit": "bp/day",
  "assumptionBasis": "方法演示，波动尺度和设计效应均为事前假设",
  "design": {
    "minimumEffect": "1",
    "alternative": "4",
    "assumedSigma": "20",
    "sigmaFloor": "10",
    "assumedDesignEffect": "1",
    "alpha": "0.05",
    "power": "0.9"
  },
  "budget": { "comparisons": 2 },
  "availableCalendarPairs": 729
}
'@
foreach ($effect in '1','2') {
    $name = "design-$effect"
    $inputFile = Join-Path $PWD "$name.json"
    $receipt = Join-Path $PWD "$name.sha256"
    if ((Test-Path $inputFile) -or (Test-Path $receipt) -or (Test-Path $name)) { throw '请使用新目录' }
    $data = $json | ConvertFrom-Json -AsHashtable
    $data.design.assumedDesignEffect = $effect
    [IO.File]::WriteAllText($inputFile, ($data | ConvertTo-Json -Depth 8), $utf8)
    $rc, $answer = Invoke-Installed @('design','preflight','--input',$inputFile,'--out',$name)
    $status = if ($rc -eq 0) { 'DESIGN_READY' } else { 'INSUFFICIENT_EVIDENCE' }
    if ($rc -notin 0,3 -or $answer.sourceKind -cne 'ASSUMPTION_ONLY' -or $answer.status -cne $status) { throw '意外裁决' }
    $saved = $answer.result.preflightSha256
    if ($saved -cnotmatch '^[0-9a-f]{64}$' -or (Get-FileHash "$name/preflight.json").Hash -ine $saved) { throw '摘要不符' }
    [IO.File]::WriteAllText($receipt, $saved, $utf8)
    $answer.result.explanation
    $answer.result.capacity
}
```

立即把两个 .sha256 文件另存到独立可信位置。以后在新会话加载“使用已安装的环境”，仅用原先保存的摘要复核。下例假设已将独立保管的摘要放回原研究目录。

<!-- offline:verify-design -->
```powershell
foreach ($name in 'design-1','design-2') {
    $trusted = [IO.File]::ReadAllText((Join-Path $PWD "$name.sha256"), $utf8)
    $rc, $check = Invoke-Installed @('design','verify-preflight','--file',"$name/preflight.json",'--expect-sha256',$trusted)
    if ($rc -ne 0 -or $check.status -cne 'VERIFIED' -or $check.sourceKind -cne 'ASSUMPTION_ONLY' -or
        $check.result.preflightSha256 -cne $trusted) { throw '复核失败' }
    $check.result.status
}
```

- 输入为 UTF-8 无 BOM 的 JSON 对象，至多 32 KiB。字段必须与示例一致。三段描述各限 1–320 字符，沿用协议的描述限制。单位用 1–32 个字母、数字、下划线或百分号，可带 `/day`。不填路径、命令、凭据、样本或来源。结果文件包含完整输入，妥善保管。
- `design` 全部使用至多 64 字符的规范十进制字符串，禁用指数、多余前导零、小数末尾零及负零。备择效应须超过最低效应。标准差和下限均为正，设计尺度取两者较大值。设计效应至少为 1。家族 alpha 在 (0, 0.5)，目标功效在 (0.5, 1)，极端分位可能被拒绝。最大比较数为整数 1–10000，单次 alpha 按 Bonferroni 均分。申报日对为整数 1–4096，旧协议仍限 729。
- `result.capacity` 中 `delta` 是备择与最低效应之差，`projectedEffective` 是申报日对除以设计效应。先向上取整得到所需有效日对，再乘设计效应向上取整得到所需可用日对。`power` 是预计功效。`mdeDifference` 是该预算达到目标功效所需的最小差额，`mdeEffectLevel` 再加最低效应，单位均为输入单位。以完整精度裁决。
- 原例需要 467 日，返回 `DESIGN_READY` 和 0。下一步先核实来源和可用日历。若只将设计效应改为 `"2"`，申报 729 日相当于 364.5 个有效日对，需要 934 日，还差 205 日，预计功效 81.70%。此时返回 `INSUFFICIENT_EVIDENCE` 和 3，仍保存结果。保持原假设，暂停推进并核实能否补足。两种结果都只评价申报条件下的容量，不证明数据质量、策略有效或交易准入。
- 输出父目录须已存在，目标子目录须全新。另行可信保存首次输出的摘要和匹配的计算环境。日后只执行复核命令，`$trusted` 取自独立保存的摘要，不得从待验文件重新生成。复核成功返回 `VERIFIED` 和 0，原裁决见 `result.status`。摘要不能证明作者或假设可信。运行时、包版本或实现不同会返回 `REPLAY_UNAVAILABLE` 和 1。文件、输入或身份错误退出 1，用法错误退出 2。
- 该文件不能用于协议冻结、样本准入或处置。旧工作区的普通验真规则不变。实现变更后，旧计算证据的严格复算需保留匹配的原环境和代码。

## 开发版新增 · 从空目录完成三次独立演练

固定协议和数据只来自示例，无需注册、历史资料或个人假设文件。先加载“使用已安装的环境”。例如首条命令的参数为 `workbench workspace init-synthetic --workspace ./iid`。不要从包内 source 导入模块。

### 先跑 IID

粘贴函数定义，再运行案例。退出码 3 和 4 是有效观察，仍要继续关闭。意外失败时保留整个现场，不清锁、不删 pending、不在同一目录重试。

<!-- offline:functions -->
```powershell
function Invoke-SyntheticStep([string[]]$Command, [string]$Status, [int]$Code = 0, [string]$Reason = '') {
    $rc, $reply = Invoke-Installed $Command
    if ($rc -ne $Code) { throw "意外退出码 $rc" }
    if ($reply.schemaVersion -cne 'workbench-response.v1' -or $reply.sourceKind -cne 'SYNTHETIC_ONLY' -or
        $reply.operation -cne ($Command[0] + '.' + $Command[1]) -or $reply.status -cne $Status -or
        $reply.reasonCodes -isnot [array] -or $reply.reasonCodes.Count -ne [int]($Reason.Length -gt 0) -or
        ($reply.reasonCodes -join ',') -cne $Reason) { throw '操作、来源、状态或原因不符' }
    return $reply.result
}
function Test-SyntheticHead([string]$CaseName, [string]$Expected) {
    if ($Expected -cnotmatch '^[0-9a-f]{64}$') { throw '缺少独立保存的末头' }
    foreach ($strict in @($false, $true)) {
        $command = @('evidence','verify','--workspace',"./$CaseName")
        $mode = 'BYTE_AND_REFERENCE_CLOSURE'
        if ($strict) { $command += '--recompute'; $mode = 'SYNTHETIC_RECOMPUTED' }
        $v = Invoke-SyntheticStep $command VERIFIED
        if ($v.operations -ne 6 -or $v.verification -cne $mode -or $v.evidenceHeadSha256 -cne $Expected) {
            throw '证据头、操作数或验证模式不符'
        }
        "$CaseName $($v.verification)  6 条回执  $($v.evidenceHeadSha256)"
    }
}
function Invoke-SyntheticCase([string]$CaseName, [string]$Verdict, [int]$Code, [string]$Reason = '') {
    $ErrorActionPreference = 'Stop'
    $ws = "./$CaseName"
    $anchor = "./$CaseName.head"
    if ((Test-Path -LiteralPath $ws) -or (Test-Path -LiteralPath $anchor)) { throw '请使用新目录和新末头文件' }
    $null = Invoke-SyntheticStep @('workspace','init-synthetic','--workspace',$ws) INITIALIZED
    $null = Invoke-SyntheticStep @('protocol','prepare','--workspace',$ws,'--example',$CaseName) PREPARED
    $null = Invoke-SyntheticStep @('protocol','freeze','--workspace',$ws) FROZEN
    $plan = Invoke-SyntheticStep @('design','requirements','--workspace',$ws) DESIGN_READY
    "$CaseName 可用日对 $($plan.capacity.availableCalendar)，所需有效日对 $($plan.capacity.requiredEffective)"
    $obs = Invoke-SyntheticStep @('design','feasibility','--workspace',$ws,'--example',$CaseName) $Verdict $Code $Reason
    $obs.status
    $obs.explanation
    $close = Invoke-SyntheticStep @('disposition','record','--workspace',$ws,'--decision','CLOSE_SYNTHETIC') RECORDED
    $head = (Get-FileHash -LiteralPath "$ws/evidence/0006.json" -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($head -cne $close.evidenceHeadSha256) { throw '末回执摘要不符' }
    $null = New-Item -ItemType File -Path $anchor -Value $head -ErrorAction Stop
    Test-SyntheticHead $CaseName $head
}
```

<!-- offline:iid -->
```powershell
Invoke-SyntheticCase iid FEASIBLE 0
```

三例的事前假设都给出 729 个可用日对，需要 467 个有效日对。IID 的两列各观察 333 日，SYN_B 是 SYN_A 同源列的两倍，不能相加。每列只有约 283.49 个观察有效日对。按当前依赖估计，需要 549 个可用日对，未来 729 日投影约 620.61 个有效日对。因此 FEASIBLE 只表示假设下的未来容量足够。分列统计见 `runs/feasibility/result.json`。中文说明仅用于展示，不计入 resultSha256。原均值和经济置信区间均不可用，市场独立性未确立，任何裁决都不授权交易。

### 再用两个新目录对照

<!-- offline:others -->
```powershell
Invoke-SyntheticCase constant INSUFFICIENT_EVIDENCE 3 ZERO_VARIANCE
Invoke-SyntheticCase overlap METHOD_NOT_APPLICABLE 4 UNSUPPORTED_TIME_STRUCTURE
```

常数列无法估计不确定性，不能解释成零风险。重叠例每 24 小时取一次 48 小时标签，方法不适用，保留 `series={}`。即使 CSV 与 IID 相同，协议、样本声明与样本身份也不同。两种结果都已消耗唯一观察机会，不缩短标签或换例重试。

### 次日只读复查

将三个工作区外的 `.head` 文件另存到可信位置，保留匹配的源码、包版本和运行环境。末头覆盖含自摘要的完整 0006 文件，不能用其中的 receiptSha256 代替。次日在原父目录恢复相同环境，只重新加载“使用已安装的环境”和上面的函数定义，用独立保存的头文件执行下段，不运行初始化或演练。普通验真核对文件和引用，严格复算重建样本并重算两种结果，二者均不改变裁决。缺少完整观察或运行环境不匹配时严格复算返回 REPLAY_UNAVAILABLE 和 1。普通验真无法独立证明作者或排除整链替换。

<!-- offline:reopen -->
```powershell
foreach ($case in 'iid','constant','overlap') {
    $trusted = (Get-Content -Raw -LiteralPath "./$case.head" -ErrorAction Stop).Trim()
    Test-SyntheticHead $case $trusted
}
```

### 真实研究前还缺哪些证据

| 申报或假设 | 需要另行核实的真实材料 |
| --- | --- |
| 数据来源与版本 | 原始清单、来源版本、独立摘要和上游生成记录 |
| 可用日对与相关性 | UTC 日历、缺日、预热、决策与执行时点、标签首次可见时点和重叠情况 |
| 效应、波动与成本 | 配对两腿、相同权重、手续费与滑点、中心化方法、原始经济量和估计依据 |
| 独立性与评价 | 历史暴露记录、封存窗口和未触碰证明 |
| 比较与尝试 | 冻结协议、比较族、参数变体、尝试及停止预算 |

合成演练不提供这些真实证据。整体复制保留原实例身份，另起合成目录也不会增加真实研究的预算。

## 离线研究工作台 · 已注册用户

工作台支持 `okx-hourly-archive.v1`。使用已有的本地 OKX SPOT 小时归档、可信渠道取得的清单摘要及两份历史暴露原件。保留归档目录结构和所有原始字节，归档脚本仅作静态哈希。不要把数据放进安装包。以下命令适用于含此功能的源码或独立安装环境。已发布的 1.0.7 包不含本增量。安装 1.0.8 时需核对 ZIP 摘要、提交和安装回执。以下命令以源码开发者为例。安装用户将命令开头的 `python -m nq_research` 或 `nq-research` 统一替换为 `& $Python -I -m nq_research` 或 `& $Console`，变量按页首会话段解析。

在 PowerShell 中将 `$archive` 和 `$history` 分别指向归档和风险预算证据目录。选择已存在、可写且位于两者之外的短路径 `$lab`，其中 `registry`、`space` 必须尚不存在。先确认可信摘要与目标版本对应。每条命令都要检查退出码，失败即停。

```powershell
$PSNativeCommandUseErrorActionPreference = $true
$ErrorActionPreference = 'Stop'
$trusted = 'f467d6ce999462a6de2ecb7f1c2dcd7e11fa076155f38aa1d8e5001c9959d7f6'
$ws = "$lab/space"
python -m nq_research workbench corpus verify --manifest "$archive/data-manifest.json" --expect-sha256 $trusted --out "$lab/registry"
python -m nq_research workbench workspace init --workspace $ws --registration "$lab/registry/registration.json" --exposure "$archive/exposure-register.json" --exposure "$history/exposure-register.json"
python -m nq_research workbench protocol prepare --workspace $ws --template daily-paired
```

仅编辑 `$ws/draft.json`。以 UTF-8 无 BOM 保存，保留模板固定字段。请勿输入私密信息、脚本、命令、路径或表达式。冻结前逐项检查下列内容。

| 字段 | 填写规则 |
| --- | --- |
| hypothesis、primaryEndpoint、stopCondition、budget.familyId | 各填 1 至 320 字的简短描述或标识。按 UTC 日、每标的独立登记配对差，单位 bp/day |
| exploration、warmupDays | 起止日期数组，格式 YYYY-MM-DD，左闭右开，含预热。仅允许 2023-12-02 至 2024-12-02 的子窗。预热天数为非负整数，另需一根前序收盘。历史日历使用 31 日加前序收盘，首 32 日排除 |
| costAssumptions | feeBps 与 slippageBps 均为单边成交额基点，非负且小于 10000 |
| design | minimumEffect、alternative、sigmaFloor、assumedSigma 按主单位填写，备择高于最低效应，两项尺度为正。assumedDesignEffect 至少 1，家族 alpha 在 (0, 0.5)，power 在 (0.5, 1)。这些仅作声明 |
| budget、seed | comparisons 为最大比较数，至少覆盖所选序列，至多 10000。每份新协议固定一个参数变体、一次观察尝试，maxAttempts 填 1。seed 为无符号 32 位整数 |
| study | availableCalendarPairs 为预热和末端扣除后的投影容量，本归档取 1 至 729。dependenceDays 声明预期依赖范围，超过 28 日停止适用。generator 与 generatorVersion 标识上游生成方法。legs 依次标识配对两腿，parameterVariants 填单个变体标识。标识只表示数据定义，不执行代码 |
| study.states、study.coverage | 不分组用 ["ALL"]，分组填两个不同状态标识。minimumWeeks、stateDays、stateWeeks、stateEffectiveDays 分别限制投影总周、分组日、分组周和分组有效日。非负整数，0 表示不另设经济门槛，仍须满足方法限制 |

成本和 design 数值用十进制字符串，例如 `"0.05"`，不接受指数、负零、冗余前导零或小数末零。symbols 可选其中一个或按模板顺序保留两者。保留评价封存状态和时钟约束。以下展示双标的流程。requirements 返回 3 时保留结果，直接按缺证处置，停止执行后续切片与观察命令。

```powershell
python -m nq_research workbench protocol freeze --workspace $ws
python -m nq_research workbench design requirements --workspace $ws
python -m nq_research workbench corpus slice --workspace $ws --symbol BTC-USDT
python -m nq_research workbench corpus slice --workspace $ws --symbol ETH-USDT
python -m nq_research workbench evidence verify --workspace $ws
```

注册以清单、原始请求及响应、规范 CSV、质量报告、页映射与日索引确定 corpusId。本地源目录单独保存在 registration.json，移动后请重新注册。全窗读取仅用于原始质量核验。工作区仅接受与上述语料身份相符的两份暴露记录，按归档在前、扩展在后导入。历史未知范围保留 UNKNOWN_PRIOR_EXPOSURE，所有日期均无独立盲样资格。

每工作区只冻结一次。修改已冻结协议时，新建工作区并为 init 增加 `--parent-protocol <旧工作区>/frozen/<完整协议摘要>/protocol.json`。保留旧工作区。输入切片按注册的逐日偏移读取，`inputs/<标的>/calendar.json` 记录可见性、理论端点与排除项。小时开盘加一小时是回顾可见假设，实际采集时钟见 pages.json。UTC 00 时决策，01 时进入，24 小时后的退出须严格早于探索上限。评价段 [2024-12-02, 2026-12-02) 始终封存。工作台不从 OHLC 生成特征、收益或效用差，也不产生交易或正式回测事实。

stdout 每次返回一个 JSON，错误详情写入 stderr。退出码 0 表示操作成功，1 表示输入、身份、冲突或文件错误，2 表示命令用法错误，3 表示缺证，4 表示方法不适用。3 和 4 均有可验证的结果。保留 corpusId、registrationSha256、workspaceId、protocolId 与最后的 evidenceHeadSha256 到独立可信位置。验真覆盖已登记的本地快照、成员、顺序、切片范围和回执。目录锁或 pending 残留会阻止继续发布，先保存现场并核查写者状态，勿删除记录或覆盖重试。整体替换需依靠外部可信摘要识别。

### 已注册工作区中的合成演练

复用上述注册和两份暴露原件，分别运行三个全新的工作区。以下 PowerShell 7.4 示例检查每次退出码。每个工作区的请求、样本和结果位于 runs 下，处置位于 dispositions/final。合成数据只使用独立虚拟序列。两个序列为固定倍数关系，不能作为独立市场。

```powershell
function Invoke-ResearchExample([int]$ExpectedCode, [string[]]$Arguments) {
    $PSNativeCommandUseErrorActionPreference = $false
    python -m nq_research workbench @Arguments
    if ($LASTEXITCODE -ne $ExpectedCode) { throw "unexpected exit $LASTEXITCODE" }
}
$codes = @{iid=0; constant=3; overlap=4}
foreach ($case in 'iid','constant','overlap') {
    $exampleWs = "$lab/example-$case"
    Invoke-ResearchExample 0 @('workspace','init','--workspace',$exampleWs,'--registration',"$lab/registry/registration.json",'--exposure',"$archive/exposure-register.json",'--exposure',"$history/exposure-register.json")
    Invoke-ResearchExample 0 @('protocol','prepare','--workspace',$exampleWs,'--example',$case)
    Invoke-ResearchExample 0 @('protocol','freeze','--workspace',$exampleWs)
    Invoke-ResearchExample 0 @('design','requirements','--workspace',$exampleWs)
    Invoke-ResearchExample $codes[$case] @('design','feasibility','--workspace',$exampleWs,'--example',$case)
    Invoke-ResearchExample 0 @('disposition','record','--workspace',$exampleWs,'--decision','CLOSE_SYNTHETIC')
    Invoke-ResearchExample 0 @('evidence','verify','--workspace',$exampleWs)
    Invoke-ResearchExample 0 @('evidence','verify','--workspace',$exampleWs,'--recompute')
}
```

### 外部日对输入

仅适用于另行获准、已冻结新模板且事前容量足够的研究。先完成每个协议标的的允许切片，再使用独立本地目录中的两个文件。旧版未声明 study 的冻结工作区继续支持普通验真，不能追加统计操作。不要为已关闭的研究重建逐日样本。

- `pairs.csv` 为 UTF-8、LF、末尾换行，表头固定为 `date,seriesId,centeredDifferenceBp,state`。按连续 UTC 日期和协议序列顺序排列。每标的每天一条等权配对差，单位 bp/day，成本已计入，固定小数格式。每列全窗去均值后，残差均值绝对值不得大于该列最大绝对值乘 1e-12。未分组的 state 填 ALL。
- `source.json` 为 `research-paired-sample.v1`，字段和取值由 `nq_research.workbench.samples.manifest(p, slices, csv_sha, upstream)` 定义。p 为冻结协议原对象。slices 以标的为键，每项为 bars.csv 和 calendar.json 两个文件名到文件 SHA-256 的映射。csv_sha 和 upstream 分别为 pairs.csv 与上游生成证据的完整小写 SHA-256。上游原件由提供者保管，摘要引用无法自行证明生成过程。文件总计最多 4 MiB，清单最多 2 MiB。
- 清单绑定 protocolId、sourceKind、generator、generatorVersion、primaryEndpoint、unit、seriesIds、legs、weighting、centering、firstDate、lastDate、sampleDays、rows、horizonHours、strideHours、entryHourUTC、lastLabelAvailableAt、calendarSha256、csvSha256、corpusId、slices、upstreamEvidenceSha256。calendarSha256 取日期字符串数组的紧凑 UTF-8 JSON 哈希。范围须等于探索日历的允许项。确有共同缺日时可通过 missing 参数提供排序去重的日期清单，写入 missingDates 并据实扣除。核对后直接记缺证，绝不压缩后估计。未声明的缺日与文件不符按输入错误拒绝。
- 运行 `nq-research workbench design feasibility --workspace <工作区> --sample-manifest <目录>/source.json`。与 --example 互斥。来源、日期、标签上限与切片身份先于 CSV 核验。成功导入后保存原字节副本。
- 使用 `nq-research workbench disposition record --workspace <工作区> --decision <裁决>`。缺证选 CLOSE_INSUFFICIENT，不适用选 CLOSE_NOT_APPLICABLE，FEASIBLE 仅可 SUBMIT_FOR_REVIEW。处置只做本地登记，终态只读，不授予策略、评价或交易权限。普通验真只核对引用和字节。--recompute 仅对运行时和实现指纹一致的冻结合成输入重算，不改文件和预算。真实来源返回 REPLAY_UNAVAILABLE。

### 统计解释

`DAILY_PAIRED_CAPACITY_V1` 按家族最大比较数 Bonferroni 等分单侧 alpha。事前计算使用假设尺度和设计效应，观察模式使用样本标准差与冻结下限的较大者，各序列独立计算。只对所需有效日数和所需日历日数依次取上整。MDE 差额与含最低效应的水平分别保存。

样本方差采用 n−1 分母，Bartlett HAC-7、HAC-28 采用样本方差对角项和分母 n 的滞后项。周聚类按 UTC 周一分组并保留短周。取四种方差最大值，不推断任意长期依赖已消除。主样本至少 60 日、两周，分组至少两日、两周，组内中心化保留原日历位置。占用投影向下取整，逐周留出只诊断覆盖敏感性。投影不能保证未来覆盖。

非循环移动块按 7、28 日顺序各 5000 次，至少需 140 日。NumPy PCG64 共用日期索引，每批至多 64 次，线性分位数。输出中心化均值误差范围及正态误差包络。原均值和经济置信区间均不可用。FEASIBLE 仅说明声明条件下的统计容量。局部 Decimal 精度 40、HALF_EVEN，NormalDist 与 float64 负责分布及重抽样。相同运行时逐字节复核，跨环境人工对比连续量绝对与相对容差各 1e-10，整数、身份与裁决须完全相同。

## 其他研究工具
- `src/nq_research/cli.py`：组合上述模块的命令入口；当前没有独立 backtest 实现包。
- `datasets/`：研究数据资产说明，不是 Python `dataset` package。
- `tests/`
- `fixtures/`：测试和本地 CLI smoke 使用的 CSV 样本。

## 验证状态

Python 工具链覆盖以下验证项；本页的历史通过记录不替代当前执行结果：

- `pytest`：已通过。
- `mypy`：已通过。
- `ruff`：已通过。
- `CLI smoke`：已通过。

## 运行方式（仅源码开发者）

首次本地验证前，先安装 Python 子工程和 dev 质量工具：

```powershell
python -m pip install -e ".[dev]"
```

在 `research/py` 目录内可直接运行：

```powershell
python -m pytest -q
python -m mypy src
python -m ruff check .
python -m nq_research --bars-csv fixtures/btcusdt_1m_sample.csv
```

安装为本地包后也可以使用脚本入口：

```powershell
nq-research --bars-csv fixtures/btcusdt_1m_sample.csv
```

## 冻结 V2 因子研究

在 NQ 的 `/research` 页面选择自己已经冻结的 Dataset，下载研究输入，再人工执行：

```powershell
python -m nq_research --frozen-input frozen-input.json --factor-output factor-artifact.json --factor-window 24 --horizon-bars 6 --seed 42 --bootstrap-repetitions 200 --created-at 2026-10-30T23:59:59Z
```

固定时间必须不早于输入的 `frozenAt`；实际使用可更换固定 UTC 时间，或省略 `--created-at` 使用当前时间。省略时统计值仍确定，但生成时间和 Artifact 身份会变化。CLI 不访问网络、数据库、凭据或 Java 运行时；下载认证在浏览器完成。然后在相同页面选择本地 Artifact，由 Java 核验身份、摘要和格式后只读显示，不保存为策略或交易绩效。旧 CSV CLI 保持兼容。

### 数据和身份

- `GET /api/marketdata/datasets/{datasetId}/factor-research/input` 只读取已存在的原 V2；未冻结、非所有者、其他租户或损坏输入不可导出。下载不会创建版本。原 Dataset 目录允许共享不代表允许读取其他用户的冻结版本。
- `frozen-research-export.v1` 包含 `dataset`、原 `manifestJson` 字符串、按原序排列的 `chunkJson` 字符串。保留原规范字节以复核 Manifest 和分块 SHA256，随后分别重算回放内容 SHA256 与实际来源 SHA256，不能用整个导出文件的字节摘要替代它们。
- 仅 OKX SPOT BTC-USDT/ETH-USDT、1h、721～4320 根；最多9块，每块500根/512KiB，原总块及导出文件均最多8MiB。拒绝缺失、重复、乱序、未收盘、非法OHLCV、未知版本、质量异常和身份漂移，不静默修复或裁切。
- `sourceObservedAt` 是实际采集观察时间。`availableAt`/因子 `featureAvailableAt` 是 `CLOSED_HOURLY_BOUNDARY_V1 / EXPERIMENT_ASSUMPTION`，不代表取得了历史 point-in-time 发布时间；Source SHA256 与 Content SHA256 因此可能不同。

### 因子与统计

三个因子版本均为 `1.0.0`，窗口为2～200根，默认24根。第t点仅消费截至t的回放可见历史，前window点为 `INSUFFICIENT_HISTORY`。

| factorKey | 定义 |
| --- | --- |
| RETURN_MOMENTUM | close[t] / close[t-window] - 1 |
| REALIZED_VOLATILITY | 最近window个对数收益的样本标准差，ddof=1，不年化 |
| VOLUME_ANOMALY | 当前volume相对前window根（不含当前）的均值及样本标准差的Z分数；零参考方差返回不可用 |

Decimal 明确固定40位精度与 HALF_EVEN 舍入，不继承调用方全局上下文；最终统计使用固定 NumPy 2.3.5 的 float64。Artifact记录数值运行时版本。

`PURGED_CHRONOLOGICAL_PEARSON_MOVING_BLOCK_V1` 使用70/30时间先后切分。horizon为1～48根；未来简单收盘收益标签为close[t+h]/close[t]-1。训练尾部剔除h根，使全部训练标签终点严格早于验证首个特征时点；最后h根没有标签。报告逐窗候选、有效、缺失、最低样本数、UTC特征及标签截止、Pearson相关系数与样本外结果。

置信区间采用成对非循环 moving-block percentile Bootstrap：块长=max(window,horizon,ceil(windowSamples^(1/3)))，PCG64独立种子，100～1000次（默认200），线性分位数，95%区间。最低有效样本为max(60,5×块长)，不足返回 `INSUFFICIENT_SAMPLES`。常量序列、有效Bootstrap不足90%或区间包含0均不作明确关系结论。排除0仅标记 `EXPLORATORY_RELATIONSHIP`，不表达可交易优势。方法保留局部自相关，但平稳性和块长选择仍是假设，没有多重检验修正或跨市场泛化证明。

### 独立 Artifact 合同

`python-factor-research-artifact.v1` 的 Dataset 对象包含原Dataset/Version、Content/Source/Manifest SHA256及市场/质量身份。每个factor包含key/version/parameters、datasetVersionId/sourceChecksum、完整points和statistics；父factor的身份和参数适用于其中全部点，点保存windowStart/windowEnd/featureAvailableAt/value/quality。最多3×4320点，UTF-8 JSON最多16MiB，不接收压缩或执行内容。

Artifact另含观察假设、统计方法/窗口/样本/置信区间、限制/警告、来源、生成时间及实现版本。强制 `diagnosticOnly=true / notTradingAuthorization=true / liveExecutionReady=false`。规范编码为UTF-8、键排序、紧凑分隔符、原始Unicode；统计实数以有限十进制字符串保存，避免Java/Python浮点JSON编码差异。artifactId=`factor-`+不含artifactId/checksum的规范SHA256；checksum是含artifactId、不含checksum的规范SHA256。固定数据/参数/方法/seed/时间/数值运行时产生相同完整文件。

`POST .../factor-research/preview` 仅核验当前owner的V2数据身份、上述摘要和格式/范围，不重算Python统计，不持久化、不授予交易能力；沿用既有HTTP写方法角色门禁。Java拒绝未知字段、重复字段、尾随JSON、超字节/超点数、非法时间和身份/摘要冲突。统计来自用户选择的本地文件，摘要匹配不证明报告的科学结论或作者可信度。

旧 `python-evaluation-artifact.v1` 要求策略版本、成交/收益/费用等字段；因子研究不伪造这些字段，不替换原合同。共享样本 `fixtures/java-frozen-v2.json` 由真实隔离PostgreSQL中的Java冻结器及导出器生成，行情标注为合成受控数据；`java-factor-artifact.json` 是同输入经真实CLI产生的固定时间产物，供Java/Python共同测试。
