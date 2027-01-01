"""Check the generated descriptions as data, and execute the package through TEAx."""

import ast
from pathlib import Path

import pytest

from tests.execution.real_teax import execute_sealed_package, generate_package_from_models

pytestmark = pytest.mark.execution


def test_model_prose_in_python_literals(tmp_path: Path):
    models = tmp_path / "models"
    models.mkdir()
    name = "quoted_meter"
    label = r'measured at "primary" in C:\new\test'
    output = 'net """AC""" bus'
    (models / "input.sysml").write_text(
        f"""package Meter {{
            private import ScalarValues::Real;
            calc def Split {{
                in attribute input_kw : Real {{ doc /* {label} */ }}
                out attribute full_kw : Real = input_kw {{ doc /* {output} */ }}
                out attribute half_kw : Real = input_kw / 2.0;
            }}
            part test {{
                attribute power : Real = 12.0;
                calc meter : Split {{ in input_kw = power; }}
            }}
        }}"""
    )
    package = generate_package_from_models(models, tmp_path / "pkg", name)
    for relative, value in (("modules/meter/split.py", label), ("schemas/split_output.py", output)):
        tree = ast.parse((package / relative).read_text())
        assert value in [
            ast.literal_eval(n.value)
            for n in ast.walk(tree)
            if isinstance(n, ast.keyword) and n.arg == "description"
        ]
    outputs = execute_sealed_package(package, name, tmp_path / "runner")["result"].outputs
    assert outputs["Meter__test__meter__full_kw"].root == 12.0
    assert outputs["Meter__test__meter__half_kw"].root == 6.0
