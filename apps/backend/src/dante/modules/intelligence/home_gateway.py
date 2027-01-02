"""Single composition root for the existing opt-in Home audience.

No development credentials, generic fallback or lab bindings. Chat retains
the durable claim and settlement ports, never the transport factory.
"""

import json
from collections.abc import Awaitable, Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from functools import cache
from hashlib import sha256
from uuid import UUID

from .adapters.outbound.model import home
from .adapters.outbound.model.chat import ChatAdapter, ChatRequest, ChatResponse, Message
from .adapters.outbound.model.pricing import ENDPOINT, SHORT_20261219_BY_MODEL
from .application.attempts import AttemptBudget, Receipt, Tariff, nano_usd
from .application.dialogue import Access, Dialogue, Limits
from .application.dispatch import Check, Coverage, Option, Policy, Request, Resolution, Task
from .application.gateway import Mandate, Manifest, ProfileReview
from .application.intent import coverage, safe_answer
from .application.interpretation_profiles import (
    HOME_PROFILES,
    HomeProfile,
    Profile,
    home_profile,
    profile_validator,
)
from .application.model_access import ModelAccessRuntime
from .application.rollout import Progress, Trial
from .application.strategy import dialogue_policy, dialogue_revisions
from .contracts.model_access import (
    ConversationExchange,
    ProviderAttemptOutcome,
    ProviderInvocationRequest,
)
from .contracts.route_config import RouteConfigIdentity

REVISION = home.POLICY
LIMITS = Limits(home.INPUT + home.OUTPUT, home.OUTPUT, home.INPUT, Decimal("0.10"))
INSTRUCTIONS = home.SYSTEM
Guard = Callable[[ProviderInvocationRequest], Awaitable[bool]]
Settlement = Callable[[Receipt, ProviderAttemptOutcome], Awaitable[None]]


def enabled() -> bool:
    return home.enabled()


def available() -> bool:
    if not enabled() or not home.transport_qualified():
        return False
    try:
        home.credential()
    except ValueError, KeyError, OSError:
        return False
    return True


def allowance() -> int:
    return home.LIMIT


def catalogue() -> tuple[Manifest, ...]:
    base = frozenset({Task.DIALOGUE, Task.EXTRACTION})
    roles = (base, base | {Task.ANALYSIS}, frozenset(Task))
    result = []
    for role, tasks in zip(home.ROLES, roles, strict=True):
        route = home.snapshot(role)
        (binding,) = route.document.provider_binding_definitions
        result.append(
            Manifest(
                REVISION,
                route,
                home.rate(binding.model),
                tasks,
                frozenset({"it", "en"}),
                "dialogue",
                "home-authorized-branch",
                INSTRUCTIONS,
                LIMITS.input_bytes,
                LIMITS.context_tokens,
                home.DIALOGUE_VALIDATOR,
                "text-only-v1",
                "utf8-envelope-v1",
                "branch-v2",
                "home-uat-only",
            )
        )
    return tuple(result)


# Approval covers these exact immutable descriptors, not a mutable alias or
# an entry merely added to the price list. Recompose only on a new deployment.
_QUALIFIED = catalogue()
_REVIEWS = dialogue_revisions(*(p.digest for p in _QUALIFIED))


def interpretation(profile: HomeProfile, language: str) -> Manifest:
    return replace(
        _QUALIFIED[0],
        policy=home.profile_policy(profile, language),
        route=home.snapshot("luna", profile, language),
        tasks=frozenset({Task.EXTRACTION}),
        languages=frozenset({language}),
        purpose=profile.value,
        data_class="masked-constituents-v1",
        instructions=home.profile_prompt(profile, language),
        validator=profile_validator(profile),
        output_profile=profile.value,
        history="current-only",
    )


_INTERPRETERS = tuple(
    interpretation(p, language) for p in HOME_PROFILES for language in ("it", "en")
)


_POLICIES = frozenset(p.policy for p in (*_QUALIFIED, *_INTERPRETERS))


def known_policy(value: object) -> str:
    """Only deployment-owned profile versions may appear in safe diagnostics."""
    return value if type(value) is str and value in _POLICIES else "unavailable"


