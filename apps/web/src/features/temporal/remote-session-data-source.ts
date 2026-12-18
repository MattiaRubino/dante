import { createWebFetch } from '../../platform/api/web-fetch';

const UUID_V7 =
  /^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export type SessionSubjectKind = 'activity' | 'occurrence';

export type TemporalSessionDurationEvaluation = Readonly<{
  constraintRef: string;
  materialStateRef: string;
  minimumDurationMicroseconds: number;
  strength: 'soft';
  evaluation: 'pending' | 'satisfied' | 'violated';
}>;

export type TemporalSessionView = Readonly<{
  sessionRef: string;
  plannedScheduleRef?: string | null;
  subjectNativeRef: string;
  timingMaterialStateRef: string;
  startedAt: string;
  endedAt: string | null;
  open: boolean;
  replayed: boolean;
  paused: boolean;
  evaluatedAt: string;
  elapsedSeconds: number;
  pausedSeconds: number;
  activeSeconds: number;
  durationEvaluations: readonly TemporalSessionDurationEvaluation[];
}>;

export class TemporalSessionRemoteError extends Error {
  constructor(
    readonly kind: 'transport' | 'http' | 'protocol' | 'authentication',
    message: string,
    readonly status: number | null = null,
    readonly code: string | null = null,
  ) {
    super(message);
    this.name = 'TemporalSessionRemoteError';
  }
}

function record(value: unknown): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    throw new TemporalSessionRemoteError(
      'protocol',
      'Invalid Session response.',
    );
  }
  return value as Record<string, unknown>;
}

function uuid(value: unknown, field: string): string {
  if (typeof value !== 'string' || !UUID_V7.test(value)) {
    throw new TemporalSessionRemoteError(
      'protocol',
      `${field} must be a UUIDv7.`,
    );
  }
  return value.toLowerCase();
}

function nonNegativeNumber(value: unknown, field: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) {
    throw new TemporalSessionRemoteError(
      'protocol',
      `${field} must be non-negative.`,
    );
  }
  return value;
}

function durationEvaluations(
  value: unknown,
): readonly TemporalSessionDurationEvaluation[] {
  if (!Array.isArray(value)) {
    throw new TemporalSessionRemoteError(
      'protocol',
      'Invalid Session duration evaluations.',
    );
  }
  return Object.freeze(
    value.map((item) => {
      const payload = record(item);
      const strength = payload.strength;
      const evaluation = payload.evaluation;
      const threshold = payload.minimum_duration_microseconds;
      if (
        strength !== 'soft' ||
        (evaluation !== 'pending' &&
          evaluation !== 'satisfied' &&
          evaluation !== 'violated') ||
        typeof threshold !== 'number' ||
        !Number.isSafeInteger(threshold) ||
        threshold <= 0
      ) {
        throw new TemporalSessionRemoteError(
          'protocol',
          'Invalid Session duration evaluation.',
        );
      }
      return Object.freeze({
        constraintRef: uuid(payload.constraint_ref, 'constraint_ref'),
        materialStateRef: uuid(
          payload.material_state_ref,
          'material_state_ref',
        ),
        minimumDurationMicroseconds: threshold,
        strength,
        evaluation,
      });
    }),
  );
}

function view(value: unknown): TemporalSessionView {
  const payload = record(value);
  const ended = payload.ended_at;
  if (
    typeof payload.open !== 'boolean' ||
    typeof payload.replayed !== 'boolean' ||
    typeof payload.paused !== 'boolean'
  ) {
    throw new TemporalSessionRemoteError('protocol', 'Invalid Session state.');
  }
  if (ended !== null && typeof ended !== 'string') {
    throw new TemporalSessionRemoteError('protocol', 'Invalid Session end.');
  }
  if (
    typeof payload.started_at !== 'string' ||
    typeof payload.evaluated_at !== 'string'
  ) {
    throw new TemporalSessionRemoteError('protocol', 'Invalid Session timing.');
  }
  const elapsedSeconds = nonNegativeNumber(
    payload.elapsed_seconds,
    'elapsed_seconds',
  );
  const pausedSeconds = nonNegativeNumber(
    payload.paused_seconds,
    'paused_seconds',
  );
  const activeSeconds = nonNegativeNumber(
    payload.active_seconds,
    'active_seconds',
  );
  if (
    pausedSeconds > elapsedSeconds + 0.001 ||
    activeSeconds > elapsedSeconds + 0.001
  ) {
    throw new TemporalSessionRemoteError(
      'protocol',
      'Invalid Session duration totals.',
    );
  }
  return Object.freeze({
    sessionRef: uuid(payload.session_ref, 'session_ref'),
    plannedScheduleRef:
      payload.planned_schedule_ref == null
        ? null
        : uuid(payload.planned_schedule_ref, 'planned_schedule_ref'),
    subjectNativeRef: uuid(payload.subject_native_ref, 'subject_native_ref'),
    timingMaterialStateRef: uuid(
      payload.timing_material_state_ref,
      'timing_material_state_ref',
    ),
    startedAt: payload.started_at,
    endedAt: ended,
    open: payload.open,
    replayed: payload.replayed,
    paused: payload.paused,
    evaluatedAt: payload.evaluated_at,
    elapsedSeconds,
    pausedSeconds,
    activeSeconds,
    durationEvaluations: durationEvaluations(payload.duration_evaluations),
  });
}

