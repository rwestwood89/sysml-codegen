"""A sealed package must still evaluate the planned assertion and report its evidence."""

from dataclasses import replace

import pytest

from sysml_codegen.cli import GenerationConfig, emit
from sysml_codegen.cli.prepare import Prepared, SnapshotFile, prepare
from tests.conftest import FIXTURES_DIR

SCHEMA = "schemas/constraint_types.py"
PREDICATES = "modules/constraints/predicates.py"
REPORT = "modules/constraints/constraintreportaggregatormodule.py"
WRAPPER = "modules/pumpstation/stationpumpfitconstraintmodule.py"


@pytest.fixture(scope="module")
def prepared():
    result = prepare(SnapshotFile(FIXTURES_DIR / "study_station/station.snapshot.json"), "sample")
    assert isinstance(result, Prepared)
    return result


def refused(tmp_path, prepared, relative):
    config = GenerationConfig(output_path=tmp_path / "pkg", package_name="sample")
    result = emit.emit_package(prepared, config)
    assert result is not None
    assert result.refusal.items[0].code.value == "SI_INTERNAL_DEFECT"
    assert f"value_mismatch({relative})" in result.message
    assert not (config.output_path / "contracts").exists()


@pytest.mark.parametrize(
    "relative,old,new",
    [
        (SCHEMA, "margin: Optional[float] = None", "margin: Optional[float] = 0"),
        (SCHEMA, "actual_value: Optional[bool]", "actual_value: bool"),
        (SCHEMA, "class CoverageAccount(BaseModel)", "class CoverageAccount(dict)"),
        (SCHEMA, "unassessed_gate_count: int", "unassessed_gate_count: bool"),
        (SCHEMA, '"partial_coverage",', ""),
        (SCHEMA, "results: list[ConstraintEvaluation]", "results: list[int]"),
        (SCHEMA, '@model_validator(mode="after")', ""),
        (SCHEMA, "constraint_id: str", "constraint_id: str\n    constraint_id: str"),
        (SCHEMA, "constraint_id: str", "constraint_id: **"),
        (PREDICATES, "capacity - demand_flow", "capacity + demand_flow"),
        (WRAPPER, "is_negated=False", "is_negated=True"),
        (REPORT, 'headline = "violation"', 'headline = "not_assessed"'),
    ],
)
def test_changed_file(tmp_path, prepared, monkeypatch, relative, old, new):
    write = emit._generate_entry_points

    def change(*args):
        write(*args)
        path = tmp_path / "pkg" / relative
        before = path.read_text()
        assert old in before
        path.write_text(before.replace(old, new, 1))

    monkeypatch.setattr(emit, "_generate_entry_points", change)
    refused(tmp_path, prepared, relative)


@pytest.mark.parametrize(
    "relative,old,new",
    [
        (PREDICATES, "capacity - demand_flow", "capacity + demand_flow"),
        (PREDICATES, "return True", "return False"),
        (WRAPPER, "capacity: float", "capacity: int"),
        (WRAPPER, "evaluation: ConstraintEvaluation", "evaluation: float"),
        (WRAPPER, 'CONSTRAINT_ID = "', 'CONSTRAINT_ID = "wrong'),
        (WRAPPER, "expected_value=True", "expected_value=1"),
        (WRAPPER, "is_negated=False", "is_negated=True"),
        (WRAPPER, "capacity=capacity", "capacity=demand_flow"),
        (WRAPPER, "demand_flow=demand_flow)", "demand_flow=capacity)"),
        (WRAPPER, "body = constraint_pred_", "body = other_pred_"),
        (WRAPPER, "float(capacity)", "float(demand_flow)"),
        (WRAPPER, "status=verdict.status", 'status="satisfied"'),
        (REPORT, 'CATALOG_FINGERPRINT = "', 'CATALOG_FINGERPRINT = "wrong'),
        (REPORT, "EXPECTED_IDS = ('", "EXPECTED_IDS = ('wrong"),
        (REPORT, "'authored_usage_total': 1", "'authored_usage_total': True"),
        (
            REPORT,
            "'coverage_state': 'complete'",
            "'coverage_state': 'none', 'coverage_state': 'complete'",
        ),
        (REPORT, '"extra": "forbid"', '"extra": "allow"'),
        (REPORT, "constraint_report: ConstraintReport", "constraint_report: bool"),
        (REPORT, "for cid in EXPECTED_IDS", "for cid in []"),
        (REPORT, 'headline = "violation"', 'headline = "not_assessed"'),
        (REPORT, "coverage.assessed_gate_count > 0", "coverage.assessed_gate_count >= 0"),
        (REPORT, "assessed_entry_count=len(results)", "assessed_entry_count=0"),
    ],
)
def test_faulty_render_matches_disk_but_not_plan_inputs(tmp_path, prepared, relative, old, new):
    plan = prepared.constraint_plan
    if relative == PREDICATES:
        assert old in plan.predicates_code
        plan = replace(plan, predicates_code=plan.predicates_code.replace(old, new, 1))
    else:
        modules = dict(plan.rendered_modules)
        (key,) = [
            k for k in modules if (k == "constraint_report_aggregator") == (relative == REPORT)
        ]
        assert old in modules[key]
        modules[key] = modules[key].replace(old, new)
        plan = replace(plan, rendered_modules=modules)
    refused(tmp_path, replace(prepared, constraint_plan=plan), relative)
