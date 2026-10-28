from pydantic import BaseModel, Field


class CdcParams(BaseModel):
    """Parameters from cdc.

    Generated from SysML calculation definitions.
    """
    cdc__car__pack__cells_0__capacity: float = Field(default=3.2, alias="cdc__car__pack__cells[0]__capacity", description="Entry point: capacity")
    cdc__car__pack__cells_1__capacity: float = Field(default=3.2, alias="cdc__car__pack__cells[1]__capacity", description="Entry point: capacity")

    model_config = {"frozen": True, "extra": "forbid", "populate_by_name": True}
