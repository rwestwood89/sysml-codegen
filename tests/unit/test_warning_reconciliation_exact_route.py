"""Clean-model warning hygiene on the exact route (Gate 4C rows L-251 / L-249).

A clean model generates with no WARNING at all — asserted across every
accepted-fixture shape the exact route has: plain formulas, aggregation,
constraints and quoted names. The costed hierarchy and v6 snapshot have
explicitly enumerated notices.

History: these rows once covered ``cli._reconcile_params_coverage`` (the V11
params-coverage boundary). ``elaboration/project.py`` constructs every graph
with ``fallback_entry_points=set()``, so that guard could never fire; it was
deleted as dead by construction (REPO-CLEANUP Move C, 2026-08-25). The
projection pins below are what keep that premise true: the field stays a
serialized part of the projection digest, and it stays empty.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from sysml_codegen.cli import GenerationConfig, run_codegen
from tests.conftest import FIXTURES_DIR, requires_license

V6_SNAPSHOT = FIXTURES_DIR / "fusion_tea" / "instance_graph_snapshot.json"

# One accepted fixture per shape the exact route can produce a package from.
CLEAN_FIXTURES = [
    "attr_expr_probe",          # formulas and EXPOSE attributes
    "wi014_toy",                # a constraint and its report
    "source_identity_mixed_consumers",  # every module kind but aggregation
    "costed_cart_d5",           # a costed hierarchy with aggregations
    "alias_agg_d5",             # quoted names and a chain alias
]

# ``costed_cart_d5`` names the same rolled attribute in three assemblies, so the
# registry legitimately reports a module-class collision and aliases the imports.
# That is a different category, owned by REQ-REG-04, and silencing it here would
# be scoping the sweep to whatever currently passes. It is named instead.
SILENT_FIXTURES = [name for name in CLEAN_FIXTURES if name != "costed_cart_d5"]


def _warnings(caplog) -> list[str]:
    return [record.message for record in caplog.records if record.levelno >= logging.WARNING]


@requires_license
@pytest.mark.parametrize("fixture", SILENT_FIXTURES)
def test_a_clean_model_generates_with_no_warning(fixture: str, tmp_path: Path, caplog) -> None:
    with caplog.at_level(logging.WARNING):
        assert run_codegen(
            GenerationConfig(
                models_path=FIXTURES_DIR / fixture,
                output_path=tmp_path / "out",
                package_name="wr",
                overwrite=True,
            )
        ), f"{fixture} should generate cleanly"
    assert _warnings(caplog) == [], f"{fixture} emitted WARNING lines"


@requires_license
def test_costed_hierarchy_reports_six_shared_outputs_and_one_class_collision(
    tmp_path: Path, caplog
) -> None:
    """The frame exposes its two children’s three cost fields under additional names."""
    with caplog.at_level(logging.WARNING):
        assert run_codegen(
            GenerationConfig(
                models_path=FIXTURES_DIR / "costed_cart_d5",
                output_path=tmp_path / "out",
                package_name="wr",
                overwrite=True,
            )
        )
    messages = _warnings(caplog)
    parent = "cart_plant__frame_assembly"
    expected = []
    for child, prefix in (("cross_brace", "brace"), ("frame_rail", "rail")):
        for port, selected, nested in (
            ("fab_cost", "fabrication", "fabrication_cost"),
            ("material_cost", "material", "raw_material_cost"),
            ("total_cost", "capital", "capital_cost"),
        ):
            expected.append(
                f"Output channel 'CostedCartDesign__{parent}__{child}__cost_model__{port}' "
                f"has multiple names. The pipeline uses '{parent}__{prefix}_{selected}.json'. "
                f"No separate files are written for '{parent}__{child}__{nested}.json'."
            )
    assert messages[:-1] == expected
    assert messages[-1].startswith("Module class name collisions detected:")
    assert "Generating aliased imports" in messages[-1]


def test_snapshot_replay_reports_only_the_six_descriptive_strings(tmp_path: Path, caplog) -> None:
    with caplog.at_level(logging.WARNING):
        assert run_codegen(
            GenerationConfig(
                from_snapshot=V6_SNAPSHOT,
                output_path=tmp_path / "out",
                package_name="fusion_tea",
                overwrite=True,
            )
        )
    paths = [
        "chamber__blanket__scope",
        "chamber__shield__scope",
        "chamber__structure__scope",
        "chamber__wall_type",
        "driver__scope",
        "target_factory__scope",
    ]
    assert _warnings(caplog) == [
        f"String metadata hif_plant_pkg__hif_plant__{name} remains in the model "
        "and has no package input (reason: string_metadata_omitted)"
        for name in paths
    ]


@requires_license
@pytest.mark.parametrize("fixture", CLEAN_FIXTURES)
def test_no_reconciliation_summary_is_emitted(fixture: str, tmp_path: Path, caplog) -> None:
    """The category the row names, checked by its message rather than by silence."""
    with caplog.at_level(logging.WARNING):
        assert run_codegen(
            GenerationConfig(
                models_path=FIXTURES_DIR / fixture,
                output_path=tmp_path / "out",
                package_name="wr",
                overwrite=True,
            )
        )
    assert not any("Unresolved after assembly" in message for message in _warnings(caplog))


@requires_license
@pytest.mark.parametrize("fixture", CLEAN_FIXTURES)
def test_the_exact_route_projects_no_fall_through_entry_points(fixture: str) -> None:
    """Why no summary is emitted, and why L-249 cannot be reached from here.

    The retired reconciliation summary and V11 abort both keyed on
    ``graph.fallback_entry_points``. The exact route's projection constructs
    every graph with that set empty — the premise on which the collector was
    deleted as dead (REPO-CLEANUP Move C), asserted here on every clean fixture.
    """
    from sysml_codegen.orchestration.exact_pipeline_context import (
        build_exact_pipeline_context,
    )

    graph = build_exact_pipeline_context([FIXTURES_DIR / fixture]).computation_graph
    assert graph.fallback_entry_points == set()


def test_the_projection_hard_codes_an_empty_fall_through_set() -> None:
    """The surfacing, pinned at its source so it cannot be closed silently.

    ``elaboration/project.py`` builds a ``ComputationGraph`` in two places, and
    both pass ``fallback_entry_points=set()`` as a literal. That premise is what
    justified deleting the V11 collector (REPO-CLEANUP Move C). If the
    projection starts populating the set, this test fails and the coverage
    question reopens — which is the point.
    """
    import importlib

    # The package re-exports a ``project`` *function* of the same name, so the
    # module has to be fetched explicitly rather than by attribute access.
    projection_module = importlib.import_module("sysml_codegen.elaboration.project")
    source = Path(projection_module.__file__).read_text()
    assert source.count("fallback_entry_points=set()") == 2
    assert "fallback_entry_points=" not in source.replace("fallback_entry_points=set()", "")


@requires_license
@pytest.mark.parametrize("fixture", CLEAN_FIXTURES)
def test_no_output_registry_alias_summary_is_ever_emitted(
    fixture: str, tmp_path: Path, caplog
) -> None:
    """The other surfacing: the alias-collision summary has no exact-route home.

    The count-summary L-251 names is emitted while building an
    ``OutputRegistry`` (``orchestration/output_registry_builder.py:385``). The
    exact route builds none, so the message cannot appear — including on
    ``costed_cart_d5``, whose four same-named module classes are the closest
    thing the exact route has to the collisions that summary counted.

    The module is still *importable* from ``sysml_codegen.orchestration``'s
    re-exports; what matters is that nothing constructs one, which is the 3E
    construction-closure pin. This asserts the consequence, at the log.
    """
    with caplog.at_level(logging.DEBUG):
        assert run_codegen(
            GenerationConfig(
                models_path=FIXTURES_DIR / fixture,
                output_path=tmp_path / "out",
                package_name="wr",
                overwrite=True,
            )
        )
    messages = [record.message for record in caplog.records]
    assert not any("OutputRegistry" in message for message in messages)
    assert not any("alias collision" in message for message in messages)