def _current_envelope() -> bool:
    # The tokenizer and maximum cost are qualified for one exact context.
    return home.transport_qualified() and (LIMITS.input_bytes, LIMITS.output_tokens) == (
        home.INPUT,
        home.OUTPUT,
    )


def qualified(profile: HomeProfile, language: str) -> Manifest | None:
    candidate = interpretation(profile, language)
    if (
        candidate not in _INTERPRETERS
        or not _current_envelope()
        or candidate.tariff != home.rate(candidate.model)
        or not home.interpretation_enabled(candidate.digest)
    ):
        return None
    return candidate


def encoded_size(value: str) -> int:
    return len(json.dumps(value, ensure_ascii=False).encode()) - 2


def projection_ceiling() -> int:
    # Each subsequent role pair occupies <=64 framing bytes in the compact
    # protocol. Reserve the actual fixed fields for the longest model ID.
    # Size the approved envelope even when the live catalogue has been withdrawn.
    # An empty live set is an availability decision, never a user length error.
    prefix = max(route_size(p.model, "x", ()) for p in _QUALIFIED) - 1 - encoded_size(INSTRUCTIONS)
    return LIMITS.input_bytes - max(0, prefix - 64)


def route_size(
    model: str,
    text: str,
    history: tuple[ConversationExchange, ...],
    *,
    destination: Manifest | None = None,
) -> int:
    digest = None
    if destination and destination.history == "current-only":
        if history or destination not in _INTERPRETERS:
            raise ValueError("unapproved context")
        digest = destination.digest
    messages = [Message("system", destination.instructions if destination else INSTRUCTIONS)]
    for pair in history:
        messages.extend((Message("user", pair.user), Message("assistant", pair.assistant)))
    messages.append(Message("user", text))
    return home.wire_size(ChatRequest(model, tuple(messages), LIMITS.output_tokens, digest))


@dataclass(frozen=True, slots=True)
class MeasuredDispatch:
    profile: Manifest
    wire_bytes: int


@dataclass(frozen=True, slots=True)
class Admission:
    scope: Mandate
    profiles: tuple[Manifest, ...]
    task: Task
    first: str
    revisions: tuple[tuple[str, str], ...]

    def bound_to(self, work: UUID, purpose: str, language: str, deadline: datetime) -> bool:
        """Recheck the immutable grant. Dispatch separately checks live eligibility."""
        if not self.profiles or self.scope.deadline.astimezone(UTC) != deadline.astimezone(UTC):
            return False
        primary = self.profiles[0]
        if self.first != primary.digest or self.task not in primary.tasks:
            return False
        if home_profile(purpose) is not None:
            if (
                self.profiles != (primary,)
                or primary not in _INTERPRETERS
                or self.revisions
                or primary.purpose != purpose
                or language not in primary.languages
            ):
                return False
            expected = replace(mandate(work, language, deadline, primary), pinned=self.first)
        else:
            if purpose != "dialogue" or any(
                p not in _QUALIFIED or language not in p.languages or self.task not in p.tasks
                for p in self.profiles
            ):
                return False
            expected = mandate(work, language, deadline)
            if self.profiles != tuple(p for p in _QUALIFIED if p in self.profiles):
                return False
            if self.revisions != _review_steps(expected, _REVIEWS, self.profiles):
                return False
        return self.scope == expected

    def resolve(
        self, digest: str, *, previous: str | None = None, spent: int = 0
    ) -> Manifest | None:
        if not self.profiles or self.first != self.profiles[0].digest:
            return None
        if self.revisions and self.revisions != _review_steps(self.scope, _REVIEWS, self.profiles):
            return None
        expected = self.first if previous is None else dict(self.revisions).get(previous)
        if digest != expected or (previous is not None and previous != self.first):
            return None
        if kind := home_profile(self.scope.purpose):
            pinned = qualified(kind, self.scope.language)
            return (
                pinned
                if pinned
                and pinned.digest == digest
                and self.profiles == (pinned,)
                and previous is None
                and self.scope.pinned == digest
                and self.scope.max_invocations == 1
                and pinned.eligible(
                    self.scope, self.task, datetime.now(UTC), ordinal=1, spent=spent
                )
                else None
            )
        current = catalogue()
        if (
            current != _QUALIFIED
            or not _current_envelope()
            or self.profiles != tuple(p for p in current if p in self.profiles)
        ):
            return None
        selected = next((p for p in self.profiles if p.digest == digest), None)
        if selected is None or not selected.eligible(
            self.scope,
            self.task,
            datetime.now(UTC),
            ordinal=1 + int(previous is not None),
            spent=spent,
        ):
            return None
        return selected

    def dispatch(
        self, request: ProviderInvocationRequest, *, previous: str | None, spent: int
    ) -> MeasuredDispatch | None:
        digest = request.route_config_identity.content_sha256
        started = datetime.now(UTC)
        profile = self.resolve(digest, previous=previous, spent=spent)
        if not profile or not profile.matches(request, self.scope, started):
            return None
        try:
            size = route_size(
                profile.model, request.rendered_input, request.history, destination=profile
            )
        except ValueError:
            return None
        if (
            not profile.fits(size)
            or self.resolve(digest, previous=previous, spent=spent) != profile
        ):
            return None
        finished = datetime.now(UTC)
        if finished < started or not profile.matches(request, self.scope, finished):
            return None
        return MeasuredDispatch(profile, size)


