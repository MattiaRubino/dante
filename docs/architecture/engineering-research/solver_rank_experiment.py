"""EXP-06a: equivalence of exact objective minimization and lexicographic grid ranking.
No OR-Tools installation or invocation; does not emulate solver failure/status semantics.
"""
from __future__ import annotations

from itertools import combinations
from pathlib import Path
from random import Random
import json
import platform

GRID_SIZE = 97
CENTER = 48
SEED = 20261215


def repeated_minimum(allowed: tuple[int, ...], limit: int) -> tuple[int, ...]:
    remaining = set(allowed)
    selected: list[int] = []
    for _ in range(limit):
        if not remaining:
            break
        value = min(remaining, key=lambda x: abs(x-CENTER)*GRID_SIZE+x)
        remaining.remove(value)
        selected.append(value)
    return tuple(selected)


def ranked(allowed: tuple[int, ...], limit: int) -> tuple[int, ...]:
    return tuple(sorted(allowed, key=lambda x: (abs(x-CENTER), x))[:limit])


def ordered_grid() -> tuple[int, ...]:
    return (CENTER, *(x for d in range(1, CENTER+1) for x in (CENTER-d, CENTER+d)))


def scan(allowed: tuple[int, ...], limit: int) -> tuple[int, ...]:
    values = frozenset(allowed)
    selected: list[int] = []
    for index in ordered_grid():
        if index in values:
            selected.append(index)
            if len(selected) == limit:
                break
    return tuple(selected)


def run() -> dict:
    grid = tuple(range(GRID_SIZE))
    assert tuple(sorted(ordered_grid())) == grid
    # Verify the total ordering for every pair, not just sampled subsets.
    for a,b in combinations(grid, 2):
        assert ((abs(a-CENTER)*GRID_SIZE+a) < (abs(b-CENTER)*GRID_SIZE+b)) == ((abs(a-CENTER),a) < (abs(b-CENTER),b))
    subset_grid = (0,1,16,45,46,47,48,49,50,80,96)
    subsets = (tuple(subset_grid[i] for i in range(len(subset_grid)) if mask & (1<<i)) for mask in range(1<<len(subset_grid)))
    rng = Random(SEED)
    random_sets = (tuple(sorted(rng.sample(grid, rng.randrange(GRID_SIZE+1)))) for _ in range(5000))
    counts = {}
    for name, cases in [('exhaustive_11_position_subsets',subsets),('random_full_grid_subsets',random_sets),('boundary_cases',((),grid,(0,96),(47,49),(48,)))]:
        n=0
        for allowed in cases:
            for k in (1,2,3):
                assert repeated_minimum(allowed,k)==ranked(allowed,k)==scan(allowed,k), (allowed,k)
                n+=1
        counts[name]=n
    return {'experiment':'EXP-06a','python':platform.python_version(),'seed':SEED,'grid_size':GRID_SIZE,'center_index':CENTER,'pairwise_order_checks':GRID_SIZE*(GRID_SIZE-1)//2,'comparisons':counts,'total_top_k_comparisons':sum(counts.values()),'mismatches':0,'limitations':['Compares exact mathematical argmin, not CP-SAT runtime or actual status.','Inputs already valid; no business rule, snapshot, version/fingerprint or failure-mode equivalence established.','No performance claim or DANTE change.']}

if __name__ == '__main__':
    result=run()
    payload=json.dumps(result,indent=2)+'\n'
    Path(__file__).with_name('solver_rank_experiment_results.json').write_text(payload,encoding='utf-8')
    print(payload,end='')
