"""The point check catches changes that a sampled oracle check can miss."""

import hashlib
import json
import sqlite3
from contextlib import closing

import pytest

from sysml_codegen.study import check_points


@pytest.fixture()
def prepared(tmp_path):
    plan = tmp_path / "plan.json"
    store = tmp_path / "inputs ?#.db"
    plan.write_text(
        json.dumps(
            dict(
                study_id="demo",
                executable_fingerprint="sealed",
                points=[{}, {"x": 1.5}, {"x": 1.5}],
            )
        )
    )
    with closing(sqlite3.connect(store)) as db:
        db.executescript("""
            CREATE TABLE compatibility(study_id, executable_fingerprint);
            INSERT INTO compatibility VALUES ('demo','sealed');
            CREATE TABLE proposals(proposal_id, candidate_id, valid, raw_json);
            INSERT INTO proposals VALUES ('A',1,1,'{}'),('B',2,1,'{"x":1.5}'),('C',3,1,'{"x":1.5}');
            CREATE TABLE cases(study_id, candidate_id, proposal_id, state,
                               inputs_json, evidence_digest, commit_order);
            INSERT INTO cases
              SELECT 'demo',candidate_id,proposal_id,'completed',raw_json,'digest',candidate_id
              FROM proposals;
        """)
    return plan, store


def run(plan, store):
    return check_points.main(["--plan", str(plan), "--store", str(store)])


def test_every_repetition_counts(prepared, capsys):
    plan, store = prepared
    before = store.read_bytes()
    assert run(plan, store) == 0
    assert json.loads(capsys.readouterr().out) == dict(
        study_id="demo",
        executable_fingerprint="sealed",
        plan_sha256=hashlib.sha256(plan.read_bytes()).hexdigest(),
        completed=3,
    )
    assert store.read_bytes() == before


@pytest.mark.parametrize(
    "mutation,reason",
    [
        ("DELETE FROM compatibility", "study ID"),
        ("UPDATE compatibility SET executable_fingerprint='old'", "fingerprint"),
        ("DELETE FROM proposals WHERE candidate_id=1", "expected 3 proposals"),
        ("DELETE FROM cases WHERE candidate_id=3", "expected 3 cases"),
        ("UPDATE proposals SET valid=0 WHERE candidate_id=2", "point 2"),
        ("UPDATE proposals SET raw_json='{}' WHERE candidate_id=3", "proposal inputs"),
        ("UPDATE cases SET inputs_json='{}' WHERE candidate_id=2", "case inputs"),
        ("UPDATE cases SET inputs_json='[]' WHERE candidate_id=1", "JSON object"),
        ("UPDATE cases SET inputs_json=NULL WHERE candidate_id=1", "case inputs"),
        ("UPDATE cases SET state='failed' WHERE candidate_id=2", "completed"),
        ("UPDATE cases SET evidence_digest=NULL WHERE candidate_id=2", "completed"),
        ("UPDATE cases SET commit_order=4 WHERE candidate_id=1", "point 1"),
        ("UPDATE cases SET study_id='another'", "point 1"),
        ("UPDATE cases SET proposal_id='A' WHERE candidate_id=3", "point 3"),
        ("DROP TABLE proposals", "proposals"),
    ],
)
def test_bad_store_refused(prepared, mutation, reason, capsys):
    plan, store = prepared
    with closing(sqlite3.connect(store)) as db:
        db.execute(mutation)
        db.commit()
    assert run(plan, store) == 1
    read = capsys.readouterr()
    assert read.out == "" and reason in read.err


@pytest.mark.parametrize(
    "bad",
    ["{}", "[]", "[null]", '[{"x":1,"x":2}]', '[{"x":NaN}]', '[{"x":1e900}]', "[1]", "...", "null"],
)
def test_bad_plan(prepared, bad, capsys):
    plan, store = prepared
    plan.write_text('{"study_id":"demo","executable_fingerprint":"sealed","points":' + bad + "}")
    assert run(plan, store) == 1
    assert capsys.readouterr().out == ""


def test_missing_store_is_never_created(prepared, tmp_path):
    missing = tmp_path / "absent.db"
    assert run(prepared[0], missing) == 1
    assert not missing.exists()
