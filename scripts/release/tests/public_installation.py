"""Windows 公共安装验收。控制端验证 Git 和交接包，用户进程只运行包内文档及安装入口。"""
from __future__ import annotations

import argparse
from decimal import Decimal
from email.parser import BytesParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

import test_installed_workbench as old
from test_installed_workbench import canonical, check, companion, doc, save, sha, snapshot

HERE = Path(__file__).resolve().parent
SYN = "SYNTHETIC_ONLY"
ASSUME = "ASSUMPTION_ONLY"
CASES = {"iid": ("FEASIBLE", 0, []), "constant": ("INSUFFICIENT_EVIDENCE", 3, ["ZERO_VARIANCE"]),
         "overlap": ("METHOD_NOT_APPLICABLE", 4, ["UNSUPPORTED_TIME_STRUCTURE"])}
MODES = ("BYTE_AND_REFERENCE_CLOSURE", "SYNTHETIC_RECOMPUTED")
DISTRIBUTION = "nexus-quant-research"
EXPECTED_VERSION = "1.0.9"
PROBE = old.PROBE.replace("('pip','setuptools','wheel')", "('pip','setuptools')")


def checked_archive(path, expected):
    check(path.stat().st_size <= companion.MAX_ASSET, "ZIP_LIMIT")
    check(sha(path.read_bytes()) == expected, "ZIP_HASH")
    with zipfile.ZipFile(path) as z:
        names = companion.archive_files(z)
        check(len(names) == len(z.infolist()) and len(names) == 63, "ZIP_LAYOUT")
        for item in z.infolist():
            check(item.external_attr == 0o100644 << 16 and not item.extra, "ZIP_ATTRIBUTES")
            with z.open(item) as stream:
                check(len(stream.read(item.file_size + 1)) == item.file_size, "ZIP_LENGTH")
    return names


def block(text, label):
    pattern = r"<!-- offline:" + label + r" -->\n```powershell\n(.*?)\n```"
    found = re.findall(pattern, text, re.S)
    check(len(found) == 1, "DOCUMENT_BLOCK " + label)
    return found[0] + "\n"


def files_at(root):
    return {p.relative_to(root).as_posix(): (sha(p.read_bytes()) if p.is_file() else None)
            for p in root.rglob("*")}


def response(raw, code, op, status, expected, reasons, source):
    value = companion.read_json(raw)
    check(value["schemaVersion"] == "workbench-response.v1" and value["operation"] == op
          and value["status"] == status and code == expected and value["sourceKind"] == source
          and value["reasonCodes"] == reasons, f"RESPONSE {op} {value['status']} {value['reasonCodes']}")
    result = value["result"]
    if op == "evidence.verify" or op == "design.verify-preflight":
        check(value["outputs"] == [], "READ_ONLY")
    if code == 1:
        check(value["outputs"] == [] and not result, "FAILURE_OUTPUT")
    return result


def expected(root, cross=False, design=False):
    # 从实际调用参数反向定位回执，不能靠计数、退出码或输出文件名替代命令身份。
    steps = {}
    for effect in ("1", "2"):
        name = "design-" + effect
        if not cross:
            state = ("DESIGN_READY", 0, []) if effect == "1" else (
                "INSUFFICIENT_EVIDENCE", 3, ["CALENDAR_CAPACITY"])
            steps[("design", "preflight", "--input", str(root/(name+".json")), "--out", name)] = (*state, ASSUME)
        else:
            digest = (root/(name+".sha256")).read_text("ascii")
            steps[("design", "verify-preflight", "--file", name+"/preflight.json",
                   "--expect-sha256", digest)] = ("VERIFIED", 0, state_reasons(effect), ASSUME)
    for case, observation in CASES.items():
        ws = ("--workspace", "./" + case)
        if not cross:
            for group, action, status in (("workspace", "init-synthetic", "INITIALIZED"),
                                          ("protocol", "prepare", "PREPARED"), (*old.PROTOCOL_FREEZE, "FROZEN"),
                                          ("design", "requirements", "DESIGN_READY"),
                                          ("design", "feasibility", observation[0]),
                                          ("disposition", "record", "RECORDED")):
                extra = ("--example", case) if action in ("prepare", "feasibility") else ()
                if action == "record":
                    extra = ("--decision", "CLOSE_SYNTHETIC")
                state = observation if action == "feasibility" else (status, 0, [])
                steps[(group, action, *ws, *extra)] = (*state, SYN)
        for suffix in ((), ("--recompute",)):
            steps[("evidence", "verify", *ws, *suffix)] = ("VERIFIED", 0, [], SYN)
    if cross:
        steps = {k: v for k, v in steps.items() if (k[0] == "design") == design}
    return steps


def state_reasons(effect):
    return [] if effect == "1" else ["CALENDAR_CAPACITY"]


