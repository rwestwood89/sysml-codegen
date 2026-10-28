"""The refusal of an unprefixed input whose name is not its formal's states both readings.

``calc diff : Sub { in b = small; in a = big; }`` over ``Sub { in a; in b; }``: SysIDE binds
``small`` to ``Sub::a`` by position, a reader of the names expects ``b``
(``.project/active/silent-wrong-numbers``, design D5). The message names the parameter
SysIDE binds and the form for each reading.
"""

from __future__ import annotations

import pytest

from sysml_codegen.elaboration import ElaborationCode, ElaborationDiagnosticError
from sysml_codegen.elaboration.diagnostics import SiteReason
from sysml_codegen.extraction.extractor import SysMLDataExtractor
from tests.conftest import FIXTURES_DIR, requires_license
from tests.helpers.raw_elaboration import elaborate

pytestmark = requires_license


def test_reversed_inputs_name_both_readings() -> None:
    extractor = SysMLDataExtractor(
        [FIXTURES_DIR / "refusal_cases" / "calc-input-formal__name_not_formal__reversed"]
    )
    assert extractor.load_models()
    with pytest.raises(ElaborationDiagnosticError) as excinfo:
        elaborate(extractor.model, extractor.extract_calculation_definitions())
    diagnostics = excinfo.value.diagnostics
    # Both inputs are reported in one run.
    assert [(item.code, item.reason, item.param_name) for item in diagnostics] == [
        (
            ElaborationCode.SI_BINDING_AMBIGUOUS,
            SiteReason.ELABORATION_CALC_INPUT_NAME_NOT_FORMAL,
            "b",
        ),
        (
            ElaborationCode.SI_BINDING_AMBIGUOUS,
            SiteReason.ELABORATION_CALC_INPUT_NAME_NOT_FORMAL,
            "a",
        ),
    ]
    first = diagnostics[0].detail
    assert "binds small to PositionalReversed::Sub::a" in first
    assert "`in a = small;`" in first
    assert "`in :>> b = small;`" in first
