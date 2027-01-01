"""C26 desk checks with two independent, synthetic operator inputs."""

import json
from pathlib import Path
from typing import Any

import pytest
from tooling import transition_review as tr

NOW = 1_800_000_000
Item = dict[str, Any]
READY = tr.Review(response="rollback_review", retirement="reader_review")


def documents() -> tuple[Item, Item]:
    cut = {
        "owner": "1" * 64,
        "release": "2" * 64,
        "generation": 2,
        "frontier": 99,
        "observed_at": NOW - 1,
        "expires_at": NOW + 1,
        "previous_reader": 2,
    }
    annual = {"identity": "a" * 64, "minimum_reader": 2}
    expected: dict[str, list[Item]] = {key: [] for key in tr.FAMILIES}
    actual: dict[str, list[Item]] = {key: [] for key in tr.FAMILIES}
    expected["suspended"] = [annual]
    actual["suspended"] = [
        dict(annual, state="isolated", reader=2, proof="3" * 64, recovery="4" * 64)
    ]
    return (
        {"cut": cut, "first_incompatible_write": None, "expected": expected},
        {
            "cut": cut.copy(),
            "first_incompatible_write": None,
            "actual": actual,
            "actions_fenced": 51,
            "writers_drained": 55,
            "credentials_retired": 56,
            "destinations_closed": 57,
            "previous_constraints_preserved": True,
            "recovery_proof": "5" * 64,
        },
    )


def check(pair: tuple[Item, Item], now: int = NOW) -> tr.Review:
    return tr.review(json.dumps(pair[0]).encode(), json.dumps(pair[1]).encode(), now=now)


def test_first_incompatible_fact_is_a_one_way_boundary_even_on_binary_failure() -> None:
    inventory, live = pair = documents()
    assert check(pair) == READY
    live["first_incompatible_write"] = 20
    forward = tr.Review(response="forward_only", retirement="reader_review")
    assert check(pair) == forward
    inventory["first_incompatible_write"] = 20
    confirmed_boundary = check(pair)
    assert confirmed_boundary == forward
    for erased in (None, 19, 21):
        live["first_incompatible_write"] = erased
        assert check(pair) == tr.HOLD
    for late in (55, 100):
        inventory["first_incompatible_write"] = live["first_incompatible_write"] = late
        assert check(pair) == tr.HOLD


@pytest.mark.parametrize("loss", ["constraint", "reader"])
def test_previous_binary_must_preserve_rights_and_every_version(loss: str) -> None:
    inventory, live = pair = documents()
    if loss == "reader":
        for doc in pair:
            doc["cut"]["previous_reader"] = 1
    else:
        live["previous_constraints_preserved"] = False
    assert check((inventory, live)).response == "forward_only"


@pytest.mark.parametrize("family", sorted(tr.FAMILIES))
def test_no_idle_period_discharges_a_dependency_in_any_family(family: str) -> None:
    inventory, live = pair = documents()
    dependency = {"identity": "b" * 64, "minimum_reader": 1}
    inventory["expected"][family].append(dependency)
    pending = dict(dependency, state="pending")
    live["actual"][family].append(pending)
    for doc in pair:
        doc["cut"]["observed_at"] = NOW - 365 * 86400
    unresolved = check(pair)
    assert unresolved == tr.HOLD
    pending.update(state="transferred", target="c" * 64, proof="d" * 64, reader=1)
    assert check(pair) == READY
    pending.update(target=dependency["identity"])
    assert check(pair) == tr.HOLD


