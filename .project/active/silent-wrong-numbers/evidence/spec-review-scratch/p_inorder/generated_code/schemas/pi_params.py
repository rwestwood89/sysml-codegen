from pydantic import BaseModel, Field


class PiParams(BaseModel):
    """Parameters from pi.

    Generated from SysML calculation definitions.
    """
    PI__plant__big: float = Field(default=10.0, description="Entry point: big")
    PI__plant__small: float = Field(default=3.0, description="Entry point: small")

    model_config = {"frozen": True, "extra": "forbid", "populate_by_name": True}
