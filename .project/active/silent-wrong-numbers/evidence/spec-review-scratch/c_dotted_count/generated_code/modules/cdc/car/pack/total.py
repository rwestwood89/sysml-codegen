"""totalModule Module Wrapper

TEAx module for total calculation.

Inputs:
    - capacity_0: capacity_0 parameter
    - capacity_1: capacity_1 parameter

Outputs:
    - total: total result

SysML Source: root-0/model.sysml:8

SysML Source: root-0/model.sysml:8

GAP: Code generator does NOT implement calc logic - only wrapper structure.
Handwritten implementation required in handwritten/cdc/car/pack/total_impl.py
"""

from pydantic import BaseModel, Field, RootModel
from simkit.core.base import ModuleBase, ModuleResult

from generated_code.primitives import Float


class totalInput(BaseModel):
    """Input model for totalModule.

    Attributes:
        capacity_0: capacity_0 input
        capacity_1: capacity_1 input
    """
    capacity_0: float = Field(..., description="capacity_0 input")
    capacity_1: float = Field(..., description="capacity_1 input")


class totalModule(ModuleBase[totalInput, Float]):
    """TEAx module for total calculation.

Inputs:
    - capacity_0: capacity_0 parameter
    - capacity_1: capacity_1 parameter

Outputs:
    - total: total result

SysML Source: root-0/model.sysml:8

    SysML Source: root-0/model.sysml:8

    Calculation Specification:

    IMPLEMENTATION: See generated_code.handwritten.cdc.car.pack.total_impl
    for manual implementation.

    NOTE: Single-output module - returns Float directly (no MultiOutput needed).
    """

    name: str = "totalModule"
    version: str = "v0.1"

    def validate_and_fill_default(
        self, capacity_0: float, capacity_1: float    ) -> totalInput:
        """Validate inputs and fill defaults.

        Args:
            capacity_0: capacity_0 input
            capacity_1: capacity_1 input

        Returns:
            Validated input model
        """
        return totalInput(capacity_0=capacity_0, capacity_1=capacity_1)

    def run(
        self, capacity_0: float, capacity_1: float    ) -> ModuleResult[Float]:
        """Execute calculation.

        Args:
            capacity_0: capacity_0 input
            capacity_1: capacity_1 input

        Returns:
            Module result with Float (single-output mode)
        """
        # Validate inputs
        validated_inputs = self.validate_and_fill_default(capacity_0, capacity_1)

        # Import handwritten implementation
        from generated_code.handwritten.cdc.car.pack.total_impl import (
            run_total,
        )

        # Execute implementation - returns single value
        total = run_total(validated_inputs)

        # Single output - return Float directly (RootModel[float])
        # TEAx assigns entire return value to the one channel declared in YAML
        return ModuleResult(data=Float(total))
