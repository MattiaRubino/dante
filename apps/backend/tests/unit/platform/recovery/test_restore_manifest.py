"""Named recovery points and exact, permission-checked material dependencies."""

from dataclasses import replace
from itertools import product
from uuid import uuid7

import pytest

from dante.platform.recovery.restore_manifest import (
    Backup,
    Build,
    Inventory,
    Manifest,
    Material,
    Point,
    Replay,
    Requirement,
    assess,
    lsn,
)

BUILD = Build(180006, frozenset({("vector", "0.8.6"), ("unaccent", "1.1")}), "head", "reader")


@pytest.mark.parametrize("size", [1 << 20, 16 << 20, 1 << 30])
def test_each_target_checks_the_whole_required_range_across_rollover(size: int) -> None:
    base = Backup(uuid7(), 100, 7, lsn("0/FFFFFFFF"), size)
    after = lsn("1/0")
    assert after == base.end + 1
    numbers = range(base.end // size, after // size + 3)
    files = [base.filename(number) for number in numbers]
    assert files[1] == "000000070000000100000000"
    foreign = replace(base, timeline=6)
    for count, end in enumerate((after, after + 1, after + size + 1, after + 2 * size + 1), 1):
        wanted = Manifest(Point(base, "named", end), BUILD, ())
        replay = Replay(wanted.target, BUILD, frozenset(), frozenset())
        for mask in product((False, True), repeat=len(files)):
            available = frozenset(f for f, present in zip(files, mask, strict=True) if present)
            mixed = available | {foreign.filename(n) for n in numbers} | {files[0] + ".partial"}
            result = assess(wanted, Inventory(base, True, mixed), replay)
            if all(mask[:count]):
                assert result.database_matched
                assert result.first_missing is None
                assert result.uncovered_bytes == 0
            else:
                first = mask.index(False)
                assert not result.database_matched
                assert result.first_missing == files[first]
                assert result.uncovered_bytes == end - max(base.end, numbers[first] * size)


def test_wrong_copy_or_unobserved_target_never_certifies_replay() -> None:
    size = 16 << 20
    base = Backup(uuid7(), 144, 1, size, size)
    target = Point(base, "decision", 2 * size)
    request = Manifest(target, BUILD, ())
    archive = Inventory(base, True, frozenset({base.filename(1)}))
    observed = Replay(target, BUILD, frozenset(), frozenset())
    assert assess(request, archive, observed).database_matched
    assert not assess(request, archive, None).database_matched
    with pytest.raises(ValueError, match="unverified_inventory"):
        assess(request, replace(archive, verified=False), observed)
    for suffix in (".partial", ".backup", " ", "0"):
        incomplete = replace(archive, segments=frozenset({base.filename(1) + suffix}))
        assert assess(request, incomplete, observed).first_missing == base.filename(1)
    with pytest.raises(ValueError, match="invalid_segments"):
        replace(archive, segments=base.filename(1) + ".partial")  # type: ignore[arg-type]
    for other in (
        replace(base, ref=uuid7()),
        replace(base, timeline=2),
        replace(base, cluster=27),
        replace(base, segment_bytes=2 * size),
        replace(base, end=size + 1),
    ):
        with pytest.raises(ValueError, match="unverified_inventory"):
            assess(request, replace(archive, backup=other), observed)
        assert not assess(
            request, archive, replace(observed, reached=replace(target, backup=other))
        ).database_matched
    for wrong in (
        replace(target, end=target.end + 1),
        replace(target, end=target.end - 1),
        replace(target, name="later"),
    ):
        assert not assess(request, archive, replace(observed, reached=wrong)).database_matched
    for changed in (
        replace(BUILD, postgres=180005),
        replace(BUILD, extensions=frozenset({("vector", "0.8.5")})),
        replace(BUILD, application="older"),
        replace(BUILD, schema="older"),
    ):
        assert not assess(request, archive, replace(observed, build=changed)).database_matched
    with pytest.raises(ValueError, match="invalid_target"):
        replace(target, end=base.end)
    with pytest.raises(ValueError, match="invalid_backup"):
        replace(base, segment_bytes=3 << 20)
    for malformed in ("ABCD", "/ABC", "1/100000000", "A/BC\n", "1/-1", "-1/0"):
        with pytest.raises(ValueError, match="invalid_lsn"):
            lsn(malformed)


def test_exact_material_or_key_loss_quarantines_all_and_only_dependent_branches() -> None:
    base = Backup(uuid7(), 10, 2, 1, 1 << 20)
    archive = Inventory(base, True, frozenset({base.filename(0)}))
    owner = uuid7()

    def material() -> Material:
        return Material(owner, uuid7(), uuid7(), uuid7(), uuid7())

    root, raw, excerpt, index, summary, independent = (material() for _ in range(6))
    items = frozenset({root, raw, excerpt, index, summary, independent})
    requirements = (
        Requirement(summary, frozenset({index, independent})),
        Requirement(index, frozenset({excerpt, raw})),
        Requirement(independent, frozenset()),
        Requirement(excerpt, frozenset({root})),
        Requirement(root, frozenset()),
        Requirement(raw, frozenset({root})),
    )
    target = Point(base, "content", 1024)
    request = Manifest(target, BUILD, requirements)
    actual = Replay(target, BUILD, items, frozenset((owner, item.key_generation) for item in items))
    assert assess(request, archive, actual).usable == items
    for field in ("version", "owner", "representation", "key_generation", "artifact"):
        newer = replace(root, **{field: uuid7()})
        changed = replace(
            actual,
            available=(items - {root}) | {newer},
            keys=actual.keys | {(newer.owner, newer.key_generation)},
        )
        result = assess(request, archive, changed)
        assert result.database_matched
        assert result.blocked == items - {independent}
        assert result.usable == {independent}
    no_key = replace(
        actual,
        keys=actual.keys - {(owner, excerpt.key_generation)} | {(uuid7(), excerpt.key_generation)},
    )
    assert assess(request, archive, no_key).blocked == {excerpt, index, summary}
    for dependencies in (
        None,
        frozenset({summary}),
        frozenset({material()}),
        frozenset({replace(independent, owner=uuid7())}),
    ):
        modified = tuple(
            Requirement(root, dependencies) if r.item == root else r for r in requirements
        )
        assert assess(replace(request, requirements=modified), archive, actual).usable == {
            independent
        }
    with pytest.raises(ValueError, match="ambiguous_provenance"):
        assess(replace(request, requirements=(*requirements, requirements[0])), archive, actual)
    assert assess(request, archive, None).blocked == items
    assert assess(request, replace(archive, segments=frozenset()), actual).blocked == items
