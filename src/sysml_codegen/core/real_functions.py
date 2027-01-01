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


# Shared by the automatic implementation writer and its on-disk syntax check.
REAL_RUNTIME = '''def _sysml_real(name, *arguments):
    """Standard scalar real functions on finite inputs."""
    import math

    if any(type(x) not in (int, float) or not math.isfinite(x) for x in arguments):
        raise ValueError(f"RealFunctions::{name} requires finite real operands")
    if name == "sqrt":
        if arguments[0] < 0:
            raise ValueError("RealFunctions::sqrt requires a nonnegative argument")
        return math.sqrt(arguments[0])
    if name == "floor":
        return math.floor(arguments[0])
    if name == "max":
        return max(*arguments)
    if name == "min":
        return min(*arguments)
    raise ValueError(f"unknown scalar function {name!r}")'''