def journal(folder, root, entry, cross, design=False):
    todo = expected(root, cross, design)
    results = {}
    commands = []
    for path in sorted(folder.glob("*.json")):
        row = doc(path)
        args = row["arguments"]
        prefix = [*map(str, entry[1:]), "workbench"]
        check(row["executable"] == str(entry[0]) and args[:len(prefix)] == prefix, "WRONG_ENTRY")
        key = tuple(args[len(prefix):])
        check(key in todo, "UNEXPECTED_COMMAND")
        state = todo.pop(key)
        raw = path.with_suffix(".out").read_bytes()
        check(not path.with_suffix(".err").read_bytes(), "STDERR")
        result = response(raw, row["exitCode"], ".".join(key[:2]), *state)
        if result:
            reply = companion.read_json(raw)
            check(reply["hashes"] and all(result[k] == v for k, v in reply["hashes"].items()), "REPLY_HASH")
            if key[1] == "preflight":
                check(reply["outputs"] == ["preflight.json"], "DESIGN_OUTPUT")
            elif key[2] == "--workspace" and key[1] != "verify":
                ws = root/key[3]
                steps = ("init-synthetic", "prepare", old.PROTOCOL_FREEZE[1], "requirements", "feasibility", "record")
                n = steps.index(key[1])+1
                receipt = f"evidence/{n:04}.json"
                check(sorted(reply["outputs"]) == sorted([*doc(ws/receipt)["outputs"], receipt]), "OUTPUTS")
        commands.append(dict(**row, expected=state[1], log=folder.name+"/"+path.stem))
        case = key[3].removeprefix("./") if key[2] == "--workspace" else key[3].split("/")[0]
        if key[1] == "preflight":
            case = key[-1]
        results[case, key[1] if key[-1] != "--recompute" else "strict"] = result
    check(not todo, "INCOMPLETE_MATRIX " + str(list(todo)[:1]))
    return results, commands


def inspect_design(root, results):
    from statistics import NormalDist
    from math import sqrt

    for effect, need, gap in (("1", 467, 0), ("2", 934, 205)):
        name = "design-" + effect
        record = root/name/"preflight.json"
        first = results[name, "preflight"]
        item = doc(record)
        digest = sha(record.read_bytes())
        check(digest == first["preflightSha256"] == (root/(name+".sha256")).read_text("ascii"), "ANCHOR")
        check(results[name, "verify-preflight"] == first and item["result"] ==
              {k: v for k, v in first.items() if k not in ("inputId", "preflightSha256")}, "DESIGN_REPLAY")
        check(item["input"] == doc(root/(name+".json")) and item["input"]["design"]["assumedDesignEffect"] == effect
              and first["tradingAuthorization"] is False and first["reasonCodes"] == state_reasons(effect)
              and first["status"] == ("DESIGN_READY" if gap == 0 else "INSUFFICIENT_EVIDENCE"), "ASSUMPTIONS")
        c = first["capacity"]
        check((c["availableCalendar"], c["requiredEffective"], c["requiredCalendar"], first["calendarShortfall"])
              == (729, 467, need, gap), "DESIGN_CAPACITY")
        normal = NormalDist()
        critical = normal.inv_cdf(.975)
        se = 20 * sqrt(int(effect)/729)
        mde = (critical + normal.inv_cdf(.9)) * se
        for key, reference in (("power", normal.cdf(3/se-critical)), ("mdeDifference", mde),
                               ("mdeEffectLevel", 1+mde)):
            check(abs(float(c[key])-reference) <= 1e-10, key)
    one, two = (doc(root/f"design-{i}.json") for i in (1, 2))
    one["design"]["assumedDesignEffect"] = "2"
    check(one == two, "ONLY_DESIGN_EFFECT")