async def _preview(_: ProviderInvocationRequest) -> bool:
    return False


def policy_for(
    question: str,
    language: str,
    quoted: bool,
    guard: Guard = _preview,
    *,
    prior: tuple[str, ...] = (),
    extracting: bool = False,
    destination: Manifest | None = None,
    measure_transport: Callable[[], AbstractContextManager[None]] = nullcontext,
) -> Policy:
    async def dispatch(packet: ChatRequest) -> ChatResponse:
        with measure_transport():
            return await home.dispatch(packet)

    def option(profile: Manifest) -> Option:
        route = profile.route
        (binding,) = route.document.provider_binding_definitions
        runtime = ModelAccessRuntime(
            route, {binding.ref: ChatAdapter(dispatch, home_route=route, authorize=guard)}
        )
        return Option(
            runtime, AttemptBudget(LIMITS.turn_usd, profile.tariff), profile.tasks, home_only=True
        )

    if extracting != (destination is not None):
        raise ValueError("unbound extraction")
    if destination is not None:
        if (
            prior
            or quoted
            or destination not in _INTERPRETERS
            or language not in destination.languages
        ):
            raise ValueError("invalid interpretation scope")
        return Policy(
            destination.policy,
            lambda _turn, _history: Request(
                Task.EXTRACTION, lambda _: Check.ACCEPT, destination.digest, False
            ),
            (option(destination),),
        )

    # This gate depends only on the immutable user projection. Do not repeat
    # lexical scans at every handoff. Access, budget and sources remain live.
    @cache
    def disposition() -> Coverage | Resolution:
        return coverage(question, language, quoted=quoted)

    # Keep role positions stable. select() and Admission.resolve() must still
    # match the live catalogue before admission and again before dispatch.
    standard, analysis, constraints = map(option, _QUALIFIED)
    return dialogue_policy(
        revision=REVISION,
        instruction=question,
        prior_instructions=prior,
        standard=standard,
        analysis=analysis,
        constraints=constraints,
        coverage=lambda *_: disposition(),
    )


def mandate(
    work: UUID,
    language: str,
    deadline: datetime,
    destination: Manifest | None = None,
    *,
    requires_verified_cache: bool = False,
) -> Mandate:
    return Mandate(
        work,
        1,
        destination.purpose if destination else "dialogue",
        language,
        destination.data_class if destination else "home-authorized-branch",
        frozenset({"remote"}),
        frozenset({ENDPOINT}),
        frozenset({destination.digest}) if destination else frozenset(p.digest for p in _QUALIFIED),
        deadline,
        1 if destination else 2,
        nano_usd(LIMITS.turn_usd),
        requires_verified_cache=requires_verified_cache,
    )


def _review_steps(
    scope: Mandate, revisions: tuple[tuple[str, str], ...], profiles: tuple[Manifest, ...]
) -> tuple[tuple[str, str], ...]:
    if scope.max_invocations <= 1 or scope.pinned is not None:
        return ()
    allowed = {p.digest for p in profiles}
    return tuple(link for link in revisions if link[0] == profiles[0].digest and link[1] in allowed)


