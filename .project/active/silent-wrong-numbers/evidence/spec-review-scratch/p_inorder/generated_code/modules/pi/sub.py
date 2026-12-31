"""SubModule Module Wrapper

TEAx module for Sub calculation.

Inputs:
    - a: a parameter
    - b: b parameter

Outputs:
    - r: r result

SysML Source: root-0/model.sysml:3

SysML Source: root-0/model.sysml:3

GAP: Code generator does NOT implement calc logic - only wrapper structure.
Handwritten implementation required in handwritten/pi/sub_impl.py
"""

from pydantic import BaseModel, Field, RootModel
from simkit.core.base import ModuleBase, ModuleResult

from generated_code.primitives import Float


class SubInput(BaseModel):
    """Input model for SubModule.

    Attributes:
        a: a input
        b: b input
    """
    a: float = Field(..., description="a input")
    b: float = Field(..., description="b input")


class SubModule(ModuleBase[SubInput, Float]):
    """TEAx module for Sub calculation.

Inputs:
    - a: a parameter
    - b: b parameter

Outputs:
    - r: r result

SysML Source: root-0/model.sysml:3

    SysML Source: root-0/model.sysml:3

    Calculation Specification:
        r = a - b

    IMPLEMENTATION: See generated_code.handwritten.pi.sub_impl
    for manual implementation.

    NOTE: Single-output module - returns Float directly (no MultiOutput needed).
    """

    name: str = "SubModule"
    version: str = "v0.1"

    def validate_and_fill_default(
        self, a: float, b: float    ) -> SubInput:
        """Validate inputs and fill defaults.

        Args:
            a: a input
            b: b input

        Returns:
            Validated input model
        """
        return SubInput(a=a, b=b)

    def run(
        self, a: float, b: float    ) -> ModuleResult[Float]:
        """Execute calculation.

        Args:
            a: a input
            b: b input

        Returns:
            Module result with Float (single-output mode)
        """
        # Validate inputs
        validated_inputs = self.validate_and_fill_default(a, b)

        # Import handwritten implementation
        from generated_code.handwritten.pi.sub_impl import (
            run_sub,
        )

        # Execute implementation - returns single value
        r = run_sub(validated_inputs)

        # Single output - return Float directly (RootModel[float])
        # TEAx assigns entire return value to the one channel declared in YAML
        return ModuleResult(data=Float(r))
