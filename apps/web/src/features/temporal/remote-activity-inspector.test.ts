import { fetchRequestBody } from '../../test-support/fetch-request';
import { describe, expect, it, vi } from 'vitest';

import { createRemoteActivityInspector } from './remote-activity-inspector';
import { subscribeTemporalTimelineInvalidation } from './timeline-invalidation';

const ref = '0199a111-1111-7111-8111-111111111111';
const profile = {
  activity_ref: ref,
  title: 'Prima',
  description: null,
  location: null,
  color_code: '#EA5C12',
  revision: 0,
};

function json(value: unknown, status = 200) {
  return new Response(JSON.stringify(value), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('remote Activity Inspector', () => {
  it.each([null, ref])(
    'records explicit non-performance with canonical confirmation, target=%s',
    async (target) => {
      const invalidated = vi.fn();
      const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
      const fetchFn = vi.fn<typeof globalThis.fetch>((input, init) => {
        if (input === '/api/v1/auth/session')
          return Promise.resolve(
            json({ authenticated: true, csrf_token: 'token' }),
          );
        if (init?.method === 'POST') {
          expect(input).toBe(
            `/api/v1/temporal/activities/${ref}/sessions/editor/batch`,
          );
          expect(new Headers(init.headers).get('X-Dante-CSRF')).toBe('token');
          expect(JSON.parse(fetchRequestBody(init.body))).toEqual({
            commands: [],
            not_performed: [target],
            reopen_not_performed: [],
            outcome_operation_id: 'outcome:stable',
          });
          expect(invalidated).not.toHaveBeenCalled();
          return Promise.resolve(json([], 201));
        }
        expect(input).toBe(
          `/api/v1/temporal/activities/${ref}/sessions/not-performed`,
        );
        expect(invalidated).not.toHaveBeenCalled();
        return Promise.resolve(
          json([{ activity_ref: ref, planned_schedule_ref: target }]),
        );
      });
      try {
        await createRemoteActivityInspector(fetchFn).recordSessionNotPerformed(
          ref,
          target,
          'outcome:stable',
        );
        expect(invalidated).toHaveBeenCalledOnce();
      } finally {
        unsubscribe();
      }
    },
  );

  it.each([409, 200])(
    'does not announce success on an outcome refusal or missing readback, status=%s',
    async (status) => {
      const invalidated = vi.fn();
      const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
      const fetchFn = vi.fn<typeof globalThis.fetch>((input, init) =>
        Promise.resolve(
          input === '/api/v1/auth/session'
            ? json({ authenticated: true, csrf_token: 'token' })
            : init?.method === 'POST' && status === 409
              ? json({ code: 'temporal.session.editor_conflict' }, 409)
              : json([]),
        ),
      );
      try {
        await expect(
          createRemoteActivityInspector(fetchFn).recordSessionNotPerformed(
            ref,
            ref,
            'stable',
          ),
        ).rejects.toThrow();
        expect(invalidated).not.toHaveBeenCalled();
      } finally {
        unsubscribe();
      }
    },
  );

  it('explains the recorded-child deletion veto without invalidating the Timeline', async () => {
    const invalidated = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
    const fetchFn = vi.fn<typeof globalThis.fetch>((input) =>
      Promise.resolve(
        input === '/api/v1/auth/session'
          ? json({ authenticated: true, csrf_token: 'token' })
          : json({ code: 'temporal.activity_session.children_recorded' }, 409),
      ),
    );
    try {
      await expect(
        createRemoteActivityInspector(fetchFn).deleteSessionAttempt(
          ref,
          ref,
          'a'.repeat(64),
        ),
      ).rejects.toThrow(
        'Elimina prima le registrazioni delle Sessioni secondarie.',
      );
      expect(invalidated).not.toHaveBeenCalled();
    } finally {
      unsubscribe();
    }
  });

  it('deletes one factual attempt with CSRF and impact CAS, then invalidates the Timeline', async () => {
    const invalidated = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
    const fingerprint = 'a'.repeat(64);
    const fetchFn = vi.fn<typeof globalThis.fetch>((input, init) => {
      if (input === '/api/v1/auth/session') {
        return Promise.resolve(
          json({ authenticated: true, csrf_token: 'token' }),
        );
      }
      expect(input).toBe(
        `/api/v1/temporal/activities/${ref}/session-attempts/${ref}`,
      );
      expect(init?.method).toBe('DELETE');
      expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('token');
      expect(JSON.parse(fetchRequestBody(init?.body))).toEqual({
        expected_session_fingerprint: fingerprint,
      });
      return Promise.resolve(new Response(null, { status: 204 }));
    });
    try {
      await createRemoteActivityInspector(fetchFn).deleteSessionAttempt(
        ref,
        ref,
        fingerprint,
      );
      expect(invalidated).toHaveBeenCalledOnce();
    } finally {
      unsubscribe();
    }
  });

  it('uses the authenticated session, CAS and Timeline invalidation for an edit', async () => {
    const invalidated = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
    const fetchFn = vi.fn<typeof globalThis.fetch>((input, init) => {
      expect(init?.credentials).toBe('same-origin');
      const headers = new Headers(init?.headers);
      expect(headers.get('X-Dante-Client')).toBe('web');
      if (input === '/api/v1/auth/session') {
        return Promise.resolve(
          json({ authenticated: true, csrf_token: 'token' }),
        );
      }
      expect(input).toBe(`/api/v1/temporal/activities/${ref}/profile`);
      if (init?.method === 'PUT') {
        expect(headers.get('X-Dante-CSRF')).toBe('token');
        const body = JSON.parse(fetchRequestBody(init.body)) as Record<
          string,
          unknown
        >;
        expect(body).toMatchObject({ expected_revision: 0, title: 'Dopo' });
        expect(typeof body.operation_id).toBe('string');
        return Promise.resolve(
          json({ ...profile, title: 'Dopo', revision: 1 }),
        );
      }
      return Promise.resolve(json(profile));
    });
    try {
      const source = createRemoteActivityInspector(fetchFn);
      const current = await source.get(ref);
      const saved = await source.revise(current, {
        title: 'Dopo',
        description: null,
        location: null,
        colorCode: current.colorCode,
      });
      expect(saved.revision).toBe(1);
      expect(invalidated).toHaveBeenCalledOnce();
    } finally {
      unsubscribe();
    }
  });

  it('keeps recorded history intact and explains the retirement veto', async () => {
    const invalidated = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
    const fetchFn = vi.fn<typeof globalThis.fetch>((input) =>
      Promise.resolve(
        input === '/api/v1/auth/session'
          ? json({ authenticated: true, csrf_token: 'token' })
          : json({ code: 'temporal.activity_profile.recorded_truth' }, 409),
      ),
    );
    try {
      await expect(
        createRemoteActivityInspector(fetchFn).retire(ref),
      ).rejects.toThrow('sessioni o risultati registrati');
      expect(invalidated).not.toHaveBeenCalled();
    } finally {
      unsubscribe();
    }
  });

  it('does not invalidate the Timeline when deletion is rejected', async () => {
    const invalidated = vi.fn();
    const unsubscribe = subscribeTemporalTimelineInvalidation(invalidated);
    const fetchFn = vi.fn<typeof globalThis.fetch>((input) =>
      Promise.resolve(
        input === '/api/v1/auth/session'
          ? json({ authenticated: true, csrf_token: 'token' })
          : json({ code: 'temporal.activity_profile.active_session' }, 409),
      ),
    );
    try {
      await expect(
        createRemoteActivityInspector(fetchFn).retire(ref),
      ).rejects.toThrow('Termina prima la sessione attiva');
      expect(invalidated).not.toHaveBeenCalled();
    } finally {
      unsubscribe();
    }
  });
  it('reopens a non-performed outcome with CSRF and a stable operation id', async () => {
    const fetchFn = vi.fn<typeof globalThis.fetch>((input, init) => {
      if (input === '/api/v1/auth/session')
        return Promise.resolve(
          json({ authenticated: true, csrf_token: 'token' }),
        );
      expect(input).toBe(
        `/api/v1/temporal/activities/${ref}/sessions/editor/batch`,
      );
      expect(new Headers(init?.headers).get('X-Dante-CSRF')).toBe('token');
      expect(JSON.parse(fetchRequestBody(init?.body))).toEqual({
        commands: [],
        not_performed: [],
        reopen_not_performed: [null],
        outcome_operation_id: 'reopen:main',
      });
      return Promise.resolve(json([]));
    });
    await createRemoteActivityInspector(fetchFn).reopenSessionOutcome(
      ref,
      null,
      'reopen:main',
    );
    expect(fetchFn).toHaveBeenCalledTimes(2);
  });
});
