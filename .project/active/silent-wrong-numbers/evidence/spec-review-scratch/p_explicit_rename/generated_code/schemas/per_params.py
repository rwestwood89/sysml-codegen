from pydantic import BaseModel, Field


class PerParams(BaseModel):
    """Parameters from per.

    Generated from SysML calculation definitions.
    """
    PER__plant__big: float = Field(default=10.0, description="Entry point: big")
    PER__plant__small: float = Field(default=3.0, description="Entry point: small")

    model_config = {"frozen": True, "extra": "forbid", "populate_by_name": True}