def _matches_option(option: Option, profile: Manifest) -> bool:
    # The route digest does not bind the capability set or the price attached
    # to the in-process budget. Check both before any projection is admitted.
    return (
        option.home_only is True
        and option.digest == profile.digest
        and option.runtime.route_config == profile.route
        and option.tasks == profile.tasks
        and option.budget.tariff == profile.tariff
    )


def select(
    scope: Mandate, policy: Policy, task: Task, text: str, history: tuple[ConversationExchange, ...]
) -> Admission | None:
    profiles: tuple[Manifest, ...]
    if kind := home_profile(scope.purpose):
        p = qualified(kind, scope.language)
        if (
            not p
            or history
            or scope.max_invocations != 1
            or scope.pinned != p.digest
            or policy.revision != p.policy
            or policy.revisions
            or len(policy.options) != 1
        ):
            return None
        profiles = (p,)
    else:
        if (
            policy.revision != REVISION
            or any(link not in _REVIEWS for link in policy.revisions)
            or not policy.options
        ):
            return None
        profiles = catalogue()
        if profiles != _QUALIFIED or not _current_envelope():
            return None
    if len(policy.options) != len(profiles) or not all(
        _matches_option(option, profile)
        for option, profile in zip(policy.options, profiles, strict=True)
    ):
        return None
    eligible = []
    for candidate in profiles:
        # Never construct a private projection for a destination already ruled out.
        if not candidate.eligible(scope, task, datetime.now(UTC), ordinal=1, spent=0):
            continue
        try:
            size = route_size(candidate.model, text, history, destination=candidate)
        except ValueError:
            continue
        if candidate.fits(size):
            eligible.append(candidate)
    if not eligible or datetime.now(UTC) >= scope.deadline:
        return None
    pairs = _review_steps(scope, policy.revisions, tuple(eligible))
    return Admission(scope, tuple(eligible), task, eligible[0].digest, pairs)


def review_selection(
    review: ProfileReview,
    scope: Mandate,
    policy: Policy,
    text: str,
    history: tuple[ConversationExchange, ...],
    *,
    rollback: bool,
) -> Manifest | None:
    """Pre-deployment check against live selection. Cannot run or replay a turn."""
    target = review.eligible(rollback=rollback)
    if not target or (scope.pinned is not None and scope.pinned != target.digest):
        return None
    # A promotion requires a usable rollback path. Never inspect a revoked
    # candidate on rollback, or render a projection before both checks pass.
    required = (target,) if rollback else (review.reference.profile, target)
    now = datetime.now(UTC)
    for profile in required:
        # A lab artifact may have no live binding. Check membership before
        # interpreting its route as a single-destination Home manifest.
        kind = home_profile(scope.purpose)
        if kind:
            if qualified(kind, scope.language) != profile:
                return None
        elif profile not in _QUALIFIED:
            return None
        if not profile.eligible(scope, review.task, now, ordinal=1, spent=0):
            return None
    admissions = []
    for profile in required:
        result = select(replace(scope, pinned=profile.digest), policy, review.task, text, history)
        if not result or result.profiles != (profile,):
            return None
        admissions.append((result, profile))
    if any(plan.resolve(profile.digest) != profile for plan, profile in admissions):
        return None
    return target


def review_assignment(
    trial: Trial,
    scope: Mandate,
    policy: Policy,
    text: str,
    history: tuple[ConversationExchange, ...],
    *,
    current: Callable[[Trial], Progress],
) -> Manifest | None:
    """Check one frozen assignment against the current owner. Never authorize a send."""
    target = trial.assignment(scope.work, scope.language)
    if not target or (scope.pinned is not None and scope.pinned != target.digest):
        return None

    def live() -> bool:
        try:
            state = current(trial)
        except OSError:
            return False
        return (
            state is Progress.LIMITED or state is Progress.REVIEW_EXTENSION
        ) and trial.validity.start <= datetime.now(UTC) < trial.validity.end

    if not live():
        return None
    selected = review_selection(
        trial.review,
        scope,
        policy,
        text,
        history,
        rollback=target == trial.review.reference.profile,
    )
    if selected != target or not live() or datetime.now(UTC) >= scope.deadline:
        return None
    return selected


