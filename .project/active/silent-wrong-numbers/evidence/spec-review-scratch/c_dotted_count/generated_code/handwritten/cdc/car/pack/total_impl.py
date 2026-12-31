"""Auto-generated implementation for total.

AUTO_IMPLEMENTED = True

SysML Source: root-0/model.sysml:8

SysML Expressions:
"""

AUTO_IMPLEMENTED = True

from generated_code.modules.cdc.car.pack.total import totalInput


def run_total(inputs: totalInput) -> float:
    """Execute total calculation.

SysML Source: root-0/model.sysml:8

Args:
    inputs: Input parameters validated against totalInput schema

Returns:
    float: total

Example:
    >>> inputs = totalInput(...)
    >>> result = run_total(inputs)
    """
    return (inputs.capacity_0 + inputs.capacity_1)
