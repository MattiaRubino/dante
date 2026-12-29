"""Synthetic mandate issuer for owner and offline connector tests."""

from uuid import UUID, uuid7

from tests.integration.database.watch_support import BASE, MIN, Scenario

from dante.modules.intelligence.application.delegation import (
    Instruction,
    Leaf,
    Limit,
    Rule,
    Target,
    Terms,
)
from dante.modules.intelligence.contracts.connector import Window
from dante.modules.watches.authority import Fence, Owner


class Issuance:
    def __init__(self, s: Scenario, *targets: Target) -> None:
        self.s = s
        window = Window(start=BASE, end=BASE + 200 * MIN)
        self.live = Terms(
            ref=uuid7(),
            owner=s.fence.owner.key,
            revision=1,
            service=uuid7(),
            beneficiary=s.fence.owner.person,
            purpose=uuid7(),
            zone="Pacific/Auckland",
            valid=window,
            state="active",
            choose=True,
            min_direct=len(targets),
            max_direct=len(targets),
            max_indirect=0,
            triggers=frozenset(),
            rules=tuple(
                Rule(target=t, windows=(window,), max_units=3, required=True) for t in targets
            ),
            limits=(
                Limit(
                    unit="effects",
                    cycle="day",
                    basis="execution",
                    per_action=len(targets),
                    maximum=len(targets),
                ),
                Limit(unit="units", cycle="mandate", basis="execution", per_action=6, maximum=6),
            ),
        )
        self.allowed = True
        self.expose = True

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.s.current(owner, epoch)

    def terms(self, fence: Fence, mandate: UUID) -> Terms | None:
        return self.live if fence == self.s.fence and mandate == self.live.ref else None

    def permits(self, fence: Fence, action: Instruction) -> bool:
        return self.allowed and self.visible(fence, action.mandate)

    def visible(self, fence: Fence, mandate: UUID) -> bool:
        return self.expose and self.terms(fence, mandate) is not None

    def issue(self, *leaves: Leaf) -> Instruction:
        terms = self.live
        return Instruction(
            command=uuid7(),
            mandate=terms.ref,
            revision=terms.revision,
            service=terms.service,
            purpose=terms.purpose,
            beneficiary=terms.beneficiary,
            deadline=terms.valid.end,
            basis=uuid7(),
            selected=True,
            trigger=None,
            leaves=leaves
            or tuple(
                Leaf(
                    ref=uuid7(),
                    target=r.target,
                    placement=Window(start=BASE + 100 * MIN, end=BASE + 125 * MIN),
                    units=2,
                )
                for r in terms.rules
            ),
        )

    def revise(self, **changes: object) -> Terms:
        self.live = self.live.model_copy(update={"revision": self.live.revision + 1, **changes})
        return self.live

    def balances(self) -> list[tuple[int, int]]:
        with self.s.admin() as conn:
            return [
                (row[0]["pending"], row[0]["spent"])
                for row in conn.execute(
                    "SELECT payload FROM dante.delegation_record WHERE kind='BALANCE' AND mandate_ref=%s ORDER BY payload->>'limit',payload->>'period'",
                    (self.live.ref,),
                )
            ]