def dialogue(
    admission: Admission,
    access: Access,
    question: str,
    quoted: bool,
    prior: tuple[str, ...],
    extracting: bool,
    guard: Guard,
    settle: Settlement,
    *,
    measure_transport: Callable[[], AbstractContextManager[None]] = nullcontext,
) -> Dialogue:
    destination = admission.profiles[0] if home_profile(admission.scope.purpose) else None
    policy = policy_for(
        question,
        admission.scope.language,
        quoted,
        guard,
        prior=prior,
        extracting=extracting,
        destination=destination,
        measure_transport=measure_transport,
    )
    option = policy.options[0]
    return Dialogue(
        option.runtime,
        option.budget,
        LIMITS,
        lambda _: access,
        lambda _, output: bool(output.strip()) if destination else safe_answer(output),
        policy=replace(policy, revisions=admission.revisions),
        home_instructions=destination.instructions if destination else INSTRUCTIONS,
        settle=settle,
    )


# Read-only identities from the pre-transition Home configuration (7bdbcbc5a).
# They are deliberately absent from the dispatch catalogue.
_V6 = {
    "a90784ee25867df5eff64873cd20586ce871fa145bb0aeeabb0ac4cb9425b9aa": "gpt-6-luna",
    "a9b8cbd6b8f8bcc97d81e4657082ffd966234f553eeee46b99b9766f797ae5b5": "gpt-6.1-terra",
    "3196cdd3311395fee1d4a51a3dc252bfe15b4e097dd0d4d480883f8f960cbc88": "gpt-6.2-sol",
}
_HISTORICAL = {
    "7d32223e817a51f7bd6fcf7d26dac5373e13bbe720d0fdcd849719d0b48903b1": "gpt-6-luna",
    "a3af7b0bd47d6e48ca5cdba4537f22c3011d8a82822e81985cbc20708c3b8df5": "gpt-6.1-terra",
    "cd48cea9fa46526dc7eaffc7deb342474cbb3af60c57a0b5c69cab13ab37e419": "gpt-6.2-sol",
}


