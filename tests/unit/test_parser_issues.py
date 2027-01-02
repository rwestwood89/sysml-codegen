"""Preserve parser codes without assigning a generator refusal site."""

from contextlib import nullcontext
from functools import cache
from types import SimpleNamespace

import pytest

from sysml_codegen.cli import prepare
from sysml_codegen.cli.refusal import ParsingRefusal, Refusal, RefusalKind
from sysml_codegen.core.errors import ParserIssue, SysMLParsingError
from sysml_codegen.orchestration import elaborated_pipeline as pipeline
from tests.helpers.refusal_cases import witnesses


def test_staged_failure_uses_manifest_locations(tmp_path, monkeypatch):
    path = tmp_path / "private" / "model.sysml"
    admission = SimpleNamespace(
        staged_files=(path,), staged_to_referent={str(path): "root-2/sub/x.sysml"}
    )
    diag = SimpleNamespace(filename=str(path), line=19, col=7, code="missing", message="no target")
    bad = SimpleNamespace(load_models=lambda: False, diagnostics=SimpleNamespace(errors=[diag]))
    monkeypatch.setattr(pipeline, "SysMLDataExtractor", lambda *args, **kwargs: bad)
    with pytest.raises(SysMLParsingError) as raised:
        pipeline.elaborate_admitted_sources(admission)
    error = raised.value
    assert error.issues == (ParserIssue("missing", "root-2/sub/x.sysml", 19, 7),)
    assert (
        str(error)
        == "Failed to load admitted SysML sources: root-2/sub/x.sysml:19:7: (missing) no target"
    )
    built = prepare.refused_at_construction(error)
    other = prepare.refused_at_generation(built.step, error)
    assert built == other
    assert built.refusal == ParsingRefusal(error.issues, 0)
    assert built.refusal.items == ()
    assert built.refusal.kind is RefusalKind.PARSING


def test_bounded_record_matches_display_order():
    errors = [SimpleNamespace(message="no location")]
    errors.extend(SimpleNamespace(code=k, message="x" * 260) for k in "abcdef")
    text, issues, omitted = pipeline._parse_diagnostics(
        SimpleNamespace(errors=errors), referents={}, model_roots=()
    )
    assert text.startswith("no location; (a) " + "x" * 240 + "…; (b)")
    assert text.endswith("…; (+2 more)")
    assert omitted == 2
    assert issues[0] == ParserIssue(None, None, None, None)
    assert [x.code for x in issues[1:]] == list("abcd")


def test_load_failure_without_diagnostics_keeps_the_existing_record():
    failure = prepare.refused_at_construction(SysMLParsingError("reader unavailable"))
    assert failure.refusal == Refusal(RefusalKind.PARSING)
    assert failure.message == "SysML parsing failed: reader unavailable"


def test_incomplete_scan_gives_all_failed_cases_and_no_partial_answer(monkeypatch):
    counts = []

    def run(key):
        counts.append(key)
        if key != "ok":
            raise AssertionError("stopped at parser")

    # A private cache avoids reusing or replacing the corpus results in the rest of the suite.
    monkeypatch.setattr(witnesses, "_generator_scan", cache(witnesses._generator_scan.__wrapped__))
    for method in ("mutated_sites", "case_witnesses", "recorded_unreached_sites"):
        monkeypatch.setattr(witnesses, method, lambda: ())
    monkeypatch.setattr(
        witnesses.cases,
        "all_answers",
        lambda: [SimpleNamespace(case_id=i) for i in ("first", "ok", "last")],
    )
    monkeypatch.setattr(witnesses.cases, "model_root", lambda answer: answer.case_id)
    monkeypatch.setattr(witnesses.mutate, "recording_sites", lambda sites: nullcontext({"site"}))
    monkeypatch.setattr(
        witnesses.observe, "generator_half", lambda key: SimpleNamespace(run=lambda: run(key))
    )
    for _ in range(2):
        with pytest.raises(AssertionError) as exc:
            witnesses.fired_in_generator("site")
        assert str(exc.value).splitlines()[1:] == [
            "first: stopped at parser",
            "last: stopped at parser",
        ]
    assert counts == ["first", "ok", "last"]