export function parseSessionList(value: unknown): TemporalSessionView[] {
  if (!Array.isArray(value)) {
    throw new TemporalSessionRemoteError(
      'protocol',
      'Session list must be an array.',
    );
  }
  return value.map(view);
}

export function createRemoteTemporalSessionDataSource(
  fetchFn: typeof globalThis.fetch = globalThis.fetch,
) {
  const webFetch = createWebFetch(fetchFn);

  async function csrf(): Promise<string> {
    const response = await webFetch('/api/v1/auth/session');
    const payload = record(await response.json());
    if (
      !response.ok ||
      payload.authenticated !== true ||
      typeof payload.csrf_token !== 'string' ||
      !payload.csrf_token
    ) {
      throw new TemporalSessionRemoteError(
        'authentication',
        'Session commands require an authenticated browser session.',
        response.status,
      );
    }
    return payload.csrf_token;
  }

  async function send(
    path: string,
    method: 'GET' | 'POST',
    body?: unknown,
    signal?: AbortSignal,
  ): Promise<unknown> {
    const headers = new Headers();
    if (method === 'POST') {
      headers.set('Content-Type', 'application/json');
      headers.set('X-Dante-CSRF', await csrf());
    }
    const response = await webFetch(path, {
      method,
      headers,
      ...(signal ? { signal } : {}),
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
    const value: unknown = await response.json();
    if (!response.ok) {
      const problem = record(value);
      throw new TemporalSessionRemoteError(
        'http',
        typeof problem.detail === 'string'
          ? problem.detail
          : 'Session command rejected.',
        response.status,
        typeof problem.code === 'string' ? problem.code : null,
      );
    }
    return value;
  }

  return Object.freeze({
    async listSubjects(subjects: readonly string[], signal?: AbortSignal) {
      const query = new URLSearchParams();
      const groups = new Map<string, TemporalSessionView[]>();
      for (const ref of subjects) {
        query.append('subject_ref', ref);
        groups.set(ref, []);
      }
      const value = await send(
        '/api/v1/temporal/subject-session-lists?' + query.toString(),
        'GET',
        undefined,
        signal,
      );
      if (!Array.isArray(value)) {
        throw new TemporalSessionRemoteError(
          'protocol',
          'Invalid Session lists.',
        );
      }
      for (const item of value) {
        const row = view(item);
        const group = groups.get(row.subjectNativeRef);
        if (!group) {
          throw new TemporalSessionRemoteError(
            'protocol',
            'Unexpected Session subject.',
          );
        }
        group.push(row);
      }
      return groups;
    },
    async list(
      kind: SessionSubjectKind,
      subjectRef: string,
      signal?: AbortSignal,
    ): Promise<TemporalSessionView[]> {
      const path =
        kind === 'activity'
          ? `/api/v1/temporal/activities/${encodeURIComponent(subjectRef)}/sessions`
          : `/api/v1/temporal/occurrences/${encodeURIComponent(subjectRef)}/sessions`;
      const value = await send(path, 'GET', undefined, signal);
      return parseSessionList(value);
    },
    async start(
      kind: SessionSubjectKind,
      subjectRef: string,
      operationId: string,
    ): Promise<TemporalSessionView> {
      const path =
        kind === 'activity'
          ? `/api/v1/temporal/activities/${encodeURIComponent(subjectRef)}/sessions`
          : `/api/v1/temporal/occurrences/${encodeURIComponent(subjectRef)}/sessions`;
      return view(await send(path, 'POST', { operation_id: operationId }));
    },
    async startPlanned(
      activityRef: string,
      scheduleRef: string,
      operationId: string,
    ): Promise<TemporalSessionView> {
      return view(
        await send(
          `/api/v1/temporal/activities/${encodeURIComponent(activityRef)}/planned-sessions/${encodeURIComponent(scheduleRef)}/sessions`,
          'POST',
          { operation_id: operationId },
        ),
      );
    },
    async recordManual(
      activityRef: string,
      operationId: string,
      startedAt: string,
      endedAt: string,
    ): Promise<TemporalSessionView> {
      return view(
        await send(
          `/api/v1/temporal/activities/${encodeURIComponent(activityRef)}/sessions/manual`,
          'POST',
          {
            operation_id: operationId,
            started_at: startedAt,
            ended_at: endedAt,
          },
        ),
      );
    },
    async end(
      sessionRef: string,
      expectedMaterialStateRef: string,
      operationId: string,
    ): Promise<TemporalSessionView> {
      return view(
        await send(
          `/api/v1/temporal/sessions/${encodeURIComponent(sessionRef)}/end`,
          'POST',
          {
            operation_id: operationId,
            expected_material_state_ref: expectedMaterialStateRef,
          },
        ),
      );
    },
    async pause(
      sessionRef: string,
      expectedMaterialStateRef: string,
      operationId: string,
    ): Promise<TemporalSessionView> {
      return view(
        await send(
          '/api/v1/temporal/sessions/' +
            encodeURIComponent(sessionRef) +
            '/pause',
          'POST',
          {
            operation_id: operationId,
            expected_material_state_ref: expectedMaterialStateRef,
          },
        ),
      );
    },
    async resume(
      sessionRef: string,
      expectedMaterialStateRef: string,
      operationId: string,
    ): Promise<TemporalSessionView> {
      return view(
        await send(
          '/api/v1/temporal/sessions/' +
            encodeURIComponent(sessionRef) +
            '/resume',
          'POST',
          {
            operation_id: operationId,
            expected_material_state_ref: expectedMaterialStateRef,
          },
        ),
      );
    },
  });
}
