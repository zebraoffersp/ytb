import pytest

from genesis.config import ConfigError, RunConfig


def test_default_is_100_residents(raw_config):
    assert RunConfig.from_dict(raw_config()).population == 100


def test_population_30_is_allowed_and_changes_the_config_hash(raw_config):
    small, default = RunConfig.from_dict(raw_config(population=30)), RunConfig.from_dict(raw_config())
    assert small.population == 30
    assert small.config_hash != default.config_hash


@pytest.mark.parametrize(
    "overrides",
    [
        *({"population": p} for p in (0, 1, 29, 31, 99, 101, 100.0, "100", True, None)),
        *({"seed": s} for s in (-1, 2**32, 1.0, True, "42")),
        {"width": 32},
        {"height": 65},
        {"max_ticks": 0},
        {"max_ticks": 24001},
        {"mode": "cloud"},
        {"schema_version": 2},
        {"schema_version": True},
        {"scenario_version": "island-v2"},
        {"scenario_version": []},
        {"unexpected": 1},
        {"hybrid": {}},
        {"hybrid": {"decision_interval_ticks": 24, "max_candidates": 9, "prompt_version": "choose-v1"}},
    ],
)
def test_invalid_config_is_rejected(raw_config, overrides):
    with pytest.raises(ConfigError):
        RunConfig.from_dict(raw_config(**overrides))


@pytest.mark.parametrize("raw", [None, [], {}, "config"])
def test_non_config_input_is_rejected(raw):
    with pytest.raises(ConfigError):
        RunConfig.from_dict(raw)
