from pydantic import BaseModel, Field


class PrParams(BaseModel):
    """Parameters from pr.

    Generated from SysML calculation definitions.
    """
    PR__plant__big: float = Field(default=10.0, description="Entry point: big")
    PR__plant__small: float = Field(default=3.0, description="Entry point: small")

    model_config = {"frozen": True, "extra": "forbid", "populate_by_name": True}
