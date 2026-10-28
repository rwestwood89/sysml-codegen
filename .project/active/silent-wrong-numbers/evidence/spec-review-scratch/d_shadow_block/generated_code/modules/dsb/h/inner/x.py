"""xModule Module Wrapper

TEAx module for x calculation.

Inputs:
    - q: q parameter

Outputs:
    - x: x result

SysML Source: root-0/model.sysml:10

SysML Source: root-0/model.sysml:10

GAP: Code generator does NOT implement calc logic - only wrapper structure.
Handwritten implementation required in handwritten/dsb/h/inner/x_impl.py
"""

from pydantic import BaseModel, Field, RootModel
from simkit.core.base import ModuleBase, ModuleResult

from generated_code.primitives import Float


class xInput(BaseModel):
    """Input model for xModule.

    Attributes:
        q: q input
    """
    q: float = Field(..., description="q input")


class xModule(ModuleBase[xInput, Float]):
    """TEAx module for x calculation.

Inputs:
    - q: q parameter

Outputs:
    - x: x result

SysML Source: root-0/model.sysml:10

    SysML Source: root-0/model.sysml:10

    Calculation Specification:

    IMPLEMENTATION: See generated_code.handwritten.dsb.h.inner.x_impl
    for manual implementation.

    NOTE: Single-output module - returns Float directly (no MultiOutput needed).
    """

    name: str = "xModule"
    version: str = "v0.1"

    def validate_and_fill_default(
        self, q: float    ) -> xInput:
        """Validate inputs and fill defaults.

        Args:
            q: q input

        Returns:
            Validated input model
        """
        return xInput(q=q)

    def run(
        self, q: float    ) -> ModuleResult[Float]:
        """Execute calculation.

        Args:
            q: q input

        Returns:
            Module result with Float (single-output mode)
        """
        # Validate inputs
        validated_inputs = self.validate_and_fill_default(q)

        # Import handwritten implementation
        from generated_code.handwritten.dsb.h.inner.x_impl import (
            run_x,
        )

        # Execute implementation - returns single value
        x = run_x(validated_inputs)

        # Single output - return Float directly (RootModel[float])
        # TEAx assigns entire return value to the one channel declared in YAML
        return ModuleResult(data=Float(x))