@pytest.mark.parametrize(
    ("state", "extra", "ok"),
    [
        ("drained", {}, True),
        ("drained", {"proof": None}, False),
        ("isolated", {"reader": 2}, False),
        ("isolated", {"reader": 1, "recovery": "d" * 64}, False),
        ("denied", {}, False),
        ("denied", {"recovery": "d" * 64}, True),
        ("transferred", {"target": "c" * 64, "reader": 1}, False),
        ("transferred", {"target": "c" * 64, "reader": 3}, True),
        ("transferred", {"reader": 3}, False),
        ("pending", {}, False),
    ],
)
def test_each_exit_requires_its_own_proof(state: str, extra: Item, ok: bool) -> None:
    inventory, live = pair = documents()
    row = dict(inventory["expected"]["suspended"][0], state=state, proof="e" * 64)
    row.update(extra)
    live["actual"]["suspended"] = [row]
    assert check(pair) == (READY if ok else tr.HOLD)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("actions_fenced", None),
        ("writers_drained", 51),
        ("writers_drained", 100),
        ("actions_fenced", True),
        ("previous_constraints_preserved", 1),
        ("recovery_proof", None),
        ("unknown", "private"),
    ],
)
def test_missing_or_unordered_fences_never_open_rollback(key: str, value: object) -> None:
    inventory, live = documents()
    live[key] = value
    assert check((inventory, live)) == tr.HOLD


@pytest.mark.parametrize("key", ["credentials_retired", "destinations_closed"])
@pytest.mark.parametrize("position", [None, 55, 100])
def test_outbound_authority_must_end_after_drain_before_reader_review(
    key: str, position: int | None
) -> None:
    inventory, live = documents()
    live[key] = position
    assert check((inventory, live)) == tr.Review(response="rollback_review")


def test_same_number_of_rows_does_not_establish_identity_or_coverage() -> None:
    for side, key in enumerate(("expected", "actual")):
        for broken in ("identity", "version", "duplicate", "missing", "extra"):
            pair = documents()
            groups = pair[side][key]
            rows = groups["suspended"]
            if broken == "identity":
                rows[0]["identity"] = "f" * 64
            elif broken == "version":
                rows[0]["minimum_reader"] = 1
            elif broken == "duplicate":
                rows.append(rows[0].copy())
            elif broken == "missing":
                del groups["copies"]
            else:
                groups["unexpected"] = []
            assert check(pair) == tr.HOLD


def test_cut_is_shared_fresh_and_exclusive_at_expiry() -> None:
    pair = documents()
    assert check(pair, NOW - 2) == tr.HOLD
    assert check(pair, NOW - 1) == READY
    assert check(pair, NOW + 1) == tr.HOLD
    for key, value in pair[1]["cut"].items():
        changed = documents()
        changed[1]["cut"][key] = value + 1 if isinstance(value, int) else "f" * 64
        assert check(changed) == tr.HOLD


def test_operator_command_is_bounded_and_only_reports_decisions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("time.time", lambda: NOW)
    inventory, live = documents()
    source = tmp_path / "owner"
    target = tmp_path / "cut"
    source.write_text(json.dumps(inventory))
    args = ["--inventory", str(source), "--evidence", str(target)]
    assert tr.main(args) == 1
    assert json.loads(capsys.readouterr().out) == tr.HOLD.model_dump()
    data = json.dumps(live).encode()
    target.write_bytes(data)
    assert tr.main(args) == 0
    assert json.loads(capsys.readouterr().out) == READY.model_dump()
    for payload in (b'{"actions_fenced":51,' + data[1:], b"\xff", data + b" " * tr.LIMITS.size):
        target.write_bytes(payload)
        assert tr.main(args) == 1
        output = capsys.readouterr()
        assert not output.err
        assert json.loads(output.out) == tr.HOLD.model_dump()
        assert target.read_bytes() == payload


