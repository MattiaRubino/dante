"""One local, exclusive ledger per bounded lab batch. No prompts or account identifiers."""

import fcntl
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile

from pydantic import BaseModel, ConfigDict

from dante.modules.intelligence.application.attempts import Receipt, SimulationBudget, Tariff
from dante.modules.intelligence.contracts.model_access import ProviderAcceptanceCertainty
from dante.modules.intelligence.contracts.route_config import RouteConfigIdentity


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    route: RouteConfigIdentity
    tariff: Tariff
    limit: Decimal
    entries: tuple[Receipt, ...]

    def store(self, path: Path) -> None:
        with NamedTemporaryFile(dir=path.parent, delete=False) as out:
            out.write(self.model_dump_json().encode())
            out.flush()
            os.fsync(out.fileno())
        Path(out.name).replace(path)
        directory = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


class DurableBudget(SimulationBudget):
    """Only batches with an exclusive lock may authorize a paid send."""

    def __init__(self, batch: Batch, path: Path, lock_closed: Callable[[], bool]):
        self.lock_closed = lock_closed
        self.route = batch.route

        def checkpoint(entries: tuple[Receipt, ...]) -> None:
            if lock_closed():
                raise RuntimeError("batch closed")
            if any(r.route != batch.route or r.tariff != batch.tariff for r in entries):
                raise ValueError("receipt outside batch")
            batch.model_copy(update={"entries": entries}).store(path)

        super().__init__(batch.limit, batch.tariff, recovered=batch.entries, checkpoint=checkpoint)


@contextmanager
def batch_budget(
    path: Path, route: RouteConfigIdentity, tariff: Tariff, limit: Decimal, *, create: bool = False
) -> Iterator[DurableBudget]:
    """Never recreate a missing recovery file or reset uncertain usage on reopen."""
    if path.suffix == ".lock" or path.is_symlink() or not limit.is_finite() or limit < 0:
        raise ValueError("invalid batch settings")
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        baseline = Batch(route=route, tariff=tariff, limit=limit, entries=())
        if create:
            if path.exists():
                raise FileExistsError(path)
            baseline.store(path)
        saved = Batch.model_validate_json(path.read_bytes(), strict=True)
        if saved.model_copy(update={"entries": ()}) != baseline:
            raise ValueError("batch settings changed")
        for r in saved.entries:
            if (
                r.tariff != tariff
                or r.route != route
                or r.reserved < 0
                or (r.amount is not None and r.amount < 0)
            ):
                raise ValueError("invalid batch receipt")

            if not r.conflict:
                expected = (
                    Decimal(0)
                    if r.acceptance is ProviderAcceptanceCertainty.NOT_ACCEPTED
                    else tariff.cost(r.usage)
                    if r.usage
                    else None
                )
                if r.amount != expected or (r.amount is not None and r.amount > r.reserved):
                    raise ValueError("inconsistent receipt")
        yield DurableBudget(saved, path, lambda: lock.closed)
