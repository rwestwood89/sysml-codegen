"""A source document and its URL must always name the same admitted file."""

from pathlib import Path

import pytest

from sysml_codegen.core.errors import SysMLParsingError
from sysml_codegen.elaboration import ElaborationCode, ElaborationDiagnosticError
from sysml_codegen.extraction.source_manifest import admit_sources
from sysml_codegen.orchestration.elaborated_pipeline import (
    _lookup_referent,
    elaborate_admitted_sources,
    elaborate_model_paths,
)
from tests.conftest import FIXTURES_DIR, requires_license


def test_only_uri_locations_are_decoded_and_only_once(tmp_path: Path) -> None:
    plus = tmp_path / "x+y.sysml"
    literal = tmp_path / "x%2By.sysml"
    sources = {str(plus): "root-0/x%2By.sysml", str(literal): "root-0/x%252By.sysml"}
    for source in (plus, literal):
        url = source.as_uri()
        for location in (str(source), url, url.removeprefix("file:")):
            assert _lookup_referent(location, sources) == sources[str(source)]

    with pytest.raises(SysMLParsingError, match="outside the declared source set"):
        _lookup_referent(plus.as_uri().removeprefix("file:"), {str(literal): "wrong"})
    with pytest.raises(SysMLParsingError, match="outside the declared source set"):
        _lookup_referent(str(literal), {str(plus): "wrong"})


@pytest.mark.parametrize("bad", ["a%2Fb", "a/%2e%2e/a/b", "a%00b", "a%FFb", "%XY"])
def test_malformed_url_cannot_select_an_admitted_document(bad: str) -> None:
    with pytest.raises(SysMLParsingError, match="SysIDE source URL"):
        _lookup_referent(f"file:///tmp/{bad}.sysml", {"/tmp/a/b.sysml": "wrong"})


@requires_license
def test_live_and_staged_urls_preserve_distinct_source_files(tmp_path: Path) -> None:
    root = tmp_path / "parent+ with space"
    root.mkdir()
    expected = {}
    for index, (filename, encoded) in enumerate(
        [("+", "%2B"), ("%2B", "%252B"), ("a b", "a%20b"), ("a%20b", "a%2520b")]
    ):
        (root / f"{filename}.sysml").write_text(f"""
            package P{index} {{
                private import ScalarValues::*;
                calc def Twice {{ in x : Real; return r : Real = x * 2.0; }}
                attribute a : Real = 3.0;
                calc twice : Twice {{ in x = a; }}
            }}
        """)
        for member in ("a", "twice"):
            expected[f"P{index}__{member}"] = f"root-0/{encoded}.sysml"
    live = elaborate_model_paths([root])
    with admit_sources([root]) as sources:
        staged = elaborate_admitted_sources(sources)
    for graph in (live, staged):
        assert {
            node.display_path: node.source_file
            for nodes in (graph.attrs, graph.calcs)
            for node in nodes.values()
        } == expected


@requires_license
def test_encoded_part_location_still_matches_the_validation_error(tmp_path: Path) -> None:
    model = FIXTURES_DIR / "elab_namespace_distinguishability_probe" / "model.sysml"
    (tmp_path / "conflict + %2B.sysml").write_bytes(model.read_bytes())
    with pytest.raises(ElaborationDiagnosticError) as caught:
        elaborate_model_paths([tmp_path])
    assert [diagnostic.code for diagnostic in caught.value.diagnostics] == [
        ElaborationCode.SYSML_NAMESPACE_NOT_DISTINGUISHABLE,
        ElaborationCode.SYSML_NAMESPACE_NOT_DISTINGUISHABLE,
    ]