def transition() -> tuple[Item, Item]:
    inventory, live = pair = documents()
    for family, ids in (("producers", "12"), ("consumers", "345")):
        for ref in ids:
            row = {"identity": ref * 64, "minimum_reader": 1}
            inventory["expected"][family].append(row)
            live["actual"][family].append(dict(row, state="drained", proof="6" * 64))
    inventory["links"] = [
        {"producer": p * 64, "consumer": c * 64, "contract": version * 64}
        for p, c, version in ("137", "138", "147", "237", "247", "259")
    ]
    live["compatibility"] = [
        dict(
            edge,
            proof="6" * 64,
            meaning_preserved=True,
            conditions_preserved=True,
            cardinality_preserved=True,
            round_trip_preserved=True,
        )
        for edge in reversed(inventory["links"])
    ]
    work = {"identity": "a" * 64, "family": "suspended", "phase": "confirmed", "binding": "8" * 64}
    inventory["commitments"] = [work]
    live["continuations"] = [dict(work, proof="6" * 64, action="suspend")]
    return pair


@pytest.mark.parametrize("loss", ["meaning", "conditions", "cardinality", "round_trip"])
def test_each_reachable_version_requires_a_lossless_round_trip(loss: str) -> None:
    inventory, live = pair = transition()
    assert check(pair) == READY
    for report in live["compatibility"]:
        key = loss + "_preserved"
        report[key] = False
        rejected = check(pair)
        assert rejected == tr.HOLD
        report[key] = True
    for key in ("producer", "consumer", "contract", "proof"):
        report = live["compatibility"][0]
        before = report.pop(key)
        assert check(pair) == tr.HOLD
        report[key] = before
    for doc, section in ((inventory, "links"), (live, "compatibility")):
        saved = doc.pop(section)
        assert check(pair) == tr.HOLD
        doc[section] = [*saved[:-1], saved[0]]
        assert check(pair) == tr.HOLD
        doc[section] = saved
    # A jointly missing reader and a swapped contract are different from reordering.
    inventory["links"].pop()
    live["compatibility"].pop(0)
    assert check(pair) == tr.HOLD
    _, changed = cloned = transition()
    changed["compatibility"][0]["contract"] = "8" * 64
    assert check(cloned) == tr.HOLD


@pytest.mark.parametrize(
    ("phase", "permitted"),
    [
        ("draft", {"recompute", "suspend"}),
        ("presented", {"recheck", "suspend"}),
        ("confirmed", {"resume", "suspend"}),
        ("possible", {"reconcile"}),
        ("follow_up", {"follow_up_only", "suspend"}),
        ("closed", {"history"}),
    ],
)
def test_transition_cannot_reopen_or_rebind_an_effect(phase: str, permitted: set[str]) -> None:
    inventory, live = pair = transition()
    (original,) = inventory["commitments"]
    (reported,) = live["continuations"]
    original["phase"] = reported["phase"] = phase
    for action in (
        "recompute",
        "recheck",
        "resume",
        "suspend",
        "reconcile",
        "follow_up_only",
        "history",
    ):
        reported["action"] = action
        assert check(pair) == (READY if action in permitted else tr.HOLD)
    reported["action"] = min(permitted)
    for key, value in (
        ("family", "active"),
        ("identity", "2" * 64),
        ("phase", "unknown"),
        ("binding", "9" * 64),
        ("proof", None),
    ):
        before = reported[key]
        reported[key] = value
        assert check(pair) == tr.HOLD
        reported[key] = before
    for doc, section in ((inventory, "commitments"), (live, "continuations")):
        rows = doc[section]
        doc[section] = []
        assert check(pair) == tr.HOLD
        doc[section] = rows + rows
        assert check(pair) == tr.HOLD
        doc[section] = rows


def test_lost_reply_keeps_original_reconciliation_even_with_a_new_reader() -> None:
    inventory, live = pair = transition()
    for doc, section, work in (
        (inventory, "expected", "commitments"),
        (live, "actual", "continuations"),
    ):
        doc[section]["uncertain"] = doc[section].pop("suspended")
        doc[section]["suspended"] = []
        doc[work][0]["family"] = "uncertain"
    assert check(pair) == tr.HOLD
    inventory["commitments"][0]["phase"] = "possible"
    live["continuations"][0].update(phase="possible", action="reconcile")
    assert check(pair) == READY
    live["continuations"][0]["binding"] = "9" * 64
    assert check(pair) == tr.HOLD


