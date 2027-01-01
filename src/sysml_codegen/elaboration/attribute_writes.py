"""A live explanation of attribute precedence, independent of the snapshot codec."""

from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sysml_codegen.core.qualified_names import sanitize_name
from sysml_codegen.elaboration.graph import (
    CalcNode,
    ConstraintNode,
    InputRef,
    InstanceGraph,
    NodeRef,
    ProducerRef,
)
from sysml_codegen.elaboration.identity import DeclarationId, NodeId
from sysml_codegen.elaboration.project import project_with_origins
from sysml_codegen.extraction.binding_source import (
    exact_path_from_relationship,
    relationship_has_path,
)


def dotted_name(feature: Any) -> str:
    """Recover a dotted spelling even when no effective writer reached the graph."""
    paths = []
    for relationship in getattr(feature, "owned_redefinitions", ()) or ():
        endpoint = getattr(relationship, "redefined_feature", None)
        if endpoint is not None and relationship_has_path(endpoint):
            path = exact_path_from_relationship(endpoint)
            paths.append(".".join([path.root.element_name, *path.resolved_member_names]))
    return ", ".join(sorted(paths))


@dataclass(frozen=True)
class WriteSite:
    file: str
    line: int
    owner: str
    name: str
    dotted: bool
    # Exact identity for joins in this live load. Never serialize an anonymous UUID.
    live_id: UUID = field(compare=False, repr=False)


@dataclass(frozen=True)
class AttributeWrite:
    source: WriteSite
    status: str
    target: NodeId | None = None
    effective: WriteSite | None = None
    sets_count: bool = False


def explain(
    graph: InstanceGraph, writes: Iterable[AttributeWrite], portable: Callable[[str], str]
) -> dict[str, Any]:
    """List direct readers of the effective node, including aliases, by exact ID."""
    readers: dict[NodeId, list[dict[str, str]]] = defaultdict(list)

    def record(edge: InputRef | None, node: NodeId, name: str, port: str) -> None:
        if isinstance(edge, NodeRef):
            key = edge.target
        elif isinstance(edge, ProducerRef):
            key = edge.target.calculation
        else:
            return
        readers[key].append(dict(node=node.to_wire(), path=name, port=port))

    for attr in graph.attrs.values():
        record(attr.alias_target, attr.node_id, attr.display_path, "alias")
    consumers: list[CalcNode | ConstraintNode] = [
        *graph.calcs.values(),
        *graph.constraints.values(),
    ]
    for consumer in consumers:
        for port, edge in consumer.inputs.items():
            record(edge, consumer.node_id, consumer.display_path, consumer.input_names[port])
    for links in readers.values():
        links.sort(key=lambda r: (r["path"], r["port"], r["node"]))

    def location(site: WriteSite) -> dict[str, Any]:
        return dict(
            file=portable(site.file),
            line=site.line,
            owner=site.owner,
            name=site.name,
            dotted=site.dotted,
        )

    rows = []
    for write in writes:
        row: dict[str, Any] = dict(source=location(write.source), status=write.status)
        key = write.target
        if key is not None and write.effective is not None:
            attr_node = graph.attrs.get(key)
            if attr_node is not None:
                path = attr_node.display_path
                kind = "alias" if attr_node.is_alias else "literal"
            else:
                path = graph.calcs[key].display_path
                kind = "computed"
            row.update(
                target=path,
                node=key.to_wire(),
                effective=location(write.effective),
            )
            if write.status == "effective":
                row.update(kind=kind, sets_count=write.sets_count, readers=readers.get(key, []))
                if attr_node is not None and not attr_node.is_alias:
                    row["value"] = attr_node.value
        rows.append(row)
    rows.sort(
        key=lambda r: (
            r["source"]["file"],
            r["source"]["line"],
            r["source"]["owner"],
            r["source"]["name"],
            r.get("target", ""),
            r.get("node", ""),
        )
    )
    return dict(format="attribute-writes/1", writes=rows)


