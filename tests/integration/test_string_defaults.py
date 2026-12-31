"""The executable calculation boundary is numeric. Report descriptive omissions."""

from pathlib import Path

import pytest

from tests.conftest import FIXTURES_DIR, requires_license
from tests.integration.test_real_functions import cli

pytestmark = requires_license
CASES = FIXTURES_DIR / "refusal_cases"


@pytest.mark.parametrize("text", ["liter", "123", ""])
def test_string_defaults_never_become_null_or_numbers(tmp_path: Path, text: str):
    model = CASES / "candidate-es-010-refusal__string_library_default__unbound_input/model.sysml"
    src = tmp_path / "src"
    src.mkdir()
    (src / "case.sysml").write_text(model.read_text().replace('"liter"', f'"{text}"'))
    dest = tmp_path / "out"
    result = cli("generate", "--models", src, "--output", dest)
    assert result.returncode != 0
    assert "String default" in result.stdout and "fx__gen__t__u" in result.stdout, result.stdout
    assert not dest.exists()


def test_report_model_only_string_and_alias_once_per_build(tmp_path):
    src = CASES / "string-value-omission__string_value__attribute_value__read_by_attribute"
    snapshot = tmp_path / "case.json"
    result = cli("snapshot", "--models", src, "--output", snapshot)
    assert result.returncode == 0, result.stdout
    for option, path in [("--models", src), ("--from-snapshot", snapshot)]:
        check = cli("check", option, path)
        assert check.returncode == 0, check.stdout
        assert check.stdout.count("string_metadata_omitted") == 2
        assert "fx__gen__label" in check.stdout
        assert "fx__gen__fuel_unit" in check.stdout
        assert "liter" not in check.stdout
