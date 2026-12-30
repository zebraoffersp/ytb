import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app.main import app
from genesis import ENGINE_VERSION, cli


def test_health_matches_contract():
    response = TestClient(app).get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "engine_version": ENGINE_VERSION,
        "schema_version": 1,
        "active_run_id": None,
        "model_available": False,
    }


@pytest.mark.parametrize(
    ("origin", "allowed"),
    [("http://127.0.0.1:5173", "http://127.0.0.1:5173"), ("http://evil.example", None)],
)
def test_cors_allows_only_the_exact_ui_origin(origin, allowed):
    response = TestClient(app).get("/api/v1/health", headers={"Origin": origin})
    assert response.headers.get("access-control-allow-origin") == allowed


def test_cli_schema_check_runs_as_a_process():
    result = subprocess.run(
        [sys.executable, "-m", "genesis.cli", "schema-check"], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stderr
    assert "SCHEMA OK: version 1" in result.stdout


def test_cli_schema_check_does_not_create_missing_database(tmp_path):
    path = tmp_path / "missing.db"
    assert cli.main(["schema-check", "--db", str(path)]) == cli.EXIT_FAILED
    assert not path.exists()


@pytest.mark.parametrize("command", sorted(cli.PLANNED))
def test_unimplemented_commands_fail_loudly(command, capsys):
    assert cli.main([command]) == cli.EXIT_NOT_IMPLEMENTED
    assert "NOT IMPLEMENTED" in capsys.readouterr().err
