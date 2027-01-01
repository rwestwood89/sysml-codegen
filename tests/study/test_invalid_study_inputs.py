"""A malformed handoff belongs to its input gate, with no internal error or result."""

import json
from types import SimpleNamespace

import pytest

from sysml_codegen.study import common, integrate, roots, verify
from tests.study.conftest import STATION, STATION_PACKAGE


def census_request(tmp_path, monkeypatch, raw):
    roots.use_project_root(STATION)
    census = tmp_path / "census.json"
    census.write_bytes(raw)
    snapshot = tmp_path / "capture.json"
    snapshot.write_text("{}")
    monkeypatch.setattr(integrate, "tracked_snapshot", lambda _: snapshot)
    monkeypatch.setattr(integrate, "recapture_snapshot", lambda _: snapshot)
    return SimpleNamespace(models_root=tmp_path, package=STATION_PACKAGE, census=census)


@pytest.mark.parametrize(
    "replacement",
    [
        None,
        True,
        [],
        {},
        {"entry_points": True},
        {"entry_points": 6.0},
        {"entry_points": -1},
        {"derived_against_semantic_fingerprint": None},
        {"derived_against_semantic_fingerprint": " "},
        {"by_entry_type": []},
        {"by_entry_type": {"key": "name"}},
        {"by_entry_type": {"key": [4]}},
    ],
)
def test_invalid_census_fails_at_gate_four(tmp_path, monkeypatch, replacement):
    live = json.loads((STATION / "census.json").read_text())
    if replacement and isinstance(replacement, dict):
        replacement = live | replacement
    request = census_request(tmp_path, monkeypatch, json.dumps(replacement).encode())
    with pytest.raises(integrate.SeamBlocker) as blocked:
        integrate.gate_census_snapshot(request, {}, None)
    assert blocked.value.gate == integrate.GATES[4].name
    assert blocked.value.mode == integrate.COULD_NOT_RUN
    assert blocked.value.condition == "input-invalid"
    assert "census.json" in blocked.value.detail


@pytest.mark.parametrize("raw", [b"broken{", b"\xff"])
def test_unreadable_census_stops_at_the_same_gate(tmp_path, monkeypatch, raw):
    request = census_request(tmp_path, monkeypatch, raw)
    with pytest.raises(integrate.SeamBlocker) as blocked:
        integrate.gate_census_snapshot(request, {}, None)
    assert blocked.value.condition == "input-invalid"


def test_well_formed_drift_is_still_a_refusal(tmp_path, monkeypatch):
    live = json.loads((STATION / "census.json").read_text())
    request = census_request(tmp_path, monkeypatch, json.dumps(live).encode())
    integrate.gate_census_snapshot(request, {}, None)
    live["entry_points"] += 1
    request.census.write_text(json.dumps(live))
    with pytest.raises(integrate.SeamBlocker) as blocked:
        integrate.gate_census_snapshot(request, {}, None)
    assert blocked.value.mode == integrate.REFUSED
    assert blocked.value.condition == "census-stale"


@pytest.mark.parametrize(
    "data",
    [
        None,
        [],
        {},
        {"executed_under": None},
        {"executed_under": []},
        *[{"executed_under": {"store_id": v}} for v in (None, "", " ", "bad\x00.db", 12, [])],
    ],
)
def test_invalid_store_id_has_a_named_error(tmp_path, data):
    source = tmp_path / "result.json"
    source.write_text(json.dumps(data))
    with pytest.raises(common.ToolError, match="executed_under.store_id"):
        integrate.resolve_store(source, tmp_path)


def test_invalid_result_does_not_escape_gate_seven(tmp_path, monkeypatch):
    roots.use_project_root(STATION)
    result = tmp_path / "result.json"
    result.write_text("{}")

    def producer(*_):
        (tmp_path / "read_coverage.json").write_text('{"dependency_digest":"test"}')
        return SimpleNamespace(
            returncode=0, stdout=json.dumps({"baseline_result": str(result), "identity": "id"})
        )

    monkeypatch.setattr(integrate, "run_producer", producer)
    monkeypatch.setattr(integrate.read_coverage, "valid_receipt", lambda *a, **k: True)
    request = SimpleNamespace(
        route=(tmp_path, "example", "baseline"),
        out_dir=tmp_path,
        package=STATION_PACKAGE,
        manifest=tmp_path / "manifest.json",
    )
    with pytest.raises(integrate.SeamBlocker) as blocked:
        integrate.execute_baseline(request, {})
    assert blocked.value.gate == integrate.GATES[7].name
    assert blocked.value.mode == integrate.COULD_NOT_RUN
    assert "result.json" in blocked.value.detail and "store_id" in blocked.value.detail


@pytest.mark.parametrize("directory", [True, False])
def test_verify_checks_all_store_paths_before_opening_any(tmp_path, monkeypatch, capsys, directory):
    roots.use_project_root(STATION)
    monkeypatch.setattr(verify, "_import_simkit", lambda: object())
    one = tmp_path / "first.db"
    one.touch()
    bad = tmp_path / "absent.db"
    if directory:
        bad.mkdir()
    out = tmp_path / "result.json"
    code = verify.main(
        [
            "--package",
            str(STATION_PACKAGE),
            "--manifest",
            "unused",
            "--identity",
            "unused",
            "--store",
            str(one),
            "--store",
            str(bad),
            "--out",
            str(out),
        ]
    )
    result = capsys.readouterr()
    assert code == 1 and not result.out and not out.exists()
    assert str(bad) in result.err and "Traceback" not in result.err
    assert one.stat().st_size == 0 and bad.exists() == directory


@pytest.mark.parametrize(
    "args", [["--seed", "not-hex"], ["--seed", ""], ["--sample-size", "0"], ["--sample-size", "-3"]]
)
def test_invalid_sampling_arguments_are_usage_errors(monkeypatch, capsys, args):
    monkeypatch.setattr(roots, "require_project_root", lambda *_: None)
    with pytest.raises(SystemExit) as exc:
        verify.main(["--package", "p", "--identity", "i", "--manifest", "m", "--store", "s", *args])
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert not captured.out and args[0] in captured.err


@pytest.mark.parametrize("count", [0, -1, 1.5, True])
def test_verification_rejects_sample_sizes_outside_the_output_schema(monkeypatch, count):
    monkeypatch.setattr(verify, "_import_simkit", lambda: object())
    with pytest.raises(verify.VerifyError, match="sample-size"):
        verify.build_summary(None, None, None, [], count, None, [])
