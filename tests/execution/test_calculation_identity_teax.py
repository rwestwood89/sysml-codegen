"""Run distinct library declarations and keyword members through the sealed package."""

from pathlib import Path

import pytest

from tests.execution.real_teax import generate_package_from_models, package_loader

pytestmark = pytest.mark.execution

TWO = """
package LibA {
    private import ScalarValues::*;
    calc def Twice { in v : Real; return r : Real = 2.0 * v; }
}
package LibB {
    private import ScalarValues::*;
    calc def Twice { in v : Real; return r : Real = 3.0 * v; }
}
package FX {
    private import ScalarValues::*;
    part def Site {
        attribute x : Real = 2.0;
        calc a : LibA::Twice { in v = x; }
        calc b : LibB::Twice { in v = x; }
        calc c : LibA::Twice { in v = x; }
    }
    part site : Site;
}
"""


def evaluate(models, folder, name):
    from simkit.evaluation.evaluator import PreparedEvaluator
    from simkit.study.bridge import CandidateBridge

    package = generate_package_from_models(models, folder / "pkg", name)
    ev = PreparedEvaluator(
        package_loader(package, name, folder / "link"),
        package / "pipelines/pipeline.yaml",
        expects_constraint_report=False,
    )
    return dict(ev.evaluate(CandidateBridge(ev.entry_models).build({})).outputs)


def test_same_simple_name_has_two_registered_classes(tmp_path):
    src = tmp_path / "models"
    src.mkdir()
    (src / "test.sysml").write_text(TWO)
    result = evaluate(src, tmp_path, "two_classes")
    assert result == {"FX__site__a__r": 4.0, "FX__site__b__r": 6.0, "FX__site__c__r": 4.0}


def test_keyword_member_calculates(tmp_path):
    src = (
        Path(__file__).parents[1]
        / "fixtures/refusal_cases/calc-def-output-stub__python_keyword_member"
    )
    assert evaluate(src, tmp_path, "keyword_calc") == {"fx__gen__t__r": 5.0}


def test_boolean_like_names_keep_both_inputs(tmp_path):
    """The runtime used to load one Boolean key instead of the two named ports."""
    models = tmp_path / "models"
    models.mkdir()
    (models / "choice.sysml").write_text("""
        package Example {
            private import ScalarValues::*;
            calc def Difference {
                in 'yes' : Real;
                in 'on' : Real;
                return result : Real = yes - on;
            }
            part plant {
                calc useBoth : Difference {
                    in 'yes' = 3.0;
                    in 'on' = 7.0;
                }
            }
        }
        """)
    assert evaluate(models, tmp_path, "boolean_names") == {"Example__plant__useBoth__result": -4.0}


def test_directionless_reference_local_reaches_the_runner(tmp_path):
    models = tmp_path / "models"
    models.mkdir()
    (models / "local.sysml").write_text("""
        package Example {
            private import ScalarValues::*;
            calc def Gross {
                in amount : Real;
                ref fee : Real = amount * 2.0;
                ref unused : Real = amount - 1.0;
                return total : Real = amount + fee;
            }
            part plant {
                calc bill : Gross { in amount = 3.0; }
            }
        }
        """)
    assert evaluate(models, tmp_path, "local_reference") == {"Example__plant__bill__total": 9.0}
