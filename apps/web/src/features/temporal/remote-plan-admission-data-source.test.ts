import { afterEach, expect, it, vi } from 'vitest';

import {
  fetchRequestBody,
  fetchRequestUrl,
} from '../../test-support/fetch-request';
import { createRemotePlanAdmissionDataSource } from './remote-plan-admission-data-source';
import type { PlanCandidates } from './remote-plan-candidate-data-source';
import type { PlanWork } from './remote-plan-work-data-source';
import {
  subscribeTemporalPlanningInvalidation,
  subscribeTemporalTimelineInvalidation,
} from './timeline-invalidation';

const ref = (n: number) =>
  '0199a8c0-5e74-7bc0-8ad0-' + String(n).padStart(12, '0');
const plan: PlanWork = {
  planRef: ref(1),
  stateRef: ref(2),
  title: 'Studio',
  steps: [],
  createdAt: '2027-01-03T08:00:00Z',
  replayed: false,
};
const step = ref(3);
const selected = {
  startsAt: '2027-03-05T10:00:00Z',
  endsAt: '2027-03-05T10:45:00Z',
  operationId: '4c14690a-c9b4-4a59-af88-77135ebef950',
};
const result: PlanCandidates = {
  basisFingerprint: 'd'.repeat(64),
  scheduleRef: ref(4),
  scheduleStateRef: ref(5),
  policyStateRef: ref(6),
  placementForm: 'absolute',
  currentStartsAt: '2027-03-05T09:00:00Z',
  currentEndsAt: '2027-03-05T09:45:00Z',
  basisStatus: 'supported',
  reasonCode: 'supported_rules_only',
  solverStatus: 'OPTIMAL',
  movementPolicyStatus: 'automatic',
  capacityEvaluated: false,
  candidates: [{ ...selected, softViolations: 0 }],
};
const proposal = ref(7);
const pending = {
  kind: 'pending_confirmation',
  schedule_ref: result.scheduleRef,
  placement_material_state_ref: null,
  proposal_ref: proposal,
  replayed: false,
};
const applied = {
  ...pending,
  kind: 'committed',
  placement_material_state_ref: ref(8),
};

const cleanup: Array<() => void> = [];
afterEach(() => {
  for (const unsubscribe of cleanup.splice(0)) unsubscribe();
});

function transport(...responses: unknown[]) {
  const timeline = vi.fn();
  const planning = vi.fn();
  cleanup.push(subscribeTemporalTimelineInvalidation(timeline));
  cleanup.push(subscribeTemporalPlanningInvalidation(planning));
  const requests: { url: string; body: string }[] = [];
  const source = createRemotePlanAdmissionDataSource((input, init) => {
    const url = fetchRequestUrl(input);
    if (url.endsWith('/auth/session')) {
      return Promise.resolve(
        Response.json({ authenticated: true, csrf_token: 'csrf' }),
      );
    }
    expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('csrf');
    expect(init?.method).toBe('POST');
    requests.push({ url, body: fetchRequestBody(init?.body) });
    return Promise.resolve(Response.json(responses.shift()));
  });
  return { source, requests, timeline, planning };
}

it.each([false, true])(
  'binds the confirmed interval across both phases, replayed=%s',
  async (replayed) => {
    const { source, requests, timeline, planning } = transport(
      { ...pending, replayed },
      { ...applied, replayed },
    );
    const first = await source.request(plan, step, result, selected);
    expect(first).toEqual({
      kind: 'pending_confirmation',
      proposalRef: proposal,
      replayed,
    });
    expect(timeline).not.toHaveBeenCalled();
    expect(planning).not.toHaveBeenCalled();
    const final = await source.confirm(plan, step, result, selected, proposal);
    expect(final).toEqual({
      kind: 'committed',
      proposalRef: proposal,
      replayed,
    });
    expect(requests).toHaveLength(2);
    expect(requests[1]?.url).toBe(
      requests[0]?.url + '/' + proposal + '/confirm',
    );
    expect(requests[1]?.body).toBe(requests[0]?.body);
    expect(JSON.parse(requests[0]?.body ?? '')).toMatchObject({
      operation_id: selected.operationId,
      starts_at: selected.startsAt,
      ends_at: selected.endsAt,
      expected_schedule_ref: result.scheduleRef,
      expected_schedule_state_ref: result.scheduleStateRef,
      expected_plan_state_ref: plan.stateRef,
      expected_policy_state_ref: result.policyStateRef,
      basis_fingerprint: result.basisFingerprint,
    });
    expect(timeline).toHaveBeenCalledTimes(1);
    expect(planning).toHaveBeenCalledTimes(1);
  },
);

