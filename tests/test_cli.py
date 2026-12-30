"""Exercise the CLI through the same streams a caller would parse."""

import json

from typer.testing import CliRunner

from sherlog.cli import app

runner = CliRunner()


def test_json_stdout_is_one_document(tmp_path):
    log = tmp_path / "demo.log"
    log.write_text("2026-03-15 12:00:00 INFO ready\n")
    service = "[bold]" + "demo" * 30 + "[/bold]"
    result = runner.invoke(app, ["--file", str(log), "--service", service, "--output", "json"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["event_count"] == 1
    assert data["services"] == [service]
    assert data["anomalies"] == []
    assert "Reading" in result.stderr


def test_json_from_stdin_with_markdown_save(tmp_path):
    report = tmp_path / "report.md"
    result = runner.invoke(
        app,
        ["--stdin", "-o", "json", "--save", str(report)],
        input='{"time":"2026-03-15T12:00:00Z","level":"info","msg":"ready"}\n',
    )

    assert result.exit_code == 0
    assert json.loads(result.stdout)["event_count"] == 1
    assert report.read_text().strip()


def test_json_error_does_not_write_to_stdout():
    result = runner.invoke(app, ["--output", "json"])

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "Provide at least one" in result.stderr
