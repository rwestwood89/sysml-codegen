"""Explain the live calculation compiler's declaration graph, including unread locals."""

from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sysml_codegen.elaboration.attribute_writes import WriteSite
from sysml_codegen.elaboration.graph import InstanceGraph
from sysml_codegen.elaboration.identity import DeclarationId
from sysml_codegen.extraction.expression_compiler import (
    Compilability,
    ExactCalcDefCompilationResult,
)


@dataclass(frozen=True)
class Member:
    source: WriteSite
    role: str
    name: str
    references: tuple[UUID, ...]
    has_value: bool


@dataclass(frozen=True)
class Body:
    name: str
    compilation: ExactCalcDefCompilationResult
    members: Mapping[UUID, Member]


def _rows(body: Body, portable: Callable[[str], str]) -> list[dict[str, Any]]:
    result = body.compilation
    outputs = set(result.declared_output_ids)
    # Follow references backwards even if a cycle prevented creation of a
    # compiled plan. A formal's own default is resolved per occurrence, outside
    # the body. Do not credit another member for an overridden default.
    reached = set()
    todo = list(outputs)
    while todo:
        uid = todo.pop()
        if uid in reached:
            continue
        reached.add(uid)
        m = body.members[uid]
        if m.role != "input":
            todo.extend(x for x in m.references if x in body.members)

    compiled = {item.output_id: item for item in result.output_results}
    steps: dict[UUID, int] = {}
    returned: dict[UUID, int] = {}
    if result.overall_compilability is Compilability.FULLY_COMPILABLE:
        used = {x for item in result.output_results for x in item.dependency_ids}
        assigned = [x for x in result.execution_order if x in used]
        steps = {x: i for i, x in enumerate(assigned, 1)}
        returned = {x: i for i, x in enumerate(sorted(outputs), 1)}
    rows = []
    for uid, member in sorted(body.members.items()):
        source = member.source
        entry = compiled.get(uid)
        rows.append(
            dict(
                id=str(uid),
                source=dict(
                    file=portable(source.file),
                    line=source.line,
                    owner=source.owner,
                    name=source.name,
                ),
                role=member.role,
                python_name=member.name,
                has_value=member.has_value,
                references=[str(x) for x in member.references],
                reaches_output=uid in reached,
                step=steps.get(uid),
                return_position=returned.get(uid),
                reason=entry.unsupported_reason if entry is not None else None,
            )
        )
    return rows


def explain_members(
    document: dict[str, Any],
    graph: InstanceGraph,
    bodies: Mapping[DeclarationId, Body],
    portable: Callable[[str], str],
) -> dict[str, Any]:
    """Use the already checked module projection, including selections, for each occurrence."""
    modules = {m["node"]: m for m in document["modules"] if m["node"] is not None}
    uses: dict[DeclarationId, list[dict[str, Any]]] = defaultdict(list)
    for key, node in graph.calcs.items():
        identity = node.calculation_definition_id
        if node.is_computed or identity is None:
            continue
        module = modules[key.to_wire()]
        uses[identity].append(
            dict(node=key.to_wire(), module=module["module"], selected=module["selected"])
        )
    records: list[dict[str, Any]] = [
        dict(
            id=k.to_wire(),
            name=body.name,
            compilability=body.compilation.overall_compilability.value,
            members=_rows(body, portable),
            uses=sorted(uses[k], key=lambda u: u["node"]),
        )
        for k, body in sorted(bodies.items())
    ]

    # A parameter may feed checks directly even if the calculation never
    # reads it. Use the complete projected port identity, not a name suffix.
    def source(port: dict[str, Any]) -> tuple[str, str]:
        if "parameter" in port:
            return ("parameter", port["parameter"])
        return ("channel", port["channel"])

    constraints: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for module in document["modules"]:
        if module["kind"] == "constraint":
            for port in module["inputs"]:
                constraints[source(port)].append(
                    dict(module=module["module"], port=port["port"], selected=module["selected"])
                )
    unread = {
        (occurrence["node"], member["id"])
        for definition in records
        for occurrence in definition["uses"]
        for member in definition["members"]
        if member["role"] == "input" and not member["reaches_output"]
    }
    for item in document["calculation_inputs"]:
        if (item.get("node"), item.get("formal_id")) in unread:
            item["same_source_checks"] = constraints[source(item["binding"])]
    return dict(document, format="attribute-writes/5", calculation_members=records)