it('allows a direct commitment only with its own new placement and no proposal', async () => {
  const { source, timeline } = transport({ ...applied, proposal_ref: null });
  expect((await source.request(plan, step, result, selected)).kind).toBe(
    'committed',
  );
  expect(timeline).toHaveBeenCalledTimes(1);
});

it.each([
  ['request', { ...pending, schedule_ref: ref(20) }],
  ['request', { ...pending, proposal_ref: '' }],
  ['request', { ...pending, placement_material_state_ref: ref(9) }],
  ['request', applied],
  ['confirm', pending],
  ['confirm', { ...applied, proposal_ref: null }],
  ['confirm', { ...applied, proposal_ref: ref(9) }],
  ['confirm', { ...applied, schedule_ref: ref(9) }],
  [
    'confirm',
    { ...applied, placement_material_state_ref: result.scheduleStateRef },
  ],
  ['confirm', { ...applied, placement_material_state_ref: null }],
  ['confirm', { ...applied, placement_material_state_ref: 'unknown' }],
  ['confirm', { ...applied, replayed: 1 }],
  [
    'confirm',
    {
      ...applied,
      current: { start: selected.endsAt, end: selected.startsAt, zone: 'UTC' },
    },
  ],
  [
    'request',
    {
      ...pending,
      current: { start: selected.startsAt, end: selected.endsAt, zone: 'UTC' },
    },
  ],
] as const)(
  'rejects a mismatched %s receipt %j without refreshing planning or timeline',
  async (phase, response) => {
    const { source, timeline, planning } = transport(response);
    await expect(
      phase === 'request'
        ? source.request(plan, step, result, selected)
        : source.confirm(plan, step, result, selected, proposal),
    ).rejects.toThrow();
    expect(timeline).not.toHaveBeenCalled();
    expect(planning).not.toHaveBeenCalled();
  },
);

it('never turns an incomplete confirmation or an unreviewed interval into a new request', async () => {
  const { source, requests } = transport();
  for (const invalid of ['', ' ', 'missing']) {
    await expect(
      source.confirm(plan, step, result, selected, invalid),
    ).rejects.toThrow();
  }
  for (const basis of [
    { ...result, candidates: [] },
    { ...result, scheduleStateRef: null },
    { ...result, basisStatus: 'unknown' as const },
    { ...result, solverStatus: 'FEASIBLE' as const },
    { ...result, movementPolicyStatus: 'blocked' as const },
  ]) {
    await expect(source.request(plan, step, basis, selected)).rejects.toThrow();
    await expect(
      source.confirm(plan, step, basis, selected, proposal),
    ).rejects.toThrow();
  }
  expect(requests).toEqual([]);
});

it('keeps the current placement separate from a replayed commitment', async () => {
  const current = {
    start: '2027-03-05T13:00:00Z',
    end: '2027-03-05T13:45:00Z',
    zone: 'UTC',
  };
  const { source, requests } = transport({
    ...applied,
    replayed: true,
    current,
  });
  expect(
    await source.confirm(plan, step, result, selected, proposal),
  ).toMatchObject({ current, replayed: true });
  expect(requests).toHaveLength(1);
  expect(JSON.parse(requests[0]!.body)).toMatchObject({
    starts_at: selected.startsAt,
  });
});
