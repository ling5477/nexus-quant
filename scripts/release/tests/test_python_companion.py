"""用独立 Git 与 Wheel 样本验证发行信任边界，不重跑因子业务资格。"""
from pathlib import Path
import base64
import hashlib
import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zipfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import python_companion as companion
import release_source as source


class WorkbenchPackagingTest(unittest.TestCase):
    def test_protocol_commands_match_documented_workbench_arguments(self):
        from test_installed_workbench import PROTOCOL_PREPARE, PROTOCOL_FREEZE
        readme = Path(__file__).resolve().parents[3] / "research/py/README.md"
        commands = [line.split()[4:] for line in readme.read_text(encoding="utf-8").splitlines()
                    if line.startswith("python -m nq_research workbench protocol ")]
        self.assertEqual(commands, [
            [*PROTOCOL_PREPARE, "--workspace", "$ws", "--template", "daily-paired"],
            [*PROTOCOL_FREEZE, "--workspace", "$ws"],
        ])

    def test_independent_example_arguments(self):
        readme = Path(__file__).resolve().parents[3] / "research/py/README.md"
        text = readme.read_text(encoding="utf-8").split("## 开发版新增 · 从空目录", 1)[1].split("## 离线研究工作台", 1)[0]
        for command in (
            "workspace init-synthetic --workspace ./iid",
            "@('workspace','init-synthetic','--workspace',$ws)",
            "@('protocol','prepare','--workspace',$ws,'--example',$CaseName)",
            "@('design','feasibility','--workspace',$ws,'--example',$CaseName)",
            "'--decision','CLOSE_SYNTHETIC'", "'--recompute'",
            "Invoke-SyntheticCase iid FEASIBLE 0",
            "Invoke-SyntheticCase constant INSUFFICIENT_EVIDENCE 3 ZERO_VARIANCE",
            "Invoke-SyntheticCase overlap METHOD_NOT_APPLICABLE 4 UNSUPPORTED_TIME_STRUCTURE",
        ):
            self.assertIn(command, text.replace(".\\iid", "./iid"))

    def test_isolated_probe_keeps_architecture_but_not_import_overrides(self):
        from argparse import Namespace
        from test_installed_workbench import Qualification
        with tempfile.TemporaryDirectory() as root, patch.dict("os.environ", {
            "SystemRoot": root, "PROCESSOR_ARCHITECTURE": "AMD64", "PYTHONPATH": "forbidden",
            "PROCESSOR_ARCHITEW6432": "ARM64",
        }):
            driver = Qualification(Namespace(output=Path(root), commit="0"*40))
            self.assertIsNone(driver.receipt["targetRelease"])
            self.assertEqual(driver.receipt["provenance"], "UNPUBLISHED_RELEASE_CANDIDATE")
            env = driver.env
            self.assertEqual(env.get("PROCESSOR_ARCHITECTURE"), "AMD64")
            self.assertEqual(env.get("PROCESSOR_ARCHITEW6432"), "ARM64")
            self.assertNotIn("PYTHONPATH", env)

    def test_real_contracts_are_bound_to_producers_and_verifiers(self):
        repo = Path(__file__).resolve().parents[3]
        paths = json.loads((repo/companion.POLICY).read_bytes())["paths"]
        files = {p: (repo/p).read_bytes() for p in paths if "/workbench/" in p}
        actual = companion.workbench_contracts(files)
        self.assertEqual(actual, {
            "corpusRegistration": "research-corpus-registration.v1", "workspace": "research-workspace.v1",
            "syntheticWorkspace": "research-synthetic-workspace.v1",
            "syntheticProtocol": "research-synthetic-protocol.v1",
            "exposureRegister": "research-exposure.v1", "researchProtocol": "research-protocol.v1",
            "designInput": "research-design-input.v1", "designPreflight": "research-design-preflight.v1",
            "pairedSample": "research-paired-sample.v1", "statisticalMethod": "DAILY_PAIRED_CAPACITY_V1",
            "researchDisposition": "research-disposition.v1", "evidence": "research-evidence.v1",
            "cliResponse": "workbench-response.v1"})
        self.assertEqual(companion.CONTRACTS, {
            "frozenExport": "frozen-research-export.v1", "artifact": "python-factor-research-artifact.v1",
            "implementation": "factor-research-1.0.0", "factorVersion": "1.0.0",
            "method": "PURGED_CHRONOLOGICAL_PEARSON_MOVING_BLOCK_V1"})
        for module, token in (("cli", b"workbench-response.v1"), ("design", b"DAILY_PAIRED_CAPACITY_V1"),
                              ("preflight", b"research-design-input.v1"), ("preflight", b"research-design-preflight.v1"),
                              ("protocol", b"DAILY_PAIRED_CAPACITY_V1"), ("evidence", b"research-evidence.v1")):
            key = companion.SRC + "nq_research/workbench/" + module + ".py"
            for raw in (b"", files[key].replace(token, b"unknown", 1)):
                with self.subTest(module=module), self.assertRaisesRegex(ValueError, "CONTRACT"):
                    companion.workbench_contracts({**files, key: raw})

        synthetic = companion.SRC + "nq_research/workbench/synthetic.py"
        bypass = files[synthetic].replace(b"expected = template(workspace_id, case)", b"expected = draft")
        with self.assertRaisesRegex(ValueError, "CONTRACT"):
            companion.workbench_contracts({**files, synthetic: bypass})
        for module, token in (("synthetic", b"research-synthetic-workspace.v1"),
                              ("synthetic", b"research-synthetic-protocol.v1"),
                              ("evidence", b"research-synthetic-workspace.v1"),
                              ("evidence", b"research-workspace.v1"),
                              ("synthetic", b"raw == canonical(expected)")):
            key = companion.SRC + "nq_research/workbench/" + module + ".py"
            parts = files[key].split(token)
            self.assertGreater(len(parts), 1)
            for index in range(1, len(parts)):
                raw = token.join(parts[:index]) + b"False" + token.join(parts[index:])
                with self.subTest(module=module, token=token, index=index), self.assertRaisesRegex(ValueError, "CONTRACT"):
                    companion.workbench_contracts({**files, key: raw})

    def test_wheel_matches_exact_production_set_entry_and_record(self):
        root = "nexus_quant_research-1.2.3.dist-info/"
        module = "nq_research/workbench/design.py"
        lock = dict(runtime=[dict(name="numpy", version="2.3.5")], buildTools=dict(setuptools="80.9.0"))
        code = b'time_pattern = r"\\d\\d:\\d\\d"\n'
        files = {companion.SRC + module: code, "research/py/README.md": b"doc\n",
                 "research/py/pyproject.toml": b'[project]\nversion="1.2.3"\nrequires-python=">=3.11"\ndescription="test"\n'
                 b'dependencies=["numpy==2.3.5"]\n[project.optional-dependencies]\ndev=[]\n'
                 b'[project.scripts]\nnq-research="nq_research.cli:main"\n'}
        members = {module: code, root+"top_level.txt": b"nq_research\n",
                   root+"entry_points.txt": b"[console_scripts]\nnq-research = nq_research.cli:main\n",
                   root+"WHEEL": b"Wheel-Version: 1.0\nGenerator: setuptools (80.9.0)\nRoot-Is-Purelib: true\nTag: py3-none-any\n\n",
                   root+"METADATA": b"Metadata-Version: 2.4\nSummary: test\nDescription-Content-Type: text/markdown\n"
                   b"Provides-Extra: dev\nName: nexus-quant-research\nVersion: 1.2.3\nRequires-Python: >=3.11\n"
                   b"Requires-Dist: numpy==2.3.5\n\ndoc\n"}
        record = root+"RECORD"
        members[record] = ("".join(f"{k},sha256={base64.urlsafe_b64encode(hashlib.sha256(v).digest()).decode().rstrip('=')},{len(v)}\n"
                                   for k, v in members.items()) + record+",,\n").encode()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"nexus_quant_research-1.2.3-py3-none-any.whl"

            def verify(items):
                with zipfile.ZipFile(path, "w") as z:
                    for name, raw in items.items():
                        z.writestr(name, raw)
                return companion.verify_wheel(path, files, lock)

            self.assertEqual(verify(members), {module: source.sha(code)})
            with self.assertRaisesRegex(ValueError, "FILE_SET"):
                verify({k: v for k, v in members.items() if k != module})
            for key, data, reason in (
                (module, code.replace(b"\n", b"\r\n"), "CONTENT"), ("nq_research/tests/test.py", b"", "FILE_SET"),
                (root+"WHEEL", b"d:\\private", "ABSOLUTE"),
                ("private.csv", b"", "FILE_SET"), ("nq_research/workbench/extra.py", b"", "FILE_SET"),
                (module.upper(), b"", "CASE_COLLISION"), (record, b"../bad,,\n", "RECORD"),
                (root+"entry_points.txt", b"bad", "ENTRY_POINT"), (root+"WHEEL", b"C:/private", "ABSOLUTE"),
                (root+"METADATA", members[root+"METADATA"].replace(b"2.3.5", b"2.3.6"), "IDENTITY"),
            ):
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, reason):
                    verify({**members, key: data})
            with patch.object(source, "MAX_FILE", 2), self.assertRaisesRegex(ValueError, "UNSAFE"):
                verify(members)
            with zipfile.ZipFile(path, "a") as z, self.assertWarns(UserWarning):
                z.writestr(module, b"duplicate")
            with self.assertRaisesRegex(ValueError, "DUPLICATE"):
                companion.verify_wheel(path, files, lock)

    def test_runtime_comparison_keeps_discrete_fields_exact(self):
        from test_installed_workbench import compare_results
        self.assertEqual(len(compare_results({"capacity": {"power": "0.6"}},
                                             {"capacity": {"power": "0.60000000001"}})), 1)
        for left, right in ((1, True), (1, 2), ("0.5", "0.51"), ("a", "b"), ([], [0])):
            with self.assertRaises(ValueError):
                compare_results({"capacity": left}, {"capacity": right})


