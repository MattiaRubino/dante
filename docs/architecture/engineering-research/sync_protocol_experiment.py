"""EXP-04: isolated protocol models; no DANTE server, no PostgreSQL benchmark."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import random
import sqlite3
import sys


@dataclass(frozen=True, slots=True)
class Change:
    cursor: int
    entity: str
    value: str | None


class Replica:
    """One fixed authorization scope and stream epoch, ordered contiguous pages."""
    def __init__(self) -> None:
        self.db = sqlite3.connect(':memory:', isolation_level=None)
        self.db.executescript('CREATE TABLE state (id TEXT PRIMARY KEY, value TEXT NOT NULL); CREATE TABLE checkpoint (cursor INTEGER NOT NULL); INSERT INTO checkpoint VALUES (0);')

    @property
    def cursor(self) -> int:
        return self.db.execute('SELECT cursor FROM checkpoint').fetchone()[0]

    @property
    def state(self) -> dict[str, str]:
        return dict(self.db.execute('SELECT id,value FROM state'))

    def apply(self, changes: tuple[Change, ...], *, fail_after: int | None = None) -> None:
        self.db.execute('BEGIN')
        try:
            cursor = self.cursor
            for i, change in enumerate(changes):
                if change.cursor <= cursor:
                    continue  # replay in this immutable stream
                if change.cursor != cursor + 1:
                    raise ValueError('gap; request missing page or full snapshot')
                if change.value is None:
                    self.db.execute('DELETE FROM state WHERE id=?', (change.entity,))
                else:
                    self.db.execute('INSERT INTO state VALUES (?,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value', (change.entity, change.value))
                cursor = change.cursor
                if i == fail_after:
                    raise RuntimeError('injected exception before cursor commit')
            self.db.execute('UPDATE checkpoint SET cursor=?', (cursor,))
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK')
            raise


def run() -> dict:
    # Model: allocation order differs from commit order. Not actual SQL concurrency.
    allocation = [(100, 'A'), (101, 'B')]
    seen = [allocation[1]]
    naive_cursor = max(x[0] for x in seen)
    late = [x for x in allocation if x[0] > naive_cursor]
    assert allocation[0] not in seen + late
    # Real SQLite transactions, deterministic random event streams, simulated delivery.
    rng = random.Random(20261215)
    trials, replay_pages, injected_rollbacks, rejected_gaps, operations = 500, 0, 0, 0, 0
    for _ in range(trials):
        count = rng.randint(20, 100)
        changes = tuple(Change(i+1, f'e{rng.randrange(12)}', None if rng.random() < .25 else str(rng.randrange(10000))) for i in range(count))
        expected: dict[str, str] = {}
        replica = Replica()
        for change in changes:
            if change.value is None:
                expected.pop(change.entity, None)
            else:
                expected[change.entity] = change.value
        try:
            replica.apply(changes[1:3])
        except ValueError:
            rejected_gaps += 1
        else:
            raise AssertionError('gap accepted')
        assert replica.cursor == 0 and not replica.state
        pos = 0
        while pos < count:
            page = changes[pos:pos+rng.randint(1, 10)]
            before = replica.cursor, replica.state
            try:
                replica.apply(page, fail_after=rng.randrange(len(page)))
            except RuntimeError:
                injected_rollbacks += 1
            else:
                raise AssertionError('fault not injected')
            assert (replica.cursor, replica.state) == before
            replica.apply(page)
            after = replica.cursor, replica.state
            replica.apply(page)
            replay_pages += 1
            assert (replica.cursor, replica.state) == after
            pos += len(page)
        assert replica.state == expected and replica.cursor == count
        replica.db.close()
        operations += count
    # Two individually valid changes, invalid combined interval. No CRDT implementation here.
    base = (9, 12)
    a, b = (11, 12), (9, 10)
    merged = (a[0], b[1])
    assert base[0] < base[1] and a[0] < a[1] and b[0] < b[1] and merged[0] >= merged[1]
    return {'environment': {'python': sys.version, 'sqlite': sqlite3.sqlite_version}, 'seed': 20261215,
            'allocation_order_counterexample': {'first_allocated': 100, 'first_committed': 101, 'lost_by_naive_cursor': 100},
            'atomic_page_model': {'trials': trials, 'changes': operations, 'replayed_pages': replay_pages, 'injected_rollbacks': injected_rollbacks, 'rejected_gaps': rejected_gaps, 'final_state_mismatches': 0},
            'field_merge_counterexample': {'base': base, 'edit_a': a, 'edit_b': b, 'merged_invalid': merged},
            'limitations': ['in-memory SQLite, not browser persistence or crash durability', 'one contiguous fixed-scope stream; filtered cursor semantics require server certified watermark', 'exceptions simulate rollback, not kill/power failure', 'allocation example is modeled, not a live PostgreSQL test', 'no authorization, networking, multi-tab, performance or DANTE integration measurement']}


if __name__ == '__main__':
    result = run()
    path = Path(__file__).with_name('sync_protocol_experiment_results.json')
    path.write_text(json.dumps(result, indent=2) + '\n')
    print(path.read_text())
