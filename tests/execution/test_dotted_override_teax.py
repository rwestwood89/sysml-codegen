"""A dotted override's value builds the model's number, in real TEAx.

``:>> inner.x = q * 2.0`` in ``part h : Host`` sets ``h.inner.x`` to the expression, with
``q`` resolved from ``h`` (the dotted feature's owner), as KerML reads it
(``.project/active/silent-wrong-numbers``, design D1). Before the fix the generator kept
only literal dotted overrides and used the base default for anything else.

Expected values are the spec's ("Dotted override"), worked from the models. Channel names
were read off each generated package's outputs once and are transcribed here.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.execution.real_teax import generate_package_from_models, package_loader

pytestmark = pytest.mark.execution

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "dotted_override"


def _outputs(models: Path, root: Path) -> dict[str, float]:
    from simkit.evaluation.evaluator import PreparedEvaluator
    from simkit.study.bridge import CandidateBridge

    # One package name per model: the loader keys loaded packages by name.
    package_name = "dotted_" + models.name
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
        # h.q = 8.0; :>> inner.x = q * 2.0 -> 16; t.r = 2 * inner.x -> 32.
        ("nest_expr", {"nest_expr__h__inner__x__x": 16.0, "nest_expr__h__t__r": 32.0}),
        # :>> inner.x = -5.0 (a negation, not a literal node) -> -5, -10.
        ("nest_neg", {"nest_neg__h__inner__x__x": -5.0, "nest_neg__h__t__r": -10.0}),
        # :>> inner.x = 2.0 * 4.0 -> 8; d.r = 2 * x -> 16.
        ("xnest_const", {"M__o__inner__x__x": 8.0, "M__o__inner__d__r": 16.0}),
        ("xnest_neg", {"M__o__inner__x__x": -5.0, "M__o__inner__d__r": -10.0}),
        # :>> inner.x = src.k (7.0): x is an alias of src.k, so only d.r is an output -> 14.
        ("xnest_other", {"M__o__inner__d__r": 14.0}),
        # Inner has its own q = 100; the dotted right-hand side resolves from h, so 16/32.
        ("d_shadow_dotted", {"dsd__h__inner__x__x": 16.0, "dsd__h__t__r": 32.0}),
        # Control: the block form resolves q from inside the nested part, 200/400.
        ("d_shadow_block", {"dsb__h__inner__x__x": 200.0, "dsb__h__t__r": 400.0}),
        # Controls that built before: literal dotted, deeper chains, a def-level dotted.
        ("nest_lit", {"nest_lit__h__t__r": 10.0}),
        ("alias_dotted", {"alias_dotted__h__t__r": 10.0}),
        ("alias_block", {"alias_block__h__t__r": 10.0}),
        ("xnest_deep2", {"M__o__mid__inner__d__r": 10.0}),
        ("xnest_indef", {"M__o__inner__d__r": 10.0}),
        ("nest_block", {"nest_block__h__inner__x__x": 16.0, "nest_block__h__t__r": 32.0}),
        ("xnest_long", {"M__o__inner__x__x": 8.0, "M__o__inner__d__r": 16.0}),
        # An expression in a specializing part def: Outer2.q = 8.0 -> 16, 32.
        ("specializing_def_expr", {"sde__o__inner__x__x": 16.0, "sde__o__inner__d__r": 32.0}),
        # Through a multi-valued part: :>> cells.capacity = q (4.0) on all 3 cells -> 12.
        ("multi_valued", {"mvd__pack__total__total": 12.0}),
    ],
)
def test_dotted_override_value(name: str, expected: dict[str, float], tmp_path: Path) -> None:
    assert _outputs(FIXTURES / name, tmp_path) == expected


@pytest.mark.parametrize(
    ("dotted", "block"),
    [("nest_expr", "nest_block"), ("xnest_const", "xnest_long")],
)
def test_dotted_and_block_forms_give_the_same_values(
    dotted: str, block: str, tmp_path: Path
) -> None:
    def by_path(name: str) -> dict[str, float]:
        # Drop the package prefix, which differs between the two models.
        return {
            channel.split("__", 1)[1]: value
            for channel, value in _outputs(FIXTURES / name, tmp_path / name).items()
        }

    assert by_path(dotted) == by_path(block)
