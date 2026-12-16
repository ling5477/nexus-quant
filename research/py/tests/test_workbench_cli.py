"""工作台分流和安装后相同的响应边界，使用显式 argv。"""

import json

import pytest

from nq_research.cli import main


@pytest.mark.parametrize("group", ["corpus", "workspace", "protocol", "design", "disposition", "evidence"])
def test_response_contract_for_each_group(capsys, group):
    assert main(["workbench", group, "--help"]) == 0
    captured = capsys.readouterr()
    value = json.loads(captured.out)
    assert captured.err == ""
    assert value["schemaVersion"] == "workbench-response.v1"
    assert value["status"] == "HELP"
    assert "nq-research workbench " + group in value["result"]["usage"]
    assert value["outputs"] == value["reasonCodes"] == []


def test_invalid_workspace_cannot_fall_back_to_legacy_command(tmp_path, capsys):
    path = tmp_path / "private-workspace"
    assert main(["workbench", "design", "feasibility", "--workspace", str(path), "--example", "iid"]) == 1
    captured = capsys.readouterr()
    assert str(path) not in captured.out + captured.err
    response = json.loads(captured.out)
    assert response["operation"] == "design.feasibility"
    assert response["status"] == "FAILED"
    assert response["outputs"] == [] and not path.exists()
