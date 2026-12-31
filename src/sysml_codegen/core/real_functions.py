"""Scalar rendering after live declaration checks or sealed IR admission.

The renderer has its own closed vocabulary. A new upstream declaration alone
cannot authorize executable Python. Snapshot replay needs no live parser.
"""

_SCALARS = {"sqrt": 1, "floor": 1, "min": 2, "max": 2}


def scalar_call(qualified: list[str] | None, arity: int) -> str | None:
    """Reject unknown names and mismatched arity even on the sealed IR path."""
    if qualified is not None and len(qualified) == 2 and qualified[0] == "RealFunctions":
        if _SCALARS.get(qualified[1]) == arity:
            return qualified[1]
    return None