def cutover_documents() -> tuple[Item, Item]:
    inventory, live = pair = transition()
    inventory["interfaces"] = [
        {
            "contract": contract * 64,
            "producers": [p * 64 for p in producers],
            "consumers": [c * 64 for c in consumers],
        }
        for contract, producers, consumers in (("7", "12", "34"), ("8", "1", "3"), ("9", "2", "5"))
    ]
    inventory["partitions"] = [
        {"partition": key * 64, "manifest": stamp * 64, "count": count, "minimum_reader": 1}
        for key, stamp, count in (("5", "6", 2), ("6", "7", 2), ("7", "8", 0))
    ]
    live["partitions"] = [
        dict(row, verified_at=96, proof="8" * 64) for row in reversed(inventory["partitions"])
    ]
    return pair


def cutover(pair: tuple[Item, Item]) -> tr.Review:
    return tr.review(
        json.dumps(pair[0]).encode(), json.dumps(pair[1]).encode(), now=NOW, cutover=True
    )


def test_cutover_requires_both_sides_and_every_reachable_pair_per_format() -> None:
    assert cutover(documents()) == tr.HOLD
    assert cutover(transition()) == tr.HOLD
    assert cutover(cutover_documents()) == READY
    for family in ("producers", "consumers"):
        inventory, live = pair = cutover_documents()
        inventory["expected"][family] = []
        live["actual"][family] = []
        inventory["links"] = live["compatibility"] = []
        inventory["commitments"] = live["continuations"] = []
        inventory["interfaces"] = []
        assert cutover(pair) == tr.HOLD
    inventory, live = pair = cutover_documents()
    inventory["links"].pop(0)
    live["compatibility"].pop()
    assert cutover(pair) == tr.HOLD
    for key in ("producers", "consumers", "contract"):
        inventory, live = pair = cutover_documents()
        row = inventory["interfaces"][0]
        if key == "contract":
            row[key] = inventory["interfaces"][1][key]
        else:
            row[key].append(row[key][0])
        assert cutover(pair) == tr.HOLD


@pytest.mark.parametrize(
    "field", ["partition", "manifest", "count", "minimum_reader", "verified_at", "proof"]
)
def test_cutover_checks_each_partition_after_drain_including_empty_ones(field: str) -> None:
    _, live = pair = cutover_documents()
    row = live["partitions"][0]
    for value in (
        None,
        {
            "partition": "9" * 64,
            "manifest": "f" * 64,
            "count": 1,
            "minimum_reader": 2,
            "verified_at": 54,
            "proof": "",
        }[field],
    ):
        row[field] = value
        assert cutover(pair) == tr.HOLD
        assert check(pair) == tr.HOLD
    _, live = pair = cutover_documents()
    live["partitions"][0]["verified_at"] = 100
    assert cutover(pair) == tr.HOLD
    _, live = pair = cutover_documents()
    live["partitions"].pop(0)
    assert cutover(pair) == tr.HOLD
    _, live = pair = cutover_documents()
    a, b = live["partitions"][1:]
    a["partition"], b["partition"] = b["partition"], a["partition"]
    assert cutover(pair) == tr.HOLD


def test_new_reader_and_irreversible_boundary_survive_an_exact_data_comparison() -> None:
    inventory, live = pair = cutover_documents()
    inventory["partitions"][0]["minimum_reader"] = live["partitions"][-1]["minimum_reader"] = 3
    assert cutover(pair).response == "forward_only"
    assert check(pair) == cutover(pair)
    inventory, live = pair = cutover_documents()
    live["first_incompatible_write"] = 40
    assert cutover(pair).response == "forward_only"
    assert (
        tr.review(
            json.dumps(inventory).encode(), json.dumps(live).encode(), now=NOW + 1, cutover=True
        )
        == tr.HOLD
    )


