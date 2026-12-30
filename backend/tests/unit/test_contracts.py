import ast
import json
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[3]


def test_runtime_is_python_312_x64():
    assert sys.version_info[:2] == (3, 12)
    assert sys.maxsize > 2**32


def test_default_config_is_offline_rule_mode():
    config = json.loads((ROOT / "spec/config.default.json").read_text(encoding="utf-8"))
    assert config["mode"] == "rule"
    assert config["population"] == 100
    llm = json.loads((ROOT / "spec/llm.default.json").read_text(encoding="utf-8"))
    assert llm["enabled"] is False
    assert llm["budget"]["max_total_tokens"] == 0
    assert llm["base_url"] is None
    assert all(task["model"] is None for task in llm["tasks"].values())
    assert "api_key" not in llm


def test_llm_settings_are_not_part_of_the_hashed_run_config():
    config = json.loads((ROOT / "spec/config.default.json").read_text(encoding="utf-8"))
    assert set(config["hybrid"]) == {"decision_interval_ticks", "max_candidates", "prompt_version"}


def test_synthetic_example_matches_event_schema():
    schema = json.loads((ROOT / "spec/event.schema.json").read_text(encoding="utf-8"))
    event = json.loads((ROOT / "examples/synthetic-event.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.Draft202012Validator(schema).validate(event)


def test_genesis_package_does_not_import_ui_or_llm_libraries():
    forbidden = {"fastapi", "starlette", "uvicorn", "openai", "anthropic", "httpx"}
    files = list((ROOT / "backend/genesis").rglob("*.py"))
    assert files
    for path in files:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            assert not forbidden & {name.split(".")[0] for name in names}, path
