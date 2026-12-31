import { useLayoutEffect, useRef } from 'react';
import type { SuggestionSession } from './web-suggestions-remote';

// Capture the signal at the gesture, before a queued mutation can run.
// Cancelling observation never asserts that a server commit was undone.
export function useSuggestionLifetime(session: SuggestionSession) {
  const lifetime = useRef<AbortSignal | null>(null);
  useLayoutEffect(() => {
    const controller = new AbortController();
    lifetime.current = controller.signal;
    return () => controller.abort();
  }, [session.account_ref, session.auth_session_ref]);
  return () => lifetime.current ?? AbortSignal.abort();
}
