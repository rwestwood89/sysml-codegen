"""Auto-generated implementation for Sub.

AUTO_IMPLEMENTED = True

SysML Source: root-0/model.sysml:3

SysML Expressions:
    r = a - b
"""

AUTO_IMPLEMENTED = True

from generated_code.modules.per.sub import SubInput


def run_sub(inputs: SubInput) -> float:
    """Execute Sub calculation.

SysML Source: root-0/model.sysml:3

SysML Expressions:
    r = a - b

Args:
    inputs: Input parameters validated against SubInput schema

Returns:
    float: r

Example:
    >>> inputs = SubInput(...)
    >>> result = run_sub(inputs)
    """
    return (inputs.a - inputs.b)
