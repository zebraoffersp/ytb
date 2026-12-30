"""Immutable run configuration with strict validation."""
from dataclasses import dataclass

from .canonical import digest
from .scenarios import SCENARIOS, Scenario

ALLOWED_POPULATIONS = (30, 100)  # ADR 0002
MAP_SIZE = 64
MAX_SEED = 2**32 - 1
MAX_TICKS = 24000


class ConfigError(ValueError):
    pass


def _exact_keys(value: object, keys: set[str], where: str) -> dict:
    if not isinstance(value, dict) or set(value) != keys:
        raise ConfigError(f"{where} must have exactly these fields: {sorted(keys)}")
    return value


def _integer(raw: dict, key: str, low: int, high: int) -> int:
    value = raw[key]
    if type(value) is not int or not low <= value <= high:
        raise ConfigError(f"{key} must be an integer in {low}..{high}")
    return value


def _constant(raw: dict, key: str, expected: object) -> None:
    if type(raw[key]) is not type(expected) or raw[key] != expected:
        raise ConfigError(f"{key} must be {expected!r}")


@dataclass(frozen=True, slots=True)
class RunConfig:
    scenario_version: str
    seed: int
    population: int
    max_ticks: int
    mode: str
    config_hash: str

    @classmethod
    def from_dict(cls, raw: object) -> "RunConfig":
        raw = _exact_keys(
            raw,
            {"schema_version", "scenario_version", "seed", "width", "height", "population", "max_ticks", "mode", "hybrid"},
            "config",
        )
        _constant(raw, "schema_version", 1)
        if not isinstance(raw["scenario_version"], str) or raw["scenario_version"] not in SCENARIOS:
            raise ConfigError(f"scenario_version must be one of {tuple(SCENARIOS)}")
        _constant(raw, "width", MAP_SIZE)
        _constant(raw, "height", MAP_SIZE)
        if type(raw["population"]) is not int or raw["population"] not in ALLOWED_POPULATIONS:
            raise ConfigError(f"population must be one of {ALLOWED_POPULATIONS}")
        if raw["mode"] not in ("rule", "hybrid"):
            raise ConfigError("mode must be 'rule' or 'hybrid'")
        hybrid = _exact_keys(raw["hybrid"], {"decision_interval_ticks", "max_candidates", "prompt_version"}, "hybrid")
        _integer(hybrid, "decision_interval_ticks", 1, MAX_TICKS)
        _integer(hybrid, "max_candidates", 2, 8)
        _constant(hybrid, "prompt_version", "choose-v1")
        return cls(
            scenario_version=raw["scenario_version"],
            seed=_integer(raw, "seed", 0, MAX_SEED),
            population=raw["population"],
            max_ticks=_integer(raw, "max_ticks", 1, MAX_TICKS),
            mode=raw["mode"],
            config_hash=digest(raw),
        )

    @property
    def scenario(self) -> Scenario:
        return SCENARIOS[self.scenario_version][self.population]
