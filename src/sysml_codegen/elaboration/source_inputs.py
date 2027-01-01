"""Compare live usage inputs with graph ports and the declared calculation signature."""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any
from uuid import UUID

from agentic_mbse.sysml.executable_profile import Eligibility

from sysml_codegen.elaboration.attribute_writes import FormalInput
from sysml_codegen.elaboration.calculation_members import Body
from sysml_codegen.elaboration.graph import CalcNode, ConstraintNode, InstanceGraph
from sysml_codegen.elaboration.identity import ConsumerPortId, DeclarationId, NodeId


def explain_ports(
    graph: InstanceGraph,
    inputs: Sequence[FormalInput],
    bodies: Mapping[DeclarationId, Body],
    constraints: Sequence[FormalInput],
    features: Mapping[UUID, Any],
) -> dict[str, Any]:
    """Match each local binding, blank or inherited formal to one concrete port.

    Calculation ports are keyed by the local writer when present. Typed constraints
    always use the formal declaration. Repeated inline reads can share one port.
    """
    nodes: dict[NodeId, CalcNode | ConstraintNode] = {
        k: c for k, c in graph.calcs.items() if not c.is_computed
    }
    nodes.update({k: c for k, c in graph.constraints.items() if c.eligibility is Eligibility.ADMIT})
    by_node: dict[NodeId, list[FormalInput]] = defaultdict(list)
    issues = []
    recorded = 0
    for group, kind in ((inputs, CalcNode), (constraints, ConstraintNode)):
        for item in group:
            if item.status in ("inactive", "superseded"):
                continue
            if item.target is None or not isinstance(nodes.get(item.target), kind):
                issues.append(
                    dict(
                        problem="unexpected",
                        node=item.target.to_wire() if item.target else None,
                        name=item.source.name,
                        file=None,
                        line=None,
                    )
                )
                continue
            by_node[item.target].append(item)

    for key, node in nodes.items():

        def issue(problem: str, name: str) -> None:
            issues.append(
                dict(
                    problem=problem,
                    node=key.to_wire(),
                    name=f"{node.display_path}.{name}",
                    file=node.source_file,
                    line=node.source_line,
                )
            )

        body = (
            bodies.get(node.calculation_definition_id)
            if isinstance(node, CalcNode) and node.calculation_definition_id
            else None
        )
        if isinstance(node, CalcNode) and body is None:
            issue("missing definition", "<inputs>")
        declared = (
            {uid: m.name for uid, m in body.members.items() if m.role == "input"} if body else {}
        )
        inline = isinstance(node, ConstraintNode) and node.source_form in (
            "inline",
            "requirement_constraint",
        )
        seen = set()
        for item in by_node[key]:
            name = item.port or "<input>"
            formal = item.formal_id
            if (
                formal is None
                or item.formal is None
                or item.formal.live_id != formal.value
                or item.usage is None
                or item.usage.live_id != node.declaration_id.value
            ):
                issue("wrong declaration", name)
                continue
            source = item.source.live_id
            if isinstance(node, CalcNode) and declared.pop(formal.value, None) != item.port:
                issue("wrong calculation formal", name)
            port = ConsumerPortId(
                key, DeclarationId(source) if isinstance(node, CalcNode) else formal
            )
            if port in seen:
                if not inline:
                    issue("duplicate", name)
            else:
                recorded += 1
                seen.add(port)
            if node.input_names.get(port) != name or port not in node.input_metadata:
                issue("unexpected", name)
                continue
            if inline:
                status = "inline"
                if source != node.declaration_id.value:
                    issue("wrong predicate", name)
            else:
                if (
                    isinstance(node, ConstraintNode)
                    and not item.source.dotted
                    and (node.input_metadata[port].qualified_name != item.source.name)
                ):
                    issue("wrong constraint writer", name)
                if item.default_written != (formal.value in features):
                    issue("wrong default", name)
                if source == formal.value:
                    status = "default" if item.default_written else "required"
                else:
                    status = "binding" if source in features else "blank"
            bound = status in ("binding", "inline")
            if (
                item.status != status
                or bound != (port in node.inputs)
                or bound == (port.formal in node.unbound_formals)
            ):
                issue("inconsistent", name)
        for missing in node.input_names.keys() - seen:
            issue("missing", node.input_names[missing])
        for name in declared.values():
            issue("missing calculation formal", name)
    return dict(
        expected=sum(len(node.input_names) for node in nodes.values()),
        recorded=recorded,
        issues=sorted(issues, key=lambda r: (r["name"], r["node"] or "", r["problem"])),
    )