def explain_projection(
    document: dict[str, Any], graph: InstanceGraph, targets: Sequence[str] | None
) -> dict[str, Any]:
    """Join effective writers by exact identity only after both projections pass."""
    complete, requested, origins = project_with_origins(graph, targets)
    selected = set(requested.execution_order)
    selected_params = {
        p.qualified_name for group in requested.entry_point_groups for p in group.parameters
    }
    modules = {key: name for name, key in origins.modules.items()}
    parameters = {
        p.qualified_name: p for group in complete.entry_point_groups for p in group.parameters
    }
    nodes = {key.to_wire(): key for key in (*graph.attrs, *graph.calcs)}

    def disposition(key: NodeId) -> dict[str, Any]:
        if key in graph.calcs:
            module = modules[key]
            return dict(role="calculation", module=module, selected=module in selected)
        edge = graph.attrs[key].alias_target
        if isinstance(edge, ProducerRef):
            channel = origins.channels[edge.target]
            return dict(
                role="output_alias",
                channel=channel,
                selected=modules[edge.target.calculation] in selected,
            )
        # Input aliases are followed before projection. Their target may itself
        # never be consumed. Do not claim an alias is a separate public input.
        target = edge.target if isinstance(edge, NodeRef) else key
        parameter = origins.attributes.get(target)
        result: dict[str, Any] = dict(
            role="parameter" if parameter else "no_parameter", selected=parameter in selected_params
        )
        if target != key:
            result = dict(
                role="input_alias",
                alias_of=target.to_wire(),
                target_selected=parameter in selected_params,
            )
        if parameter:
            result.update(parameter=parameter)
        return result

    rows = [
        dict(row, projection=disposition(nodes[row["node"]]))
        if row["status"] == "effective"
        else row
        for row in document["writes"]
    ]
    bindings = []
    for module in complete.modules:
        key = origins.modules.get(module.name)
        connections = []
        for value in module.inputs:
            source = value.source
            port: dict[str, Any] = dict(port=value.param_name)
            if source.qualified_name is not None:
                param = parameters[source.qualified_name]
                port.update(
                    source=param.entry_type.value,
                    parameter=param.qualified_name,
                    group=param.param_group,
                    default=param.default_value,
                    unresolved_default=param.unresolved_default_kind,
                )
            else:
                port.update(source="module_output", channel=source.producer_channel)
            connections.append(port)
        bindings.append(
            dict(
                module=module.name,
                node=key.to_wire() if key is not None else None,
                kind=module.module_kind.value,
                selected=module.name in selected,
                inputs=connections,
                outputs=[o.channel_name for o in module.outputs],
            )
        )
    return dict(
        format="attribute-writes/2",
        targets=sorted(set(targets)) if targets is not None else None,
        writes=rows,
        modules=bindings,
    )


@dataclass(frozen=True)
class FormalInput:
    """A local input or an effective formal, recorded only on live source loads."""

    source: WriteSite
    status: str
    target: NodeId | None = None
    usage: WriteSite | None = None
    port: str | None = None
    formal: WriteSite | None = None
    default_written: bool = False
    formal_id: DeclarationId | None = None


@dataclass(frozen=True)
class DefinitionDefault:
    source: WriteSite
    expression: str
    literal: float | int | bool | None


@dataclass
class ConstraintInputs:
    inputs: list[FormalInput] = field(default_factory=list)
    defaults: dict[DeclarationId, DefinitionDefault] = field(default_factory=dict)
    inactive: dict[DeclarationId, list[WriteSite]] = field(default_factory=dict)


def explain_constraints(
    graph: InstanceGraph,
    report: ConstraintInputs,
    portable: Callable[[str], str],
    targets: Sequence[str] | None,
) -> dict[str, Any]:
    """Every authored usage, including uninstantiated and non-numerical constraints."""
    document = explain_projection({"writes": []}, graph, targets)
    details = explain_inputs(document, report.inputs, portable, report.defaults)
    modules = {m["node"]: m for m in document["modules"] if m["node"] is not None}
    occurrences: dict[DeclarationId, list[dict[str, Any]]] = defaultdict(list)
    for key, node in sorted(graph.constraints.items(), key=lambda pair: pair[0].to_wire()):
        wire = key.to_wire()
        module = modules.get(wire)
        occurrences[node.declaration_id].append(
            dict(
                node=wire,
                path=node.display_path,
                module=module["module"] if module else None,
                selected=module["selected"] if module else False,
            )
        )
    usages = []
    for identity, usage in sorted(graph.constraint_usages.items()):
        decision = usage.disposition
        usages.append(
            dict(
                id=identity.to_wire(),
                name=usage.usage_qualified_name,
                file=usage.source_file,
                line=usage.source_line,
                form=usage.source_form,
                definition=usage.definition_qualified_name,
                negated=usage.is_negated,
                disposition=decision.kind,
                reason=decision.reason,
                inapplicable=usage.inapplicability.reason if usage.inapplicability else None,
                occurrences=occurrences[identity],
                inactive_inputs=[
                    dict(file=portable(item.file), line=item.line, name=item.name, owner=item.owner)
                    for item in report.inactive.get(identity, [])
                ],
            )
        )
    return dict(
        format="constraint-inputs/1",
        targets=document["targets"],
        inputs=details["calculation_inputs"],
        definition_defaults=details["definition_defaults"],
        usages=usages,
    )


