"""显式运行的 Windows 离线安装资格驱动，普通单测发现不会触发安装。"""
from __future__ import annotations

import argparse
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import python_companion as companion
from release_source import canonical, sha

MANIFEST = "f467d6ce999462a6de2ecb7f1c2dcd7e11fa076155f38aa1d8e5001c9959d7f6"
CORPUS = "80d7f80391301394fea2a2e5909e1d94b6ce0e3e5f9721cd1a5d0cea8c82a04a"
SLICES = {
    "BTC-USDT": "22b6b98db6265ff1b46eba19fa482b3a7a37e0af8f8e05a98deda0ccf2e7c299",
    "ETH-USDT": "c415ef0b97cbd981fba2e84aebf95ac91e2c4bad0aaa3e0e04f1f5e3813168c9",
}
REFERENCE = "ed01d9e90778dfcdc641bb0dd11351146805b66457b015c46e3b012e9986fc1f"
# 日历校验与合成案例共用协议操作名，按 CLI 的命令组、动词两段传参。
PROTOCOL_PREPARE = tuple("protocol_prepare".split("_"))
PROTOCOL_FREEZE = tuple("protocol_freeze".split("_"))
CASES = {"iid": ("FEASIBLE", 0), "constant": ("INSUFFICIENT_EVIDENCE", 3),
         "overlap": ("METHOD_NOT_APPLICABLE", 4)}
LEGACY = """symbol,interval,open_time,close_time,open,high,low,close,volume
BTC-USDT,1h,2024-01-01T00:00:00Z,2024-01-01T00:59:59Z,10,12,9,11,1
BTC-USDT,1h,2024-01-01T01:00:00Z,2024-01-01T01:59:59Z,11,13,10,12,2
"""


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def doc(path):
    return companion.read_json(path.read_bytes())


def save(path, value):
    with path.open("xb") as stream:
        stream.write(canonical(value) + b"\n")


def snapshot(root):
    check(root.is_dir(), f"MISSING_DIRECTORY: {root.name}")
    result = {}
    total = 0
    for path in root.rglob("*"):
        check(not path.is_symlink() and not getattr(path.stat(), "st_file_attributes", 0) & 0x400, "LINK")
        if path.is_file():
            size = path.stat().st_size
            total += size
            check(size <= companion.source.MAX_FILE and total <= companion.MAX_ASSET and len(result) < 2048,
                  "INPUT_LIMIT")
            result[path.relative_to(root).as_posix()] = sha(path.read_bytes())
    return result


def compare_results(left, right, path="", differences=None):
    # 仅允许连续十进制量有浮点差异。身份、整数、布尔、空值和集合形状必须严格一致。
    if differences is None:
        differences = []
    check(type(left) is type(right), "TYPE " + path)
    if isinstance(left, dict):
        check(left.keys() == right.keys(), "FIELDS " + path)
        for key in left:
            compare_results(left[key], right[key], path + "/" + key, differences)
    elif isinstance(left, list):
        check(len(left) == len(right), "COUNT " + path)
        for index, (a, b) in enumerate(zip(left, right, strict=True)):
            compare_results(a, b, path + "/" + str(index), differences)
    elif left != right:
        numeric = r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?"
        check(isinstance(left, str) and re.fullmatch(numeric, left) and re.fullmatch(numeric, right)
              and ("/series/" in path or "/bootstrap/bounds/" in path or "/capacity/" in path),
              "SEMANTIC " + path)
        a, b = Decimal(left), Decimal(right)
        check(abs(a-b) <= Decimal("1e-10") * max(1, abs(a), abs(b)), "TOLERANCE " + path)
        differences.append(dict(path=path, accepted=left, installed=right))
    return differences


