"""Match a prepared TEAx study to the exact input list selected before execution."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def _unique(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _point(value: object) -> str:
    if not isinstance(value, dict):
        raise ValueError("each point must be a JSON object")
    # Like TEAx, preserve array order, repetitions and JSON scalar types.
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))


def check(plan: Path, store: Path) -> dict:
    source = plan.read_bytes()
    doc = json.loads(source.decode("utf-8"), object_pairs_hook=_unique)
    names = {"study_id", "executable_fingerprint", "points"}
    if not isinstance(doc, dict) or set(doc) != names:
        raise ValueError("expected study_id, executable_fingerprint and points")
    study, fingerprint, points = doc["study_id"], doc["executable_fingerprint"], doc["points"]
    if any(not isinstance(x, str) or not x.strip() for x in (study, fingerprint)):
        raise ValueError("expected nonempty study_id and executable_fingerprint strings")
    if not isinstance(points, list) or not points:
        raise ValueError("points must be a nonempty array")
    expected = [_point(p) for p in points]
    if not store.is_file():
        raise ValueError(f"--store must name an existing study database file: {store}")
    with closing(sqlite3.connect(store.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        if db.execute("SELECT study_id, executable_fingerprint FROM compatibility").fetchall() != [
            (study, fingerprint)
        ]:
            raise ValueError("study ID or executable fingerprint differs from plan")
        count = len(expected)
        for name, sql in (
            ("proposals", "SELECT count(*) FROM proposals"),
            ("cases", "SELECT count(*) FROM cases"),
        ):
            actual = db.execute(sql).fetchone()[0]
            if actual != count:
                raise ValueError(f"expected {count} {name}, found {actual}")
        rows = db.execute("""
            SELECT c.study_id, c.candidate_id, c.state, c.inputs_json, c.evidence_digest,
                   p.valid, p.raw_json
            FROM cases AS c LEFT JOIN proposals AS p ON
              p.proposal_id = c.proposal_id AND c.candidate_id = p.candidate_id
            ORDER BY c.commit_order
        """)
        for index, (target, row) in enumerate(zip(expected, rows, strict=True), 1):
            owner, candidate, state, inputs, evidence, valid, raw = row
            if owner != study or not candidate or valid != 1:
                raise ValueError(f"point {index} has no matching accepted proposal")
            if state != "completed" or not evidence:
                raise ValueError(f"point {index} ({candidate}) has no completed result")
            for kind, data in (("proposal", raw), ("case", inputs)):
                if (
                    not isinstance(data, str)
                    or _point(json.loads(data, object_pairs_hook=_unique)) != target
                ):
                    raise ValueError(f"point {index} ({candidate}) {kind} inputs differ from plan")
    return {
        "study_id": study,
        "executable_fingerprint": fingerprint,
        "plan_sha256": hashlib.sha256(source).hexdigest(),
        "completed": count,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sysml-codegen study check-points", description=__doc__)
    parser.add_argument("--plan", type=Path, required=True, help="prepared JSON plan")
    parser.add_argument("--store", type=Path, required=True, help="study database for this plan")
    args = parser.parse_args(argv)
    try:
        receipt = check(args.plan, args.store)
    except (ValueError, OSError, sqlite3.Error, RecursionError) as exc:
        print(f"check-points: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(receipt, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
