from __future__ import annotations

import sys

import pytest

from app.evaluation import cli


def test_cli_catalog_separates_formal_diagnostic_and_legacy(capsys):
    cli.main(["list"])

    output = capsys.readouterr().out
    assert "govukEvidenceTestSet250_v3.jsonl" in output
    assert "govukThreeAgentWorkflowSet_v2.jsonl" in output
    assert "govukFeeAccuracyTestSet_v3.jsonl" in output
    assert "formal" in output
    assert "diagnostic" in output
    assert "legacy" in output


def test_cli_dispatches_formal_agent_run_with_fixed_dataset(monkeypatch):
    captured = []

    def handler():
        captured.extend(sys.argv[1:])

    monkeypatch.setattr(cli, "load_handler", lambda target: handler)

    cli.main(["agents", "run", "--limit", "5"])

    assert captured == ["--dataset", "all", "--limit", "5"]


def test_cli_keeps_workflow_diagnostic_out_of_formal_agent_command():
    with pytest.raises(SystemExit, match="fixes --dataset"):
        cli.main(["agents", "run", "--dataset", "workflow"])


def test_cli_dispatches_workflow_only_from_diagnostics(monkeypatch):
    captured = []

    def handler():
        captured.extend(sys.argv[1:])

    monkeypatch.setattr(cli, "load_handler", lambda target: handler)

    cli.main(["diagnostics", "workflow", "--limit", "2"])

    assert captured == ["--dataset", "workflow", "--limit", "2"]