class CompanionSourceTest(unittest.TestCase):
    def test_repository_component_version_matches_product(self):
        repo = Path(__file__).resolve().parents[3]
        project = tomllib.loads((repo / "research/py/pyproject.toml").read_text(encoding="utf-8"))["project"]
        self.assertEqual(project["version"], (repo / "VERSION").read_text().strip())
        self.assertEqual(project["dependencies"], ["numpy==2.3.5"])

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Companion Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.paths = ["VERSION", "research/py/pyproject.toml", "research/py/src/nq_research/__init__.py", companion.POLICY]
        self.write("VERSION", b"1.0.3\n")
        self.write("research/py/src/nq_research/__init__.py", b'"""fixture"""\n')
        self.write("research/py/pyproject.toml", b'[project]\nname="nexus-quant-research"\nversion="1.0.3"\ndependencies=["numpy==2.3.5"]\n')
        self.policy()
        self.head = self.commit(self.paths)

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE, timeout=30)

    def write(self, path, raw):
        dest = self.repo / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)

    def policy(self):
        self.write(companion.POLICY, source.canonical({"schemaVersion": 1, "productVersion": "1.0.3",
                   "companionVersion": "1.0.3", "paths": sorted(self.paths)}) + b"\n")

    def commit(self, paths):
        self.git("add", "--", *paths)
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD").decode().strip()

    def test_exact_git_source_ignores_worktree_and_repeats(self):
        self.write("research/py/src/nq_research/__init__.py", b"dirty worktree\n")
        a, b = self.root / "a", self.root / "b"
        first = companion.export(self.repo, self.head, a)
        second = companion.export(self.repo, self.head, b)
        self.assertEqual(first, second)
        self.assertEqual((a / "research/py/src/nq_research/__init__.py").read_bytes(), b'"""fixture"""\n')
        self.assertEqual(companion.verify(self.repo, self.head, a), first)
        with self.assertRaisesRegex(ValueError, "FRESH_EXTERNAL"):
            companion.export(self.repo, self.head, a)

    def test_corrupt_or_extra_export_is_rejected(self):
        out = self.root / "out"
        companion.export(self.repo, self.head, out)
        (out / "VERSION").write_bytes(b"1.0.4\n")
        with self.assertRaisesRegex(ValueError, "CONTENT_MISMATCH"):
            companion.verify(self.repo, self.head, out)
        (out / "extra.txt").write_bytes(b"extra")
        with self.assertRaisesRegex(ValueError, "FILE_SET_MISMATCH"):
            companion.verify(self.repo, self.head, out)

    def test_new_runtime_cannot_silently_disappear(self):
        path = "research/py/src/nq_research/new_runtime.py"
        self.write(path, b"value = 1\n")
        head = self.commit([path])
        with self.assertRaisesRegex(ValueError, "RUNTIME_NOT_INCLUDED"):
            companion.plan(self.repo, head)

    def test_package_version_mismatch_fails(self):
        self.write("VERSION", b"1.0.4\n")
        head = self.commit(["VERSION"])
        with self.assertRaisesRegex(ValueError, "VERSION_OR_DEPENDENCY_MISMATCH"):
            companion.plan(self.repo, head)

    def test_source_escape_and_test_inclusion_fail(self):
        self.paths.append("research/py/tests/test_private.py")
        self.write(self.paths[-1], b"pass\n")
        self.policy()
        head = self.commit(self.paths)
        with self.assertRaisesRegex(ValueError, "FORBIDDEN_COMPANION_PATH"):
            companion.plan(self.repo, head)
        with self.assertRaisesRegex(ValueError, "EXACT_COMMIT_REQUIRED"):
            companion.plan(self.repo, "HEAD")

    def test_locked_wheel_hash_metadata_platform_and_closure(self):
        name = "numpy-2.3.5-cp311-cp311-win_amd64.whl"
        wheel = self.root / name
        with zipfile.ZipFile(wheel, "w") as archive:
            archive.writestr("numpy/", "")
            archive.writestr("numpy/__init__.py", "")
            archive.writestr("numpy-2.3.5.dist-info/METADATA", "Name: numpy\nVersion: 2.3.5\n\n")
        lock = {"schemaVersion": 1, "target": {"os": "windows", "architecture": "amd64", "python": "3.11", "implementation": "cpython"},
                "buildTools": {}, "runtime": [{"name": "numpy", "version": "2.3.5", "filename": name,
                "sha256": source.sha(wheel.read_bytes()), "url": "https://files.pythonhosted.org/fixture.whl"}]}
        self.assertEqual(companion.dependencies(lock, self.root), lock["runtime"])
        wheel.write_bytes(wheel.read_bytes() + b"changed")
        with self.assertRaisesRegex(ValueError, "DEPENDENCY_HASH_MISMATCH"):
            companion.dependencies(lock, self.root)
        lock["runtime"][0]["filename"] = "../" + name
        with self.assertRaisesRegex(ValueError, "UNSAFE_PATH"):
            companion.dependencies(lock, self.root)

    def test_wheel_traversal_and_special_members_fail(self):
        wheel = self.root / "invalid.whl"
        with zipfile.ZipFile(wheel, "w") as archive:
            archive.writestr("../unsafe/", "")
        with self.assertRaisesRegex(ValueError, "UNSAFE_PATH"):
            companion.wheel_metadata(wheel)
        with zipfile.ZipFile(wheel, "w") as archive:
            link = zipfile.ZipInfo("unsafe")
            link.create_system = 3
            link.external_attr = 0o120777 << 16
            archive.writestr(link, "outside")
        with self.assertRaisesRegex(ValueError, "SPECIAL_WHEEL_MEMBER"):
            companion.wheel_metadata(wheel)

    def test_cli_from_clean_projection_does_not_create_bytecode(self):
        scripts = Path(__file__).resolve().parents[1]
        for name in ("python_companion.py", "release_source.py"):
            path = "scripts/release/" + name
            self.write(path, (scripts / name).read_bytes())
            self.paths.append(path)
        self.policy()
        head = self.commit(self.paths)
        output = self.root / "projection"
        companion.export(self.repo, head, output)
        command = [sys.executable, str(output / "scripts/release/python_companion.py"), "verify",
                   "--repo", str(self.repo), "--commit", head, "--output", str(output)]
        result = subprocess.run(command, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertFalse(list(output.rglob("*.pyc")))
        companion.verify(self.repo, head, output)


if __name__ == "__main__":
    unittest.main()
