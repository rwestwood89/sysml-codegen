"""Test source declarations independently from the filtered calculation payload."""

import pytest

from sysml_codegen.extraction.extractor import SysMLDataExtractor
from sysml_codegen.orchestration.elaborated_pipeline import (
    ElaborationDiagnosticError,
    elaborate_model_paths,
)
from tests.conformance.test_calculation_members import inspect
from tests.conftest import requires_license

pytestmark = requires_license


def write(path, body):
    (path / "case.sysml").write_text(f"""package Balance {{
    private import ScalarValues::*;
    calc def Gross {{
        in amount : Real default 3.0;
        {body}
    }}
    part site {{ calc bill : Gross; }}
}}""")


def test_reference_locals(tmp_path):
    write(
        tmp_path,
        """ref fee : Real = amount * 2.0;
        ref spare : Real = amount + 1.0;
        out result_value : Real = amount + fee;""",
    )
    (body,) = inspect(tmp_path)["calculation_members"]
    assert body["compilability"] == "fully_compilable"
    members = {row["python_name"]: row for row in body["members"]}
    assert members["spare"]["has_value"] and not members["spare"]["reaches_output"]
    assert members["fee"]["step"] == 1
    assert members["fee"]["references"] == [members["amount"]["id"]]
    assert members["fee"]["id"] in members["result_value"]["references"]


@pytest.mark.parametrize(
    "body,detail",
    [
        ("out y : Real = amount; y = amount + 1.0;", "y"),
        ("inout quota : Real default 2.0; out y : Real = amount + quota;", "quota"),
        ("inout attribute quota : Real default 2.0; out y : Real = amount + quota;", "quota"),
    ],
)
def test_unrepresented_member(tmp_path, body, detail):
    write(tmp_path, body)
    with pytest.raises(ElaborationDiagnosticError) as caught:
        elaborate_model_paths([tmp_path])
    text = str(caught.value)
    assert "SI_EVIDENCE_INCOMPLETE" in text and "Gross" in text and detail in text
    assert "case.sysml:5" in text


def test_unvalued_return_with_assignment_remains_manual(tmp_path):
    write(tmp_path, "return attribute y : Real; y = amount + 1.0;")
    (body,) = inspect(tmp_path)["calculation_members"]
    assert body["compilability"] == "manual_required"
    assert sorted(row["python_name"] for row in body["members"]) == ["amount", "y"]


@pytest.mark.parametrize(
    "fault", ["definition", "input", "output", "unused", "expression", "replace", "name"]
)
def test_changed_inventory(tmp_path, monkeypatch, fault):
    write(
        tmp_path,
        """attribute unused : Real = amount * 2.0;
        out y : Real = amount;""",
    )
    original = SysMLDataExtractor.extract_calculation_definitions

    def change(extractor):
        defs = original(extractor)
        (data,) = defs
        (unused,) = data.member_expressions_by_id
        (y,) = data.output_expression_asts_by_id
        if fault == "definition":
            return []
        if fault == "input":
            data.input_attributes.clear()
        if fault == "output":
            data.output_attributes.clear()
        if fault == "unused":
            data.member_expressions_by_id.clear()
            data.all_member_ids.remove(unused)
            del data.member_names_by_id[unused]
        if fault == "expression":
            data.output_expression_asts_by_id.clear()
        if fault == "replace":
            data.output_expression_asts_by_id[y] = data.member_expressions_by_id[unused]
        if fault == "name":
            data.member_names_by_id[unused] = "changed"
        return defs

    monkeypatch.setattr(SysMLDataExtractor, "extract_calculation_definitions", change)
    with pytest.raises(ElaborationDiagnosticError) as caught:
        elaborate_model_paths([tmp_path])
    text = str(caught.value)
    assert "SI_INTERNAL_DEFECT" in text and "Gross" in text


def specialized(path, child):
    (path / "case.sysml").write_text(f"""package Balance {{
    private import ScalarValues::*;
    calc def Gross {{
        in amount : Real default 3.0;
        attribute fee : Real = amount * 2.0;
        out cost : Real default amount * 2.0;
        out tax : Real = amount * 0.1;
    }}
    calc def Net :> Gross {{ {child} }}
    part site {{ calc bill : Net; }}
}}""")


@pytest.mark.parametrize(
    "child",
    [
        "in x : Real default 2.0; out y : Real = x + 5.0;",
        "in x : Real; out y : Real = x + 7.0;",
        "in x : Real default 2.0; out y : Real = x + fee;",
    ],
)
def test_inherited_calculation_requires_effective_ports(tmp_path, child):
    specialized(tmp_path, child)
    with pytest.raises(ElaborationDiagnosticError) as caught:
        elaborate_model_paths([tmp_path])
    text = str(caught.value)
    assert "SI_EVIDENCE_INCOMPLETE" in text and "Gross" in text and "Net" in text
    assert "case.sysml:9" in text
    assert "specialization" in text