def unpack(args, bundle, receipt):
    # 外部给定的提交和 ZIP 摘要是信任锚。先验证全部成员再落盘，不执行随包源码。
    identity, files = companion.plan(args.repo, args.commit)
    check(args.zip.stat().st_size <= companion.MAX_ASSET and sha(args.zip.read_bytes()) == args.sha256, "ZIP_HASH")
    with zipfile.ZipFile(args.zip) as z:
        names = companion.archive_files(z)
        check(len(names) == len(z.infolist()), "UNEXPECTED_DIRECTORY")
        data = {name: z.read(name) for name in names}
    manifest = companion.read_json(data["companion-manifest.json"])
    lock = companion.read_json(files[companion.LOCK])
    check(data["dependencies.json"] == files[companion.LOCK], "DEPENDENCIES")
    check(data["source.json"] == data["source/"+companion.IDENTITY] == canonical(identity)+b"\n", "PROJECTION")
    for key in ("sourceCommit", "sourceTree", "sourceHash", "productVersion", "companionVersion"):
        check(manifest[key] == identity[key], key)
    check(manifest["sourceManifestSha256"] == identity["manifestSha256"]
          and manifest["dependencyManifestSha256"] == sha(files[companion.LOCK])
          and manifest["target"] == lock["target"] and manifest["qualification"] == "NOT_RUN"
          and manifest["provenance"] == "UNSIGNED_RELEASE_SOURCE_MAPPING", "MAPPING")
    check(manifest["contracts"] == companion.CONTRACTS and
          manifest["workbenchContracts"] == companion.workbench_contracts(files), "CONTRACTS")
    for name, raw in files.items():
        check(data["source/"+name] == raw, "SOURCE " + name)
    docs = {"LICENSE", "DISCLAIMER.md", "THIRD_PARTY_NOTICES.md", "INSTALL.md"}
    for name in docs:
        check(data[name] == files["research/py/INSTALL.md" if name == "INSTALL.md" else name], name)
    own = companion.source.safe_path(manifest["pythonArtifact"])
    runtime = lock["runtime"][0]
    expected = docs | {"requirements.lock", "dependencies.json", "source.json", "source/"+companion.IDENTITY,
                       "wheelhouse/"+own, "wheelhouse/"+runtime["filename"]} | {"source/"+p for p in files}
    check(set(names) == expected | {"companion-manifest.json", "SHA256SUMS.txt"}, "BUNDLE_FILES")
    hashes = {p: sha(v) for p, v in data.items()}
    inventory = [dict(path=p, sha256=hashes[p], bytes=len(data[p])) for p in sorted(expected)]
    check(sorted(manifest["files"], key=lambda r: r["path"]) == inventory, "MANIFEST_INVENTORY")
    lines = [hashes[p]+"  "+p for p in names if p != "SHA256SUMS.txt"]
    check(sorted(data["SHA256SUMS.txt"].decode().splitlines()) == sorted(lines), "SHA256SUMS")
    wheel_hash = hashes["wheelhouse/"+own]
    requirements = (f'nexus-quant-research=={identity["companionVersion"]} --hash=sha256:{wheel_hash}\n'
                    f'numpy=={runtime["version"]} --hash=sha256:{runtime["sha256"]}\n')
    check(manifest["pythonArtifactSha256"] == wheel_hash and data["requirements.lock"] == requirements.encode(),
          "WHEEL_OR_LOCK")
    for name, raw in data.items():
        path = bundle/name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
    companion.dependencies(lock, bundle/"wheelhouse")
    production = companion.verify_wheel(bundle/"wheelhouse"/own, files, lock)
    receipt.update(targetRelease="v"+identity["productVersion"], companionVersion=identity["companionVersion"],
                   archiveSha256=args.sha256, bundleHashes=hashes, sourceHash=identity["sourceHash"],
                   sourceTree=identity["sourceTree"], workbenchContracts=manifest["workbenchContracts"],
                   wheelMembers=production, checksumsVerified=len(lines))
    return identity, production, lock


