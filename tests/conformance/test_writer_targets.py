"""One surviving instance is insufficient evidence for a shared declaration."""

from dataclasses import replace

import pytest

from sysml_codegen.orchestration import elaborated_pipeline as p
from tests.conformance.test_source_values import COUNTS, inspect
from tests.conftest import requires_license

pytestmark = requires_license


def test_distinct_effective_targets(monkeypatch, capsys):
    report = inspect(COUNTS, monkeypatch, capsys)
    assert report["targets"] == dict(expected=6, effective=6, issues=[])
    assert sum(r["status"] == "superseded" for q in report["values"] for r in q["records"]) == 1


@pytest.mark.parametrize(
    "fault", ["lost", "duplicate", "retarget", "extra", "winner", "foreign", "computed", "alias"]
)
def test_fail_even_if_the_shared_declaration_survives(monkeypatch, capsys, fault):
    original = p.explain_values

    def alter(model, graph, portable, writes, *others):
        items = list(writes)
        cells = [x for x in items if x.source.name == "cdc::Cell::capacity"]
        assert len(cells) == 3
        first = cells[0]
        if fault == "lost":
            items.remove(first)
        elif fault == "duplicate":
            items.append(first)
        elif fault == "retarget":
            items.remove(first)
            items.append(replace(first, target=cells[1].target))
        elif fault == "extra":
            del graph.attrs[first.target]
        elif fault == "winner":
            items.remove(first)
            items.append(replace(first, effective=next(x.source for x in items if x.source.dotted)))
        elif fault == "foreign":
            from uuid import UUID

            items.remove(first)
            site = replace(first.source, live_id=UUID(int=0))
            items.append(replace(first, source=site, effective=site))
        else:
            items = [
                x
                for x in items
                if x.source.name
                != ("cdc::Pack::total" if fault == "computed" else "cdc::Car::energy")
            ]
        return original(model, graph, portable, items, *others)

    monkeypatch.setattr(p, "explain_values", alter)
    report = inspect(COUNTS, monkeypatch, capsys, 1)
    assert report["targets"]["issues"]
    if fault not in ("computed", "alias"):
        assert report["unaccounted"] == 0
        assert all("capacity" in item["name"] for item in report["targets"]["issues"])
    with pytest.raises(p.ElaborationDiagnosticError) as caught:
        p.elaborate_model_paths([COUNTS])
    assert all(d.reason == p.SiteReason.SOURCE_VALUE_UNACCOUNTED for d in caught.value.diagnostics)
