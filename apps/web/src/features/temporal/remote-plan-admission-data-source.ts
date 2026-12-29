import type { PlacementWindow } from '@dante/api-client';
import { isPlacementWindow } from './placement-window';
import { createWebFetch } from '../../platform/api/web-fetch';
import {
  invalidateTemporalPlanningRead,
  invalidateTemporalTimelineRead,
} from './timeline-invalidation';

import type { PlanWork } from './remote-plan-work-data-source';
import type { PlanCandidates } from './remote-plan-candidate-data-source';

export type ReviewedAlternative = Readonly<{
  startsAt: string;
  endsAt: string;
  operationId: string;
}>;
export type Admission = Readonly<{
  kind: 'committed' | 'pending_confirmation';
  proposalRef: string | null;
  replayed: boolean;
  current?: PlacementWindow;
}>;

function record(value: unknown): Record<string, unknown> {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) {
    throw new Error('Risposta dello spostamento non valida.');
  }
  return value as Record<string, unknown>;
}

const UUID_V7 =
  /^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function isReference(value: unknown): value is string {
  return typeof value === 'string' && UUID_V7.test(value);
}

function parse(
  value: unknown,
  result: PlanCandidates,
  confirmation: string | null,
): Admission {
  const row = record(value);
  if (
    (row.kind !== 'committed' && row.kind !== 'pending_confirmation') ||
    typeof row.replayed !== 'boolean' ||
    (row.current != null &&
      (row.kind !== 'committed' || !isPlacementWindow(row.current))) ||
    row.schedule_ref !== result.scheduleRef ||
    (row.proposal_ref !== null && !isReference(row.proposal_ref)) ||
    (row.kind === 'pending_confirmation'
      ? confirmation !== null ||
        row.proposal_ref === null ||
        row.placement_material_state_ref !== null
      : row.proposal_ref !== confirmation ||
        !isReference(row.placement_material_state_ref) ||
        row.placement_material_state_ref === result.scheduleStateRef)
  ) {
    throw new Error('Esito dello spostamento non valido.');
  }
  if (row.kind === 'committed') {
    invalidateTemporalPlanningRead();
    invalidateTemporalTimelineRead();
  }
  return Object.freeze({
    kind: row.kind,
    proposalRef: row.proposal_ref,
    replayed: row.replayed,
    ...(row.current ? { current: row.current } : {}),
  });
}

export function createRemotePlanAdmissionDataSource(
  fetchFn: typeof globalThis.fetch = globalThis.fetch,
) {
  const webFetch = createWebFetch(fetchFn);
  async function csrf(): Promise<string> {
    const response = await webFetch('/api/v1/auth/session');
    if (!response.ok) throw new Error('Sessione non disponibile.');
    const row = record(await response.json());
    if (row.authenticated !== true || typeof row.csrf_token !== 'string') {
      throw new Error('Accedi prima di spostare un’Attività.');
    }
    return row.csrf_token;
  }
  async function submit(
    plan: PlanWork,
    stepRef: string,
    result: PlanCandidates,
    selected: ReviewedAlternative,
    confirmation: string | null,
  ): Promise<Admission> {
    if (
      !isReference(result.scheduleRef) ||
      !isReference(result.scheduleStateRef) ||
      !isReference(result.policyStateRef) ||
      result.basisStatus !== 'supported' ||
      result.solverStatus !== 'OPTIMAL' ||
      result.movementPolicyStatus !== 'automatic' ||
      !result.candidates.some(
        (item) =>
          item.startsAt === selected.startsAt &&
          item.endsAt === selected.endsAt,
      )
    ) {
      throw new Error('Esito dello spostamento non valido.');
    }
    const endpoint =
      `/api/v1/temporal/plans/${encodeURIComponent(plan.planRef)}` +
      `/steps/${encodeURIComponent(stepRef)}/candidate-moves` +
      (confirmation === null
        ? ''
        : `/${encodeURIComponent(confirmation)}/confirm`);
    const body = {
      operation_id: selected.operationId,
      expected_plan_state_ref: plan.stateRef,
      expected_schedule_ref: result.scheduleRef,
      expected_schedule_state_ref: result.scheduleStateRef,
      expected_policy_state_ref: result.policyStateRef,
      basis_fingerprint: result.basisFingerprint,
      starts_at: selected.startsAt,
      ends_at: selected.endsAt,
    };
    const response = await webFetch(endpoint, {
      method: 'POST',
      cache: 'no-store',
      headers: {
        'Content-Type': 'application/json',
        'X-Dante-CSRF': await csrf(),
      },
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      const payload: unknown = await response.json().catch(() => null);
      const detail =
        payload !== null &&
        typeof payload === 'object' &&
        'detail' in payload &&
        typeof payload.detail === 'string'
          ? payload.detail
          : `Spostamento non disponibile (HTTP ${response.status}).`;
      throw new Error(detail);
    }
    return parse(await response.json(), result, confirmation);
  }
  return Object.freeze({
    request(
      plan: PlanWork,
      stepRef: string,
      result: PlanCandidates,
      selected: ReviewedAlternative,
    ): Promise<Admission> {
      return submit(plan, stepRef, result, selected, null);
    },
    async confirm(
      plan: PlanWork,
      stepRef: string,
      result: PlanCandidates,
      selected: ReviewedAlternative,
      proposalRef: string,
    ): Promise<Admission> {
      if (!isReference(proposalRef)) {
        throw new Error('Esito dello spostamento non valido.');
      }
      return submit(plan, stepRef, result, selected, proposalRef);
    },
  });
}
