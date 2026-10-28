"""TwiceModule Module Wrapper

TEAx module for Twice calculation.

Inputs:
    - v: v parameter

Outputs:
    - r: r result

SysML Source: root-0/model.sysml:3

SysML Source: root-0/model.sysml:3

GAP: Code generator does NOT implement calc logic - only wrapper structure.
Handwritten implementation required in handwritten/dsd/twice_impl.py
"""

from pydantic import BaseModel, Field, RootModel
from simkit.core.base import ModuleBase, ModuleResult

from generated_code.primitives import Float


class TwiceInput(BaseModel):
    """Input model for TwiceModule.

    Attributes:
        v: v input
    """
    v: float = Field(..., description="v input")


class TwiceModule(ModuleBase[TwiceInput, Float]):
    """TEAx module for Twice calculation.

Inputs:
    - v: v parameter

Outputs:
    - r: r result

SysML Source: root-0/model.sysml:3

    SysML Source: root-0/model.sysml:3

    Calculation Specification:
        r = 2.0 * v

    IMPLEMENTATION: See generated_code.handwritten.dsd.twice_impl
    for manual implementation.

    NOTE: Single-output module - returns Float directly (no MultiOutput needed).
    """

    name: str = "TwiceModule"
    version: str = "v0.1"

    def validate_and_fill_default(
        self, v: float    ) -> TwiceInput:
        """Validate inputs and fill defaults.

        Args:
            v: v input

        Returns:
            Validated input model
        """
        return TwiceInput(v=v)

    def run(
        self, v: float    ) -> ModuleResult[Float]:
        """Execute calculation.

        Args:
            v: v input

        Returns:
            Module result with Float (single-output mode)
        """
        # Validate inputs
        validated_inputs = self.validate_and_fill_default(v)

        # Import handwritten implementation
        from generated_code.handwritten.dsd.twice_impl import (
            run_twice,
        )

        # Execute implementation - returns single value
        r = run_twice(validated_inputs)

        # Single output - return Float directly (RootModel[float])
        # TEAx assigns entire return value to the one channel declared in YAML
        return ModuleResult(data=Float(r))
