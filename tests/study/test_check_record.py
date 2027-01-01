"""Close the discovery-log join, placeholder, fingerprint, store and artifact checks."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from sysml_codegen.study import check_record

SID = "20270101-price"
ROW = f"| `{SID}#1` | model | detail | hold | unrouted |\n"
LOG = f"| 2027-01-01 | model | {SID}#1 | detail | hold | unrouted |\n"
SHA = hashlib.sha256(b"results").hexdigest()


@pytest.fixture
def record(tmp_path: Path) -> Path:
    root = tmp_path / SID
    root.mkdir()
    (root / "record.md").write_text("## 15. Findings\n" + ROW)
    (tmp_path / "DISCOVERY_LOG.md").write_text(LOG * 2 + LOG.replace(SID, SID + "-b"))
    (root / "rows.csv").write_bytes(b"results")
    (root / "snapshot.json").write_text(
        json.dumps(
            {
                "study_id": SID,
                "manifest": {"content_used": {"fingerprint_names": ["source", "extra"]}},
                "fingerprints": {"source": "x", "extra": "y"},
                "arms": [{"store_id": "a", "artifacts": [{"path": "rows.csv", "sha256": SHA}]}] * 2,
                "stores": [{"store_id": "a"}],
            }
        )
    )
    return root


def cli(record: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "sysml_codegen", "study", "check-record", *args],
        cwd=record,
        capture_output=True,
        text=True,
    )


def test_cli_read_only_and_no_teax_or_live_package_needed(record: Path):
    before = {p: p.read_bytes() for p in record.parent.rglob("*") if p.is_file()}
    result = cli(record, "--check-files")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == dict(
        study_id=SID, findings=1, arms=2, artifacts=1, files_checked=1
    )
    assert {p: p.read_bytes() for p in record.parent.rglob("*") if p.is_file()} == before
    (record / "rows.csv").unlink()
    assert cli(record).returncode == 0
    result = cli(record, "--check-files")
    assert result.returncode == 1 and not result.stdout
    assert "rows.csv" in result.stderr and "Traceback" not in result.stderr


def test_findings_check_can_precede_snapshot_and_report_placeholders(record: Path):
    (record / "snapshot.json").unlink()
    (record / "record.md").write_text("## 15. Findings\n<draft>\n## Addendum\n" + ROW)
    result = cli(record, "--findings-only")
    assert result.returncode == 0
    assert json.loads(result.stdout) == dict(study_id=SID, findings=1)
    assert cli(record, "--check-files", "--findings-only").returncode == 2


def test_named_violations_are_reported_together_without_an_output_document(record: Path, capsys):
    path = record / "snapshot.json"
    doc = json.loads(path.read_text())
    del doc["fingerprints"]["extra"]
    doc["arms"][0]["store_id"] = "b"
    del doc["arms"][0]["artifacts"][0]["sha256"]
    path.write_text(json.dumps(doc))
    (record / "record.md").write_text("## 15. Findings\n<text>\n" + ROW.replace("#1", "#2"))
    assert check_record.main([str(record)]) == 1
    out = capsys.readouterr()
    assert not out.out
    for part in ("placeholder", "extra", "store_id", "rows.csv", SID + "#2", SID + "#1"):
        assert part in out.err


@pytest.mark.parametrize("name", ["record.md", "../DISCOVERY_LOG.md", "snapshot.json"])
def test_missing_file(record: Path, name: str, capsys):
    (record / name).unlink()
    assert check_record.main([str(record)]) == 1
    out = capsys.readouterr()
    assert Path(name).name in out.err and not out.out


@pytest.mark.parametrize(
    "edit",
    [
        lambda d: d.update(study_id="wrong"),
        lambda d: d.update(arms=[]),
        lambda d: d.update(arms=[None]),
        lambda d: d.update(fingerprints=[]),
        lambda d: d.update(manifest={}),
        lambda d: d.update(stores=[{}, {}]),
        lambda d: d["stores"].append(dict(store_id="a")),
        lambda d: d["arms"][1].update(artifacts={}),
        lambda d: d["arms"][1]["artifacts"][0].update(sha256="d" * 64),
        lambda d: d["arms"][1]["artifacts"][0].update(sha256="not a digest"),
        lambda d: d["manifest"]["content_used"].update(fingerprint_names="xy"),
    ],
)
def test_malformed_or_conflicting_evidence(record: Path, edit, capsys):
    path = record / "snapshot.json"
    doc = json.loads(path.read_text())
    edit(doc)
    path.write_text(json.dumps(doc))
    assert check_record.main([str(record)]) == 1
    out = capsys.readouterr()
    assert not out.out and out.err


@pytest.mark.parametrize("content", ["{", '{"a":1,"a":1}', "null"])
def test_invalid_snapshot(record: Path, content: str, capsys):
    (record / "snapshot.json").write_text(content)
    assert check_record.main([str(record)]) == 1
    assert not capsys.readouterr().out


def test_modified_or_escaping_artifact(record: Path, capsys):
    path = record / "rows.csv"
    path.write_bytes(b"changed")
    assert check_record.main([str(record), "--check-files"]) == 1
    assert "rows.csv" in capsys.readouterr().err
    path.unlink()
    outside = record.parent / "elsewhere"
    outside.write_bytes(b"results")
    path.symlink_to(outside)
    assert check_record.main([str(record), "--check-files"]) == 1
    doc = json.loads((record / "snapshot.json").read_text())
    for arm in doc["arms"]:
        arm["artifacts"][0]["path"] = "../elsewhere"
    (record / "snapshot.json").write_text(json.dumps(doc))
    assert check_record.main([str(record), "--check-files"]) == 1
