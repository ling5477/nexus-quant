"""公共驱动的负例不能触发真实安装或读取维护者资料。"""
from pathlib import Path
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import zipfile

import public_installation as q


class PublicTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.console = [self.root/"Scripts/nq-research.exe"]

    @unittest.skipUnless(os.name == "nt", "Windows 安装隔离")
    def test_ancestor_probe_is_metadata_only(self):
        folder = self.root/"user"
        (folder/"observations").mkdir(parents=True)
        observer = folder/"runtime/Lib/sitecustomize.py"
        observer.parent.mkdir(parents=True)
        observer.write_bytes(Path(q.__file__).with_name("offline_observer.py").read_bytes())
        marker = self.root/"workspace.json"
        marker.write_bytes(b"{}")
        script = """import os, sys
sys.path.insert(0,sys.argv[1])
import sitecustomize
assert os.lstat(sys.argv[2]).st_size == 2
for call, path in [(open, sys.argv[2]), (os.stat, sys.argv[3])]:
    try: call(path)
    except PermissionError: continue
    raise RuntimeError('outside')
"""
        subprocess.run([sys.executable, "-I", "-S", "-B", "-c", script, observer.parent, marker,
                        self.root/"other"], cwd=folder, check=True, timeout=15)

    def test_wrong_external_digest_before_zip(self):
        bad = self.root/"bad.zip"
        bad.write_bytes(b"not a zip")
        with self.assertRaisesRegex(ValueError, "ZIP_HASH"):
            q.checked_archive(bad, "0"*64)

    def test_unsafe_archive(self):
        for n, (file, mode) in enumerate((("../out", stat.S_IFREG), ("NUL", stat.S_IFREG),
                                          ("A", stat.S_IFREG), ("a/b", stat.S_IFREG),
                                          ("link", stat.S_IFLNK), ("pipe", stat.S_IFIFO))):
            target = self.root/f"{n}.zip"
            with zipfile.ZipFile(target, "w") as z:
                z.writestr("a", b"")
                info = zipfile.ZipInfo(file)
                info.external_attr = mode << 16
                z.writestr(info, b"")
            with self.assertRaisesRegex(ValueError, "UNSAFE|COLLISION|SPECIAL"):
                q.checked_archive(target, q.sha(target.read_bytes()))

    def test_valid_nonzero_and_mutations(self):
        for verdict, rc, reasons in q.CASES.values():
            expected = (rc, "design.feasibility", verdict, rc, reasons, q.SYN)
            good = dict(schemaVersion="workbench-response.v1", operation=expected[1],
                        status=verdict, sourceKind=q.SYN, reasonCodes=reasons, result={})
            q.response(q.canonical(good), *expected)
            for mutation in (dict(status="VERIFIED"), dict(sourceKind="OFFLINE_CORPUS"),
                             dict(reasonCodes=["WRONG"]), dict(operation="design.requirements")):
                with self.assertRaises(ValueError):
                    q.response(q.canonical(good | mutation), *expected)
            with self.assertRaises(ValueError):
                q.response(q.canonical(good), 1, *expected[1:])

    def test_no_missing_steps_or_wrong_executable(self):
        for i, (cmd, (status, code, reasons, source)) in enumerate(q.expected(self.root).items()):
            p = self.root/str(i)
            p.with_suffix(".err").write_bytes(b"")
            p.with_suffix(".out").write_bytes(q.canonical(dict(schemaVersion="workbench-response.v1",
                  operation=".".join(cmd[:2]), status=status, reasonCodes=reasons, sourceKind=source,
                  result={}, outputs=[])))
            q.save(p.with_suffix(".json"), dict(arguments=["workbench", *cmd],
                   executable=str(self.console[0]), exitCode=code))
        self.assertEqual(len(q.journal(self.root, self.root, self.console, False)[1]), 26)
        with self.assertRaisesRegex(ValueError, "WRONG_ENTRY"):
            q.journal(self.root, self.root, [Path("nq-research")], False)
        for file in self.root.glob("*.json"):
            if any(x in q.doc(file)["arguments"] for x in ("record", "--recompute", "requirements")):
                raw = file.read_bytes()
                file.unlink()
                with self.assertRaisesRegex(ValueError, "INCOMPLETE_MATRIX"):
                    q.journal(self.root, self.root, self.console, False)
                file.write_bytes(raw)

    def test_imports_cannot_escape(self):
        site = self.root/"Lib/site-packages"
        good = dict(prefix=str(self.root), base=str(self.root.parent), site=str(site),
                    package=str(site/"nq_research/__init__.py"), numpyFile=str(site/"numpy/__init__.py"), path=[])
        for bad in (dict(package="source/nq_research/__init__.py"), dict(path=["elsewhere"]),
                    dict(numpyFile="global/numpy/__init__.py")):
            with self.assertRaisesRegex(ValueError, "IMPORT_ORIGIN"):
                q.installed(good | bad, self.root, self.root.parent, {}, "1.0.9")

    def test_release_binding_rejects_old_assets_and_receipt_only_change(self):
        args = SimpleNamespace(repo=self.root, commit="a"*40, zip=self.root/"test.zip", output=self.root)
        identity = dict(sourceCommit=args.commit, sourceTree="b"*40, sourceHash="c"*64,
                        productVersion="1.0.9", companionVersion="1.0.9")
        self.assertEqual(q.release_version(identity), "1.0.9")
        old = dict(productVersion="1.0.8", companionVersion="1.0.8")
        for change in (old, dict(productVersion="1.0.8"), dict(companionVersion="1.0.8")):
            with self.assertRaisesRegex(ValueError, "RELEASE_VERSION"):
                q.release_version(identity | change)
        for commit in ("d"*40, "e"*40):
            # 正式旧包与同名开发包的来源不同，伪造回执目标不能改变实际清单。
            manifest = identity | old | dict(sourceCommit=commit)
            with zipfile.ZipFile(args.zip, "w") as z:
                for name in ["companion-manifest.json", *map(str, range(62))]:
                    member = zipfile.ZipInfo(name)
                    member.external_attr = 0o100644 << 16
                    z.writestr(member, q.canonical(manifest) if name.endswith(".json") else b"")
            args.sha256 = q.sha(args.zip.read_bytes())
            # 跨平台负例只检查交接身份，不启动 Windows 进程。
            with patch.dict(os.environ, {"SystemRoot": str(self.root)}):
                test = q.Public(args)
            self.assertNotIn("targetRelease", test.receipt)
            test.receipt["targetRelease"] = "v1.0.9"
            with patch.object(q.companion, "plan", return_value=(identity, {})), \
                    self.assertRaisesRegex(ValueError, "ARCHIVE_IDENTITY"):
                test.prepare()
            self.assertEqual(test.receipt["archiveIdentity"], manifest)
            self.assertEqual(test.receipt["status"], "BLOCKED")

    def test_installed_version_directory_and_metadata_must_agree(self):
        site = self.root/"Lib/site-packages"
        pkg = site/"nq_research"
        pkg.mkdir(parents=True)
        for i in range(37):
            (pkg/f"{i}.py").touch()
        production = {"nq_research/"+p: h for p, h in q.snapshot(pkg).items()}
        self.console[0].parent.mkdir()
        self.console[0].touch()
        probe = dict(prefix=str(self.root), base=str(self.root.parent), site=str(site), path=[],
                     package=str(pkg/"__init__.py"), numpyFile=str(site/"numpy/__init__.py"),
                     implementation="CPython", python="3.11.9", windows=[10, 0, 22000], workstation=1,
                     bits=64, abi="win-amd64", machine="AMD64", version="1.0.9", numpy="2.3.5",
                     entries=[["console_scripts", "nq-research", "nq_research.cli:main"]])
        args = (self.root, self.root.parent, production, "1.0.9")
        info = site/"nexus_quant_research-1.0.9.dist-info"
        wrong = site/"nexus_quant_research-1.0.8.dist-info"
        wrong.mkdir()
        with self.assertRaisesRegex(ValueError, "DIST_INFO"):
            q.installed(probe, *args)
        info.mkdir()
        with self.assertRaisesRegex(ValueError, "DIST_INFO"):
            q.installed(probe, *args)
        wrong.rmdir()
        for version in ("1.0.8", "1.0.9\nVersion: 1.0.8", "1.0.9"):
            (info/"METADATA").write_bytes(f"Name: nexus-quant-research\nVersion: {version}\n".encode())
            if version == "1.0.9":
                self.assertEqual(q.installed(probe, *args)["metadata"], q.snapshot(info))
            else:
                with self.assertRaisesRegex(ValueError, "DIST_METADATA"):
                    q.installed(probe, *args)
        with self.assertRaisesRegex(ValueError, "ENVIRONMENT"):
            q.installed(probe | dict(version="1.0.8"), *args)

    def test_examples_bound_to_installation(self):
        docs = Path(__file__).resolve().parents[3]/"research/py"
        install = q.block((docs/"INSTALL.md").read_text("utf8"), "install")
        for arg in ("--isolated", "--require-hashes", "--no-index", "--only-binary=:all:", "--no-cache-dir"):
            self.assertIn(arg, install)
        readme = (docs/"README.md").read_text("utf8")
        for label in ("session", "functions", "preflight", "verify-design", "iid", "others", "reopen"):
            sample = q.block(readme, label)
            self.assertNotIn("Resolve-Path -LiteralPath ./src", sample)
            self.assertNotIn("--corpus", sample)
            self.assertNotIn("--registration", sample)
        with self.assertRaises(ValueError):
            q.block(readme+readme, "session")
        self.assertIn("research-design-input.v1", q.block(readme, "preflight"))
