"""Auto-generated implementation for Twice.

AUTO_IMPLEMENTED = True

SysML Source: root-0/model.sysml:3

SysML Expressions:
    r = 2.0 * v
"""

AUTO_IMPLEMENTED = True

from generated_code.modules.dsd.twice import TwiceInput


def run_twice(inputs: TwiceInput) -> float:
    """Execute Twice calculation.

SysML Source: root-0/model.sysml:3

SysML Expressions:
    r = 2.0 * v

Args:
    inputs: Input parameters validated against TwiceInput schema

Returns:
    float: r

Example:
    >>> inputs = TwiceInput(...)
    >>> result = run_twice(inputs)
    """
    return (2.0 * inputs.v)
