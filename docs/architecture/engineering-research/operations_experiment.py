#!/usr/bin/env python3
"""EXP-05: synthetic queueing, coordinated omission and retry burst examples.

No network, no DANTE access, no timing benchmark. Python standard library only.
Time is discrete integer milliseconds. A single FCFS resource serves 1 job/5 ms,
except during [1000, 2000). A finite queue may reject arrivals. A closed-loop
client issues another request 5 ms after completion; the open generator schedules
one every 10 ms. Offered rates agree before the stall, not during it.
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import asdict, dataclass, field
from math import ceil
from pathlib import Path
from random import Random
import json
import platform
import statistics

SEED = 20261215


@dataclass(frozen=True, slots=True)
class Job:
    arrival: int
    start: int
    finish: int

    @property
    def latency(self) -> int:
        return self.finish - self.arrival


@dataclass(slots=True)
class QueueModel:
    service_ms: int = 5
    outage_start_ms: int = 1000
    outage_end_ms: int = 2000
    capacity: int | None = None  # total admitted, including service
    jobs: list[Job] = field(default_factory=list)
    rejected: list[int] = field(default_factory=list)
    pending: deque[Job] = field(default_factory=deque)
    max_pending: int = 0

    def submit(self, now: int) -> Job | None:
        while self.pending and self.pending[0].finish <= now:
            self.pending.popleft()
        if self.capacity is not None and len(self.pending) >= self.capacity:
            self.rejected.append(now)
            return None
        start = max(now, self.pending[-1].finish if self.pending else now)
        if self.outage_start_ms <= start < self.outage_end_ms:
            start = self.outage_end_ms
        finish = start + self.service_ms
        if start < self.outage_start_ms < finish:
            finish += self.outage_end_ms - self.outage_start_ms
        job = Job(now, start, finish)
        self.jobs.append(job)
        self.pending.append(job)
        self.max_pending = max(self.max_pending, len(self.pending))
        return job

    def summarize(self, horizon: int) -> dict:
        values = sorted(j.latency for j in self.jobs)
        def percentile(q: float) -> int:
            return values[ceil(q * len(values)) - 1]
        offered = len(values) + len(self.rejected)
        good = sum(x <= 100 for x in values)
        return dict(offered=offered, admitted=len(values), rejected=len(self.rejected),
                    completed_by_horizon=sum(j.finish <= horizon for j in self.jobs),
                    median_ms=statistics.median(values), p95_ms=percentile(.95),
                    p99_ms=percentile(.99), max_ms=max(values),
                    max_inflight=self.max_pending, accepted_within_100ms=good,
                    good_fraction_of_offered=good/offered)


def run() -> dict:
    horizon = 3000
    models = {"open_unbounded": QueueModel(), "open_bounded_20": QueueModel(capacity=20),
              "closed_one_client": QueueModel()}
    for t in range(0, horizon, 10):
        for name in ("open_unbounded", "open_bounded_20"):
            models[name].submit(t)
    t = 0
    while t < horizon:
        job = models["closed_one_client"].submit(t)
        assert job is not None
        t = job.finish + 5
    summaries = {name: model.summarize(horizon) for name, model in models.items()}
    for m in models.values():
        assert all(j.arrival <= j.start < j.finish for j in m.jobs)
        assert all(a.finish <= b.start for a, b in zip(m.jobs, m.jobs[1:]))
        assert all(j.start >= 2000 or j.finish <= 1000 for j in m.jobs)
        if m.capacity is not None:
            assert m.max_pending <= m.capacity
    assert summaries['open_unbounded']['offered'] == summaries['open_bounded_20']['offered'] == 300
    assert summaries['closed_one_client']['offered'] < 300
    assert summaries['open_unbounded']['p95_ms'] > summaries['closed_one_client']['p95_ms']
    # Retry timer clustering only. 2,000 clients each independently schedule ONE retry.
    # Neither server capacity nor retry outcomes are simulated. Count timers per 10ms bucket.
    rng = Random(SEED)
    clients = 2000
    fixed = Counter([1000 // 10] * clients)
    jitter = Counter(rng.randrange(0, 1000) // 10 for _ in range(clients))
    assert sum(fixed.values()) == sum(jitter.values()) == clients
    return {"experiment": "EXP-05", "python": platform.python_version(), "seed": SEED,
            "model": {"horizon_ms": horizon, "arrival_interval_ms": 10,
                      "service_ms": 5, "outage_ms": [1000, 2000], "closed_think_ms": 5,
                      "good_latency_budget_ms": 100, "quantiles": "nearest rank except median"},
            "queues": summaries,
            "first_retry_timer_bursts": {"clients": clients, "bucket_ms": 10,
                                         "fixed_delay_ms": 1000, "jitter_range_ms": [0, 999],
                                         "fixed_peak_bucket": max(fixed.values()),
                                         "jitter_peak_bucket": max(jitter.values()),
                                         "jitter_nonempty_buckets": len(jitter),
                                         "jitter_average_per_bucket": clients/100},
            "limitations": ["Discrete synthetic single FCFS resource, not a measured runtime.",
                            "Closed generator models serial user think time; not same offered load in stall.",
                            "Latencies are for admitted jobs including drain after arrival horizon; rejects reported separately.",
                            "No actual retry outcomes, network, CPU or database. No universal jitter recommendation."]}


if __name__ == '__main__':
    result = run()
    out = Path(__file__).with_name('operations_experiment_results.json')
    payload = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
    out.write_text(payload, encoding='utf-8')
    print(payload, end='')
