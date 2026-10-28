"""Auto-generated implementation for x.

AUTO_IMPLEMENTED = True

SysML Source: root-0/model.sysml:10

SysML Expressions:
"""

AUTO_IMPLEMENTED = True

from generated_code.modules.dsb.h.inner.x import xInput


def run_x(inputs: xInput) -> float:
    """Execute x calculation.

SysML Source: root-0/model.sysml:10

Args:
    inputs: Input parameters validated against xInput schema

Returns:
    float: x

Example:
    >>> inputs = xInput(...)
    >>> result = run_x(inputs)
    """
    return (inputs.q * 2.0)
