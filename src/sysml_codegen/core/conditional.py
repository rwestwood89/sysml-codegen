"""Render lazy branches while consuming expression references in source order."""

from collections.abc import Callable

from agentic_mbse.sysml.expression_ir import ExpressionIR, LiteralNode, OperatorNode


def _test(condition: ExpressionIR, render: Callable[[ExpressionIR], str]) -> str | None:
    if (
        isinstance(condition, OperatorNode)
        and condition.operator in ("<", ">", "<=", ">=", "==", "!=")
        and len(condition.operands) == 2
    ):
        left, right = (render(op) for op in condition.operands)
        return f"({left} {condition.operator} {right})"
    elif isinstance(condition, LiteralNode) and type(condition.literal.value) is bool:
        return str(condition.literal.value)
    else:
        return None


def render_conditional(node: OperatorNode, render: Callable[[ExpressionIR], str]) -> str | None:
    """Return None for unsupported predicates so callers can diagnose at the use site."""
    if node.operator != "if" or len(node.operands) != 3:
        return None
    condition, yes, no = node.operands
    test = _test(condition, render)
    if test is None:
        return None
    # Attribute edges are numbered by encounter. Render the condition first
    # even though Python writes the true expression first.
    positive = render(yes)
    negative = render(no)
    return f"({positive} if {test} else {negative})"
