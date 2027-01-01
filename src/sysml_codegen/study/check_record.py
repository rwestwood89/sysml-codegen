"""Check the findings and frozen references in a study record without executing it."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key in snapshot.json")
    return result


def _field(parent: Any, name: str, kind: type, where: str) -> Any:
    value = parent.get(name) if isinstance(parent, dict) else None
    if not isinstance(value, kind) or (kind is str and not value.strip()):
        raise ValueError(f"{where}.{name} must be a {kind.__name__}")
    return value


def _ids(text: str, column: int, study: str) -> set[str]:
    ids = set()
    for line in text.splitlines():
        fields = line.lstrip().split("|")
        if fields[0] or len(fields) <= column:
            continue
        cell = fields[column].strip().strip("`")
        if cell.startswith(study + "#"):
            if not re.fullmatch(r"[0-9]+", cell[len(study) + 1 :]):
                raise ValueError(f"invalid finding ID {cell!r}")
            ids.add(cell)
    return ids


def _file_error(root: Path, name: str, sha: str) -> str | None:
    path = root / name
    if not path.resolve().is_relative_to(root) or not path.is_file():
        return f"{name} is missing or outside the study"
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != sha.lower():
        return f"{name} does not match its SHA-256"
    return None


def _snapshot(root: Path, files: bool, errors: list[str]) -> dict[str, int]:
    doc = json.loads(
        (root / "snapshot.json").read_text(encoding="utf-8"), object_pairs_hook=_object
    )
    if _field(doc, "study_id", str, "snapshot") != root.name:
        errors.append("snapshot.study_id differs from the record directory name")
    manifest = _field(doc, "manifest", dict, "snapshot")
    content = _field(manifest, "content_used", dict, "manifest")
    names = _field(content, "fingerprint_names", list, "manifest.content_used")
    if any(not isinstance(k, str) or not k.strip() for k in names):
        raise ValueError("fingerprint_names must contain nonempty strings")
    fingerprints = _field(doc, "fingerprints", dict, "snapshot")
    for name in sorted(set(names) - fingerprints.keys()):
        errors.append(f"missing fingerprint {name}")
    stores = set()
    for i, store in enumerate(_field(doc, "stores", list, "snapshot")):
        key = _field(store, "store_id", str, f"stores[{i}]")
        if key in stores:
            errors.append(f"duplicate store_id {key}")
        stores.add(key)
    arms = _field(doc, "arms", list, "snapshot")
    if not arms:
        errors.append("snapshot has no arms")
    artifacts: dict[str, str] = {}
    for i, arm in enumerate(arms):
        where = f"arms[{i}]"
        store_id = _field(arm, "store_id", str, where)
        if store_id not in stores:
            errors.append(f"{where} has unknown store_id {store_id}")
        for j, entry in enumerate(_field(arm, "artifacts", list, where)):
            path = _field(entry, "path", str, f"{where}.artifacts[{j}]")
            digest = entry.get("sha256")
            if Path(path).is_absolute() or ".." in Path(path).parts:
                errors.append(f"{where} needs a record-relative artifact path for {path}")
            elif not isinstance(digest, str) or not re.fullmatch("[a-fA-F0-9]{64}", digest):
                errors.append(f"{where} has missing or invalid SHA-256 for {path}")
            elif artifacts.setdefault(path, digest.lower()) != digest.lower():
                errors.append(f"conflicting SHA-256 for {path}")
    if files:
        for path, digest in sorted(artifacts.items()):
            if error := _file_error(root, path, digest):
                errors.append(error)
    return dict(
        arms=len(arms), artifacts=len(artifacts), files_checked=len(artifacts) if files else 0
    )


def check(
    directory: Path, *, findings_only: bool = False, check_files: bool = False
) -> dict[str, Any]:
    """Return counts for a sound join, or raise with the references needing repair."""
    root = directory.resolve()
    record = (root / "record.md").read_text(encoding="utf-8")
    log = (root.parent / "DISCOVERY_LOG.md").read_text(encoding="utf-8")
    findings = _ids(record, 1, root.name)
    logged = _ids(log, 3, root.name)
    errors = [f"{sid} missing from DISCOVERY_LOG.md" for sid in sorted(findings - logged)]
    errors.extend(f"{sid} missing from record.md" for sid in sorted(logged - findings))
    report: dict[str, Any] = dict(study_id=root.name, findings=len(findings))
    if not findings_only:
        if "<" in record:
            errors.append(f"record.md has {record.count('<')} possible placeholder(s)")
        report.update(_snapshot(root, check_files, errors))
    if errors:
        raise ValueError("\n".join(errors))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sysml-codegen study check-record", description=__doc__)
    parser.add_argument(
        "directory",
        type=Path,
        nargs="?",
        default=Path.cwd(),
        help="study directory, default current directory",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--findings-only",
        action="store_true",
        help="check the discovery log before freezing the snapshot",
    )
    mode.add_argument(
        "--check-files",
        action="store_true",
        help="also compare the bytes of all listed result files with their SHA-256 digests",
    )
    args = parser.parse_args(argv)
    try:
        report = check(
            args.directory, findings_only=args.findings_only, check_files=args.check_files
        )
    except (ValueError, OSError, RuntimeError) as problem:
        print(f"check-record: {problem}", file=sys.stderr)
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
