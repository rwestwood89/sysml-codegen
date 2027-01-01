"""Read back the data schemas in a freshly emitted package without importing it."""

from __future__ import annotations

import ast
from typing import TYPE_CHECKING, Any

from sysml_codegen.cli.package_values import _match, _unique
from sysml_codegen.core.qualified_names import params_field_name
from sysml_codegen.generation.module_paths import module_python_path
from sysml_codegen.generation.registry import class_owners
from sysml_codegen.resolution.models import ModuleKind

if TYPE_CHECKING:
    from pathlib import Path

    from sysml_codegen.resolution.models import ComputationGraph


def _read(tree: ast.Module, name: str) -> dict[str, Any]:
    (cls,) = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == name]
    (base,) = cls.bases
    if cls.decorator_list or cls.keywords:
        raise ValueError(f"unexpected class options on {name}")
    fields = []
    config = None
    for node in cls.body:
        if (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            continue
        if (
            isinstance(node, ast.Assign)
            and [ast.unparse(t) for t in node.targets] == ["model_config"]
            and isinstance(node.value, ast.Dict)
        ):
            if config is not None:
                raise ValueError(f"duplicate configuration on {name}")
            config = _unique(
                [
                    (ast.literal_eval(k), ast.literal_eval(v))
                    for k, v in zip(node.value.keys, node.value.values, strict=True)
                    if k is not None
                ]
            )
            if len(config) != len(node.value.keys):
                raise ValueError(f"unexpected configuration unpacking on {name}")
            continue
        if not (
            isinstance(node, ast.AnnAssign)
            and node.simple
            and isinstance(node.target, ast.Name)
            and isinstance(node.value, ast.Call)
            and ast.unparse(node.value.func) == "Field"
        ):
            raise ValueError(f"unexpected {name} declaration on line {node.lineno}")
        call = node.value
        options = _unique([(kw.arg or "**", ast.literal_eval(kw.value)) for kw in call.keywords])
        if not isinstance(options.pop("description", None), str):
            raise ValueError(f"invalid description on {name}.{node.target.id}")
        fields.append(
            (
                node.target.id,
                dict(
                    annotation=ast.unparse(node.annotation),
                    arguments=tuple(ast.unparse(arg) for arg in call.args),
                    options=options,
                ),
            )
        )
    return dict(
        base=ast.unparse(base),
        config=config,
        fields=_unique(fields),
        order=tuple(k for k, _ in fields),
    )


def check_schema_values(graph: ComputationGraph, root: Path) -> None:
    """Compare parameter, wrapper input and multi-output declarations to the graph."""
    seen: dict[str, ast.Module] = {}

    def check(relative, name, base, fields, config=None):
        try:
            if relative not in seen:
                source = (root / relative).read_text()
                seen[relative] = ast.parse(source, filename=relative)
                # parse alone accepts some invalid programs, e.g. repeated keywords.
                compile(seen[relative], relative, "exec", dont_inherit=True)
            expected = dict(
                base=base, config=config, fields=_unique(fields), order=tuple(k for k, _ in fields)
            )
            actual = _read(seen[relative], name)
            # Named inputs can arrive in different orders at uses of a shared class.
            # Multi-output results are positional, so their order must agree.
            if base == "BaseModel" and config is None:
                del expected["order"], actual["order"]
            _match(name, expected, actual)
        except (SyntaxError, ValueError) as error:
            raise ValueError(f"value_mismatch({relative}): {name}: {error}") from error

    for group in graph.entry_point_groups:
        fields = []
        for entry in group.parameters:
            name = params_field_name(entry.qualified_name)
            options: dict[str, Any] = {}
            if name != entry.qualified_name:
                options["alias"] = entry.qualified_name
            if entry.default_value is not None:
                options["default"] = entry.default_value
                if entry.python_type in {"int", "bool"}:
                    options["validate_default"] = True
            fields.append((name, dict(annotation=entry.python_type, arguments=(), options=options)))
        check(
            f"schemas/{group.name}.py",
            group.class_name,
            "BaseModel",
            fields,
            dict(frozen=True, extra="forbid", populate_by_name=True),
        )

    for module in class_owners(graph.modules):
        if module.module_kind in (ModuleKind.CONSTRAINT, ModuleKind.REPORT_AGGREGATOR):
            continue
        stem = module.module_type.split(".")[-1].removesuffix("Module")
        check(
            f"modules/{module_python_path(module).full_path}",
            f"{stem}Input",
            "BaseModel",
            [
                (p.param_name, dict(annotation=p.python_type, arguments=("...",), options={}))
                for p in module.inputs
            ],
        )
        if len(module.outputs) > 1:
            check(
                f"schemas/{stem.lower()}_output.py",
                f"{stem}Output",
                "MultiOutput",
                [
                    (p.field_name, dict(annotation=p.python_type, arguments=(), options={}))
                    for p in module.outputs
                ],
            )
