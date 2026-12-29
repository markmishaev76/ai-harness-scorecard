"""Exercise the Click entry point with real, temporary repositories."""

from __future__ import annotations

import json
from importlib.metadata import version
from typing import TYPE_CHECKING

import pytest
from click.testing import CliRunner

from ai_harness_scorecard.cli import main

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "demo project"
    path.mkdir()
    (path / "README.md").write_text("# Demo\n", encoding="utf-8")
    (path / "main.py").write_text("print('hello')\n", encoding="utf-8")
    return path


def test_assess_terminal(repo: Path) -> None:
    result = CliRunner().invoke(main, ["assess", str(repo)])

    assert result.exit_code == 0, result.output
    assert "Grade:" in result.stdout
    assert "/100" in result.stdout
    assert "Category Scores" in result.stdout


def test_assess_json_and_badge(repo: Path, tmp_path: Path) -> None:
    badge = tmp_path / "reports" / "badge.json"
    result = CliRunner().invoke(
        main, ["assess", str(repo), "--format", "json", "--badge", str(badge)]
    )

    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["repo_name"] == repo.name
    assert report["total_checks"] > 0
    data = json.loads(badge.read_text(encoding="utf-8"))
    assert data["schemaVersion"] == 1
    assert data["message"] == f"{report['grade']} {report['overall_score']:.0f}/100"


def test_assess_markdown(repo: Path) -> None:
    result = CliRunner().invoke(main, ["assess", str(repo), "--format", "markdown"])

    assert result.exit_code == 0, result.output
    assert result.stdout.startswith(f"# AI Harness Scorecard: {repo.name}")
    assert "## Summary" in result.stdout
    assert "## References" in result.stdout


def test_assess_output_writes_json_instead_of_stdout(repo: Path, tmp_path: Path) -> None:
    output = tmp_path / "report.json"
    result = CliRunner().invoke(
        main, ["assess", str(repo), "--format", "json", "--output", str(output)]
    )

    assert result.exit_code == 0, result.output
    report = output.read_text(encoding="utf-8")
    assert json.loads(report)["repo_name"] == repo.name
    # Click 8.1 mixes stderr progress messages into stdout.
    assert report not in result.stdout


def test_assess_output_defaults_to_markdown(repo: Path, tmp_path: Path) -> None:
    output = tmp_path / "report.md"
    result = CliRunner().invoke(main, ["assess", str(repo), "-o", str(output)])

    assert result.exit_code == 0, result.output
    assert output.read_text(encoding="utf-8").startswith(f"# AI Harness Scorecard: {repo.name}")
    assert "Report written to" in result.stdout


def test_version() -> None:
    result = CliRunner().invoke(main, ["--version"])

    assert result.exit_code == 0, result.output
    assert version("ai-harness-scorecard") in result.stdout


def test_assess_missing_path(tmp_path: Path) -> None:
    result = CliRunner().invoke(main, ["assess", str(tmp_path / "does-not-exist")])

    assert result.exit_code == 2
    assert "does-not-exist" in result.output


def test_assess_empty_directory(tmp_path: Path) -> None:
    result = CliRunner().invoke(main, ["assess", str(tmp_path), "--format", "json"])

    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["grade"] == "F"
    assert 0 <= report["overall_score"] < 50
