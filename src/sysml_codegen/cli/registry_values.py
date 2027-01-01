"""Check which classes the generated registry actually gives to TEAx."""

from __future__ import annotations

import ast
from typing import TYPE_CHECKING

from sysml_codegen.cli.package_values import _match, _unique
from sysml_codegen.generation.module_paths import module_python_path
from sysml_codegen.generation.registry import class_owners, required_exit_point_wrapper_types
from sysml_codegen.resolution.models import ModuleKind, ships_constraint_machinery

if TYPE_CHECKING:
    from sysml_codegen.cli import GenerationConfig
    from sysml_codegen.resolution.models import ComputationGraph


def _classes(graph: ComputationGraph, package: str) -> dict[str, str]:
    """Map each runtime type to its defining class, before any local aliases."""
    result: dict[str, str] = {}
    for module in class_owners(graph.modules):
        name = (
            f"{module.calc_def_name}Module"
            if module.module_kind is ModuleKind.CALCULATION
            else module.module_type.split(".")[-1]
        )
        path = f"{package}.modules.{module_python_path(module).import_path}.{name}"
        previous = result.setdefault(module.module_type, path)
        _match(module.module_type, previous, path)
    return result


def _factory(node: ast.stmt, package: str) -> tuple[ast.List, ast.Dict]:
    match node:
        case ast.FunctionDef(
            name=name,
            decorator_list=[],
            type_params=[],
            args=ast.arguments(posonlyargs=[], args=[], vararg=None, kwonlyargs=[], kwarg=None),
            returns=ast.Name(id="PipelineModuleRegistry"),
            body=[
                ast.Expr(value=ast.Constant(value=str())),
                ast.Return(
                    value=ast.Call(
                        func=ast.Name(id="create_registry"),
                        args=[ast.List() as modules],
                        keywords=[
                            ast.keyword(arg="module_type_override", value=ast.Dict() as types)
                        ],
                    )
                ),
            ],
        ) if name == f"create_{package}_registry":
            return modules, types
    raise ValueError("unexpected registry factory")


def _check(tree: ast.Module, graph: ComputationGraph, package: str) -> None:
    # Resolve symbols to their definitions. Two libraries can export identically
    # named classes, so comparing the local names would miss a swapped alias.
    imports = []
    body = iter(tree.body)
    for node in body:
        if not isinstance(node, ast.ImportFrom):
            break
        if node.level or not node.module:
            raise ValueError("unexpected relative import")
        for symbol in node.names:
            imports.append((symbol.asname or symbol.name, f"{node.module}.{symbol.name}"))
    else:
        raise ValueError("missing registry factory")
    symbols = _unique(imports)
    for name in ("CUSTOM_SCHEMA_TYPES", f"create_{package}_registry"):
        if name in symbols:
            raise ValueError(f"shadowed import {name}")
    _match(
        "builder", "simkit.core.registry_builder.create_registry", symbols.pop("create_registry")
    )
    _match(
        "registry",
        "simkit.core.pipeline_registry.PipelineModuleRegistry",
        symbols.pop("PipelineModuleRegistry"),
    )

    def resolve(expr: ast.expr | None) -> str:
        if not isinstance(expr, ast.Name):
            raise ValueError("expected imported class")
        return symbols[expr.id]

    modules, types = _factory(node, package)
    expected = _classes(graph, package)
    _match(
        "modules",
        _unique([(path, True) for path in expected.values()]),
        _unique([(resolve(e), True) for e in modules.elts]),
    )
    pairs = []
    for key, val in zip(types.keys, types.values, strict=True):
        if not isinstance(val, ast.Constant) or not isinstance(val.value, str):
            raise ValueError("expected literal module type")
        pairs.append((val.value, resolve(key)))
    _match("module_type_override", expected, _unique(pairs))

    schemas = [f"{package}.schemas.{g.name}.{g.class_name}" for g in graph.entry_point_groups]
    if ships_constraint_machinery(graph):
        schemas.extend(
            f"{package}.schemas.constraint_types.{name}"
            for name in ("ConstraintEvaluation", "ConstraintReport")
        )
    schemas.extend(
        f"{package}.primitives.{name}" for name in required_exit_point_wrapper_types(graph)
    )
    if schemas:
        match next(body, None):
            case ast.Assign(
                targets=[ast.Name(id="CUSTOM_SCHEMA_TYPES")], value=ast.List(elts=items)
            ):
                _match("CUSTOM_SCHEMA_TYPES", schemas, [resolve(item) for item in items])
            case _:
                raise ValueError("missing CUSTOM_SCHEMA_TYPES")
    if next(body, None) is not None:
        raise ValueError("unexpected registry statements")
    _match("imports", sorted([*expected.values(), *schemas]), sorted(symbols.values()))


def check_registry_values(graph: ComputationGraph, config: GenerationConfig) -> None:
    """Read and compile the registration file without importing the package."""
    name = "__init__.py"
    try:
        tree = ast.parse((config.output_path / name).read_text(), filename=name)
        compile(tree, name, "exec", dont_inherit=True)
        _check(tree, graph, config.package_name)
    except (KeyError, SyntaxError, ValueError) as error:
        raise ValueError(f"value_mismatch({name}): {error}") from error
