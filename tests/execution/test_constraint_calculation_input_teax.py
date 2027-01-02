"""Two calls in two occurrences keep their independent constraint operands."""

import pytest

from sysml_codegen.snapshot.capture import capture_instance_graph_snapshot
from tests.execution.real_teax import generate_package_from_models, generate_package_from_snapshot
from tests.execution.test_constraint_verdicts_exact_route import (
    _entry_injector,
    _generated_inputs,
    _verdicts,
)
from tests.integration.test_constraint_calculation_input import MODEL


@pytest.mark.execution
@pytest.mark.parametrize("route", ["live", "snapshot"])
@pytest.mark.parametrize("producer", ["a", "usage_b.r"])
def test_limits(tmp_path, route, producer):
    src = tmp_path / "src"
    src.mkdir()
    (src / "case.sysml").write_text(MODEL.replace("in v = a;", f"in v = {producer};"))
    name = f"shared_input_{route}_{len(producer)}"
    package = tmp_path / name
    if route == "live":
        generate_package_from_models(src, package, name)
    else:
        snap = capture_instance_graph_snapshot([src], tmp_path / "model.json")
        generate_package_from_snapshot(snap, package, name)
    inputs = _generated_inputs(package)
    evaluate = _entry_injector(package, name, tmp_path)
    assert not any("__limit_" in k or "__usage_" in k for k in inputs)
    for changes in [{}, {"west__a": 6.0, "east__b": 5.0}, {"west__b": 2.5, "east__a": 5.0}]:
        trial = evaluate(
            {"Charge__" + k: v for k, v in changes.items() if "Charge__" + k in inputs}
        )
        statuses = _verdicts(trial)
        assert len(statuses) == 4
        for part, a, b in [("west", 4.0, 10.0), ("east", 7.0, 2.0)]:
            b = changes.get(part + "__b", b)
            a = changes.get(part + "__a", a) if producer == "a" else 2 * b
            for label, x in [("a", a), ("b", b)]:
                assert trial.outputs[f"Charge__{part}__usage_{label}__r"] == x * 2
                (status,) = [v for k, v in statuses.items() if f"__{part}__limit_{label}" in k]
                assert status == ("satisfied" if x <= 5 else "violated")