# 只观察已安装模块的文件操作。切片要求无缓冲并逐次记录偏移，统计和复算禁止打开行情。
TRACE = r"""
import json, pathlib, runpy, sys
from pathlib import Path
archive, log, allowed = sys.argv[1:4]
sys.argv = sys.argv[4:]
archive = Path(archive)
reads, opens = [], []
def audit(event, args):
    if event == 'socket.connect':
        raise PermissionError('NETWORK')
    if event == 'open' and isinstance(args[0], str):
        path = Path(args[0]).absolute()
        if path.is_relative_to(archive):
            opens.append(str(path))
            if not allowed or path != Path(allowed):
                raise PermissionError('MARKET_READ')
sys.addaudithook(audit)
original = Path.open
class Observed:
    def __init__(self, stream):
        self.stream = stream
    def __enter__(self):
        return self
    def __exit__(self, *args):
        self.stream.close()
    def tell(self):
        return self.stream.tell()
    def seek(self, offset):
        return self.stream.seek(offset)
    def read(self, size):
        start = self.tell()
        data = self.stream.read(size)
        reads.append([start, size, len(data)])
        return data
def observe(path, *args, **kw):
    if allowed and path == Path(allowed):
        if kw.get("buffering") != 0:
            raise ValueError("BUFFERING")
        return Observed(original(path, *args, **kw))
    return original(path, *args, **kw)
Path.open = observe
try:
    runpy.run_module('nq_research', run_name='__main__')
finally:
    with original(Path(log), "x", encoding="utf8") as stream:
        json.dump(dict(opens=opens, reads=reads), stream)
"""

PROBE = r"""
import json, platform, sys, sysconfig
from pathlib import Path
from importlib import metadata
import numpy, nq_research
from nq_research.workbench.evidence import implementation_id
dist = metadata.distribution("nexus-quant-research")
print(json.dumps(dict(python=platform.python_version(), implementation=platform.python_implementation(),
    windows=list(sys.getwindowsversion()[:3]), workstation=sys.getwindowsversion().product_type,
    machine=platform.machine(), abi=sysconfig.get_platform(), bits=sys.maxsize.bit_length()+1,
    numpy=numpy.__version__, numpyFile=numpy.__file__,
    prefix=sys.prefix, base=sys.base_prefix, site=sysconfig.get_path('purelib'), path=sys.path,
    package=nq_research.__file__, version=dist.version, implementationSha256=implementation_id(),
    tools={k:metadata.version(k) for k in ('pip','setuptools','wheel')},
    entries=[[e.group,e.name,e.value] for e in dist.entry_points])))
"""


