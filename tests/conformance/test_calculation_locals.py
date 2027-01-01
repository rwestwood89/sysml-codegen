"""Guard exact dependencies when local variables become Python assignments."""

from pathlib import Path

import pytest

from sysml_codegen.elaboration.diagnostics import SiteReason
from sysml_codegen.extraction.expression_compiler import (
    Compilability,
    CompilationError,
    compile_calc_def_exact,
)
from sysml_codegen.extraction.extractor import SysMLDataExtractor
from tests.conftest import requires_license
from tests.helpers.expression_evidence import calculation_dependencies

pytestmark = requires_license


def compile_body(tmp_path: Path, body: str):
    source = f"""package Probe {{
        private import ScalarValues::*;
        calc def Scale {{
            in attribute load_high : Real = 5.0;
            {body}
        }}
        part def Rig {{ calc split : Scale; }}
        part rig : Rig;
    }}"""
    (tmp_path / "model.sysml").write_text(source)
    ex = SysMLDataExtractor([tmp_path])
    assert ex.load_models()
    assert not ex.diagnostics.validation
    (definition,) = ex.extract_calculation_definitions()
    return compile_calc_def_exact(definition, calculation_dependencies(ex.model))


@pytest.mark.parametrize(
    "body",
    [
        "attribute 'load-high' : Real = load_high * 2.0; out total : Real = 'load-high' + 1.0;",
        "out 'load-high' : Real = load_high * 2.0; out total : Real = 'load-high' + 1.0;",
        """attribute 'unit-a' : Real = load_high * 2.0;
       attribute unit_a : Real = load_high + 1.0;
       out total : Real = 'unit-a' + unit_a;""",
        "attribute inputs : Real = load_high; out total : Real = inputs + load_high;",
    ],
)
def test_compiler_refuses_shadowed_local(tmp_path, body):
    with pytest.raises(CompilationError) as caught:
        compile_body(tmp_path, body)
    assert caught.value.reason is SiteReason.COMPILE_LOCAL_NAME_COLLISION
    assert "Scale" in str(caught.value)


@pytest.mark.parametrize(
    "body",
    [
        "out total : Real = total + 1.0;",
        "attribute k : Real = k + 1.0; out total : Real = k;",
    ],
)
def test_single_member_cycle_never_auto_implemented(tmp_path, body):
    result = compile_body(tmp_path, body)
    assert result.execution_order == ()
    assert result.overall_compilability is Compilability.MANUAL_REQUIRED
    assert result.output_results[0].stub_reason is SiteReason.COMPILE_DEPENDENCY_CYCLE


def test_unread_local_does_not_shadow_input(tmp_path):
    result = compile_body(
        tmp_path, "attribute 'load-high' : Real = 0.0; out total : Real = load_high + 1.0;"
    )
    assert result.overall_compilability is Compilability.FULLY_COMPILABLE
    (value,) = result.output_results
    assert value.python_expression == "(inputs.load_high + 1.0)"
