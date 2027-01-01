"""Shared definitions must account for the inputs of each individual usage."""

from dataclasses import replace

import pytest

from sysml_codegen.orchestration import elaborated_pipeline as p
from tests.conformance.test_calculation_writes import SOURCE
from tests.conformance.test_constraint_reports import design
from tests.conformance.test_source_values import inspect
from tests.conftest import requires_license

pytestmark = requires_license


def plant(folder):
    (folder / "model.sysml").write_text(
        SOURCE.replace("part west : Plant;", "part west : Plant[2];")
        .replace("in b : Real default 3.0;", "in b : Real default 3.0; in c : Real; in d : Real;")
        .replace("= x; }", "= x; in :>> c; }")
    )


def test_declared_inputs_and_repeated_reads(tmp_path, monkeypatch, capsys):
    plant(tmp_path)
    report = inspect(tmp_path, monkeypatch, capsys)
    assert report["ports"] == dict(expected=12, recorded=12, issues=[])
    design(tmp_path, "in :>> b;")
    # x + x is one operand port per store. The computed attribute is not a usage.
    report = inspect(tmp_path, monkeypatch, capsys)
    assert report["ports"] == dict(expected=8, recorded=8, issues=[])


@pytest.mark.parametrize(
    "fault",
    [
        "binding",
        "blank",
        "default",
        "required",
        "duplicate",
        "retarget",
        "wrong formal",
        "wrong status",
        "missing default",
        "wrong usage",
        "lost both",
        "extra graph port",
    ],
)
def test_calculation_input_loss(tmp_path, monkeypatch, capsys, fault):
    plant(tmp_path)
    original = p.explain_values

    def alter(model, graph, portable, writes, inputs, *others):
        records = list(inputs)
        matches = [i for i in inputs if i.status == "binding" and i.port == "a"]
        first, second = matches
        at = records.index(first)
        if fault == "duplicate":
            records.append(first)
        elif fault == "retarget":
            records[at] = replace(first, target=second.target)
        elif fault == "wrong formal":
            other = next(i for i in inputs if i.port == "b")
            records[at] = replace(first, formal=other.formal, formal_id=other.formal_id)
        elif fault == "wrong usage":
            records[at] = replace(first, usage=first.formal)
        elif fault == "missing default":
            i = next(i for i, r in enumerate(inputs) if r.status == "default")
            records[i] = replace(inputs[i], status="required")
        elif fault == "wrong status":
            records[at] = replace(first, status="blank")
        elif fault in {"lost both", "extra graph port"}:
            node = graph.calcs[first.target]
            key = next(k for k in node.input_names if node.input_names[k] == "a")
            if fault == "lost both":
                records.pop(at)
                del node.input_names[key], node.input_metadata[key], node.inputs[key]
            else:
                node.input_names[replace(key, formal=first.formal_id)] = "extra"
        else:
            records.remove(
                next(i for i in inputs if i.status == fault and i.target == first.target)
            )
        return original(model, graph, portable, writes, records, *others)

    monkeypatch.setattr(p, "explain_values", alter)
    check_refusal(tmp_path, monkeypatch, capsys)


def check_refusal(folder, monkeypatch, capsys):
    report = inspect(folder, monkeypatch, capsys, 1)
    assert report["unaccounted"] == report["inconsistent"] == 0
    assert report["ports"]["issues"]
    for issue in report["ports"]["issues"]:
        assert issue["file"] == "root-0/model.sysml" and issue["line"] > 0
    with pytest.raises(p.ElaborationDiagnosticError) as caught:
        p.elaborate_model_paths([folder])
    assert all(d.reason == p.SiteReason.SOURCE_VALUE_UNACCOUNTED for d in caught.value.diagnostics)


@pytest.mark.parametrize("status", ["binding", "blank", "default", "inline"])
def test_constraint_input_loss(tmp_path, monkeypatch, capsys, status):
    design(tmp_path, "in :>> b;")
    original = p.explain_values

    def alter(model, graph, portable, writes, inputs, defaults, bodies, constraints, members):
        first = next(i for i in constraints.inputs if i.status == status)
        constraints.inputs = [
            i for i in constraints.inputs if (i.status, i.target) != (status, first.target)
        ]
        return original(
            model, graph, portable, writes, inputs, defaults, bodies, constraints, members
        )

    monkeypatch.setattr(p, "explain_values", alter)
    check_refusal(tmp_path, monkeypatch, capsys)


def test_constraint_writer_replaced_by_another_local_input(tmp_path, monkeypatch, capsys):
    design(tmp_path, "in limit redefines b = 4.0;")
    original = p.explain_values

    def alter(model, graph, portable, writes, inputs, defaults, bodies, constraints, members):
        records = constraints.inputs
        first = next(i for i in records if i.port == "a")
        other = next(i for i in records if i.port == "limit")
        records[records.index(first)] = replace(first, source=other.source)
        return original(
            model, graph, portable, writes, inputs, defaults, bodies, constraints, members
        )

    monkeypatch.setattr(p, "explain_values", alter)
    check_refusal(tmp_path, monkeypatch, capsys)
