"""``check`` gives every case's stored generator answer (Item 2b Success Criterion 4).

For every 2a case, ``run_check`` reports the generator outcome, codes and site reasons the case
stores.

Licensed.
"""

from __future__ import annotations

import pytest

from sysml_codegen.cli import CheckRequest, prepare, run_check
from tests.conftest import requires_license
from tests.helpers.refusal_cases import cases
from tests.helpers.refusal_cases.cases import GeneratorOutcome, GeneratorRun, StoredAnswer

pytestmark = requires_license


def _generator_run(generator: prepare.Prepared | prepare.Refused) -> GeneratorRun:
    if isinstance(generator, prepare.Prepared):
        return GeneratorRun(GeneratorOutcome.GENERATED, (), ())
    items = generator.refusal.items
    return GeneratorRun(
        GeneratorOutcome.REFUSED,
        tuple(sorted(item.code.value for item in items)),
        tuple(sorted(item.reason for item in items if item.reason is not None)),
    )


@pytest.mark.parametrize("answer", cases.all_answers(), ids=lambda a: a.case_id)
def test_check_reports_the_stored_generator_answer(answer: StoredAnswer):
    request = CheckRequest(prepare.LiveModels((cases.model_root(answer),)), "generated_code", None)
    assert _generator_run(run_check(request)) == answer.generator.run


@pytest.mark.parametrize(
    "suffix,usage,line",
    [("untyped", "fx::Site::c", 6), ("subsetting_only", "fx::Site::c2", 7)],
)
def test_typing_error_names_the_source_usage(suffix, usage, line):
    case_id = f"calc-usage-typing__{suffix}"
    answer = next(a for a in cases.all_answers() if a.case_id == case_id)
    request = CheckRequest(prepare.LiveModels((cases.model_root(answer),)), "generated_code", None)
    result = run_check(request)
    assert isinstance(result, prepare.Refused)
    assert _generator_run(result) == answer.generator.run
    assert f"{usage} has 0 exact CalculationDefinition typings" in result.message
    assert "QualifiedName(" not in result.message
    assert result.refusal.items[0].source_line == line
