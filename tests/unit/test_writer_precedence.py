"""Writer precedence for one slot in one scope: pure, no SysIDE.

Fake writers carry only what the precedence reads: the owner's kind and identity and
whether the writer is the slot's root declaration.
"""

from __future__ import annotations

from collections.abc import Collection
from uuid import NAMESPACE_URL, uuid5

import pytest

from sysml_codegen.elaboration.identity import DeclarationId
from sysml_codegen.elaboration.occurrence import (
    InvalidRedefinitionFamilyError,
    OccurrenceWriterScope,
    PackageWriterScope,
    SlotWriter,
    WriterOwnerKind,
    writer_precedence,
)


def _id(name: str) -> DeclarationId:
    return DeclarationId(uuid5(NAMESPACE_URL, f"writer-precedence/{name}"))


def _writer(kind: WriterOwnerKind, owner: str, *, root: bool = False) -> SlotWriter:
    owner_id = None if kind == "other" else _id(owner)
    return SlotWriter(element=f"{owner}.x", owner_kind=kind, owner_id=owner_id, is_root=root)


def usage_writer(owner: str, *, root: bool = False) -> SlotWriter:
    return _writer("part_usage", owner, root=root)


def def_writer(owner: str, *, root: bool = False) -> SlotWriter:
    return _writer("part_definition", owner, root=root)


def occurrence_facts(
    *,
    usage: str,
    redefines: Collection[str] = (),
    closure: set[str],
    specializes: dict[str, set[str]] | None = None,
) -> OccurrenceWriterScope:
    """One occurrence: its usage, the usages that usage redefines, its type closure.

    ``specializes`` maps a definition to the definitions it specializes, for the
    most-specific-definition lookup; a definition specializes itself.
    """
    supertypes = {
        _id(name): {_id(name), *(_id(parent) for parent in parents)}
        for name, parents in (specializes or {}).items()
    }

    def most_specific(candidates: set[DeclarationId]) -> DeclarationId:
        winners = {
            candidate
            for candidate in candidates
            if all(other in supertypes.get(candidate, {candidate}) for other in candidates)
        }
        if len(winners) != 1:
            raise InvalidRedefinitionFamilyError(
                "no unique most-specific owner", reference=None, location=None
            )
        return min(winners, key=lambda item: item.to_wire())

    redefined = {_id(name) for name in redefines}
    return OccurrenceWriterScope(
        effective_usage_id=_id(usage),
        type_closure=frozenset(_id(name) for name in closure),
        usage_redefines=lambda declaration: declaration in redefined,
        most_specific_definition=most_specific,
    )


PACK = occurrence_facts(usage="pack", redefines={"pack_base"}, closure={"Pack"})


def test_exact_usage_writer_beats_redefined_usage_and_definition() -> None:
    w = writer_precedence(
        [def_writer("Pack"), usage_writer("pack"), usage_writer("pack_base")], [], PACK
    )
    assert w.winners == (usage_writer("pack"),) and w.conflict is None


def test_redefined_usage_writer_beats_definition() -> None:
    w = writer_precedence([def_writer("Pack"), usage_writer("pack_base")], [], PACK)
    assert w.winners == (usage_writer("pack_base"),) and w.conflict is None


def test_most_specific_definition_writer_wins() -> None:
    facts = occurrence_facts(
        usage="pack",
        closure={"Pack", "BasePack"},
        specializes={"Pack": {"BasePack"}, "BasePack": set()},
    )
    w = writer_precedence([def_writer("BasePack", root=True), def_writer("Pack")], [], facts)
    assert w.winners == (def_writer("Pack"),) and w.conflict is None


def test_two_writers_of_the_most_specific_definition_tie() -> None:
    first = SlotWriter("Pack.x#1", "part_definition", _id("Pack"), is_root=False)
    second = SlotWriter("Pack.x#2", "part_definition", _id("Pack"), is_root=False)
    w = writer_precedence([first, second], [], PACK)
    assert w.winners == (first, second) and w.conflict is None


def test_incomparable_definition_writers_raise_from_the_lookup() -> None:
    facts = occurrence_facts(usage="pack", closure={"A", "B"}, specializes={"A": set(), "B": set()})
    with pytest.raises(InvalidRedefinitionFamilyError):
        writer_precedence([def_writer("A"), def_writer("B")], [], facts)


def test_writer_outside_scope_is_filtered() -> None:
    other_usage = usage_writer("other_pack")
    outside_definition = def_writer("Unrelated")
    package_writer = _writer("package", "Lib")
    other_kind = _writer("other", "calc")
    w = writer_precedence(
        [other_usage, outside_definition, package_writer, other_kind], [], PACK
    )
    assert w.winners == () and w.conflict is None


def test_package_scope_keeps_only_that_packages_writers() -> None:
    mine = _writer("package", "Lib")
    theirs = _writer("package", "Other")
    w = writer_precedence(
        [mine, theirs, usage_writer("pack"), def_writer("Pack")],
        [],
        PackageWriterScope(_id("Lib")),
    )
    assert w.winners == (mine,) and w.conflict is None


def test_two_dotted_writers_conflict() -> None:
    first, second = usage_writer("car"), usage_writer("garage")
    w = writer_precedence([def_writer("Pack", root=True)], [first, second], PACK)
    assert w.winners == () and w.conflict == (first, second)


def test_dotted_over_usage_level_redefinition_conflicts() -> None:
    dotted = usage_writer("car")
    redefinition = usage_writer("pack")
    w = writer_precedence([def_writer("Pack", root=True), redefinition], [dotted], PACK)
    assert w.winners == () and w.conflict == (dotted, redefinition)


def test_dotted_over_attribute_declared_in_the_usage_does_not_conflict() -> None:
    # An attribute declared directly in a part usage is its own root.
    dotted = usage_writer("car")
    w = writer_precedence([usage_writer("pack", root=True)], [dotted], PACK)
    assert w.winners == (dotted,) and w.conflict is None


def test_dotted_beats_definition_and_root_writer() -> None:
    facts = occurrence_facts(
        usage="pack",
        closure={"Pack", "BasePack"},
        specializes={"Pack": {"BasePack"}, "BasePack": set()},
    )
    dotted = usage_writer("car")
    w = writer_precedence(
        [def_writer("BasePack", root=True), def_writer("Pack")], [dotted], facts
    )
    assert w.winners == (dotted,) and w.conflict is None
