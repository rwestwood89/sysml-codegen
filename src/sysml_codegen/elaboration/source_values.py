"""Reconcile the parser's FeatureValue relationships with live elaboration records."""

from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from typing import Any
from uuid import UUID

from agentic_mbse.sysml.syside_adapter import SysideAdapter

from sysml_codegen.elaboration.attribute_writes import (
    AttributeWrite,
    ConstraintInputs,
    DefinitionDefault,
    FormalInput,
    Membership,
    WriteSite,
    dotted_name,
)
from sysml_codegen.elaboration.calculation_members import Body
from sysml_codegen.elaboration.graph import InstanceGraph, ValueSite
from sysml_codegen.elaboration.identity import DeclarationId, NodeId
from sysml_codegen.elaboration.occurrence import authored_site, semantic_owner
from sysml_codegen.elaboration.source_inputs import explain_ports
from sysml_codegen.elaboration.source_results import explain_results


def _operand(feature: Any) -> bool:
    # Invocation arguments in SysIDE are anonymous KerML Features with a
    # FeatureValue each. Never discard a named feature or a usage this way.
    return bool(
        type(feature).__name__ == "Feature"
        and feature.qualified_name is None
        and SysideAdapter.is_instance(semantic_owner(feature), "InvocationExpression")
    )


def _annotation(feature: Any) -> tuple[str | None, str | None] | None:
    """An assignment directly on a metadata usage belongs to the annotation.

    Data consumers can read it from the live model. It is not a port or a generated
    calculation. Never exempt an entire subtree underneath metadata.
    """
    parent = semantic_owner(feature)
    if type(parent).__name__ != "MetadataUsage" or feature.owner != parent:
        return None
    declarations = [
        target
        for relation, target in feature.heritage
        if SysideAdapter.is_instance(relation, "Redefinition")
    ]
    if (
        len(declarations) != 1
        or type(semantic_owner(declarations[0])).__name__ != "MetadataDefinition"
    ):
        return None
    name, _ = authored_site(declarations[0])
    owner, _ = authored_site(semantic_owner(parent))
    return name, owner


def _excluded_member(feature: Any, bodies: Mapping[DeclarationId, Body]) -> dict[str, str] | None:
    """Identify declaration-only data and statements in existing manual stubs."""
    parent = semantic_owner(feature)
    if parent is None or feature.owner != parent:
        return None
    kind = type(parent).__name__
    if (
        type(feature).__name__ == "AttributeUsage"
        and feature.declared_name
        and kind in {"ItemDefinition", "AttributeDefinition", "RequirementDefinition"}
    ):
        return dict(role="definition_member", status="not_projected", kind=kind)
    if (
        type(feature).__name__ == "ReferenceUsage"
        and feature.declared_name
        and feature.qualified_name is None
        and kind == "CalculationDefinition"
    ):
        body = bodies.get(DeclarationId(SysideAdapter.element_id(parent)))
        if (
            body is not None
            and body.compilation.overall_compilability.value == "manual_required"
            and any(
                not body.members[k].has_value and body.members[k].name == feature.declared_name
                for k in body.compilation.declared_output_ids
            )
        ):
            return dict(
                role="manual_calculation",
                status="manual_required",
                kind=kind,
                output=feature.declared_name,
            )
    return None


def _targets(
    graph: InstanceGraph, writes: Sequence[AttributeWrite], features: Mapping[UUID, Any]
) -> dict[str, Any]:
    """Join from graph to active writers. Repeated declarations have distinct targets."""
    expected = {
        k
        for k, attr in graph.attrs.items()
        if attr.value_site != ValueSite.NONE or attr.value is not None or attr.is_alias
    }
    expected.update(k for k, calc in graph.calcs.items() if calc.is_computed)
    active: dict[NodeId | None, list[AttributeWrite]] = defaultdict(list)
    for write in writes:
        if write.status == "effective":
            active[write.target].append(write)
    issues = []
    for key in expected | active.keys():
        candidates = active.get(key, [])
        if key not in expected:
            problem = "unexpected"
        elif not candidates:
            problem = "missing"
        elif len(candidates) != 1:
            problem = "duplicate"
        else:
            item = candidates[0]
            if item.source.live_id not in features:
                problem = "unknown source"
            elif item.effective is None or item.effective.live_id != item.source.live_id:
                problem = "different winner"
            else:
                continue
        node = (graph.attrs.get(key) or graph.calcs.get(key)) if key is not None else None
        issues.append(
            dict(
                problem=problem,
                node=key.to_wire() if key is not None else None,
                name=node.display_path if node is not None else candidates[0].source.name,
                file=node.source_file if node is not None else None,
                line=node.source_line if node is not None else None,
                writers=len(candidates),
            )
        )
    return dict(
        expected=len(expected),
        effective=sum(map(len, active.values())),
        issues=sorted(issues, key=lambda item: (item["name"], item["node"] or "")),
    )


