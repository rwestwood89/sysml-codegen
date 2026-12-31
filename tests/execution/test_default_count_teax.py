"""A count read from a redefined Integer default builds the redefined count, in real TEAx.

``part cells : Cell[cell_count]`` with ``cell_count default := 2`` builds as many cells as
the winning writer of ``cell_count`` says: a usage's ``:>> cell_count = 3`` (keyword or
not), a specializing definition's, or a dotted ``:>> pack.cell_count = 3``
(``.project/active/silent-wrong-numbers``, design D3). Before the fix a usage's or a
dotted override was dropped and the count stayed 2.

Expected values are the spec's ("Count from a redefined Integer default"), worked from the
models: each cell holds 3.2, so 3 cells give 9.6 and 2 give 6.4. Channel names were read
off each generated package's outputs once and are transcribed here.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.execution.real_teax import generate_package_from_models, package_loader

pytestmark = pytest.mark.execution

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "default_count"

# Each cell's ``d`` doubles its 3.2 capacity; one channel per cell built.
THREE_CELLS = {f"Packs__pack__cells[{index}]__d__y": 6.4 for index in range(3)}


def _outputs(models: Path, root: Path) -> dict[str, float]:
    from simkit.evaluation.evaluator import PreparedEvaluator
    from simkit.study.bridge import CandidateBridge

    # One package name per model: the loader keys loaded packages by name.
    package_name = "count_" + models.name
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
        # part pack : Pack { :>> cell_count = 3; } -> 3 cells, total 9.6.
        ("default_count_usage", {**THREE_CELLS, "Packs__pack__total__total": 9.6}),
        # part def BigPack :> Pack { :>> cell_count = 3; } -> 3 cells.
        ("default_count_spec", THREE_CELLS),
        # attribute :>> cell_count = 3 in the usage -> 3 cells, total 9.6.
        ("control_attribute_keyword", {**THREE_CELLS, "Packs__pack__total__total": 9.6}),
        # pack_a writes 3, pack_b keeps the default 2 -> 9.6 and 6.4.
        ("two_usages", {"tu__pack_a__total__total": 9.6, "tu__pack_b__total__total": 6.4}),
        # part car : Car { :>> pack.cell_count = 3; } -> 9.6; car.energy is an alias of
        # pack.total, so pack.total is the output.
        ("c_dotted_count", {"cdc__car__pack__total__total": 9.6}),
        # :>> packs.cell_count = 3 reaches the unnamed pack and the named member a:
        # 3 cells of 1.0 each per pack, total 6.
        (
            "dotted_count_through_named_member",
            {
                "dcn__rack__packs[0]__energy__energy": 3.0,
                "dcn__rack__a__energy__energy": 3.0,
                "dcn__rack__total__total": 6.0,
            },
        ),
    ],
)
def test_count_from_redefined_default(
    name: str, expected: dict[str, float], tmp_path: Path
) -> None:
    assert _outputs(FIXTURES / name, tmp_path) == pytest.approx(expected)
