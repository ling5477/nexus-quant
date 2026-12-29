# NexusQuant Python Research Companion 1.0.9

从[v1.0.9 正式发行页](https://github.com/ling5477/nexus-quant/releases/tag/v1.0.9)下载独立 Companion ZIP 和同名 `.sha256` 文件。已验证 Windows 11 amd64、CPython 3.11.9 x64、PowerShell 7.4.13、NumPy 2.3.5 下的全新离线安装。控制台与模块双入口共通过 96 项检查。v1.0.8 不含个人事前设计和独立合成入口。

从可信渠道独立取得并核对 ZIP SHA-256 `56d25afb50e8c38c37e02d4566d458f648510272f29106d2f850372a905a7c89` 与来源提交 `10d1236e074c56f272d44f3a85dd066fad6de3c6`。来源映射未签名，包内 SHA256SUMS.txt 只能检测损坏。原包的候选说明与 `qualification=NOT_RUN` 记录构建时状态，实际安装资格以发行页绑定同一 ZIP 的外部记录为准。

## 从空目录安装

准备 Windows 11 amd64、可信的 CPython 3.11.9 x64 与 PowerShell 7.4。无需 Git、Java、数据库、构建工具或全局 NumPy。不要使用管理员权限。打开无配置文件的新 PowerShell，在空目录中先执行下段，提示时输入路径（不带外层引号）和从可信渠道独立保存的摘要。只对可信且完整匹配的资产继续。失败即停，保留现场，勿覆盖、换源或在线补包。

<!-- offline:archive -->
```powershell
$ErrorActionPreference = 'Stop'
$Zip = (Resolve-Path -LiteralPath (Read-Host 'ZIP 绝对路径')).Path
$Expected = (Read-Host '独立保存的 SHA-256').Trim()
if ($Expected -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash -LiteralPath $Zip).Hash -ine $Expected) { throw 'ZIP 摘要错误' }
if (Get-ChildItem -Force) { throw '请选择空目录' }
Expand-Archive -LiteralPath $Zip -DestinationPath ./bundle
```

若已在可信环境完成上述核验和解压，直接在含 bundle 的目录继续。使用解释器的实际完整路径，不依赖 py 启动器。保留此父目录和 venv 的位置。安装日志和两个帮助回执写到 setup。

<!-- offline:install -->
```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$BasePython = (Resolve-Path -LiteralPath (Read-Host 'CPython 3.11.9 的 python.exe 绝对路径')).Path
$Root = $PWD.Path
$Venv = Join-Path $Root 'venv'
if ((Test-Path -LiteralPath $Venv) -or (Test-Path ./setup)) { throw '目标已存在' }
$null = New-Item -ItemType Directory -Path ./setup
$env:PYTHONHOME = $env:PYTHONPATH = $null
$env:PYTHONNOUSERSITE = '1'
$env:PIP_CONFIG_FILE = 'nul'
$env:PIP_DISABLE_PIP_VERSION_CHECK = '1'
function Invoke-Setup([string]$Step, [string]$Exe, [string[]]$Options) {
    $file = Join-Path $Root "setup/$Step"
    & $Exe @Options 1> "$file.out" 2> "$file.err"
    $rc = $LASTEXITCODE
    Set-Content "$file.code" $rc -Encoding utf8NoBOM
    if ($rc -ne 0) { throw "$Step 失败，请查看 $file.err" }
    Get-Content -Raw "$file.out" -Encoding utf8
}
Invoke-Setup version $BasePython @('-I','-c','import sys; print(sys.version); sys.exit(sys.version_info[:3] != (3,11,9) or sys.maxsize <= 2**32)')
Invoke-Setup create $BasePython @('-I','-m','venv',$Venv)
$Python = (Resolve-Path -LiteralPath "$Venv/Scripts/python.exe").Path
Invoke-Setup initial $Python @('-I','-m','pip','--isolated','list','--format=json','--disable-pip-version-check')
Push-Location -LiteralPath ./bundle
try {
    Invoke-Setup install $Python @('-I','-m','pip','--isolated','install','--no-index','--no-cache-dir','--only-binary=:all:','--find-links','.\wheelhouse','--require-hashes','-r','.\requirements.lock')
} finally { Pop-Location }
Invoke-Setup check $Python @('-I','-m','pip','check')
$Console = (Resolve-Path -LiteralPath "$Venv/Scripts/nq-research.exe").Path
Invoke-Setup imports $Python @('-I','-c','import sys,nq_research,numpy; print(sys.prefix,sys.base_prefix,nq_research.__file__,numpy.__file__,numpy.__version__)')
$help1 = Invoke-Setup console $Console @('workbench','--help')
$help2 = Invoke-Setup module $Python @('-I','-m','nq_research','workbench','--help')
foreach ($raw in $help1,$help2) {
    $h = $raw | ConvertFrom-Json
    if ($h.schemaVersion -cne 'workbench-response.v1' -or $h.status -cne 'HELP') { throw '帮助响应异常' }
    $h.result.usage
}
```

检查两包均从新 venv 的 Lib/site-packages 导入，NumPy 为 2.3.5。安装只读取本包的两只 Wheel 和 requirements.lock。勿执行 source 下的开发安装命令。NumPy 及数值库的许可证随 Wheel 提供。项目许可和声明在根目录 LICENSE、DISCLAIMER.md、THIRD_PARTY_NOTICES.md。dependencies.json 保留构建工具版本，清单 contracts 和 workbenchContracts 分别绑定因子与工作台合同。

## 个人假设与独立演练

打开 bundle/source/research/py/README.md，从“使用已安装的环境”开始。选择一个新目录保存假设和结果，再做 IID、Constant、Overlap 三次独立演练。无需历史注册或暴露资料。退出码 3、4 仍须按示例关闭并验真。另存摘要，次日重新定位同一环境，只运行复核段。仅已注册语料路径需要真实归档、清单摘要和两份暴露原件。安装和统计结果均不授权交易或打开评价窗。

## Frozen V2 与因子研究

在 NQ 原 research 页选择自己的已冻结 V2 Dataset。支持 OKX SPOT BTC/ETH 1h、721～4320根，导出最多8MiB。目录可选不代表已冻结 V2；未冻结或 V1 输入先沿原研究/回测配置流程显式准备，不由下载自动冻结或补采。

成功下载后，页面按原 Dataset/Version 显示专属文件名、研究子目录和命令。在含 venv 的父目录新建该研究子目录，将下载输入移入，在该父目录重新解析下例的解释器路径并使用页面参数。不要从源码 checkout 安装正式运行环境；复用上面已安装的独立 `venv`。

以下仅为手工路径示例，实际文件名和固定 UTC 时间使用页面所示原导出身份：

```powershell
$Python = (Resolve-Path -LiteralPath ./venv/Scripts/python.exe).Path
& $Python -I -m nq_research --frozen-input .\my-research\frozen-input.json --factor-output .\my-research\factor-repeat-a.json --factor-window 24 --horizon-bars 6 --seed 42 --bootstrap-repetitions 200 --created-at '<替换为原导出frozenAt或不早于它的固定UTC时间>'
if ($LASTEXITCODE -ne 0) { throw '因子研究失败' }
```

也可执行 `& (Resolve-Path -LiteralPath ./venv/Scripts/nq-research.exe).Path` 加相同参数。页面从真实 frozenAt 建议固定时间，不在未知时伪造；需保留该时间的完整精度。省略 `--created-at` 时统计仍确定，但生成时间、Artifact ID/checksum 会变化。固定输入/参数/seed/时间和 NumPy 运行时后重复到另一个输出名，并比较完整文件 SHA256。不同 Dataset/Version 分目录；CLI 仍可覆盖已有输出，页面示例先用 Test-Path 拒绝覆盖，不能把相同输出名当成另一份独立研究。

保留输入、参数、固定时间、数值运行时、manifest 和 Artifact。随后在同一 NQ 页面选择本地 Artifact，Java 验证身份/摘要/格式并只读预览，不持久化该文件。请人工在研究材料中记录原观察/版本、Artifact ID/checksum、本地路径和局限；不会建立自动策略关联。

合同为 frozen-research-export.v1 → factor-research-1.0.0 / 三因子版本1.0.0 / PURGED_CHRONOLOGICAL_PEARSON_MOVING_BLOCK_V1 → python-factor-research-artifact.v1；产品/Wheel 版本更新不改变这些数学合同。source/research/py/fixtures 的共享721根向量是合成受控兼容样本，不是用户真实市场研究。

CLI 仅处理本地文件，无网络、数据库、凭据、Java subprocess 或交易权限。浏览器认证下载/预览仍需要访问自己的 Self-Hosted 服务；Java 安装和原研究/SIM能力不需要安装 Companion。统计仅为探索诊断，不证明长期盈利或可交易优势；回放可用时间是假设，Java摘要校验不认证科学结论。LIVE=DISABLED，Kill Switch=ENGAGED。