def explain_values(
    model: Any,
    graph: InstanceGraph,
    portable: Callable[[str], str],
    writes: Sequence[AttributeWrite],
    inputs: Sequence[FormalInput],
    defaults: Mapping[DeclarationId, DefinitionDefault],
    bodies: Mapping[DeclarationId, Body],
    constraints: ConstraintInputs,
    memberships: Sequence[Membership],
) -> dict[str, Any]:
    evidence: dict[UUID, list[dict[str, Any]]] = defaultdict(list)

    def record(site: WriteSite, role: str, status: str, **extra: Any) -> None:
        evidence[site.live_id].append(dict(role=role, status=status, **extra))

    for write in writes:
        attr = graph.attrs.get(write.target) if write.target else None
        record(
            write.source,
            "attribute",
            write.status,
            node=write.target.to_wire() if write.target else None,
            sets_count=write.sets_count,
            string_metadata=bool(
                write.status == "effective" and attr and graph.has_string_value(attr)
            ),
        )
    for members in memberships:
        record(members.source, "membership", members.status, parent=members.parent)
    for body in bodies.values():
        for member in body.members.values():
            if member.role != "input" and member.has_value:
                record(
                    member.source,
                    "calculation_member",
                    member.role,
                    compilation=body.compilation.overall_compilability.value,
                )
    for role, declarations, ports in (
        ("calculation", defaults, inputs),
        ("constraint", constraints.defaults, constraints.inputs),
    ):
        for declared in declarations.values():
            record(declared.source, role + "_default", "declared")
        for port in ports:
            node = port.target.to_wire() if port.target else None
            if port.status in ("binding", "inactive", "superseded"):
                record(port.source, role + "_input", port.status, node=node, port=port.port)
            if port.default_written and port.formal is not None:
                status = {
                    "blank": "blank_override",
                    "binding": "overridden",
                    "default": "default",
                }.get(port.status, "inconsistent")
                record(port.formal, role + "_default", status, node=node, port=port.port)
    for inactive in constraints.inactive.values():
        for site in inactive:
            record(site, "constraint_input", "inactive")

    features: dict[UUID, Any] = {}
    relationships: dict[UUID, dict[UUID, UUID]] = defaultdict(dict)
    for link in SysideAdapter.elements_of_type(model, "FeatureValue", include_subtypes=True):
        feature = link.feature_with_value
        uid = SysideAdapter.element_id(feature)
        features[uid] = feature
        relationships[uid][SysideAdapter.element_id(link)] = SysideAdapter.element_id(link.value)
    visible: dict[UUID, UUID] = {}
    for feature in SysideAdapter.elements_of_type(model, "Feature", include_subtypes=True):
        expr = getattr(feature, "feature_value_expression", None)
        if expr is not None:
            uid = SysideAdapter.element_id(feature)
            features[uid] = feature
            visible[uid] = SysideAdapter.element_id(expr)

    omitted = {
        SysideAdapter.element_id(item): kind
        for kind in ("ActionDefinition", "ActionUsage", "StateDefinition", "StateUsage")
        for item in SysideAdapter.elements_of_type(model, kind)
    }
    rows = []
    counts: Counter[str] = Counter()
    operands = 0
    for uid, feature in features.items():
        links = relationships[uid]
        annotation = None
        if len(links) != 1 or visible.get(uid) not in links.values():
            status = "inconsistent"
        elif _operand(feature):
            operands += 1
            continue
        elif uid not in evidence and (annotation := _annotation(feature)) is not None:
            status = "recorded"
            evidence[uid].append(dict(role="metadata", status="annotation"))
        elif uid not in evidence and (excluded := _excluded_member(feature, bodies)) is not None:
            status = "omitted"
            evidence[uid].append(excluded)
        elif uid not in evidence:
            status = "unaccounted"
            # Match only exact action and state elements reported by the live route.
            # A calculation usage can itself be a subtype of action usage.
            parent = semantic_owner(feature)
            while parent is not None:
                ancestor = SysideAdapter.element_id(parent)
                if ancestor in omitted:
                    status = "omitted"
                    evidence[uid].append(
                        dict(role="behavior", status="omitted", kind=omitted[ancestor])
                    )
                    break
                parent = semantic_owner(parent)
        else:
            status = "recorded"
        counts[status] += 1
        name, place = authored_site(feature)
        owner, _ = authored_site(semantic_owner(feature))
        if annotation is not None:
            name, owner = annotation
        if not name:
            name = dotted_name(feature) or None
        rows.append(
            dict(
                file=portable(place[0]) if place else None,
                line=place[1] if place else None,
                name=name,
                owner=owner,
                kind=type(feature).__name__,
                status=status,
                relationships=len(links),
                records=sorted(evidence[uid], key=_order),
            )
        )
    return dict(
        format="source-values/1",
        results=explain_results(model, graph, portable),
        targets=_targets(graph, writes, features),
        ports=explain_ports(graph, inputs, bodies, constraints.inputs, features),
        relationships=sum(map(len, relationships.values())),
        operands=operands,
        recorded=counts["recorded"],
        omitted=counts["omitted"],
        unaccounted=counts["unaccounted"],
        inconsistent=counts["inconsistent"],
        values=sorted(rows, key=_order),
    )


def _order(row: dict[str, Any]) -> tuple[Any, ...]:
    return (row.get("file") or "", row.get("line") or 0, row.get("name") or "", str(row))