def inspect_case(root, case, results, again):
    ws = root/case
    previous = None
    check(sorted(x.name for x in (ws/"evidence").iterdir()) == [f"{n:04}.json" for n in range(1, 7)], "CHAIN")
    ops = ("workspace.init-synthetic", "protocol.prepare", ".".join(old.PROTOCOL_FREEZE),
           "design.requirements", "design.feasibility", "disposition.record")
    for n, op in enumerate(ops, 1):
        path = ws/f"evidence/{n:04}.json"
        row = doc(path)
        answer = results[case, op.split(".")[1]]
        check(row["number"] == n and row["previousSha256"] == previous and row["operation"] == op
              and row["status"] == "COMPLETE", "CHAIN_LINK")
        digest = row.pop("receiptSha256")
        check(sha(canonical(row)) == digest == answer["receiptSha256"], "RECEIPT")
        previous = sha(path.read_bytes())
        check(previous == answer["evidenceHeadSha256"] != digest, "HEAD")
        for k, h in row["outputs"].items():
            companion.source.safe_path(k)
            raw = b"{}" if n == 1 and k == "draft.json" else (ws/k).read_bytes()
            check(sha(raw) == h, "OUTPUT")
        if n in (4, 5):
            request = doc(ws/"runs"/op.split(".")[1]/"request.json")
            check(request == row["reads"] and request["attempt"] == n-4 and request["budget"]["maxAttempts"] == 1
                  and request["marketRowsReadForStatistics"] == 0, "BUDGET")
    check(previous == (root/(case+".head")).read_text("ascii"), "EXTERNAL_HEAD")
    pid = sha((ws/"draft.json").read_bytes())
    check(pid == results[case, old.PROTOCOL_FREEZE[1]]["protocolId"] == sha((ws/"frozen"/pid/"protocol.json").read_bytes()),
          "PROTOCOL")
    hashes = {}
    for kind in ("requirements", "feasibility"):
        result = ws/"runs"/kind/"result.json"
        body = doc(result)
        hashes[kind] = sha(result.read_bytes())
        value = results[case, kind]
        check(body["tradingAuthorization"] is False and body["protocolId"] == pid
              and hashes[kind] == value["resultSha256"] and all(canonical(value[k]) == canonical(v)
              for k, v in body.items()), "RESULT")
    cap = results[case, "requirements"]["capacity"]
    check((cap["availableCalendar"], cap["requiredEffective"]) == (729, 467), "REQUIREMENTS")
    disp = ws/"dispositions/final/disposition.json"
    decision = doc(disp)
    status, _, reasons = CASES[case]
    check(decision["decision"] == results[case, "record"]["decision"] == "CLOSE_SYNTHETIC"
          and decision["status"] == body["status"] == status and decision["reasonCodes"] == body["reasonCodes"] == reasons
          and decision["tradingAuthorization"] is False and decision["resultSha256"] == hashes["feasibility"],
          "DISPOSITION")
    for group in (results, again):
        for key, mode in zip(("verify", "strict"), MODES, strict=True):
            r = group[case, key]
            check(r["verification"] == mode and r["operations"] == 6 and r["evidenceHeadSha256"] == previous
                  and r["resultHashes"] == hashes and r["dispositionSha256"] == sha(disp.read_bytes()), "VERIFICATION")
    texts = {"iid": ["333", "283.49", "549", "620.61", "不能相加"], "constant": ["方差为零", "不能推断为零风险"],
             "overlap": ["48", "24", "重叠", "方法不适用"]}
    check(all(t in value["explanation"] for t in texts[case]+["唯一尝试", "不授予交易权限"]), "EXPLANATION")
    if case == "iid":
        check(sorted(body["series"]) == ["SYN_A", "SYN_B"], "SERIES")
        for col in body["series"].values():
            check(col["days"] == 333 and col["capacity"]["requiredCalendar"] == 549
                  and round(Decimal(col["effective"]), 2) == Decimal("283.49")
                  and round(Decimal(col["capacity"]["projectedEffective"]), 2) == Decimal("620.61"), "IID")
    data = ws/"runs/feasibility"
    source = doc(data/"source.json")
    if case == "overlap":
        check(body["series"] == {} and (source["strideHours"], source["horizonHours"]) == (24, 48), "OVERLAP")
    sample = {k: sha((data/k).read_bytes()) for k in ("pairs.csv", "source.json")}
    check(source["protocolId"] == pid and sample["pairs.csv"] == source["csvSha256"]
          and sha(canonical(sample)) == value["sampleId"], "SAMPLE")
    return dict(head=previous, protocol=pid, workspace=doc(ws/"workspace.json")["workspaceId"],
                sample=value["sampleId"], files=sample, results=hashes, status=status, explanation=value["explanation"])


def release_version(identity):
    # 独立目标不能来自待验包、探针或可修改的回执。
    check(identity["productVersion"] == identity["companionVersion"] == EXPECTED_VERSION, "RELEASE_VERSION")
    return identity["companionVersion"]


