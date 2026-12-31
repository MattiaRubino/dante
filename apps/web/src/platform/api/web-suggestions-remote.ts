import {
  SuggestionPage,
  suggestionPreferences,
  type SuggestionSubject,
  suggestionRespond,
  suggestionTopicChange,
  suggestionVisit,
  type SuggestionResponse,
  type SuggestionTopic,
} from '@dante/api-client';
import { createWebFetch } from './web-fetch';

export type { SuggestionSubject };

export type SuggestionAction = SuggestionTopic | SuggestionResponse;

export function suggestionsApi(csrf: string) {
  const request = createWebFetch(globalThis.fetch);
  const transport: typeof globalThis.fetch = async (input, init) => {
    const headers = new Headers(init?.headers);
    headers.set('X-Dante-CSRF', csrf);
    const timeout = AbortSignal.timeout(15000);
    const response = await request(input, {
      ...init,
      headers,
      cache: 'no-store',
      redirect: 'error',
      signal: init?.signal ? AbortSignal.any([init.signal, timeout]) : timeout,
    });
    if (!response.ok) {
      const problem: unknown =
        response.status === 409 ? await response.json() : null;
      if (
        response.status === 422 ||
        (problem &&
          typeof problem === 'object' &&
          'code' in problem &&
          problem.code === 'watch.invalid_deadline')
      )
        throw new Error('invalid');
      throw new Error('unavailable');
    }
    return response;
  };
  return {
    async read(
      topic: SuggestionSubject,
      mode: 'visit' | 'preferences',
      signal: AbortSignal,
    ) {
      const fetchPage =
        mode === 'visit' ? suggestionVisit : suggestionPreferences;
      return SuggestionPage.parse(
        (await fetchPage({ topic }, { signal }, transport)).data,
      );
    },
    async change(this: void, action: SuggestionAction, signal: AbortSignal) {
      signal.throwIfAborted();
      if ('origins' in action) {
        await suggestionTopicChange(action, { signal }, transport);
      } else {
        await suggestionRespond(action, { signal }, transport);
      }
    },
  };
}

export type SuggestionSession = {
  account_ref: string;
  auth_session_ref: string;
  csrf_token: string;
};
export function suggestionKey(s: SuggestionSession, topic: SuggestionSubject) {
  return ['suggestions', s.account_ref, s.auth_session_ref, topic] as const;
}

// Only the device presentation interval belongs in browser storage.
const displayKey = (account: string) => 'dante.suggestion-interval.' + account;
export const displayEvent = 'dante:suggestion-interval';
export function intervalSeconds(account: string) {
  try {
    const raw = localStorage.getItem(displayKey(account));
    const value = Number(raw);
    if (
      raw !== null &&
      Number.isSafeInteger(value) &&
      value >= 0 &&
      value <= 2147483
    )
      return value;
  } catch {
    /* The browser may forbid storage. */
  }
  return 10;
}
export function changeInterval(account: string, seconds: number) {
  if (!Number.isSafeInteger(seconds) || seconds < 0 || seconds > 2147483)
    throw new RangeError();
  localStorage.setItem(displayKey(account), String(seconds));
  window.dispatchEvent(new Event(displayEvent));
}
