"""A calc input port is named by the formal it binds, in real TEAx.

``calc diff : Sub { in y redefines b = small; in x redefines a = big; }`` binds ``y`` to
``Sub::b`` and ``x`` to ``Sub::a``; the generated inputs now carry the formals' names, so
the calc body's ``a - b`` reads them (``.project/active/silent-wrong-numbers``, design
D5). Before the fix the ports kept the members' names and the package crashed at run.

Expected values are the spec's ("Calc inputs"), worked from the models: big 10.0, small
3.0, r = a - b = 7.0. Channel names were read off each generated package's outputs once.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.execution.real_teax import generate_package_from_models, package_loader

pytestmark = pytest.mark.execution

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "calc_input_formal"


def _outputs(models: Path, root: Path) -> dict[str, float]:
    from simkit.evaluation.evaluator import PreparedEvaluator
    from simkit.study.bridge import CandidateBridge

    # One package name per model: the loader keys loaded packages by name.
    package_name = "formal_" + models.name
    package = generate_package_from_models(models, root / "pkg", package_name)
    evaluator = PreparedEvaluator(
        package_loader(package, package_name, root / "link"),
        package / "pipelines" / "pipeline.yaml",
        expects_constraint_report=False,
    )
    result = evaluator.evaluate(CandidateBridge(evaluator.entry_models).build({}))
    assert result.responses == {}
    return dict(result.outputs)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        # in y redefines b = small; in x redefines a = big; -> 10 - 3.
        ("p_explicit_rename", {"PER__plant__diff__r": 7.0}),
        # in :>> b = small; in :>> a = big; -> 10 - 3.
        ("positional_byname", {"PositionalByName__plant__diff__r": 7.0}),
        # in a = big; in b = small; (unprefixed, in the definition's order) -> 10 - 3.
        ("p_inorder", {"PI__plant__diff__r": 7.0}),
    ],
)
def test_calc_input_port_takes_the_formal_name(
    name: str, expected: dict[str, float], tmp_path: Path
) -> None:
    assert _outputs(FIXTURES / name, tmp_path) == expected
