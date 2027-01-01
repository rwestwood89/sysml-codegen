"""A live explanation of attribute precedence, independent of the snapshot codec."""

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from sysml_codegen.elaboration.graph import (
    CalcNode,
    ConstraintNode,
    InputRef,
    InstanceGraph,
    NodeRef,
    ProducerRef,
)
from sysml_codegen.elaboration.identity import NodeId


@dataclass(frozen=True)
class WriteSite:
    file: str
    line: int
    owner: str
    name: str
    dotted: bool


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