def installed(probe, venv, base, production, version):
    site = venv/"Lib/site-packages"
    check(Path(probe["prefix"]) == venv and Path(probe["base"]) == base and Path(probe["site"]) == site
          and Path(probe["numpyFile"]) == site/"numpy/__init__.py"
          and Path(probe["package"]) == site/"nq_research/__init__.py"
          and all(Path(p).is_relative_to(venv) or Path(p).is_relative_to(base) for p in probe["path"]),
          "IMPORT_ORIGIN")
    check(probe["implementation"] == "CPython" and probe["python"] == "3.11.9" and probe["windows"][2] >= 22000
          and probe["workstation"] == 1 and probe["bits"] == 64 and probe["abi"] == "win-amd64"
          and probe["machine"] == "AMD64" and probe["version"] == version == EXPECTED_VERSION
          and probe["numpy"] == "2.3.5"
          and probe["entries"] == [["console_scripts", "nq-research", "nq_research.cli:main"]], "ENVIRONMENT")
    members = snapshot(site/"nq_research")
    actual = {"nq_research/"+p: h for p, h in members.items() if not (p.endswith(".pyc") and "__pycache__/" in p)}
    check(actual == production and len(actual) == 37, "INSTALLED_MEMBERS")
    stem = DISTRIBUTION.replace("-", "_")
    info = site/f"{stem}-{version}.dist-info"
    matches = [p.name for p in site.iterdir() if p.name.lower().startswith(stem+"-")
               and p.name.lower().endswith(".dist-info")]
    check(matches == [info.name] and info.is_dir() and not info.is_symlink()
          and not getattr(info.stat(), "st_file_attributes", 0) & 0x400, "DIST_INFO")
    metadata = snapshot(info)
    check("METADATA" in metadata, "DIST_METADATA")
    headers = BytesParser().parsebytes((info/"METADATA").read_bytes(), headersonly=True)
    check(not headers.defects and headers.get_all("Name") == [DISTRIBUTION]
          and headers.get_all("Version") == [version], "DIST_METADATA")
    return dict(modules=actual, bytecode=sorted(k for k in members if k.endswith(".pyc")),
                metadata=metadata,
                launcher=sha((venv/"Scripts/nq-research.exe").read_bytes()))


def incompatible(root):
    # 仅在合成负例副本改实现身份并重建链，使严格复算能区分不兼容和损坏。
    prev = sha((root/"evidence/0003.json").read_bytes())
    for i in (4, 5, 6):
        file = root/f"evidence/{i:04}.json"
        row = doc(file)
        if i < 6:
            key = "runs/" + ("requirements" if i == 4 else "feasibility") + "/request.json"
            row["reads"]["implementationSha256"] = "0"*64
            raw = canonical(row["reads"])
            (root/key).write_bytes(raw)
            row["outputs"][key] = sha(raw)
        row["previousSha256"] = prev
        del row["receiptSha256"]
        row["receiptSha256"] = sha(canonical(row))
        file.write_bytes(canonical(row))
        prev = sha(file.read_bytes())