_PREVIOUS_INTERPRETERS = {
    "b7e899ce0ae760c3b686d7a2d3f1f59d3f02e0ee1cd8d234717c118bf8692c91": "home-interpret-single_move_interpretation_v1-it-10",
    "d8711f43cfce88c6431dbaa64714a3f825e2acf0dc251437f1be16a093740180": "home-interpret-single_move_interpretation_v1-en-10",
    "57236531a868a042e0d53286efd864a9e2d7fe1eea91a12e268bc4e31fb9c3ae": "home-interpret-availability_watch_v1-it-12",
    "b674010909bc006d3c517e2935b208bb037bf76d53fe25a90ef1379e6877c517": "home-interpret-availability_watch_v1-en-12",
    "38d63cdfdb7ae7a5ba873ca7c9c6857315d82a6011b5415d1bbfe69685517895": "home-interpret-single_move_interpretation_v1-it-9",
    "29b3f7de70ff795602b0cb3cc1909b7ad01fc547d1405a76d18056ab608710a3": "home-interpret-single_move_interpretation_v1-en-9",
    "c40af239c6870e49107a8ed49aea680d6b052e9ba25903acb768a2ed5b74d46d": "home-interpret-memory_claim_v1-it-10",
    "ac2ab4b9d6315b934077a9f7cea022978eb196cd84966d303760c1c7c1941590": "home-interpret-memory_claim_v1-en-10",
    "ff45c12a5891e864e89c22b0d9348cf217397d32779355c458669660cfe1ba6a": "home-interpret-calendar_title_v1-it-2",
    "5a98fe69410e5cb826fdce7b87f4a032d6703799af75b68b44c245e6f79bbe1e": "home-interpret-calendar_title_v1-en-2",
    "ecd78660698a5c3270631bae212d33f2f125e5135660a6a8dc300abf2696ce19": "home-interpret-availability_watch_v1-it-11",
    "ba503667f832ddbcfeffeec21f34e54b4cf406bec931fb8daeaec6b789f6aae4": "home-interpret-availability_watch_v1-en-11",
    "6c111cd7bb5a27c2a2dcb1162eca4c30e1c8650de4493be3af74bee068a11d2f": "home-interpret-availability_watch_v1-en-10",
    "5750195ce037b99c0198cb3808c07e266d88e7741f8b99fd70c4b950ee543ae0": "home-interpret-availability_watch_v1-it-10",
    "8198c468ea6821f67c0e358c88e1d0316b23becc3762f0ac28def76d32167ab5": "home-interpret-memory_claim_v1-en-9",
    "a5757af5edd523850faea8f5592082577fdd4f9491dccdca44604f5378a5bbfb": "home-interpret-memory_claim_v1-it-9",
    "40122f4e3277307a03c30270b2eb1655a227d674f14734cedb5d23a38b5297b2": "home-interpret-calendar_title_v1-en-1",
    "cabe363a6fbbf358943139198f15423aa2e7bf9110ead12351225dbe3cd18b97": "home-interpret-calendar_title_v1-it-1",
    "a7d42b92eae9d835af13d48871ee940f0975cda8e9ff22c774762cf3c496e87a": "home-interpret-availability_watch_v1-en-9",
    "16df21d5bd5dabf8fa7440a5c80c3dbe8b7ee15b57776bb021e7cc6b16ac8224": "home-interpret-availability_watch_v1-it-9",
    "a922a4b57823001689ea3a7d843a7b8fb2ffb896f805200c6a4ab43f63720c3a": "home-interpret-single_move_interpretation_v1-en-8",
    "86c0dd3eff389a3ece4d0bef22ca8e9103e799bdd2e8bf63e99ca6b4ecfad37b": "home-interpret-single_move_interpretation_v1-it-8",
    "410e3d79c1896647f55c84189e84b5bf20b24cadab17e5019b9731223b94eb83": "home-interpret-availability_watch_v1-it-8",
    "1108505421d7d63172cf2ca618a9b05298119bf6f93d0efd6e3c55216b6bcf7a": "home-interpret-availability_watch_v1-en-8",
    "55a86eb213a8b2c81a43099e0249983139f1d2b13b52d28fac00d496d7de9cf5": "home-interpret-single_move_interpretation_v1-it-7",
    "43210adade16e618b4d549fced6c0eb8afb6c0a38639cc666a69d20c6bc8daa1": "home-interpret-single_move_interpretation_v1-en-7",
    "9c522644a06ef123c62425ecb71ccf9bbc4ecb8340d3b3f47a145533cfd6d3cb": "home-interpret-memory_claim_v1-it-8",
    "6631debb16c438f9a0b86dfea90717aa42ca32e5c45e9d2de69a785b0ccbe71f": "home-interpret-memory_claim_v1-en-8",
    "ff696683fa04cd3e1b8cc666b063fff011c707577f00026f94fc5fc2ab981400": "home-interpret-availability_watch_v1-it-7",
    "3c86984d9009a100dc26189360d93dd2a2ab7d1114e984e1ffcb298007f85707": "home-interpret-availability_watch_v1-en-7",
    "ca2d2fa9f94750c29602e0752ea60e46b5e20f3075d0025ba93762d43fdc29a7": "home-interpret-availability_watch_v1-en-6",
    "3902f213f148690cd97b7d387e57b5110c9bd566f75879854b89736b5f3cc2ed": "home-interpret-availability_watch_v1-it-6",
    "1bf2c3d28b1cdad21bbbfb1ca31cd96bd2ecbdb5efb4282b220442d968dd8312": "home-interpret-availability_watch_v1-it-5",
    "b6fc22e8b4616c9f82de7aded74e8419e8e46ef37c0973cbf67d5ab9512ae571": "home-interpret-availability_watch_v1-en-5",
    "00823076a059170ab8906d7336d3b63b77b01bc73f98faa12f820c616821461f": "home-interpret-availability_watch_v1-it-4",
    "1e9d43e96ebfedb225f1921e7186ee5bdf95a130fc285ca5a8ce552e817affc8": "home-interpret-availability_watch_v1-en-4",
    "418ef64c3690ffb088379399c32cdd99a577cdc42229cf809154d1cfed68e0a4": "home-interpret-single_move_interpretation_v1-it-6",
    "59be3ad9f27d114387fe3069814b37c6a3fb6bf663f6e9f539144a8f20191901": "home-interpret-single_move_interpretation_v1-en-6",
    "e7f3d99be58a6428e5ba6f6904904646f84cf83807794fd311af1e7cca3b1ad6": "home-interpret-memory_claim_v1-it-7",
    "5fa1839e1b5f876aaee1b264d22d6566ece19543812495ebe11a840a8a3eafbe": "home-interpret-memory_claim_v1-en-7",
    "a862b0dbf3005f3849e0b4a880df881e0d77664582dfed3ed3d33ccd2fe52fca": "home-interpret-memory_claim_v1-it-6",
    "6ea6ddc7303b873b256f748ec241310b5b1a4cd9dc2288feb9160b7843b71e1c": "home-interpret-memory_claim_v1-en-6",
    "463ace4341091a02f1506e78c7887cace4f5401fe10cd671b3dd21ae8eba4084": "home-interpret-availability_watch_v1-it-2",
    "12ccdd3004c9eebb5a21079e7c739f6a43a4f091971b4ad1504aa0a415546818": "home-interpret-availability_watch_v1-en-2",
    "7077fb4c894d099cc5aacf764ab5e6b6477cb5a0ca92cb4b928550be55090ed0": "home-interpret-single_move_interpretation_v1-it-4",
    "16e2067904f4d9580eb40bf0e2f2d6c38a190e8eaecc5c3fb16ea3428bb5911c": "home-interpret-single_move_interpretation_v1-en-4",
    "b4b080f1d57633716909376c085e33cc79201dc04c37f688691fa3f94600bc95": "home-interpret-single_move_interpretation_v1-it-5",
    "3cb0e2b30f62031df0ed4df136c1dff69cad5aafd946f0a1968dc4d7f61d7e4a": "home-interpret-single_move_interpretation_v1-en-5",
    "0d180510dba1e968fec4ede15d967b30a1b6e13e8e37bdde37e1863ed28d452b": "home-interpret-availability_watch_v1-it-3",
    "734aea821b24e43a055bb74bd36eaf3e594617f7dffec342ef4216e72ae34572": "home-interpret-availability_watch_v1-en-3",
    "5b030dfa5449808afefe35c4f495a1fc27230e35b14e93f5f2caa8a0ed893304": "home-interpret-memory_claim_v1-it-5",
    "d39e50e7b86b3a92d603fd41ee4a8d35c1ff9b6684deab7da0fdce31a6234db0": "home-interpret-memory_claim_v1-en-5",
    "a0d3acd71b5dfdd662b08041bfa5c48ae0a42cb394afe71c7702ff9ec4893592": "home-interpret-memory_claim_v1-it-4",
    "2cb06cfd91860e5ba5fe5a05d3af9f5c22c41a03ab27d80eab486a11d47173e7": "home-interpret-memory_claim_v1-en-4",
    "25fcea3cfc7b11f1996ce684e746a838a40812b9f15248399b035f82131b61f5": "home-interpret-memory_claim_v1-it-3",
    "63da3697459c03c2377646f5c9372eaf7be698f4191b6efe038d597b54d9d62d": "home-interpret-memory_claim_v1-en-3",
    "5f13b64f2dbe2a2326278989fce85262d53458a214bdab5851d0cfc9004c3e86": "home-interpret-memory_claim_v1-it-2",
    "0ecc98275b584d049a8a22afc29bc41fd084723a0c0883dd96de8d53bc830756": "home-interpret-memory_claim_v1-en-2",
    "317507e4d9b9b9075f27e77973dae950f1f38817008c317500059d06c142f35f": "home-interpret-single_move_interpretation_v1-it-3",
    "665952d469590d37095d10ff5159b50c5bebe7e4b6b788784b88285d07c0fe3b": "home-interpret-single_move_interpretation_v1-en-3",
    "db4b2448560e95ba66bd1f387fcf635d2822480ab31181aa84a1dcbfefad28a4": "home-interpret-availability_watch_v1-it-1",
    "62ab41ec6ce1b199bac7b7608656baebbd40867b62ca0451202f38aff6957e18": "home-interpret-availability_watch_v1-en-1",
    "482ef1a20f2edc0d2c7c447ab84bd7923701e2e279b32e606371ccb6a1414f75": "home-interpret-single_move_interpretation_v1-it-2",
    "d264a19612974c6c213f5164a8e745af8549c5d63538ad640f6d7afac9ae2ebb": "home-interpret-single_move_interpretation_v1-en-2",
    "bc79d69e319c2152dd6bdc6e43c9bdb4328ebda5647960fd57187b2b5e1b29cc": "home-interpret-memory_claim_v1-it-1",
    "2ccdde330ebf5f9dc8341dcbf656f84a4acc684b9486d42aa0198c1d3e61475f": "home-interpret-memory_claim_v1-en-1",
}
_V9 = {
    "ed4b00c8507880545f3ed54558b6537ae722b4800b45274f36dc9bd75a9e8649": "gpt-6-luna",
    "baf01d88146a257098865b4bd739e31993e2125ce76524e4a23ad2e1e7b47a03": "gpt-6.1-terra",
    "054ac253146aebaa763dd7451e09fe305c6612117c4b4c84af6828c22051b4d2": "gpt-6.2-sol",
}
_V8 = {
    "34ae7bc5f1b403d4dfb4f8e0a5487b1ba253469d661c1c90933b092643c165b6": "gpt-6-luna",
    "1638db744e84ac7ae53bdf17f1caa52d1ab20bacdca612422f9d33910621008f": "gpt-6.1-terra",
    "e44c84cc01befe46559b98053371c707477ce57951d8fc78bce49d4b58a76bfb": "gpt-6.2-sol",
}
_V7 = {
    "25cb0c341520a42bf70df389fd07ec6f88018af42f00a15340775f59a509dd4d": "gpt-6-luna",
    "41c1fdb1aa8aa97801fa5996b249f46dfee8ac670828e8d982381e7d9b555547": "gpt-6.1-terra",
    "f26c7b0d7157291d384e61c671e4a6ffeb182fe25a4d219b972eb68e84284508": "gpt-6.2-sol",
}


