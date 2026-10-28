from pydantic import BaseModel, Field


class DsbParams(BaseModel):
    """Parameters from dsb.

    Generated from SysML calculation definitions.
    """
    dsb__h__inner__q: float = Field(default=100.0, description="Entry point: q")

    model_config = {"frozen": True, "extra": "forbid", "populate_by_name": True}