@pytest.mark.parametrize("family", sorted(tr.FAMILIES))
def test_retirement_rejects_circular_transfers_and_lost_reader_requirements(family: str) -> None:
    inventory, live = pair = documents()
    for identity, target in (("c", "d"), ("d", "e"), ("e", "f")):
        row = {"identity": identity * 64, "minimum_reader": 2 if identity == "c" else 1}
        inventory["expected"][family].append(row)
        live["actual"][family].append(
            dict(row, state="transferred", target=target * 64, reader=2, proof="3" * 64)
        )
    chain = live["actual"][family]
    assert check(pair) == READY
    chain[-1]["target"] = "c" * 64
    assert check(pair) == tr.HOLD
    chain[-1].update(target="f" * 64, reader=1)
    assert check(pair) == tr.HOLD
    chain[-1]["reader"] = 2
    chain.reverse()
    assert check(pair) == READY


def test_cutover_cli_cannot_fall_back_to_a_retirement_only_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("time.time", lambda: NOW)
    source, target = tmp_path / "inventory", tmp_path / "evidence"
    args = ["--inventory", str(source), "--evidence", str(target), "--cutover"]
    for (inventory, live), decision in (
        (documents(), tr.HOLD),
        (transition(), tr.HOLD),
        (cutover_documents(), READY),
    ):
        source.write_text(json.dumps(inventory))
        target.write_text(json.dumps(live))
        assert tr.main(args) == (0 if decision == READY else 1)
        assert json.loads(capsys.readouterr().out) == decision.model_dump()


def test_large_reachable_matrix_rejects_missing_pairs_with_bounded_work() -> None:
    inventory, _ = pair = cutover_documents()
    # Both sides fit in the input byte budget. Their full product does not.
    members = [f"{i:064x}" for i in range(2500)]
    inventory["interfaces"][0].update(producers=members, consumers=members)
    assert len(json.dumps(inventory)) < tr.LIMITS.size
    assert cutover(pair) == tr.HOLD


def receipt_documents() -> tuple[Item, Item]:
    inventory, live = pair = cutover_documents()
    for part in inventory["partitions"]:
        digest = tr.PendingDigest(part["partition"])
        if part["count"]:
            dep = {"identity": part["partition"], "minimum_reader": 1}
            work = {
                "identity": dep["identity"],
                "family": "active",
                "phase": "follow_up",
                "binding": part["manifest"],
                "receipt_partition": part["partition"],
            }
            digest.add(dep["identity"], work["binding"], dep["minimum_reader"])
            inventory["expected"]["active"].append(dep)
            live["actual"]["active"].append(
                dict(dep, state="transferred", target="d" * 64, proof="f" * 64, reader=1)
            )
            inventory["commitments"].append(work)
            live["continuations"].append(dict(work, action="follow_up_only", proof="e" * 64))
        part["pending_digest"] = digest.value()
        for row in live["partitions"]:
            if row["partition"] == part["partition"]:
                row["pending_digest"] = digest.value()
    return pair


def receipts(pair: tuple[Item, Item]) -> tr.Review:
    return tr.review(
        json.dumps(pair[0]).encode(), json.dumps(pair[1]).encode(), now=NOW, receipts=True
    )


def test_native_notice_inventory_binds_absence_partitions_and_each_original_commitment() -> None:
    assert receipts(cutover_documents()) == tr.HOLD
    source, target = pair = receipt_documents()
    target["continuations"].reverse()
    target["actual"]["active"].reverse()
    source["commitments"].reverse()
    assert receipts(pair) == READY
    for field, value in (
        ("binding", "0" * 64),
        ("receipt_partition", None),
        ("receipt_partition", "7" * 64),
        ("phase", "confirmed"),
        ("identity", "9" * 64),
    ):
        source, target = pair = receipt_documents()
        source["commitments"][1][field] = value
        target["continuations"][1][field] = value
        assert receipts(pair) == tr.HOLD
    source, target = pair = receipt_documents()
    source["expected"]["active"][0]["minimum_reader"] = 2
    target["actual"]["active"][0].update(minimum_reader=2, reader=2)
    assert receipts(pair) == tr.HOLD
    source, target = pair = receipt_documents()
    source["partitions"][-1].pop("pending_digest")
    assert cutover(pair) == tr.HOLD
    target["partitions"][0].pop("pending_digest")
    assert receipts(pair) == tr.HOLD
    source, target = pair = receipt_documents()
    target["actual"]["active"][0]["target"] = target["actual"]["active"][1]["identity"]
    assert receipts(pair) == tr.HOLD


