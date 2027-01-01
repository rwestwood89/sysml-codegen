"""A declaration can be active on one node and overridden on another."""

import json

from tests.conformance.test_calculation_writes import SOURCE
from tests.conftest import requires_license
from tests.integration.test_real_functions import cli

pytestmark = requires_license


def inspect(root, *args):
    result = cli("attribute-writes", "--models", root, "--definition-defaults", *args)
    assert result.returncode == 0, result.stdout
    assert str(root) not in result.stdout
    doc = json.loads(result.stdout)
    assert doc["format"] == "attribute-writes/4"
    return doc


def test_distinct_defaults_with_and_without_occurrences(tmp_path):
    model = SOURCE.replace(
        "    part def Plant",
        """    calc def Idle {
        in a : Real default 6.0;
        in b : Real default 1.0 + 3.0;
        return r : Real = a + b;
    }
    part def Plant""",
    )
    (tmp_path / "case.sysml").write_text(model)
    doc = inspect(tmp_path)
    declarations = doc["definition_defaults"]
    assert len(declarations) == 4
    assert len({d["default_id"] for d in declarations}) == 4
    inactive = [d for d in declarations if not d["active"]]
    assert sorted(d["expression"] for d in inactive) == ["literal", "operator"]
    assert all(d["source"]["owner"] == "Providers::Idle" and d["uses"] == [] for d in inactive)
    rows = doc["calculation_inputs"]
    for d in declarations:
        if not d["active"]:
            continue
        assert d["literal"] in [3, 6] and d["source"]["owner"] == "Providers::Ratio"
        assert sorted(u["status"] for u in d["uses"]) == ["overridden", "projected"]
        for u in d["uses"]:
            (row,) = [
                r for r in rows if r.get("default_id") == d["default_id"] and r["node"] == u["node"]
            ]
            assert row["formal"] == d["source"]
            assert row["binding"]["port"] == u["port"]
            if u["status"] == "projected":
                assert row["binding"]["default"] == d["literal"]
    target = doc["modules"][0]["outputs"][0]
    selected = inspect(tmp_path, "--target", target)["definition_defaults"]
    assert [d["default_id"] for d in declarations] == [d["default_id"] for d in selected]
    assert sum(u["selected"] for d in selected for u in d["uses"]) == 2


def test_unresolved_and_omitted(tmp_path):
    (tmp_path / "case.sysml").write_text("""package Active {
        private import ScalarValues::*;
        calc def Add {
            in a : Real default 6.0 + 3.0;
            in b : Real;
            return r : Real = a + b;
        }
        part design { calc result : Add; }
    }""")
    doc = inspect(tmp_path)
    (d,) = doc["definition_defaults"]
    assert d["literal"] is None and d["expression"] == "operator"
    (use,) = d["uses"]
    assert use["status"] == "unresolved"
    (required,) = [r for r in doc["calculation_inputs"] if r["status"] == "required"]
    assert "default_id" not in required


def test_rounded_default_is_irrelevant_when_always_overridden(tmp_path):
    (tmp_path / "case.sysml").write_text("""package Active {
        private import ScalarValues::*;
        calc def Add {
            in a : Integer default 9007199254740993;
            return r : Real = a + 1.0;
        }
        part design { calc answer : Add { in :>> a = 1; } }
    }""")
    doc = inspect(tmp_path)
    (d,) = doc["definition_defaults"]
    assert d["literal"] == 9007199254740993
    (use,) = d["uses"]
    assert use["status"] == "overridden"
    assert doc["calculation_inputs"][0]["binding"]["default"] == 1
