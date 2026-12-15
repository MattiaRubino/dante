"""EXP-03: deterministic models, no PostgreSQL connection or production data.
Run: python postgres_model_experiment.py > postgres_model_experiment_results.json
"""
from __future__ import annotations

import json
import platform
import random
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, time, timedelta
from itertools import product
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class ReceiptModel:
    sources: int
    opens: int
    priority_days: int = 5
    full_days: int = 43

    def run(self) -> dict[str, int]:
        # Hypothesis: one daily candidate per date, fixed overlapping windows,
        # distinct operation IDs, no skips, all candidates included each time.
        operations = {(source, opening, stage) for source, opening, stage in
                      product(range(self.sources), range(self.opens), (0, 1))}
        links = {(source, opening, stage, day)
                 for source, opening, stage in operations
                 for day in (range(6, 6 + self.priority_days) if stage == 0
                             else range(self.full_days))}
        distinct = {(source, day) for source, _, _, day in links}
        return {**asdict(self), 'operation_rows': len(operations),
                'result_link_rows': len(links), 'unique_occurrences': len(distinct)}


def timezone_probe() -> dict[str, object]:
    rng = random.Random(20261215)
    cases = (
        ('Europe/Rome', '2026-03-29'), ('Europe/Rome', '2026-10-25'),
        ('America/New_York', '2026-03-08'), ('America/New_York', '2026-11-01'),
        ('Australia/Lord_Howe', '2026-04-05'), ('Australia/Lord_Howe', '2026-10-04'),
        ('Asia/Kathmandu', '2026-12-15'), ('UTC', '2026-12-15'),
    )
    result = []
    for name, day_text in cases:
        day = date.fromisoformat(day_text)
        end = day + timedelta(days=1)
        zone = ZoneInfo(name)
        lo = datetime.combine(day, time.min, tzinfo=zone).astimezone(UTC)
        hi = datetime.combine(end, time.min, tzinfo=zone).astimezone(UTC)
        center = lo - timedelta(hours=12)
        instants = [center + timedelta(microseconds=rng.randrange(0, 49*3600*10**6))
                    for _ in range(10_000)]
        instants.extend(bound + timedelta(microseconds=d) for bound in (lo, hi)
                        for d in (-1, 0, 1))
        differences = sum((day <= t.astimezone(zone).date() < end) != (lo <= t < hi)
                          for t in instants)
        result.append({'zone': name, 'date': day_text, 'hours': (hi-lo).total_seconds()/3600,
                       'comparisons': len(instants), 'differences': differences})
    return {'seed': 20261215, 'cases': result,
            'comparisons': sum(r['comparisons'] for r in result),
            'differences': sum(r['differences'] for r in result),
            'limitation': 'Python zoneinfo only; selected civil days, not proof for all IANA transitions, PostgreSQL tzdata, or DANTE predicates.'}


def historical_counterexample() -> list[dict[str, object]]:
    """A backward transition across a civil date boundary defeats naive UTC bounds."""
    zone = ZoneInfo("America/St_Johns")
    result = []
    for day in (date(1988, 10, 29), date(1988, 10, 30)):
        end = day + timedelta(days=1)
        lo = datetime.combine(day, time.min, tzinfo=zone).astimezone(UTC)
        hi = datetime.combine(end, time.min, tzinfo=zone).astimezone(UTC)
        samples = [lo + timedelta(minutes=i) for i in range(-720, 3600)]
        mismatches = [t for t in samples
                      if (day <= t.astimezone(zone).date() < end) != (lo <= t < hi)]
        result.append({'zone': zone.key, 'date': str(day), 'comparisons': len(samples),
                       'differences': len(mismatches), 'lo_utc': lo.isoformat(),
                       'hi_utc': hi.isoformat(),
                       'first_mismatch_utc': mismatches[0].isoformat() if mismatches else None,
                       'first_mismatch_local': mismatches[0].astimezone(zone).isoformat() if mismatches else None})
    return result


def main() -> None:
    probes = [ReceiptModel(sources=s, opens=o).run() for s,o in ((1,1),(1,100),(10,100),(100,100))]
    result = {'experiment':'EXP-03a/b', 'python':platform.python_version(),
              'receipt_model': probes, 'timezone_probe': timezone_probe(),
              'historical_counterexample': historical_counterexample(),
              'scope':'Synthetic cardinality and predicate-equivalence probes only; no SQL plan, runtime timings, or database mutations.'}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
