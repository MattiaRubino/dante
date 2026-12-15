"""Standalone differential study of lane assignment, not a DANTE runtime benchmark.
Run: python overlap_experiment.py. No third-party dependencies, no repo writes.
"""
from dataclasses import dataclass
from random import Random
import json
from pathlib import Path

@dataclass(frozen=True, slots=True)
class Event:
    id: str
    start: int
    end: int
    group: int

def overlap(a: Event, b: Event) -> bool:
    return a.start < b.end and b.start < a.end

def assign(events: list[Event], *, improved: bool) -> tuple[dict[str, tuple[int,int]], int]:
    ordered = sorted(events, key=lambda e: (e.start,e.end,e.group,e.id))
    clusters: list[list[Event]] = []
    end = -1
    for e in ordered:
        if not clusters or e.start >= end:
            clusters.append([])
            end = e.end
        clusters[-1].append(e)
        end = max(end, e.end)
    results = {}
    visits = 0
    for cluster in clusters:
        assigned: list[Event] = []
        lanes: dict[str, int] = {}
        for e in sorted(cluster, key=lambda e: (e.group,e.start,e.end,e.id)):
            lane = 0
            occupied = set()
            for previous in assigned:
                visits += 1
                if overlap(previous,e):
                    if improved:
                        occupied.add(lanes[previous.id])
                    if previous.group < e.group:
                        lane = max(lane, lanes[previous.id]+1)
            if improved:
                while lane in occupied:
                    lane += 1
            else:
                while True:
                    blocked = False
                    for p in assigned:
                        visits += 1
                        if lanes[p.id] == lane and overlap(p,e):
                            blocked = True
                            break
                    if not blocked:
                        break
                    lane += 1
            lanes[e.id] = lane
            assigned.append(e)
        lane_count = max(lanes.values(), default=-1)+1
        results.update({k:(v,lane_count) for k,v in lanes.items()})
    return results, visits

def main() -> None:
    rng = Random(20261215)
    for i in range(5000):
        events = [Event(f'e{j:04d}', (start:=rng.randrange(0,1440)), min(1440,start+rng.randrange(1,180)), rng.randrange(0,6)) for j in range(rng.randrange(0,81))]
        assert assign(events,improved=False)[0] == assign(events,improved=True)[0], i
    dense = []
    for n in (10,50,100,250,500):
        events = [Event(f'e{i:04d}',60,120,0) for i in range(n)]
        a,na=assign(events,improved=False)
        b,nb=assign(events,improved=True)
        assert a==b
        dense.append(dict(cards=n,original_visits=na,variant_visits=nb,ratio=na/nb))
    report=dict(seed=20261215,random_cases=5000,identical=True,dense=dense,limits='Python model, integer intervals, numeric pre-resolved group order; not production TypeScript; counts visits, not runtime; no DOM/API/DB.')
    print(json.dumps(report,indent=2))
    Path(__file__).with_name('overlap_experiment_results.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__ == '__main__':
    main()
