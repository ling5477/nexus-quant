import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from nq_research.cli import main


def test_cli_reads_local_bars_and_prints_summary(capsys: Any) -> None:
    exit_code = main(["--bars-csv", "fixtures/btcusdt_1m_sample.csv"])

    captured = capsys.readouterr()
    result = json.loads(captured.out)

    assert exit_code == 0
    assert result["bar_count"] == 6
    assert result["first_bar_time"] == "2025-01-01T00:00:00Z"
    assert result["last_bar_time"] == "2025-01-01T00:05:59Z"
    assert result["dataset_id"].startswith("ds_")
    assert result["experiment_id"].startswith("exp_")
    assert result["evaluation"]["win_rate"] == "NOT_AVAILABLE"


def test_explicit_argv_and_none(capsys, monkeypatch):
    args = [
        "--bars-csv",
        "fixtures/btcusdt_1m_sample.csv",
        "--notes",
        "workbench",
        "--created-at",
        "2026-10-30T23:59:59Z",
        "--parameter",
        "size=3",
    ]
    monkeypatch.setattr(sys, "argv", ["nq-research", *args])
    assert main([]) == 0 and "usage:" in capsys.readouterr().out
    assert main(None) == 0
    implicit = json.loads(capsys.readouterr().out)
    assert main(args) == 0
    explicit = json.loads(capsys.readouterr().out)
    assert implicit["experiment_metadata"].pop("command") == "nq-research"
    assert explicit["experiment_metadata"].pop("command") == "nq-research " + " ".join(args)
    assert implicit == explicit and implicit["experiment_metadata"]["notes"] == ["workbench"]


@pytest.mark.parametrize("mode", ["module", "console"])
def test_both_entry_points(mode, tmp_path):
    command = [sys.executable, "-m", "nq_research"]
    if mode == "console":
        console = shutil.which("nq-research")
        if console is None:
            pytest.skip("当前环境未安装 console script")
        command = [console]
    env = dict(os.environ, PYTHONUTF8="1", PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))

    def run(*args, code=0):
        result = subprocess.run([*command, *args], capture_output=True, encoding="utf-8", env=env, timeout=30)
        assert result.returncode == code, result.stderr
        assert bool(result.stderr) == bool(code)
        return result.stdout

    assert "usage: nq-research" in run()
    args = [
        "--bars-csv",
        "fixtures/btcusdt_1m_sample.csv",
        "--created-at",
        "2026-10-30T23:59:59Z",
        "--notes",
        "workbench",
        "--notes",
        "测试",
        "--parameter",
        "size=3",
    ]
    data = json.loads(run(*args))
    assert data["bar_count"] == 6
    assert data["experiment_metadata"]["notes"] == ["workbench", "测试"]
    assert data["experiment_metadata"]["created_at"] == args[3]
    assert data["experiment_metadata"]["command"] == "nq-research"
    assert "NexusQuant Research Run Summary" in run(*args, "--summary-format", "text")
    assert run("--bars-csv", "missing.csv", code=1) == ""
    output = tmp_path / "factor.json"
    frozen = [
        "--frozen-input",
        "fixtures/java-frozen-v2.json",
        "--factor-output",
        str(output),
        "--created-at",
        args[3],
        "--bootstrap-repetitions",
        "100",
    ]
    summary = json.loads(run(*frozen))
    first = output.read_bytes()
    assert summary["checksum"] == json.loads(first)["checksum"]
    output.write_bytes(b"replace")
    assert json.loads(run(*frozen)) == summary and output.read_bytes() == first
    response = json.loads(run("workbench", "evidence", "verify", "--workspace", str(tmp_path / "private"), code=1))
    assert response["status"] == "FAILED" and "private" not in str(response)
    assert {"schemaVersion", "operation", "reasonCodes", "hashes", "sourceKind", "outputs"} <= response.keys()


@pytest.mark.parametrize(
    "args",
    [
        ["corpus", "slice", "--work", "private", "--symbol", "BTC-USDT"],
        ["corpus", "slice", "--workspace", "private", "--symbol", "BTC-USDT", "--end", "2025-01-01"],
        ["protocol", "prepare", "--workspace", "private", "--template", "daily-paired", "--example", "iid"],
        ["evidence", "verify", "--workspace", "private", "--recompute"],
        ["design", "requirements"],
    ],
)
def test_workbench_usage_is_bounded(args, capsys):
    assert main(["workbench", *args]) == 2
    result = capsys.readouterr()
    assert result.err and "private" not in result.out + result.err
    assert json.loads(result.out)["status"] == "CLI_USAGE_ERROR"


def test_workbench_help(capsys):
    assert main(["workbench", "corpus", "verify", "--help"]) == 0
    assert "--expect-sha256" in json.loads(capsys.readouterr().out)["result"]["usage"]