class Qualification:
    def __init__(self, args):
        self.args = args
        self.root = args.output
        self.bundle = self.root/"bundle"
        self.logs = self.root/"receipts"
        self.logs.mkdir()
        # Windows 的 platform.machine() 依赖这两个架构变量，另用解释器平台标签核对实际 ABI。
        self.env = {k: v for k, v in os.environ.items() if k.upper() in {
            "PROCESSOR_ARCHITECTURE", "PROCESSOR_ARCHITEW6432",
            "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "APPDATA"}}
        self.env.update(PYTHONNOUSERSITE="1", PYTHONUTF8="1", PIP_CONFIG_FILE=os.devnull,
                        PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
                        PATH=str(Path(os.environ["SystemRoot"])/"System32"))
        self.venv = self.root/"installed-environment"
        self.python = self.venv/"Scripts/python.exe"
        self.console = [self.venv/"Scripts/nq-research.exe"]
        self.module = [self.python, "-I", "-B", "-m", "nq_research"]
        self.registration = self.root/"registration-a"
        self.receipt = dict(status="BLOCKED", stage="input", commit=args.commit, commands=[],
                            provenance="UNPUBLISHED_RELEASE_CANDIDATE", targetRelease=None)
        self.seq = 0

    def run(self, command, code=0):
        self.seq += 1
        name = f"{self.seq:03d}"
        cmd = list(map(str, command))
        entry = dict(id=name, stage=self.receipt["stage"], argv=cmd, expected=code)
        self.receipt["commands"].append(entry)
        with (self.logs/(name+".out")).open("xb") as out, (self.logs/(name+".err")).open("xb") as err:
            proc = subprocess.run(cmd, cwd=self.root, env=self.env, stdin=subprocess.DEVNULL,
                                  stdout=out, stderr=err, timeout=180)
        entry["exit"] = proc.returncode
        check(proc.returncode == code, f"COMMAND {name} EXIT {proc.returncode}")
        return (self.logs/(name+".out")).read_bytes()

    def wb(self, *argv, code=0, entry=None, trace=False, allowed=None):
        command = entry or self.module
        if trace:
            log = self.logs/f"{self.seq+1:03d}.reads.json"
            command = [self.python, "-I", "-B", "-c", TRACE, self.args.corpus, log, allowed or "", "nq-research"]
        result = json.loads(self.run([*command, "workbench", *argv], code))
        check(result["schemaVersion"] == companion.WORKBENCH["cliResponse"], "CLI_SCHEMA")
        if trace:
            self.last_trace = doc(log)
            check(list(map(Path, self.last_trace["opens"])) == ([allowed] if allowed else []), "FILE_READS")
        return result

    def install(self, identity, production, lock):
        tools = self.args.tools.read_text(encoding="ascii").splitlines()
        check(len(tools) == len(lock["buildTools"]) and all(
            sum(bool(re.fullmatch(re.escape(f"{name}=={version}") + r" --hash=sha256:[0-9a-f]{64}", line))
                for line in tools) == 1 for name, version in lock["buildTools"].items()), "BUILD_TOOL_LOCK")
        self.run([self.args.python, "-I", "-B", "-m", "venv", self.venv])
        pip = [self.python, "-I", "-m", "pip", "--isolated"]
        options = ["install", "--no-index", "--no-cache-dir", "--only-binary=:all:", "--require-hashes"]
        self.run([*pip, *options, "--find-links", self.args.tools.parent/"wheelhouse", "-r", self.args.tools])
        self.run([self.python, "-I", "-c",
                  "import importlib.util as u; raise SystemExit(any(u.find_spec(p) for p in ('numpy','nq_research')))"])
        self.run([*pip, *options, "--find-links", self.bundle/"wheelhouse", "-r", self.bundle/"requirements.lock"])
        self.run([*pip, "check"])
        probe = json.loads(self.run([self.python, "-I", "-B", "-c", PROBE]))
        self.receipt["installed"] = probe
        site = self.venv/"Lib/site-packages"
        check(Path(probe["prefix"]) == self.venv != Path(probe["base"]) and Path(probe["site"]) == site
              and Path(probe["package"]) == site/"nq_research/__init__.py"
              and Path(probe["numpyFile"]).is_relative_to(site)
              and all(not Path(p).is_relative_to(x) for p in probe["path"] for x in (self.bundle, self.args.repo)),
              "IMPORT_ORIGIN")
        check(probe["python"] == "3.11.9" and probe["implementation"] == "CPython" and probe["machine"] == "AMD64"
              and probe["abi"] == "win-amd64" and probe["bits"] == 64
              and probe["windows"][2] >= 22000 and probe["workstation"] == 1
              and probe["numpy"] == "2.3.5" and probe["tools"] == lock["buildTools"]
              and probe["version"] == identity["companionVersion"]
              and probe["entries"] == [["console_scripts", "nq-research", "nq_research.cli:main"]], "TARGET")
        installed = {p.relative_to(site).as_posix(): sha(p.read_bytes()) for p in (site/"nq_research").rglob("*")
                     if p.is_file() and not (p.suffix == ".pyc" and p.parent.name == "__pycache__")}
        check(installed == production, "SITE_PACKAGES_MISMATCH")
        self.receipt["installedMembers"] = installed
        for entry in (self.console, self.module):
            check(self.wb("--help", entry=entry)["status"] == "HELP", "WORKBENCH_HELP")

    def register(self):
        corpus = self.args.corpus
        source = corpus/"data-manifest.json"
        check(sha(source.read_bytes()) == MANIFEST and len(list((corpus/"raw").iterdir())) == 534, "ARCHIVE")
        for side, entry in zip("ab", (self.console, self.module)):
            dest = self.root/("registration-"+side)
            result = self.wb("corpus", "verify", "--manifest", source, "--expect-sha256", MANIFEST,
                             "--out", dest, entry=entry)["result"]
            check((result["corpusId"], result["totalBars"], result["barsPerSymbol"], result["clientCalls"],
                   result["successfulPages"], result["failedCalls"]) == (CORPUS, 52608, 26304, 178, 176, 2),
                  "CORPUS_TOTALS")
            check(doc(dest/"registration.json")["corpusVersion"] == "okx-spot-hourly-offline.20261209.v1", "VERSION")
        check(snapshot(self.registration) == snapshot(self.root/"registration-b"), "UNSTABLE_REGISTRATION")
        quality = doc(self.registration/"quality.json")["symbols"]
        for symbol in SLICES:
            q = quality[symbol]
            check(q["bars"] == q["unique"] == 26304 and q["pages"] == 88 and
                  all(q[k] == 0 for k in ("missing", "duplicate", "invalid", "unclosed", "unexpected")), "QUALITY")
        attempts = doc(self.registration/"pages.json")["attempts"]
        failed = [a for a in attempts if a["error"]]
        check([(a["symbol"], a["page"], a["attempt"]) for a in failed] ==
              [("BTC-USDT", 66, 1), ("BTC-USDT", 79, 1)], "FAILURE_HISTORY")
        for a in failed:
            check(any(b["symbol"] == a["symbol"] and b["page"] == a["page"] and b["attempt"] == 2
                      and not b["error"] and b["count"] > 0 for b in attempts), "RECOVERY")
        collision = self.root/"collision"
        collision.mkdir()
        changed = source.read_bytes()+b"\n"
        (collision/source.name).write_bytes(changed)
        # 输出在语料目录内时只读保护先行，版本冲突必须使用独立的输出路径验证。
        for dest, reason in ((collision/"rejected", "READ_ONLY_ARCHIVE"),
                             (self.root/"rejected-registration", "VERSION_CONFLICT")):
            bad = self.wb("corpus", "verify", "--manifest", collision/source.name, "--expect-sha256", sha(changed),
                          "--out", dest, code=1)
            check(bad["reasonCodes"] == [reason] and not dest.exists(), reason)
        self.receipt["registration"] = result

    def init(self, ws):
        self.wb("workspace", "init", "--workspace", ws, "--registration", self.registration/"registration.json",
                "--exposure", self.args.corpus/"exposure-register.json", "--exposure", self.args.exposure)
        check(doc(ws/"workspace.json")["exposureRegisterSha256"] ==
              "84ef9c064d38780143420a2165d580eb117c8a6a19b08ce5c2c620dcaa52649d", "EXPOSURE")

    def slices(self):
        ws = self.root/"data-validation-workspace"
        self.init(ws)
        self.wb(*PROTOCOL_PREPARE, "--workspace", ws, "--template", "daily-paired")
        path = ws/"draft.json"
        draft = doc(path)
        draft.update(hypothesis="Calendar integrity only", primaryEndpoint="No economic labels",
                     stopCondition="Stop after byte verification", warmupDays=31, seed=20261209,
                     exploration=["2023-12-02", "2024-12-03"],
                     costAssumptions=dict(feeBps="10", slippageBps="10"),
                     design=dict(minimumEffect="1", alternative="4", sigmaFloor="20", assumedSigma="20",
                                 assumedDesignEffect="1", alpha="0.05", power="0.9"),
                     budget=dict(familyId="calendar-only", comparisons=2, maxAttempts=1))
        path.write_bytes(canonical(draft))
        bad = self.wb(*PROTOCOL_FREEZE, "--workspace", ws, code=1, trace=True)
        check(bad["reasonCodes"] == ["SEALED_WINDOW"] and not list((ws/"frozen").iterdir()), "WINDOW")
        draft["exploration"][1] = "2024-12-02"
        path.write_bytes(canonical(draft))
        self.wb(*PROTOCOL_FREEZE, "--workspace", ws, trace=True)
        self.receipt["slices"] = {}
        for symbol, expected in SLICES.items():
            allowed = self.args.corpus/"normalized"/(symbol+".csv")
            self.wb("corpus", "slice", "--workspace", ws, "--symbol", symbol, trace=True, allowed=allowed)
            days = doc(self.registration/"day-index.json")[symbol]
            data = (ws/"inputs"/symbol/"bars.csv").read_bytes()
            calendar = doc(ws/"inputs"/symbol/"calendar.json")
            check(sha(data) == expected == calendar["csvSha256"] and len(data.splitlines()) == 8785
                  and calendar["utcHalfOpen"] == draft["exploration"] and calendar["eligibleDays"] == 333
                  and calendar["firstDecisionMs"] == 1704240000000 and calendar["lastLabelEndMs"] == 1733014800000,
                  "SLICE")
            check([c["status"] for c in calendar["calendar"]] ==
                  ["WARMUP_OR_PRECEDING_CLOSE"]*32 + ["PAIR"]*333 + ["EXIT_OUTSIDE_SLICE"], "CALENDAR")
            ranges = [[0, days[0]["offset"], days[0]["offset"]]]
            for d in days[:366]:
                offset, length = d["offset"], d["length"]
                check(sha(data[offset:offset+length]) == d["sha256"], "DAY_HASH")
                ranges.append([offset, length, length])
            check(ranges == self.last_trace["reads"] and len(data) == days[366]["offset"], "READ_BOUNDARY")
            self.receipt["slices"][symbol] = dict(sha256=expected, endExclusive=len(data), days=366,
                                                  eligibleDays=333, lastLabelEndMs=calendar["lastLabelEndMs"])
        check(self.wb("evidence", "verify", "--workspace", ws, trace=True)["result"]["operations"] == 5, "VERIFY")

    def synthetic(self, case, status, code):
        ws = self.root/case
        old = self.args.reference/case
        self.init(ws)
        def invoke(group, action, *args, code=0, root=ws):
            return self.wb(group, action, "--workspace", root, *args, trace=True, code=code)
        invoke(*PROTOCOL_PREPARE, "--example", case)
        pid = invoke(*PROTOCOL_FREEZE)["result"]["protocolId"]
        p = doc(ws/"draft.json")
        check(p == doc(old/"draft.json") and sha(canonical(p)) == pid and p["seed"] == 20261209
              and p["symbols"] == ["SYN_A", "SYN_B"] and p["sourceKind"] == "SYNTHETIC_ONLY", "PROTOCOL")
        check(invoke("design", "requirements")["status"] == "DESIGN_READY", "PRE_DATA")
        check(invoke("design", "feasibility", "--example", case, code=code)["status"] == status, "OBSERVED")
        invoke("disposition", "record", "--decision", "CLOSE_SYNTHETIC")
        final = doc(ws/"dispositions/final/disposition.json")
        check(final["decision"] == "CLOSE_SYNTHETIC" and final["status"] == status
              and final["tradingAuthorization"] is False, "DISPOSITION")
        before = snapshot(ws)
        normal = invoke("evidence", "verify")["result"]
        actual = invoke("evidence", "verify", "--recompute")["result"]
        check(normal["verification"] == "BYTE_AND_REFERENCE_CLOSURE" and actual["operations"] == 6
              and actual["verification"] == "SYNTHETIC_RECOMPUTED"
              and actual["evidenceHeadSha256"] == normal["evidenceHeadSha256"], "RECOMPUTE")
        retry = invoke("design", "feasibility", "--example", case, code=1)
        check(retry["reasonCodes"] == ["WORKSPACE_CLOSED"] and snapshot(ws) == before, "TERMINAL")
        invoke("evidence", "verify", root=old)
        check(invoke("evidence", "verify", "--recompute", root=old, code=1)["status"] ==
              "REPLAY_UNAVAILABLE", "STRICT_RUNTIME")
        audit = doc(self.args.reference/(case+"-receipts")/"audit.json")
        check(audit["steps"][4]["exit"] == code and audit["steps"][4]["status"] == status, "REFERENCE_STATUS")
        summary = dict(protocolId=pid, status=status, exit=code, disposition=final["decision"], marketReads=0,
                       evidenceHead=actual["evidenceHeadSha256"], strictHistoricalReplay="REPLAY_UNAVAILABLE",
                       recomputation=actual["verification"], comparisons={})
        for slot, mode in enumerate(("requirements", "feasibility")):
            target, reference = ws/"runs"/mode, old/"runs"/mode
            request, previous = doc(target/"request.json"), doc(reference/"request.json")
            check(request["runtime"] == {"python": "3.11.9", "numpy": "2.3.5"}
                  and previous["runtime"] == {"python": "3.14.2", "numpy": "2.3.5"}
                  and request["implementationSha256"] == self.receipt["installed"]["implementationSha256"]
                  and request["marketRowsReadForStatistics"] == 0 and request["attempt"] == slot
                  and request["budget"] == p["budget"], "REQUEST")
            if slot:
                for filename in ("source.json", "pairs.csv"):
                    check((target/filename).read_bytes() == (reference/filename).read_bytes(), "SAMPLE")
            a, b = reference/"result.json", target/"result.json"
            differences = compare_results(doc(a), doc(b))
            summary["comparisons"][mode] = dict(reference=sha(a.read_bytes()), installed=sha(b.read_bytes()),
                                                 continuousDifferences=differences)
        save(self.root/"cross-runtime"/(case+".json"), summary)
        self.receipt[case] = summary

    def legacy(self):
        folder = self.root/"legacy-regression"
        folder.mkdir()
        csv_path = folder/"legacy.csv"
        # 历史 Windows 向量按 CRLF 原始字节计算身份，LF 向量另行断言，禁止归一化产品输入。
        csv_path.write_bytes(LEGACY.replace("\n", "\r\n").encode())
        lf_path = folder/"legacy-lf.csv"
        lf_path.write_bytes(LEGACY.encode())
        fixtures = self.bundle/"source/research/py/fixtures"
        golden = doc(fixtures/"java-factor-artifact.json")
        frozen = fixtures/"java-frozen-v2.json"
        f = golden["factors"][0]
        stats = f["statistics"]
        bootstrap = stats["bootstrap"]
        factor = ["--factor-window", f["parameters"]["window"], "--horizon-bars", stats["horizonBars"],
                  "--seed", bootstrap["seed"], "--bootstrap-repetitions", bootstrap["repetitions"],
                  "--created-at", golden["generatedAt"]]
        invalid = self.invalid_exports(folder, frozen)
        for name, entry in (("console", self.console), ("module", self.module)):
            check(b"usage: nq-research" in self.run(entry), "HELP")
            args = [*entry, "--bars-csv", csv_path, "--created-at", "2026-10-30T23:59:59Z"]
            base = json.loads(self.run(args))
            check(base["dataset_id"] == "ds_29b8b324a9fdc1a5" and base["experiment_id"] == "exp_23369c4c682de7b5"
                  and base["dataset_manifest"]["checksum"] == sha(csv_path.read_bytes())
                  and base["bar_count"] == 2, "CSV_BASE")
            lf = json.loads(self.run([*entry, "--bars-csv", lf_path, "--created-at", args[-1]]))
            check(lf["dataset_id"] == "ds_84ef3819c43222cf" and lf["experiment_id"] == "exp_59ec9bb5327a4e3b"
                  and lf["dataset_manifest"]["checksum"] == sha(lf_path.read_bytes())
                  and lf["evaluation"] == base["evaluation"], "CSV_LF")
            options = [*args, "--notes", "workbench", "--parameter", "size=3"]
            value = json.loads(self.run(options))
            meta = value["experiment_metadata"]
            check(value["dataset_id"] == "ds_29b8b324a9fdc1a5" and value["experiment_id"] == "exp_4900b7f8b4e0ecd9"
                  and meta["parameters_hash"] == "params_1187f385e20463a0" and meta["notes"] == ["workbench"]
                  and meta["created_at"] == args[-1] and all(value["evaluation"][k] == "NOT_AVAILABLE"
                  for k in ("annualized_return", "win_rate", "profit_factor", "exposure", "turnover")), "CSV")
            check(b"NexusQuant Research Run Summary" in self.run([*options, "--summary-format", "text"]), "TEXT")
            check(not self.run([*entry, "--bars-csv", folder/"missing.csv"], 1), "INVALID_CSV")
            target = folder/(name+".json")
            command = [*entry, "--frozen-input", frozen, "--factor-output", target, *factor]
            summary = json.loads(self.run(command))
            first = target.read_bytes()
            check(doc(target) == golden and summary["checksum"] == golden["checksum"], "GOLDEN_ARTIFACT")
            target.write_bytes(b"replace")
            check(json.loads(self.run(command)) == summary and target.read_bytes() == first, "REPLACE")
            for bad, reason in invalid.items():
                out = bad if bad.name == "same.json" else folder/"unexpected.json"
                original = sha(bad.read_bytes())
                self.run([*entry, "--frozen-input", bad, "--factor-output", out], 1)
                check(reason in (self.logs/f"{self.seq:03d}.err").read_bytes() and sha(bad.read_bytes()) == original
                      and (bad == out or not out.exists()), "NEGATIVE "+bad.name)
        check((folder/"console.json").read_bytes() == (folder/"module.json").read_bytes(), "ENTRY_PARITY")
        self.receipt["legacy"] = dict(datasetId=value["dataset_id"], experimentId=value["experiment_id"],
                                      checksum=golden["checksum"], artifactSha256=sha(first), options=factor)

    @staticmethod
    def invalid_exports(folder, frozen):
        bad = {folder/"same.json": b"Output must not overwrite", folder/"limit.json": b"RESEARCH_EXPORT_BYTE_LIMIT_EXCEEDED",
               folder/"chunks.json": b"CHUNK_COVERAGE_INVALID", folder/"chunk.json": b"CHUNK_IDENTITY_MISMATCH",
               folder/"source.json": b"SOURCE_DIGEST_MISMATCH", folder/"bars.json": b"DATASET_SCOPE_INVALID"}
        (folder/"same.json").write_bytes(frozen.read_bytes())
        (folder/"limit.json").write_bytes(b" "*(8*1024*1024+1))
        for key in ("chunks", "chunk", "source", "bars"):
            value = doc(frozen)
            manifest = json.loads(value["manifestJson"])
            if key == "chunks":
                value["chunkJson"].pop()
            elif key == "chunk":
                value["chunkJson"][0] += " "
            else:
                dataset = value["dataset"]
                ref = dataset["frozenInput"]
                if key == "source":
                    ref["sourceSha256"] = manifest["sourceSha256"] = "0"*64
                else:
                    dataset["barCount"] = manifest["dataset"]["barCount"] = 4321
                value["manifestJson"] = canonical(manifest).decode()
                ref["manifestSha256"] = sha(value["manifestJson"].encode())
            save(folder/(key+".json"), value)
        return bad

    def execute(self):
        args = self.args
        check(args.corpus.is_dir() and args.exposure.is_file(), "CORPUS_OR_EXPOSURE_UNAVAILABLE")
        check(sha(canonical(snapshot(args.reference))) == REFERENCE, "ACCEPTED_REFERENCE")
        before = snapshot(args.corpus)
        save(self.root/"archive-before.json", before)
        self.receipt["stage"] = "bundle"
        identity, production, lock = unpack(args, self.bundle, self.receipt)
        self.receipt["stage"] = "installation"
        self.install(identity, production, lock)
        self.receipt["stage"] = "registration"
        self.register()
        self.receipt["stage"] = "calendar"
        self.slices()
        (self.root/"cross-runtime").mkdir()
        for case, (status, code) in CASES.items():
            self.receipt["stage"] = case
            self.synthetic(case, status, code)
        self.receipt["stage"] = "legacy"
        self.legacy()
        self.receipt["stage"] = "preservation"
        after = snapshot(args.corpus)
        save(self.root/"archive-after.json", after)
        check(before == after and sha(canonical(snapshot(args.reference))) == REFERENCE, "INPUT_CHANGED")
        check(snapshot(self.bundle) == self.receipt["bundleHashes"], "BUNDLE_CHANGED")
        self.receipt.update(status="PASS", stage="complete", archiveFiles=len(before), archiveIdentity=sha(canonical(before)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("zip", "python", "corpus", "exposure", "reference", "tools", "output", "repo"):
        parser.add_argument("--"+name, type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    if args.output.exists() or any(args.output.is_relative_to(p) for p in (args.repo, args.corpus, args.reference,
                                                                          args.exposure.parent)):
        parser.error("FRESH_EXTERNAL_OUTPUT_REQUIRED")
    args.output.mkdir(parents=True)
    test = Qualification(args)
    try:
        test.execute()
    except Exception as exc:
        test.receipt["error"] = f"{type(exc).__name__}: {exc}"
        print(test.receipt["stage"], test.receipt["error"], file=sys.stderr)
        raise
    finally:
        test.receipt["exit"] = 0 if test.receipt["status"] == "PASS" else 1
        save(test.root/"qualification.json", test.receipt)
    print(test.receipt["status"], test.root/"qualification.json")


if __name__ == "__main__":
    main()