@pytest.mark.parametrize("state", ["pending", "drained", "transferred", "isolated", "denied"])
@pytest.mark.parametrize("action", ["follow_up_only", "suspend"])
def test_open_notice_cannot_be_discharged_by_its_completed_placement(
    state: str, action: str
) -> None:
    _, live = pair = receipt_documents()
    row = live["actual"]["active"][0]
    row["state"] = state
    if state != "transferred":
        row.pop("target")
    if state not in {"isolated", "transferred"}:
        row.pop("reader")
    if state in {"isolated", "denied"}:
        row["recovery"] = "9" * 64
    live["continuations"][1]["action"] = action
    allowed = (action == "suspend" and state in {"isolated", "denied"}) or (
        action == "follow_up_only" and state == "transferred"
    )
    assert receipts(pair) == (READY if allowed else tr.HOLD)
    assert cutover(pair) == receipts(pair)


def test_receipt_review_cli_rejects_downgrade_to_unbound_documents(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr("time.time", lambda: NOW)
    source, target = tmp_path / "inventory", tmp_path / "evidence"
    for (inventory, live), decision in (
        (documents(), tr.HOLD),
        (cutover_documents(), tr.HOLD),
        (receipt_documents(), READY),
    ):
        source.write_text(json.dumps(inventory))
        target.write_text(json.dumps(live))
        args = ["--inventory", str(source), "--evidence", str(target), "--receipts"]
        assert tr.main(args) == (0 if decision == READY else 1)
        assert json.loads(capsys.readouterr().out) == decision.model_dump()

        retained = tr.inventory_identity(source.read_bytes())
        for pin, expected in ((retained, decision), ("", tr.HOLD), ("0" * 64, tr.HOLD)):
            assert tr.main([*args, "--retained-identity", pin]) == (0 if expected == READY else 1)
            assert json.loads(capsys.readouterr().out) == expected.model_dump()


@pytest.mark.parametrize("removed", ["empty", "reachable", "work", "reader", "frontier"])
def test_cutover_detects_joint_omissions_against_retained_inventory(removed: str) -> None:
    source, target = pair = cutover_documents()
    original = json.dumps(source).encode()
    retained = tr.inventory_identity(original)

    # Formatting and member order in JSON objects have no operational meaning.
    def anchored() -> tr.Review:
        return tr.review(
            json.dumps(source, sort_keys=True, indent=2).encode(),
            json.dumps(target).encode(),
            now=NOW,
            cutover=True,
            retained_identity=retained,
        )

    assert anchored() == READY
    if removed == "empty":
        source["partitions"].pop()
        target["partitions"].pop(0)
    elif removed == "reachable":
        source["interfaces"].pop(1)
        for doc, section in ((source, "links"), (target, "compatibility")):
            doc[section] = [item for item in doc[section] if item["contract"] != "8" * 64]
    elif removed == "work":
        source["expected"]["suspended"].clear()
        target["actual"]["suspended"].clear()
        source["commitments"].clear()
        target["continuations"].clear()
    elif removed == "reader":
        source["expected"]["suspended"][0]["minimum_reader"] = 1
        target["actual"]["suspended"][0]["minimum_reader"] = 1
    else:
        source["cut"]["frontier"] = target["cut"]["frontier"] = 102
    # The documents are internally consistent but no longer the owner's inventory.
    assert cutover(pair) == READY
    assert anchored() == tr.HOLD