def explain_inputs(
    document: dict[str, Any],
    records: Iterable[FormalInput],
    portable: Callable[[str], str],
    defaults: dict[DeclarationId, DefinitionDefault] | None = None,
    *,
    include_formal_ids: bool = False,
) -> dict[str, Any]:
    """Only effective ports join to projected inputs. Replacements can have other formals."""

    def site(value: WriteSite) -> dict[str, Any]:
        return dict(file=portable(value.file), line=value.line, owner=value.owner, name=value.name)

    uses: dict[DeclarationId, list[dict[str, Any]]] = defaultdict(list)
    modules = {m["node"]: m for m in document["modules"] if m["node"] is not None}
    rows = []
    for item in records:
        row: dict[str, Any] = dict(source=site(item.source), status=item.status)
        if item.target is not None and item.usage is not None:
            key = item.target.to_wire()
            module = modules[key]
            row.update(
                node=key,
                module=module["module"],
                selected=module["selected"],
                usage=site(item.usage),
            )
            if item.port is not None and item.formal is not None:
                name = sanitize_name(item.port)
                (binding,) = (b for b in module["inputs"] if b["port"] == name)
                row.update(
                    formal=site(item.formal), default_written=item.default_written, binding=binding
                )
                if include_formal_ids and item.formal_id is not None:
                    row["formal_id"] = item.formal_id.to_wire()
                if defaults is not None and item.formal_id is not None and item.default_written:
                    state = item.status
                    if state == "default":
                        state = "unresolved" if binding["default"] is None else "projected"
                    elif state == "binding":
                        state = "overridden"
                    row["default_id"] = item.formal_id.to_wire()
                    uses[item.formal_id].append(
                        dict(node=key, port=name, status=state, selected=module["selected"])
                    )
        rows.append(row)
    rows.sort(
        key=lambda r: (
            r["source"]["file"],
            r["source"]["line"],
            r["source"]["name"],
            r.get("node", ""),
            r["status"],
        )
    )
    if defaults is None:
        return dict(document, format="attribute-writes/3", calculation_inputs=rows)
    declarations = []
    for identity, declaration in sorted(defaults.items()):
        ports = sorted(uses[identity], key=lambda r: (r["node"], r["port"]))
        declarations.append(
            dict(
                default_id=identity.to_wire(),
                source=site(declaration.source),
                expression=declaration.expression,
                literal=declaration.literal,
                active=bool(ports),
                uses=ports,
            )
        )
    return dict(
        document,
        format="attribute-writes/4",
        calculation_inputs=rows,
        definition_defaults=declarations,
    )


@dataclass(frozen=True)
class Membership:
    source: WriteSite
    status: str
    parent: str | None = None
    effective: WriteSite | None = None
    members: tuple[tuple[str, str, str], ...] = ()


def explain_memberships(
    records: Iterable[Membership], portable: Callable[[str], str]
) -> dict[str, Any]:
    def site(value: WriteSite) -> dict[str, Any]:
        return dict(file=portable(value.file), line=value.line, owner=value.owner, name=value.name)

    rows = []
    for record in records:
        row: dict[str, Any] = dict(source=site(record.source), status=record.status)
        if record.effective is not None:
            row.update(parent=record.parent, effective=site(record.effective))
        if record.status == "matched":
            row["members"] = [
                dict(written=text, path=path, occurrence=key) for text, path, key in record.members
            ]
        rows.append(row)
    rows.sort(
        key=lambda r: (
            r["source"]["file"],
            r["source"]["line"],
            r["source"]["name"],
            r.get("parent", ""),
        )
    )
    return dict(format="membership-lists/1", lists=rows)
