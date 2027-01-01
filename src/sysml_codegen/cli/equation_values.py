"""Check automatic calculation bodies and the TEAx calls that route their values.

Read the actual files without importing them. Explicitly retained implementations
belong to the package owner. Their wrappers are still generated and checked.
"""

from __future__ import annotations

import ast
from typing import TYPE_CHECKING

from sysml_codegen.cli.constraint_values import _body, _class, _classes, _read, _statements
from sysml_codegen.cli.package_values import _match
from sysml_codegen.core.real_functions import REAL_RUNTIME
from sysml_codegen.generation.module_paths import module_python_path
from sysml_codegen.generation.registry import class_owners
from sysml_codegen.resolution.models import ModuleKind

if TYPE_CHECKING:
    from pathlib import Path

    from sysml_codegen.cli import GenerationConfig
    from sysml_codegen.resolution.models import ComputationGraph, PipelineModule


def _function(node: ast.stmt) -> ast.FunctionDef:
    if not isinstance(node, ast.FunctionDef):
        raise ValueError(f"expected a function on line {node.lineno}")
    if ast.get_docstring(node) is not None:
        node.body = node.body[1:]
    return node


def _wrapper(tree: ast.Module, module: PipelineModule, package: str) -> None:
    name = module.module_type.split(".")[-1]
    stem = name.removesuffix("Module")
    inputs = stem + "Input"
    multiple = len(module.outputs) > 1
    output = stem + "Output" if multiple else "Float"
    paths = module_python_path(module)
    bindings = {p.param_name: p.python_type for p in module.inputs}
    primitives = {"Float"} | (set(bindings.values()) & {"Int", "String", "Bool"})
    imports = [
        "from pydantic import BaseModel, Field, RootModel",
        "from simkit.core.base import ModuleBase, ModuleResult",
        f"from {package}.primitives import {', '.join(sorted(primitives))}",
    ]
    if multiple:
        imports.append(f"from {package}.schemas.{stem.lower()}_output import {output}")
    body = _body(tree)
    _statements("wrapper imports", body[: len(imports)], "\n".join(imports))
    classes = _classes(body[len(imports) :])
    _match("wrapper classes", sorted([name, inputs]), sorted(classes))
    members = _class(classes[name], f"ModuleBase[{inputs}, {output}]")
    _statements("wrapper identity", members[:2], f'name: str = "{name}"\nversion: str = "v0.1"')
    validate, run = map(_function, members[2:])
    # Instances of one class can bind the same named arguments in different
    # orders. The order used in the wrapper's internal positional call matters.
    fields = [p.arg for p in validate.args.args[1:]]
    _match("input names", sorted(bindings), sorted(fields))
    signature = ", ".join(["self", *(f"{k}: {bindings[k]}" for k in fields)])
    keywords = ", ".join(f"{k}={k}" for k in fields)
    _statements(
        "validation",
        [validate],
        f"""def validate_and_fill_default({signature}) -> {inputs}:
    return {inputs}({keywords})""",
    )
    out_names = [
        p.field_name if p.field_name != "root" else p.channel_name.split("__")[-1]
        for p in module.outputs
    ]
    destinations = ", ".join(out_names)
    payload = ", ".join(f"{k}={k}" for k in out_names) if multiple else destinations
    handler = f"run_{str(module.calc_def_name).lower()}"
    _statements(
        "implementation call",
        [run],
        f"""def run({signature}) -> ModuleResult[{output}]:
    validated_inputs = self.validate_and_fill_default({", ".join(fields)})
    from {package}.handwritten.{paths.impl_import_path} import {handler}
    {destinations} = {handler}(validated_inputs)
    return ModuleResult(data={output}({payload}))""",
    )


def _implementation(tree: ast.Module, module: PipelineModule, package: str) -> None:
    inputs = module.module_type.split(".")[-1].removesuffix("Module") + "Input"
    count = len(module.outputs)
    returns = "float" if count == 1 else "tuple[" + ", ".join(["float"] * count) + "]"
    path = module_python_path(module)
    imports = f"from {package}.modules.{path.import_path} import {inputs}"
    name = f"run_{str(module.calc_def_name).lower()}"
    *prefix, fn = _body(tree)
    function = _function(fn)
    auto = module.auto_impl_context
    if auto is None:
        _statements("manual imports", prefix, imports)
        # A stub can explain the missing calculation, never return a number.
        (stop,) = function.body
        if not (
            isinstance(stop, ast.Raise)
            and isinstance(stop.exc, ast.Call)
            and len(stop.exc.args) == 1
            and isinstance(stop.exc.args[0], ast.Constant)
            and isinstance(stop.exc.args[0].value, str)
        ):
            raise ValueError("expected a manual implementation stub")
        lines = [f"raise NotImplementedError({stop.exc.args[0].value!r})"]
    else:
        _match("automatic output count", count, len(auto.output_expressions))
        _match("declared output count", count, auto.output_count)
        steps = [f"{s.name} = {s.expression}" for s in auto.execution_steps]
        outputs = [o.expression for o in auto.output_expressions]
        if count == 1:
            _match("scalar return", outputs[0], auto.single_output_expression)
            result = outputs[0]
        else:
            _match(
                "tuple order",
                [p.field_name for p in module.outputs],
                [o.name for o in auto.output_expressions],
            )
            result = "(" + ", ".join(outputs) + ")"
        lines = [*steps, f"return {result}"]
        runtime = REAL_RUNTIME if any("_sysml_real(" in line for line in lines) else ""
        _statements(
            "automatic imports and scalar functions",
            prefix,
            f"AUTO_IMPLEMENTED = True\n{imports}\n{runtime}",
        )
    expected = f"def {name}(inputs: {inputs}) -> {returns}:\n    " + "\n    ".join(lines)
    _statements(name, [function], expected)


def check_equation_values(
    graph: ComputationGraph, config: GenerationConfig, preserved: set[Path]
) -> None:
    for module in class_owners(graph.modules):
        if module.module_kind in (ModuleKind.CONSTRAINT, ModuleKind.REPORT_AGGREGATOR):
            continue
        path = module_python_path(module)
        wrapper = f"modules/{path.full_path}"
        implementation = f"handwritten/{path.full_path.removesuffix('.py')}_impl.py"
        for relative, verify in ((wrapper, _wrapper), (implementation, _implementation)):
            file = config.output_path / relative
            if relative == implementation and file in preserved:
                continue
            try:
                verify(_read(file), module, config.package_name)
            except (SyntaxError, ValueError, KeyError) as error:
                raise ValueError(f"value_mismatch({relative}): {module.name}: {error}") from error
