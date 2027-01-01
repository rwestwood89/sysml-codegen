"""Reconcile written entry values and pipeline wires before sealing a generated graph."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import yaml

from sysml_codegen.contracts.seal import PackageSealError
from sysml_codegen.core.qualified_names import params_field_name

if TYPE_CHECKING:
    from sysml_codegen.cli import GenerationConfig
    from sysml_codegen.resolution.models import ComputationGraph


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for key, value in pairs:
        if key in values:
            raise ValueError(f"duplicate key {key!r}")
        values[key] = value
    return values


def _strings(node: yaml.Node) -> Any:
    """Generated pipelines use only mappings and strings. Check tags before key collapse."""
    if isinstance(node, yaml.ScalarNode) and node.tag == "tag:yaml.org,2002:str":
        return node.value
    if isinstance(node, yaml.MappingNode) and node.tag == "tag:yaml.org,2002:map":
        pairs = []
        for key, value in node.value:
            if not isinstance(key, yaml.ScalarNode):
                raise ValueError("expected scalar key")
            pairs.append((_strings(key), _strings(value)))
        return _unique(pairs)
    raise ValueError(f"expected mapping or string, found {node!r}")


def _match(path: str, expected: Any, actual: Any) -> None:
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key, value in expected.items():
            if key not in actual:
                raise ValueError(f"{path}: missing {key!r}")
            _match(f"{path}.{key}", value, actual[key])
        for key in sorted(actual.keys() - expected.keys()):
            raise ValueError(f"{path}: unexpected {key!r}")
    elif type(expected) is not type(actual) or expected != actual:
        raise ValueError(f"{path}: expected {expected!r}, found {actual!r}")


def _modules(graph: ComputationGraph) -> dict[str, Any]:
    """Reconstruct the runtime addresses from graph identities, independently of Jinja."""
    groups = graph.entry_point_groups
    entries = {(g.name, p.qualified_name) for g in groups for p in g.parameters}
    loader: dict[str, Any] = {"module_type": "EntryPoint"}
    if groups:
        loader["inputs"] = _unique(
            [(g.name, f"{g.class_name} ../inputs/{g.json_filename}") for g in groups]
        )
    modules = [("entry_fusion", loader)]
    channels: dict[str, str] = {}
    exits: dict[str, str] = {}
    filenames: dict[str, str] = {}
    for alias in graph.output_aliases:
        filenames.setdefault(alias.canonical_channel, alias.output_filename)
    for module in graph.modules:
        record: dict[str, Any] = {"module_type": module.module_type}
        inputs = []
        for port in module.inputs:
            source = port.source
            group, key = source.param_group, source.qualified_name
            channel = source.producer_channel
            if source.source_type == "entry_point" and key and (group, key) in entries:
                address = f"{group}.{params_field_name(key)}"
            elif (
                source.source_type == "module_output"
                and channel is not None
                and channel in channels
            ):
                address = channels[channel]
            else:
                raise ValueError(f"{module.name}.{port.param_name}: missing producer for {source}")
            inputs.append((port.param_name, f"{port.python_type} {address}"))
        if inputs:
            record["inputs"] = _unique(inputs)
        outputs = []
        for output in module.outputs:
            name = output.channel_name
            if name in channels:
                raise ValueError(f"{module.name}: duplicate producer for {name!r}")
            root = output.field_name == "root"
            channels[name] = name + ".root" if root else name
            kind = f"RootModel[{output.python_type}]" if root else output.python_type
            outputs.append((output.field_name, f"{kind} {name}"))
            exits[name] = f"{kind} {filenames.get(name, name + '.json')}"
        if outputs:
            record["outputs"] = _unique(outputs)
        modules.append((module.name, record))
    if exits:
        modules.append(("exit_point", {"module_type": "ExitPoint", "outputs": exits}))
    return _unique(modules)


def check_package_values(graph: ComputationGraph, config: GenerationConfig) -> None:
    """Read back exactly what a new package will publish, without importing generated code."""
    relative = f"pipelines/{config.pipeline_name}.yaml"
    try:
        node = yaml.compose((config.output_path / relative).read_text(), Loader=yaml.SafeLoader)
        if not isinstance(node, yaml.MappingNode):
            raise ValueError("pipeline must be a mapping")
        document = _strings(node)
        _match("modules", _modules(graph), document.get("modules"))
        for group in graph.entry_point_groups:
            relative = f"inputs/{group.json_filename}"
            actual = json.loads(
                (config.output_path / relative).read_text(), object_pairs_hook=_unique
            )
            expected = _unique([(p.qualified_name, p.default_value) for p in group.parameters])
            _match(group.name, expected, actual)
    except (OSError, ValueError, yaml.YAMLError) as error:
        raise PackageSealError(kind="value_mismatch", path=relative, message=str(error)) from error
