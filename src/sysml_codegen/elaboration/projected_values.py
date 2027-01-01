"""Reconcile completed public wires with the graph that requested them.

Do not read the projector's mutable module, channel or entry point indexes.
An omission there would otherwise disappear from both sides of the check.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field

from agentic_mbse.sysml.executable_profile import Eligibility

from sysml_codegen.core.qualified_names import (
    get_channel_name,
    sanitize_name,
    sanitize_qualified_name,
)
from sysml_codegen.elaboration.graph import (
    CalcNode,
    ConstraintNode,
    InstanceGraph,
    LiteralInput,
    NodeRef,
    ProducerRef,
)
from sysml_codegen.elaboration.identity import (
    ConsumerPortId,
    ExpressionPortId,
    NodeId,
    OccurrenceId,
    OutputPortId,
)
from sysml_codegen.resolution.models import (
    ComputationGraph,
    EntryPoint,
    EntryPointType,
    InputSource,
    ModuleKind,
    ModuleOutput,
    PipelineModule,
)


@dataclass
class ConfirmedOrigins:
    """Gather identities while matching the completed projection to typed edges."""

    modules: dict[str, NodeId] = field(default_factory=dict)
    attributes: dict[NodeId, str] = field(default_factory=dict)
    channels: dict[OutputPortId, str] = field(default_factory=dict)


def _channel(graph: InstanceGraph, port: OutputPortId) -> str:
    producer = graph.calcs[port.calculation]
    return get_channel_name(producer.display_path, producer.output_names[port.output])


def _check_inputs(
    graph: InstanceGraph,
    node: CalcNode | ConstraintNode,
    module: PipelineModule,
    params: dict[str, EntryPoint],
    consumed: set[str],
    origins: ConfirmedOrigins | None,
) -> str | None:
    if origins is not None:
        origins.modules[module.name] = node.node_id
    by_name = {value.param_name: value for value in module.inputs}
    names: set[str] = set()
    for port, raw in node.input_names.items():
        name = sanitize_name(raw)
        if (
            isinstance(node, CalcNode)
            and isinstance(port, ExpressionPortId)
            and port.reference_ordinal in node.aggregation_reference_ordinals
        ):
            name += f"_{port.edge_ordinal}"
        # A computed expression may use one producer repeatedly.
        names.add(name)
        value = by_name.get(name)
        site = f"{module.name}.{name}"
        meta = node.input_metadata[port]
        if (
            value is None
            or value.python_type != meta.python_type
            or value.default_value != meta.default_value
            or type(value.default_value) is not type(meta.default_value)
        ):
            return f"missing or changed input {site}"
        if isinstance(node, ConstraintNode):
            formal = value.formal_identity
            provenance = meta.formal_provenance
            if (
                not isinstance(port, ConsumerPortId)
                or provenance is None
                or provenance.declaration_id != port.formal
                or formal is None
                or formal.raw_name != provenance.raw_name
                or formal.qualified_name != provenance.qualified_name
            ):
                return f"changed constraint formal {site}"
        elif value.formal_identity is not None:
            return f"unexpected constraint formal {site}"
        edge = node.inputs.get(port)
        if isinstance(edge, ProducerRef):
            channel = _channel(graph, edge.target)
            if value.source != InputSource(source_type="module_output", producer_channel=channel):
                return f"{site} must read output {channel}"
            continue
        owner: str | None
        if isinstance(edge, NodeRef):
            attr = graph.attrs[edge.target]
            qualified, simple, owner = attr.display_path, attr.display_name, None
            kind, default = EntryPointType.DESIGN_ATTRIBUTE, attr.value
        else:
            qualified, simple, owner = f"{node.display_path}__{name}", name, node.display_path
            if isinstance(edge, LiteralInput):
                kind, default = EntryPointType.USAGE_LITERAL, edge.value
            else:
                kind, default = EntryPointType.LIBRARY_DEFAULT, meta.default_value
        param = params.get(qualified)
        if param is None or value.source != InputSource(
            source_type="entry_point", param_group=param.param_group, qualified_name=qualified
        ):
            return f"{site} must read parameter {qualified}"
        if (
            param.simple_name != simple
            or param.source_calc_usage != owner
            or param.entry_type != kind
            or param.python_type != meta.python_type
            or param.unit_text != meta.unit
            or param.unresolved_default_kind != meta.unresolved_default_kind
            or param.default_value != default
        ):
            return f"changed parameter {qualified} for {site}"
        if origins is not None and isinstance(edge, NodeRef):
            origins.attributes[edge.target] = qualified
        consumed.add(qualified)
    if len(module.inputs) != len(names) or names != by_name.keys():
        return f"unexpected or repeated input on {module.name}"
    return None


def _selected_names(complete: ComputationGraph, roots: set[str]) -> set[str]:
    """Check the cut via public wires, independently of typed closure traversal."""
    modules = {m.name: m for m in complete.modules}
    producers = {o.channel_name: m.name for m in complete.modules for o in m.outputs}
    pending = list(roots)
    pending.extend(
        m.name
        for m in complete.modules
        if m.module_kind in (ModuleKind.CONSTRAINT, ModuleKind.REPORT_AGGREGATOR)
    )
    needed: set[str] = set()
    while pending:
        name = pending.pop()
        if name in needed:
            continue
        needed.add(name)
        for value in modules[name].inputs:
            channel = value.source.producer_channel
            if channel is not None:
                pending.append(producers[channel])
    return needed


def projection_mismatch(
    graph: InstanceGraph,
    result: ComputationGraph,
    identity: Callable[[ConstraintNode], tuple[str, str, str]],
    *,
    origins: ConfirmedOrigins | None = None,
    selection: tuple[ComputationGraph, set[str]] | None = None,
) -> str | None:
    modules = {m.name: m for m in result.modules}
    if len(modules) != len(result.modules) or result.execution_order != list(modules):
        return "repeated module or inconsistent execution order"
    seen: set[str] = set()
    for ordinal, module in enumerate(result.modules):
        if module.execution_order != ordinal:
            return f"wrong execution position for {module.name}"
        for value in module.inputs:
            channel = value.source.producer_channel
            if channel is not None and channel not in seen:
                return f"missing upstream output {channel} for {module.name}.{value.param_name}"
        seen.update(output.channel_name for output in module.outputs)
    params: dict[str, EntryPoint] = {}
    for group in result.entry_point_groups:
        for param in group.parameters:
            if param.param_group != group.name or param.qualified_name in params:
                return f"misplaced or repeated parameter {param.qualified_name}"
            params[param.qualified_name] = param
    consumed: set[str] = set()
    selected = _selected_names(*selection) if selection is not None else None
    outputs: set[OutputPortId] = set()
    for calc in graph.calcs.values():
        name = calc.display_path.lower()
        if selected is not None and name not in selected:
            continue
        actual = modules.pop(name, None)
        kind = ModuleKind.CALCULATION
        if calc.is_computed:
            kind = (
                ModuleKind.AGGREGATION
                if calc.aggregation_reference_ordinals
                else ModuleKind.FORMULA
            )
        if (
            actual is None
            or actual.module_kind != kind
            or actual.calc_def_qualified_name != calc.calc_def_qualified_name
        ):
            return f"missing or changed calculation {name}"
        if issue := _check_inputs(graph, calc, actual, params, consumed, origins):
            return issue
        if len(actual.outputs) != len(calc.outputs):
            return f"output count changed on {name}"
        for output, decl in zip(
            actual.outputs, sorted(calc.outputs, key=lambda key: key.to_wire()), strict=True
        ):
            port = calc.outputs[decl]
            outputs.add(port)
            meta = calc.output_metadata[decl]
            if output != ModuleOutput(
                field_name="root" if len(calc.outputs) == 1 else calc.output_names[decl],
                python_type=meta.python_type,
                channel_name=_channel(graph, port),
                unit=meta.unit,
                description=meta.description,
                default_value=meta.default_value,
            ):
                return f"changed output {name}.{calc.output_names[decl]}"
            if origins is not None:
                origins.channels[port] = output.channel_name
    report_inputs: dict[str, str] = {}
    for gate in graph.constraints.values():
        if gate.eligibility not in (Eligibility.ADMIT, Eligibility.BLOCK):
            continue
        key, _, channel = identity(gate)
        actual = modules.pop(key.lower(), None)
        if (
            actual is None
            or actual.module_kind != ModuleKind.CONSTRAINT
            or actual.outputs
            != [
                ModuleOutput(
                    field_name="evaluation",
                    python_type="ConstraintEvaluation",
                    channel_name=channel,
                )
            ]
        ):
            return f"missing or changed assessment {key}"
        if issue := _check_inputs(graph, gate, actual, params, consumed, origins):
            return issue
        report_inputs[sanitize_name(key)] = channel
    if graph.constraint_usages:
        report = modules.pop("constraint_report_aggregator", None)
        if (
            report is None
            or report.module_kind != ModuleKind.REPORT_AGGREGATOR
            or report.outputs
            != [
                ModuleOutput(
                    field_name="constraint_report",
                    python_type="ConstraintReport",
                    channel_name="constraint_report",
                )
            ]
        ):
            return "missing or changed constraint report"
        for value in report.inputs:
            expected = report_inputs.pop(value.param_name, None)
            if (
                expected is None
                or value.python_type != "ConstraintEvaluation"
                or value.source
                != InputSource(source_type="module_output", producer_channel=expected)
            ):
                return f"changed assessment on report input {value.param_name}"
        if report_inputs:
            return f"missing report inputs {sorted(report_inputs)}"
    if modules:
        return f"unexpected modules {sorted(modules)}"
    if params.keys() != consumed:
        return f"unconsumed parameters {sorted(params.keys() - consumed)}"
    aliases: Counter[tuple[str, str, str, str]] = Counter(
        (a.instance_path, a.alias_name, a.canonical_channel, a.shape) for a in result.output_aliases
    )
    for attr in graph.attrs.values():
        target = attr.alias_target
        if not attr.is_alias or not isinstance(target, ProducerRef) or target.target not in outputs:
            continue
        path = (
            graph.occurrence_instance_path(attr.scope)
            if isinstance(attr.scope, OccurrenceId)
            else sanitize_qualified_name(attr.owner_qualified_name)
        )
        shape = "part_usage" if attr.alias_shape == "part_usage" else "part_def"
        aliases[path, attr.display_name, _channel(graph, target.target), shape] -= 1
    if residual := [key for key, count in aliases.items() if count]:
        return f"missing or unexpected output aliases {sorted(residual)}"
    return None
