"""Reconcile live result memberships with their owners and admitted predicates."""

from collections import Counter, defaultdict
from collections.abc import Callable
from typing import Any
from uuid import UUID

from agentic_mbse.sysml.constraint_extraction import extract_expression_ir
from agentic_mbse.sysml.executable_profile import Eligibility
from agentic_mbse.sysml.syside_adapter import SysideAdapter

from sysml_codegen.elaboration.graph import InstanceGraph
from sysml_codegen.elaboration.occurrence import authored_site


def _predicate_owner(usage: Any, form: str) -> Any:
    if form == "named_usage_reference":
        usage = usage.asserted_constraint
    if form not in ("named_usage_reference", "definition_typed"):
        return usage
    targets = [
        target
        for relation, target in usage.heritage
        if SysideAdapter.is_instance(relation, "FeatureTyping")
        and SysideAdapter.is_instance(target, "ConstraintDefinition")
        and getattr(target, "qualified_name", None) is not None
    ]
    return targets[0] if len(targets) == 1 else None


def explain_results(
    model: Any, graph: InstanceGraph, portable: Callable[[str], str]
) -> dict[str, Any]:
    """Keep relationship counts separate from assignments in source-values/1."""
    uid = SysideAdapter.element_id
    owners: dict[UUID, Any] = {}
    links: dict[UUID, dict[UUID, UUID]] = defaultdict(dict)
    for link in SysideAdapter.elements_of_type(model, "OwningMembership", include_subtypes=True):
        if type(link).__name__ != "ResultExpressionMembership":
            continue
        owner = link.owning_type
        owners[uid(owner)] = owner
        links[uid(owner)][uid(link)] = uid(link.owned_result_expression)
    usages = {}
    visible = {}
    for kind in (
        "ConstraintDefinition",
        "ConstraintUsage",
        "CalculationDefinition",
        "CalculationUsage",
    ):
        for item in SysideAdapter.elements_of_type(model, kind, include_subtypes=True):
            if kind == "ConstraintUsage":
                usages[uid(item)] = item
            if item.result_expression is not None:
                owners[uid(item)] = item
                visible[uid(item)] = item.result_expression

    # Join by live identity, never a display name. One definition can supply
    # several usages, each of which can expand to multiple occurrences.
    expected: Counter[UUID] = Counter()
    actual: Counter[UUID] = Counter()
    sources = {}
    declared = {k.value for k in graph.constraint_usages}
    missing = [
        str(u.qualified_name or "<anonymous>") for k, u in usages.items() if k not in declared
    ]
    for identity, record in graph.constraint_usages.items():
        if record.disposition.kind != "eligible":
            continue
        usage = usages.get(identity.value)
        site = _predicate_owner(usage, record.source_form) if usage is not None else None
        if site is None or uid(site) not in owners:
            missing.append(record.usage_qualified_name)
            continue
        expected[identity.value] = record.occurrence_count
        sources[identity.value] = uid(site)

    records: dict[UUID, list[dict[str, Any]]] = defaultdict(list)
    invalid = set()
    predicates = {}
    for key, node in sorted(graph.constraints.items(), key=lambda kv: kv[0].to_wire()):
        if node.eligibility is not Eligibility.ADMIT:
            continue
        usage_id = node.declaration_id.value
        source = sources.get(usage_id)
        if source is None:
            missing.append(node.display_path)
            continue
        actual[usage_id] += 1
        if source not in predicates:
            expr = visible.get(source)
            predicates[source] = extract_expression_ir(expr) if expr is not None else None
        predicate = predicates[source]
        target = (
            node.effective_definition_id
            if node.source_form == "definition_typed"
            else node.declaration_id
        )
        checked = bool(
            target
            and target.value == source
            and node.node_id == key
            and key.declaration == node.declaration_id
            and key.scope == node.scope
            and node.source_form == graph.constraint_usages[node.declaration_id].source_form
            and predicate is not None
            and predicate == node.predicate_ir
        )
        if not checked:
            invalid.add(source)
        records[source].append(dict(node=key.to_wire(), path=node.display_path, checked=checked))
    for usage_id, total in expected.items():
        if actual[usage_id] != total:
            invalid.add(sources[usage_id])

    values = []
    counts: Counter[str] = Counter()
    for identity, owner in owners.items():
        rel = links[identity]
        expr = visible.get(identity)
        if identity in invalid or expr is None or len(rel) != 1 or uid(expr) not in rel.values():
            status = "inconsistent"
        elif identity in declared or SysideAdapter.is_instance(owner, "ConstraintDefinition"):
            status = "recorded"
        else:
            status = "unaccounted"
        counts[status] += 1
        name, place = authored_site(owner)
        values.append(
            dict(
                name=name,
                file=portable(place[0]) if place else None,
                line=place[1] if place else None,
                kind=type(owner).__name__,
                status=status,
                relationships=len(rel),
                records=records[identity],
            )
        )
    return dict(
        relationships=sum(map(len, links.values())),
        checked=sum(r["checked"] for group in records.values() for r in group),
        recorded=counts["recorded"],
        unaccounted=counts["unaccounted"],
        inconsistent=counts["inconsistent"],
        missing=sorted(missing),
        values=sorted(
            values, key=lambda v: (v["file"] or "", v["line"] or 0, v["name"] or "", str(v))
        ),
    )
