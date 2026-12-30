from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from genesis import ENGINE_VERSION, SCHEMA_VERSION

router = APIRouter()


class Health(BaseModel):
    status: Literal["ok"]
    engine_version: str
    schema_version: int
    active_run_id: str | None
    model_available: bool


@router.get("/health")
def health() -> Health:
    # M0 has no RunManager and no model adapter, so these two are constants.
    return Health(
        status="ok",
        engine_version=ENGINE_VERSION,
        schema_version=SCHEMA_VERSION,
        active_run_id=None,
        model_available=False,
    )
