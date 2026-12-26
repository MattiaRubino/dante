"""One explicit actual-occurrence prerequisite between two existing plan steps."""

from dante.modules.intelligence.application.change_intent import Change
from dante.modules.temporal.plan_dependency import PlanDependencyApplication
from dante.modules.temporal.plan_work import PlanWorkApplication
from dante.platform.titles import title_key

from .change_basis import Run, Step, require, unique
from .preferences import literal


async def dependency(run: Run, c: Change) -> Step:
    source = PlanWorkApplication(run.factory)
    graph = PlanDependencyApplication(run.factory)
    plan = unique(
        [
            p
            for p in await source.list(self_person_ref=run.actor)
            if title_key(p.title) == title_key(c.title)
        ]
    )
    first = unique([x for x in plan.steps if title_key(x.title) == title_key(c.value)])
    last = unique([x for x in plan.steps if title_key(x.title) == title_key(c.dependent)])
    require(first.activity_ref and last.activity_ref and first.activity_ref != last.activity_ref)
    edges = await graph.list(self_person_ref=run.actor, plan_ref=plan.plan_ref)
    pair = [
        x
        for x in edges
        if x.prerequisite_step_ref == first.step_ref
        and x.dependent_step_ref == last.step_ref
        and x.active
    ]
    enable = c.kind == "link"
    existing = None
    if enable:
        require(not pair)
        reachable = {last.step_ref}
        for _ in range(len(edges)):
            bigger = reachable | {
                x.dependent_step_ref
                for x in edges
                if x.active and x.prerequisite_step_ref in reachable
            }
            if bigger == reachable:
                break
            reachable = bigger
        require(first.step_ref not in reachable)
    else:
        existing = unique(pair)
        require(existing.qualifier_code == "actual_occurred")
    summary = (
        literal(plan.title)
        + " · "
        + (
            run.say("Richiedi lo svolgimento di ", "Require performance of ")
            if enable
            else run.say(
                "Rimuovi il requisito di svolgimento di ", "Remove performance requirement for "
            )
        )
        + literal(first.title)
        + run.say(" prima di ", " before ")
        + literal(last.title)
        + run.say(". Orari invariati.", ". No time changes.")
    )
    step = run.check(c, plan.plan_ref, (plan, edges), summary)
    if run.operation:
        updated = await graph.write(
            self_person_ref=run.actor,
            plan_ref=plan.plan_ref,
            operation_id=run.operation,
            prerequisite_step_ref=first.step_ref,
            dependent_step_ref=last.step_ref,
            qualifier_code="actual_occurred",
            disposition_code=None,
            dependency_ref=existing.dependency_ref if existing else None,
            expected_state_ref=existing.state_ref if existing else None,
            active=enable,
        )
        require(updated.active == enable and not updated.cycle)
        require(
            any(
                x.state_ref == updated.state_ref and x.active == enable
                for x in await graph.list(self_person_ref=run.actor, plan_ref=plan.plan_ref)
            )
        )
    return step
