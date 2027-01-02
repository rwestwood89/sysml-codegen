"""An arithmetic expression consumes the local result declaration of each call."""

from pathlib import Path

import pytest

from tests.conftest import requires_license
from tests.integration.test_real_functions import cli

MODEL = """package Efficiency {
    private import ScalarValues::*;
    calc def Convert {
        in source : Real;
        in rate : Real;
        return delivered : Real = source * rate;
    }
    part site {
        attribute supply : Real = 8.0;
        attribute high : Real = 0.75;
        attribute low : Real = 0.25;
        calc left_path : Convert { in source = supply; in rate = high; }
        calc right_path : Convert { in source = supply; in rate = low; }
        attribute difference : Real = left_path.delivered - right_path.delivered;
        attribute amplified : Real = right_path.delivered * supply;
    }
}
"""


@requires_license
@pytest.mark.parametrize("direction", ["return", "out attribute"])
def test_check_return_expression(tmp_path: Path, direction: str):
    (tmp_path / "eff.sysml").write_text(MODEL.replace("return delivered", f"{direction} delivered"))
    result = cli("check", "--models", tmp_path)
    assert result.returncode == 0, result.stdout
    assert "builds (4 modules)" in result.stdout


@requires_license
def test_missing_return_declaration_still_refuses(tmp_path: Path):
    from sysml_codegen.elaboration.diagnostics import ElaborationInvariantError, SiteReason
    from sysml_codegen.elaboration.elaborate import _ExactElaborator
    from sysml_codegen.elaboration.expression_evidence import build_expression_evidence_inventory
    from sysml_codegen.extraction.extractor import SysMLDataExtractor

    (tmp_path / "eff.sysml").write_text(MODEL)
    extractor = SysMLDataExtractor([tmp_path])
    assert extractor.load_models()
    elab = _ExactElaborator(
        extractor.model,
        extractor.extract_calculation_definitions(),
        inventory=build_expression_evidence_inventory(extractor.model),
        strict=True,
    )
    graph = elab.run()
    (result,) = graph.calc_by_display_path("Efficiency__site__left_path").outputs
    assert elab._feature_python_type(result) == "float"
    del elab._elements[result]
    with pytest.raises(ElaborationInvariantError) as missing:
        elab._feature_python_type(result)
    assert missing.value.reason == SiteReason.ELABORATION_FEATURE_DECLARATION_UNINDEXED
