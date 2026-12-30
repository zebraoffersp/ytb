"""Which decision function belongs to which recorded engine version (ADR 0013). Unknown versions are refused."""
from experiments import water
from genesis import ENGINE_VERSION, policy
from genesis.engine import Policy

BASE = ENGINE_VERSION
RULES: dict[str, Policy] = {
    BASE: policy.decide,
    f"{BASE}+water-reserve-v1": water.reserve,
    f"{BASE}+water-crowd-v1": water.crowd,
}


def decide_of(version: str) -> Policy:
    if version not in RULES:
        raise ValueError(f"unknown rules {version}")
    return RULES[version]