@dataclass(frozen=True, slots=True)
class BillingProfile:
    """Receipt verification needs prices and exact identities, never a dispatch target."""

    identity: RouteConfigIdentity
    tariff: Tariff
    maximum: int


def _billing_profiles() -> dict[tuple[str, str, str, str], BillingProfile]:
    profiles = {
        (p.policy, p.digest, p.model, p.tariff.version): BillingProfile(
            p.route.identity, p.tariff, p.maximum
        )
        for p in (*_QUALIFIED, *_INTERPRETERS)
    }

    def retired(policy: str, digest: str, model: str, revision: str) -> None:
        _, rate = SHORT_20261219_BY_MODEL[model]
        # Shared December 19 tariff and original input/output envelope.
        ceiling = nano_usd(rate.ceiling(19968, 1536), reserve=True)
        profiles[policy, digest, model, rate.version] = BillingProfile(
            RouteConfigIdentity(revision, digest), rate, ceiling
        )

    for version, routes in ((5, _HISTORICAL), (6, _V6), (7, _V7), (8, _V8), (9, _V9)):
        for digest, model in routes.items():
            retired(
                f"home-bilingual-{version}",
                digest,
                model,
                f"home-{SHORT_20261219_BY_MODEL[model][0]}-v{version}",
            )
    for digest, policy in _PREVIOUS_INTERPRETERS.items():
        retired(policy, digest, "gpt-6-luna", policy)
    return profiles


_BILLING = _billing_profiles()


def recovery_reference(policy: str, route: str, model: str, tariff: str) -> str:
    """Stable billing identity only. Does not select a model or enable a route."""
    return sha256(
        json.dumps([policy, route, model, tariff], separators=(",", ":")).encode()
    ).hexdigest()


_RECOVERY_LIMITS = {recovery_reference(*key): profile.maximum for key, profile in _BILLING.items()}


def reads_reservation(reference: str | None, maximum: int) -> bool:
    return (
        type(reference) is str
        and type(maximum) is int
        and _RECOVERY_LIMITS.get(reference) == maximum
    )


def historical_profile(policy: str, route: str, model: str, tariff: str) -> BillingProfile | None:
    return _BILLING.get((policy, route, model, tariff))


def interpretation_origins(profile: Profile) -> tuple[tuple[str, str, str, str, str], ...]:
    """Read-only identities. Recognizing a past adoption never enables dispatch."""
    return tuple(
        (language, policy, route, model, tariff)
        for policy, route, model, tariff in _BILLING
        for language in ("it", "en")
        if policy.startswith(f"home-interpret-{profile.value}-{language}-")
    )
