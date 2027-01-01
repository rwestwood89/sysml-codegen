"""Every selected model input and output must survive projection."""

from __future__ import annotations

import pytest

from sysml_codegen.elaboration import ElaborationCode, ProjectionError, project
from sysml_codegen.elaboration.project import _Projection
from sysml_codegen.resolution.models import ModuleKind
from sysml_codegen.snapshot.envelope import load_instance_graph_snapshot
from tests.conftest import FIXTURES_DIR


@pytest.fixture(scope="module")
def model():
    return load_instance_graph_snapshot(
        FIXTURES_DIR / "constraint_domain_satisfy_calc_def" / "instance_graph_snapshot.json"
    )


def test_selection_retains_the_report_when_nothing_can_be_assessed(model):
    full = project(model)
    calc = next(m for m in full.modules if m.module_kind == ModuleKind.CALCULATION)
    selected = project(model, [calc.outputs[0].channel_name])
    assert selected.constraint_catalog == full.constraint_catalog
    (report,) = [m for m in selected.modules if m.module_kind == ModuleKind.REPORT_AGGREGATOR]
    assert report.inputs == []
    assert report.outputs[0].channel_name == "constraint_report"


@pytest.mark.parametrize(
    "change",
    [
        "no_input",
        "no_output",
        "duplicate_input",
        "other_field",
        "other_type",
        "other_unit",
        "other_channel",
        "other_source",
        "other_default",
        "lost_parameter",
        "extra_parameter",
        "lost_report",
        "report_channel",
        "reorder",
    ],
)
def test_a_projected_write_cannot_vanish(model, monkeypatch, change):
    real = _Projection.run

    def corrupt(self):
        result = real(self)
        calc = next(m for m in result.modules if m.module_kind == ModuleKind.CALCULATION)
        report = next(m for m in result.modules if m.module_kind == ModuleKind.REPORT_AGGREGATOR)
        params = result.entry_point_groups[0].parameters
        match change:
            case "no_input":
                calc.inputs.clear()
            case "no_output":
                calc.outputs.clear()
            case "duplicate_input":
                calc.inputs.append(calc.inputs[0])
            case "other_field":
                calc.outputs[0].field_name = "alternate"
            case "other_type":
                calc.inputs[0].python_type = "str"
            case "other_unit":
                calc.outputs[0].unit = "km"
            case "other_channel":
                calc.outputs[0].channel_name += "_other"
            case "other_source":
                calc.inputs[0].source.qualified_name += "_other"
            case "other_default":
                params[0].default_value = 101.0
            case "lost_parameter":
                params.clear()
            case "extra_parameter":
                params.append(params[0])
            case "lost_report":
                result.modules.remove(report)
            case "report_channel":
                report.outputs[0].channel_name += "_other"
            case "reorder":
                result.execution_order.reverse()
        return result

    monkeypatch.setattr(_Projection, "run", corrupt)
    with pytest.raises(ProjectionError) as caught:
        project(model)
    assert caught.value.diagnostics[0].code is ElaborationCode.SI_INTERNAL_DEFECT


@pytest.mark.parametrize(
    "change",
    [
        "parameter",
        "gate",
        "report",
        "no_gate",
        "alias",
        "default_units",
        "unresolved",
        "wrong_cut",
        "missing_root",
    ],
)
def test_selection_preserves_identity_and_the_whole_constraint_population(monkeypatch, change):
    fixture = {
        "alias": "wi014_toy",
        "default_units": "modeled_default_fidelity",
        "unresolved": "modeled_default_fidelity",
        "wrong_cut": "chain_spike_d5",
        "missing_root": "chain_spike_d5",
    }.get(change, "constraint_multi_instance")
    graph = load_instance_graph_snapshot(FIXTURES_DIR / fixture / "instance_graph_snapshot.json")
    full = project(graph)
    target = full.modules[0].outputs[0].channel_name
    control = project(graph, [target])
    if fixture == "chain_spike_d5":
        assert len(control.modules) == 1
    elif fixture == "constraint_multi_instance":
        assert len(control.modules) == 7
    real = _Projection.select

    def corrupt(self, targets):
        result = real(self, targets)
        if change == "wrong_cut":
            return full
        if change == "missing_root":
            result.modules.clear()
            result.execution_order.clear()
            result.entry_point_groups.clear()
        elif change == "alias":
            result.output_aliases[0].canonical_channel = "other"
        elif change in ("default_units", "unresolved"):
            formal = next(
                p
                for group in result.entry_point_groups
                for p in group.parameters
                if p.qualified_name.endswith("__limit")
            )
            if change == "default_units":
                formal.unit_text = "second"
            else:
                assert formal.unresolved_default_kind is not None
                formal.unresolved_default_kind = None
        else:
            kind = {
                "parameter": ModuleKind.CALCULATION,
                "report": ModuleKind.REPORT_AGGREGATOR,
            }.get(change, ModuleKind.CONSTRAINT)
            ports = [i for m in result.modules if m.module_kind == kind for i in m.inputs]
            if change == "no_gate":
                next(m for m in result.modules if m.module_kind == kind).inputs.clear()
            else:
                ports[0].source, ports[1].source = ports[1].source, ports[0].source
        return result

    monkeypatch.setattr(_Projection, "select", corrupt)
    with pytest.raises(ProjectionError) as caught:
        project(graph, [target])
    assert caught.value.diagnostics[0].code is ElaborationCode.SI_INTERNAL_DEFECT