class Public:
    invalid_exports = staticmethod(old.Qualification.invalid_exports)

    def __init__(self, args):
        self.args = args
        self.output = args.output
        self.user = args.output/"Public User"
        self.home = self.user/"home"
        self.root = self.user/"work"
        self.bundle = self.home/"bundle"
        self.logs = self.user/"receipts"
        self.venv = self.home/"venv"
        self.python = self.venv/"Scripts/python.exe"
        self.console = [self.venv/"Scripts/nq-research.exe"]
        self.module = [self.python, "-I", "-m", "nq_research"]
        self.base = self.user/"runtime"
        self.seq = 0
        self.receipt = dict(status="BLOCKED", stage="asset", commit=args.commit, commands=[],
                            provenance="UNPUBLISHED_RELEASE_CANDIDATE", expectedVersion=EXPECTED_VERSION)
        self.env = {k: v for k, v in os.environ.items() if k.upper() in
                    {"SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "PROCESSOR_ARCHITECTURE"}}
        self.env.update(TEMP=str(self.user/"tmp"), TMP=str(self.user/"tmp"), USERPROFILE=str(self.user),
                        HOME=str(self.user), APPDATA=str(self.user/"roaming"), LOCALAPPDATA=str(self.user/"local"),
                        PATH=str(Path(os.environ["SystemRoot"])/"System32"), PIP_CONFIG_FILE="nul",
                        PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1", PYTHONNOUSERSITE="1", PYTHONUTF8="1",
                        POWERSHELL_TELEMETRY_OPTOUT="1", POWERSHELL_UPDATECHECK="Off", DOTNET_CLI_TELEMETRY_OPTOUT="1")

    def run(self, command, code=0, *, cwd=None, stdin=b""):
        self.seq += 1
        name = f"{self.seq:03d}"
        cmd = list(map(str, command))
        row = dict(id=name, argv=cmd, expected=code, stage=self.receipt["stage"], cwd=str(cwd or self.root))
        self.receipt["commands"].append(row)
        p = subprocess.run(cmd, input=stdin, cwd=cwd or self.root, env=self.env, capture_output=True, timeout=240)
        for ext, raw in ((".out", p.stdout), (".err", p.stderr)):
            (self.logs/(name+ext)).write_bytes(raw)
        row["exit"] = p.returncode
        check(p.returncode == code, "COMMAND " + name + " EXIT " + str(p.returncode))
        return p.stdout

    def script(self, labels, folder, answers):
        path = self.logs/f"step-{self.seq+1}.ps1"
        script = "$ErrorActionPreference = 'Stop'\n" + "".join(block(self.text, label) for label in labels)
        path.write_bytes(script.encode())
        self.run([self.args.pwsh, "-NoLogo", "-NoProfile", "-File", path],
                 cwd=folder, stdin="".join(str(v)+"\n" for v in answers).encode())

    def prepare(self):
        args = self.args
        projected, _ = companion.plan(args.repo, args.commit)
        keys = ("sourceCommit", "sourceTree", "sourceHash", "productVersion", "companionVersion")
        self.receipt["projection"] = {k: projected[k] for k in keys}
        self.version = release_version(projected)
        check(args.zip.stat().st_size <= companion.MAX_ASSET, "ZIP_LIMIT")
        self.receipt["archiveSha256"] = sha(args.zip.read_bytes())
        checked_archive(args.zip, args.sha256)
        with zipfile.ZipFile(args.zip) as archive:
            manifest = companion.read_json(archive.read("companion-manifest.json"))
        self.receipt["archiveIdentity"] = {k: manifest.get(k) for k in keys}
        check(self.receipt["archiveIdentity"] == self.receipt["projection"], "ARCHIVE_IDENTITY")
        builder = self.output/"validated"
        result = {}
        identity, production, lock = old.unpack(args, builder, result)
        self.receipt.update(targetRelease=result["targetRelease"], companionVersion=result["companionVersion"])
        check(identity == projected and result["targetRelease"] == "v"+identity["productVersion"]
              and result["companionVersion"] == self.version, "RELEASE_BINDING")
        check((len(identity["files"]), len(production), len(result["workbenchContracts"])) == (51, 37, 13),
              "CLOSURE")
        check(identity["sourceHash"] == sha(canonical({k: v for k, v in identity.items()
              if k not in ("sourceHash", "schemaVersion")})), "SOURCE_HASH")
        save(self.output/"mapping.json", dict(identity=identity, build=result))
        self.receipt.update(sourceTree=identity["sourceTree"], sourceHash=identity["sourceHash"],
                            wheel=doc(builder/"companion-manifest.json")["pythonArtifactSha256"])
        self.receipt["stage"] = "isolation"
        self.user.mkdir()
        for folder in (self.root, self.logs, self.home, self.user/"observations", self.user/"tmp",
                       self.user/"roaming", self.user/"local"):
            folder.mkdir()
        check(args.python.name.lower() == "python.exe" and not (args.python.parent/"Lib/sitecustomize.py").exists(),
              "BASE_INTERPRETER")
        shutil.copytree(args.python.parent, self.base, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(HERE/"offline_observer.py", self.base/"Lib/sitecustomize.py")
        interpreter = self.base/"python.exe"
        check(sha(interpreter.read_bytes()) == sha(args.python.read_bytes()), "INTERPRETER")
        shell = self.run([args.pwsh, "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"]).strip()
        check(shell.startswith(b"7.4."), "POWERSHELL")
        self.receipt["shell"] = shell.decode()
        sentinel = self.output/"public-sentinel.txt"
        sentinel.write_text("control", encoding="ascii")
        calibration = """import os, socket, sys
for call in (open, os.stat, os.lstat):
    try: call(sys.argv[1])
    except PermissionError: continue
    raise SystemExit(2)
try: socket.getaddrinfo('localhost', 80)
except PermissionError: print('DENIED')
else: raise SystemExit(3)
"""
        check(self.run([interpreter, "-I", "-c", calibration, sentinel]).strip() == b"DENIED", "CONTROL")
        self.receipt["stage"] = "installation"
        archive = self.user/"companion.zip"
        shutil.copyfile(args.zip, archive)
        checked_archive(archive, args.sha256)
        self.text = (builder/"INSTALL.md").read_text("utf8")
        self.script(["archive"], self.home, [archive, args.sha256])
        check(snapshot(self.bundle) == result["bundleHashes"], "EXTRACTED")
        self.text = (self.bundle/"INSTALL.md").read_text("utf8")
        self.script(["install"], self.home, [interpreter])
        setup = self.home/"setup"
        for step in ("version", "create", "initial", "install", "check", "imports", "console", "module"):
            check((setup/(step+".code")).read_text("utf8").strip() == "0" and
                  not (setup/(step+".err")).stat().st_size, step)
        initial = doc(setup/"initial.out")
        check(len(initial) == 2 and {x["name"] for x in initial} == {"pip", "setuptools"}, "INITIAL")
        self.receipt["initial"] = initial
        for entry in ("console", "module"):
            help_result = response((setup/(entry+".out")).read_bytes(), 0, "workbench", "HELP", 0, [], "OFFLINE_CORPUS")
            check("workspace" in help_result["usage"], "HELP")
        probe = json.loads(self.run([self.python, "-I", "-c", PROBE]))
        self.receipt["environment"] = probe
        check(probe["tools"] == {x["name"]: x["version"] for x in initial}, "PIP_CHANGED")
        self.receipt["installation"] = installed(probe, self.venv, self.base, production, self.version)
        meta = self.receipt["installation"]["metadata"]
        with zipfile.ZipFile(self.bundle/"wheelhouse"/doc(builder/"companion-manifest.json")["pythonArtifact"]) as wh:
            static = {n.split("/")[-1]: sha(wh.read(n)) for n in wh.namelist()
                      if ".dist-info/" in n and not n.endswith("/RECORD")}
        check(len(static) == 4 and set(meta) == static.keys() | {"RECORD", "INSTALLER", "REQUESTED"}
              and all(meta[k] == v for k, v in static.items()), "INSTALLED_METADATA")
        self.text = (self.bundle/"source/research/py/README.md").read_text("utf8")
        self.production = production
        self.lock = lock

    def session(self, folder, name, labels):
        before = set(self.home.glob("session-*"))
        self.script(["session", *labels], self.home, [name, folder])
        journal_dir, = set(self.home.glob("session-*"))-before
        return journal_dir

    def matrix(self):
        self.receipt["stage"] = "matrix"
        summary = {}
        first = {}
        for name, entry in (("console", self.console), ("module", self.module)):
            folder = self.root/name
            folder.mkdir()
            logs = self.session(folder, name, ["preflight", "functions", "iid", "others"])
            replies, commands = journal(logs, folder, entry, False)
            check(len(commands) == 26, "PRIMARY")
            anchors = self.output/"anchors"/name
            anchors.mkdir(parents=True)
            for item in [*folder.glob("*.head"), *folder.glob("*.sha256")]:
                shutil.copyfile(item, anchors/item.name)
            check(len(snapshot(anchors)) == 5, "ANCHORS")
            before = files_at(folder)
            save(self.logs/(name+"-before.json"), before)
            # 新会话的个人设计复核用相同入口，合成复查改走另一入口。
            own = self.session(folder, name, ["verify-design"])
            other = "module" if name == "console" else "console"
            opposite = self.module if other == "module" else self.console
            cross = self.session(folder, other, ["functions", "reopen"])
            again, extra = journal(cross, folder, opposite, True, design=False)
            design, verify = journal(own, folder, entry, True, design=True)
            check(files_at(folder) == before and len(verify) == 2 and len(extra) == 6, "READ_ONLY")
            save(self.logs/(name+"-commands.json"), dict(main=commands+verify, cross=extra))
            replies.update(design)
            inspect_design(folder, replies)
            cases = {k: inspect_case(folder, k, replies, again) for k in CASES}
            a, b = cases["iid"], cases["overlap"]
            check(a["files"]["pairs.csv"] == b["files"]["pairs.csv"] and
                  a["files"]["source.json"] != b["files"]["source.json"] and a["sample"] != b["sample"]
                  and a["protocol"] != b["protocol"], "PROVENANCE")
            summary[name] = cases
            first[name] = replies
        for field in ("workspace", "protocol", "head"):
            check(len({c[field] for group in summary.values() for c in group.values()}) == 6, "INDEPENDENCE")
        for key, result in first["console"].items():
            if key[1] in ("preflight", "requirements", "feasibility"):
                def stable(value):
                    return {k: v for k, v in value.items() if k not in {
                        "protocolId", "sampleId", "hypothesisId", "receiptSha256", "evidenceHeadSha256",
                        "files", "resultSha256"}}
                check(stable(result) == stable(first["module"][key]), "ENTRY_PARITY")
        self.receipt.update(cases=summary, designCommands=8, syntheticCommands=48, crossChecks=12)

    def refusals(self):
        self.receipt["stage"] = "refusals"
        folder = self.root/"negative"
        shutil.copytree(self.root/"console", folder)
        args = ["design", "verify-preflight", "--file", folder/"design-1/preflight.json", "--expect-sha256"]
        head = (folder/"design-1.sha256").read_text("ascii")

        def reject(opts, reason, source=SYN):
            before = files_at(folder)
            raw = self.run([*self.module, "workbench", *opts], 1)
            status = "REPLAY_UNAVAILABLE" if reason == "REPLAY_UNAVAILABLE" else "FAILED"
            response(raw, 1, ".".join(opts[:2]), status, 1, [reason], source)
            check(before == files_at(folder), "NEGATIVE_MUTATION")
            self.receipt["commands"][-1]["reason"] = reason

        reject([*args, "0"*64], "IDENTITY_MISMATCH", ASSUME)
        reject(["design", "preflight", "--input", folder/"design-1.json", "--out", folder/"design-1"],
               "OUTPUT_EXISTS", ASSUME)
        args[3].write_bytes(args[3].read_bytes()+b" ")
        reject([*args, head], "IDENTITY_MISMATCH", ASSUME)
        reject(["design", "requirements", "--workspace", folder/"iid"], "WORKSPACE_CLOSED", "UNKNOWN")
        ws = folder/"observed"
        ws.mkdir()
        for command, expected_code in ((["workspace", "init-synthetic"], 0), (["protocol", "prepare"], 0),
                                       (list(old.PROTOCOL_FREEZE), 0), (["design", "requirements"], 0),
                                       (["design", "feasibility"], 3)):
            # 初始化需要不存在的目标，预先建立的是其父目录。
            target = ws/"s"
            extra = ["--example", "constant"] if command[1] in ("prepare", "feasibility") else []
            self.run([*self.console, "workbench", *command, "--workspace", target, *extra], expected_code)
        reject(["design", "feasibility", "--workspace", target, "--example", "constant"], "BUDGET_EXHAUSTED")
        for case, residue, reason in (("constant", ".writer", "EVIDENCE_MEMBERS"),
                                      ("overlap", "evidence/0007.pending", "INCOMPLETE_OPERATION")):
            (folder/case/residue).mkdir()
            for opt in ([], ["--recompute"]):
                reject(["evidence", "verify", "--workspace", folder/case, *opt], reason)
        incompatible(folder/"iid")
        opts = ["evidence", "verify", "--workspace", folder/"iid"]
        raw = self.run([*self.console, "workbench", *opts])
        response(raw, 0, "evidence.verify", "VERIFIED", 0, [], SYN)
        reject([*opts, "--recompute"], "REPLAY_UNAVAILABLE")
        fake = self.root/"nq_research"
        fake.mkdir()
        (fake/"__init__.py").write_text("raise RuntimeError('unexpected import')", encoding="ascii")
        for entry in (self.console, self.module):
            response(self.run([*entry, "workbench", "--help"]), 0, "workbench", "HELP", 0, [], "OFFLINE_CORPUS")

    def assets(self):
        self.receipt["stage"] = "asset-negatives"
        try:
            checked_archive(self.args.zip, "0"*64)
        except ValueError as exc:
            check(str(exc) == "ZIP_HASH", "OUTER")
        else:
            raise ValueError("FALSE_ACCEPT_OUTER")
        name = self.lock["runtime"][0]["filename"]
        lock = self.bundle/"requirements.lock"
        tests = {}
        for mode, message in (("missing", b"No matching distribution"), ("replaced", b"DO NOT MATCH"),
                              ("lock", b"DO NOT MATCH"), ("internal", None)):
            base = self.user/("bad-"+mode)
            base.mkdir()
            wheels = base/"wheelhouse"
            shutil.copytree(self.bundle/"wheelhouse", wheels)
            control = base/"requirements.lock"
            shutil.copyfile(lock, control)
            dep = wheels/name
            if mode == "missing":
                dep.unlink()
            if mode == "replaced":
                dep.write_bytes(dep.read_bytes()+b"X")
            if mode == "lock":
                control.write_bytes(lock.read_bytes().replace(self.lock["runtime"][0]["sha256"].encode(), b"0"*64))
            # 内层探针只改一个成员。故意重新计算测试容器摘要以到达内层，不将其当作可信来源。
            altered = base/"negative.zip"
            with zipfile.ZipFile(self.args.zip) as src, zipfile.ZipFile(altered, "x") as dst:
                for item in src.infolist():
                    raw = src.read(item)
                    if item.filename == "wheelhouse/"+name:
                        if not dep.exists():
                            continue
                        raw = dep.read_bytes()
                    if item.filename == "requirements.lock":
                        raw = control.read_bytes()
                    if item.filename == "INSTALL.md" and mode == "internal":
                        raw += b"X"
                    dst.writestr(item, raw)
            probe = argparse.Namespace(**vars(self.args))
            probe.zip = altered
            probe.sha256 = sha(altered.read_bytes())
            try:
                old.unpack(probe, base/"unexpected", {})
            except ValueError as exc:
                check(str(exc) == {"missing": "BUNDLE_FILES", "internal": "INSTALL.md"}.get(mode, "MANIFEST_INVENTORY"),
                      "INNER_REJECTION " + str(exc))
                tests[mode] = str(exc)
            else:
                raise ValueError("FALSE_ACCEPT_INNER")
            if message:
                self.run([self.python, "-I", "-m", "pip", "--isolated", "install", "--no-index", "--no-cache-dir",
                          "--only-binary=:all:", "--find-links", "./wheelhouse", "--require-hashes", "-r",
                          "requirements.lock", "--target", "target", "--ignore-installed"], 1, cwd=base)
                check(message in (self.logs/f"{self.seq:03d}.err").read_bytes()
                      and not files_at(base/"target"), "PIP_REFUSAL")
        self.receipt["innerRejections"] = tests

    def observation(self):
        events = []
        for path in sorted((self.user/"observations").glob("*.jsonl")):
            rows = [json.loads(line) for line in path.read_bytes().splitlines()]
            check(rows[0].get("start") and rows[-1].get("done"), "AUDIT_INCOMPLETE")
            for module in ("numpy", "nq_research"):
                origin = rows[-1]["modules"].get(module)
                if origin:
                    check(Path(origin) == self.venv/"Lib/site-packages"/module/"__init__.py", "OBSERVED_IMPORT")
            events.append(rows)
        check([e["denied"] for e in events[0][1:-1]] == ["open", "stat", "lstat", "socket.getaddrinfo"],
              "CALIBRATION")
        for rows in events[1:]:
            for denied in rows[1:-1]:
                check(denied["denied"] in ("stat", "lstat", "socket.bind"), "ACCESS " + str(denied))
        # 内建 ensurepip 还会派生两个解释器。分别核对校准、安装、帮助和每条用户命令。
        starts = [r[0] for r in events]
        check(all(Path(e["executable"]) == (self.base/"python.exe" if i < 3 else self.python)
                  and Path(e["argv"][0]) == self.base/"python.exe" for i, e in enumerate(starts)), "PYTHON_ORIGIN")
        setup = [e["argv"][1:] for e in starts[:11]]
        check(setup[1][:2] == ["-I", "-c"] and setup[2] == ["-I", "-m", "venv", str(self.venv)]
              and setup[3][:2] == ["-m", "ensurepip"] and "pip" in events[4][-1]["modules"]
              and setup[5][:5] == ["-I", "-m", "pip", "--isolated", "list"]
              and Path(starts[6]["cwd"]) == self.bundle
              and setup[6] == ["-I", "-m", "pip", "--isolated", "install", "--no-index", "--no-cache-dir",
                               "--only-binary=:all:", "--find-links", r".\wheelhouse", "--require-hashes",
                               "-r", r".\requirements.lock"]
              and setup[7] == ["-I", "-m", "pip", "check"] and setup[8][:2] == ["-I", "-c"]
              and setup[9] == [str(self.console[0]), "workbench", "--help"]
              and setup[10] == [*self.module[1:], "workbench", "--help"], "SETUP_OBSERVATION")
        calls = [(e["cwd"], e["argv"][1:]) for e in starts[11:]]
        expected_calls = [(r["cwd"], r["argv"]) for r in self.receipt["commands"]
                          if r["argv"][0] in (str(self.python), str(self.console[0]))]
        for name in ("console", "module"):
            groups = doc(self.logs/(name+"-commands.json"))
            for item in groups["main"] + groups["cross"]:
                expected_calls.append((str(self.root/name), [item["executable"], *item["arguments"]]))
        for cwd, cmd in expected_calls:
            args = cmd[1:] if cmd[0] == str(self.python) else cmd
            check((cwd, args) in calls, "UNOBSERVED_COMMAND " + str(args))
            calls.remove((cwd, args))
        check(not calls, "UNEXPECTED_PROCESS")
        self.receipt["observedProcesses"] = len(events)

    def execute(self):
        self.prepare()
        self.matrix()
        self.refusals()
        self.receipt["stage"] = "legacy"
        old.Qualification.legacy(self)
        self.assets()
        self.receipt["stage"] = "final"
        probe = json.loads(self.run([self.python, "-I", "-c", PROBE]))
        self.receipt["finalEnvironment"] = probe
        self.observation()
        check(probe == self.receipt["environment"], "ENV_CHANGED")
        check(installed(probe, self.venv, self.base, self.production, self.version) == self.receipt["installation"],
              "INSTALLATION_CHANGED")
        self.receipt.update(status="PASS", stage="complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("zip", "python", "pwsh", "output"):
        parser.add_argument("--"+name, type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    args.repo = HERE.parents[2]
    check(re.fullmatch("[0-9a-f]{40}", args.commit) and re.fullmatch("[0-9a-f]{64}", args.sha256)
          and not args.output.is_relative_to(args.repo), "IDENTITY")
    args.output.mkdir()
    test = Public(args)
    try:
        pinned = {}
        for file in [Path(__file__), HERE/"offline_observer.py", HERE/"test_installed_workbench.py",
                     HERE.parent/"python_companion.py", HERE.parent/"release_source.py"]:
            key = file.relative_to(args.repo).as_posix()
            blob = companion.source.git(args.repo, "show", args.commit+":"+key)
            check(blob == file.read_bytes(), "DRIVER_SOURCE " + key)
            pinned[key] = sha(blob)
        test.receipt["drivers"] = pinned
        save(args.output/"plan.json", dict(commit=args.commit, expectedVersion=EXPECTED_VERSION,
             drivers=pinned, archive=args.sha256,
             python=sha(args.python.read_bytes()), pwsh=sha(args.pwsh.read_bytes()), cases=CASES,
             primary=[8, 48], cross=12, isolation="private CPython Lib observer, allowlisted environment"))
        test.execute()
    except Exception as exc:
        test.receipt["error"] = str(exc)
        raise
    finally:
        save(args.output/"qualification.json", test.receipt)


if __name__ == "__main__":
    main()
