from pydantic import BaseModel, Field


class DsdParams(BaseModel):
    """Parameters from dsd.

    Generated from SysML calculation definitions.
    """
    dsd__h__inner__x: float = Field(default=1.0, description="Entry point: x")

    model_config = {"frozen": True, "extra": "forbid", "populate_by_name": True}
