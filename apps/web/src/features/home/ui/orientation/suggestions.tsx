import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';
import type { HomeSuggestion, SuggestionSubject } from '@dante/api-client';
import {
  displayEvent,
  intervalSeconds,
  suggestionKey,
  suggestionsApi,
  type SuggestionAction,
  type SuggestionSession,
} from '../../../../platform/api/web-suggestions-remote';
import { useSuggestionLifetime } from '../../../../platform/api/use-suggestion-lifetime';
import './suggestions.css';

function useLabels() {
  const { t, i18n } = useTranslation('common');
  const l = t(($) => $.common.home.suggestions, { returnObjects: true });
  const header = t(($) => $.common.home.orientation, { returnObjects: true });
  const stamp = (iso: string, zone: string) =>
    new Intl.DateTimeFormat(i18n.language, {
      dateStyle: 'medium',
      timeStyle: 'short',
      timeZone: zone,
    }).format(new Date(iso));
  return { l, header, stamp };
}

function subscribe(update: () => void) {
  const media = window.matchMedia('(prefers-reduced-motion: reduce)');
  media.addEventListener('change', update);
  document.addEventListener('visibilitychange', update);
  window.addEventListener(displayEvent, update);
  window.addEventListener('storage', update);
  return () => {
    media.removeEventListener('change', update);
    document.removeEventListener('visibilitychange', update);
    window.removeEventListener(displayEvent, update);
    window.removeEventListener('storage', update);
  };
}

function Details({
  card,
  close,
  busy,
  change,
  issue,
}: {
  card: HomeSuggestion;
  close: () => void;
  busy: boolean;
  change: (action: 'later' | 'dismiss' | 'off', local?: string) => void;
  issue: string | undefined;
}) {
  const { l, stamp } = useLabels();
  const dialog = useRef<HTMLDialogElement>(null);
  const [later, setLater] = useState(false);
  const [local, setLocal] = useState('');
  useEffect(() => {
    const node = dialog.current;
    node?.showModal();
    return () => node?.close();
  }, []);
  return createPortal(
    <dialog
      className="idea-dialog"
      aria-label={card.title ?? l.plan}
      ref={dialog}
      onCancel={close}
    >
      <header>
        <span>{l[card.origin]}</span>
        <button type="button" onClick={close}>
          {l.close}
        </button>
      </header>
      <h2>{card.title ?? l.plan}</h2>
      <p>{card.detail ?? l.reason}</p>
      {card.windows.map((w) => (
        <p key={w.start}>
          <strong>
            {stamp(w.start, card.zone)} – {stamp(w.end, card.zone)}
          </strong>
        </p>
      ))}
      <p>
        {l.deadline} {stamp(card.deadline, card.zone)} · {card.zone}
      </p>
      {issue && <p role="alert">{issue === 'invalid' ? l.invalid : l.error}</p>}
      <fieldset disabled={busy}>
        {later ? (
          <form
            onSubmit={(event) => {
              event.preventDefault();
              change('later', local);
            }}
          >
            <label>
              {l.until} · {card.zone}
              <input
                type="datetime-local"
                value={local}
                onChange={(event) => setLocal(event.currentTarget.value)}
                required
              />
            </label>
            <button type="submit">{l.save}</button>
          </form>
        ) : (
          <button type="button" onClick={() => setLater(true)}>
            {l.later}
          </button>
        )}
        <button type="button" onClick={() => change('dismiss')}>
          {l.discard}
        </button>
        <button type="button" onClick={() => change('off')}>
          {l.disable}
        </button>
      </fieldset>
    </dialog>,
    document.body,
  );
}

function Feed({
  session,
  topic,
}: {
  session: SuggestionSession;
  topic: SuggestionSubject;
}) {
  const { l, stamp } = useLabels();
  const info = topic === 'interests';
  const client = useQueryClient();
  const key = suggestionKey(session, topic);
  const api = suggestionsApi(session.csrf_token);
  const query = useQuery({
    queryKey: [...key, 'visit'],
    queryFn: ({ signal }) => api.read(topic, 'visit', signal),
    gcTime: 0,
    retry: false,
  });
  const [position, setPosition] = useState(0);
  const [hover, setHover] = useState(false);
  const [focused, setFocused] = useState(false);
  const [opened, setOpened] = useState<string>();
  const seconds = useSyncExternalStore(subscribe, () =>
    document.hidden ||
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
      ? 0
      : intervalSeconds(session.account_ref),
  );
  const lifetime = useSuggestionLifetime(session);
  const command = useMutation({
    // Try once now. A reconnect may refresh the view, never replay a gesture.
    networkMode: 'always',
    mutationFn: ({
      action,
      signal,
    }: {
      action: SuggestionAction;
      signal: AbortSignal;
    }) => api.change(action, signal),
    retry: false,
    gcTime: 0,
    onSuccess: async (_, { signal }) => {
      if (signal.aborted) return;
      setOpened(undefined);
      await client.invalidateQueries({ queryKey: key });
    },
    onError: async (error, { signal }) => {
      if (!signal.aborted && error.message !== 'invalid')
        await client.invalidateQueries({ queryKey: key });
    },
  });
  const [cutoff, setCutoff] = useState(() => Date.now());
  const cards = query.isError
    ? []
    : (query.data?.cards ?? []).filter(
        (item) => Date.parse(item.deadline) > cutoff,
      );
  const count = cards.length;
  const index = position % Math.max(1, count);
  const card = cards[index];
  const revision = card && JSON.stringify([card.ref, card.version]);
  if (opened !== undefined && opened !== revision) setOpened(undefined);
  const running =
    info &&
    count > 1 &&
    seconds > 0 &&
    !hover &&
    !focused &&
    !opened &&
    !command.isPending;
  const refetch = query.refetch;
  useEffect(() => {
    if (!running || !card) return;
    let cancelled = false;
    let waiting = false;
    const id = window.setInterval(() => {
      if (waiting) return;
      waiting = true;
      void refetch({ cancelRefetch: false }).then((result) => {
        waiting = false;
        if (cancelled || !result.isSuccess) return;
        const fresh = result.data.cards;
        const current = fresh.findIndex(
          (item) => item.ref === card.ref && item.version === card.version,
        );
        if (current >= 0 && fresh.length > 1)
          setPosition((current + 1) % fresh.length);
      });
    }, seconds * 1000);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [card, running, seconds, refetch]);
  const deadline = Math.min(...cards.map((c) => Date.parse(c.deadline)));
  useEffect(() => {
    if (!Number.isFinite(deadline)) return;
    let id: number;
    const schedule = () => {
      const remaining = deadline - Date.now();
      if (remaining > 0) {
        id = window.setTimeout(schedule, Math.min(2147483647, remaining));
        return;
      }
      setCutoff(Date.now());
      void refetch();
    };
    id = window.setTimeout(
      schedule,
      Math.max(0, Math.min(2147483647, deadline - Date.now())),
    );
    return () => window.clearTimeout(id);
  }, [deadline, refetch]);
  if (query.isError)
    return (
      <button type="button" onClick={() => void refetch()}>
        {l.retry}
      </button>
    );
  if (query.isPending || (query.isFetching && !card))
    return <p role="status">{l.loading}</p>;
  if (!card) return <p>{info ? l.emptyIdeas : l.emptyPlans}</p>;
  const page = query.data;
  const change = (
    action: 'later' | 'dismiss' | 'off',
    local_until?: string,
  ) => {
    const signal = lifetime();
    if (signal.aborted) return;
    const send = (payload: SuggestionAction) =>
      command.mutate({ action: payload, signal });
    if (action === 'off')
      send({
        topic,
        version: page.version,
        policy_ref: page.policy_ref,
        origins: [],
      });
    else
      send({
        topic,
        ref: card.ref,
        version: card.version,
        action,
        ...(local_until ? { local_until } : {}),
      });
  };
  return (
    <div
      className="idea-content"
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
      onFocus={() => setFocused(true)}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget))
          setFocused(false);
      }}
    >
      <button
        className="idea-main"
        type="button"
        key={card.ref}
        onClick={() => {
          command.reset();
          void refetch().then((refreshed) => {
            if (
              refreshed.isSuccess &&
              refreshed.data.cards[index]?.ref === card.ref &&
              refreshed.data.cards[index]?.version === card.version
            )
              setOpened(revision);
          });
        }}
      >
        <strong>{card.title ?? l.plan}</strong>
        <span>
          {card.detail ??
            (card.windows[0]
              ? stamp(card.windows[0].start, card.zone)
              : l.reason)}
        </span>
      </button>
      {count > 1 && (
        <div className="idea-controls">
          <button
            type="button"
            aria-label={l.previous}
            onClick={() =>
              void refetch().then((result) => {
                if (result.isSuccess) setPosition((index + count - 1) % count);
              })
            }
          >
            ‹
          </button>
          <span>
            {index + 1} / {count}
          </span>
          <button
            type="button"
            aria-label={l.next}
            onClick={() =>
              void refetch().then((result) => {
                if (result.isSuccess) setPosition((index + 1) % count);
              })
            }
          >
            ›
          </button>
        </div>
      )}
      {opened === revision && (
        <Details
          card={card}
          close={() => setOpened(undefined)}
          busy={command.isPending}
          change={change}
          issue={command.error?.message}
        />
      )}
    </div>
  );
}

export function Suggestions({
  session,
}: {
  session: SuggestionSession | undefined;
}) {
  const { l, header } = useLabels();
  return (
    <>
      {(['courses', 'interests'] as const).map((topic) => {
        const info = topic === 'interests';
        const name = info ? 'for-you' : 'highlight';
        const label = info ? header.forYou : header.highlight;
        return (
          <article
            key={topic}
            className={'home-orientation-' + name + ' home-ideas'}
            data-home-orientation={name}
            aria-label={label}
          >
            <div className="home-orientation-kicker-row">
              <span>{label}</span>
            </div>
            {session ? (
              <Feed
                key={session.account_ref + ':' + session.auth_session_ref}
                session={session}
                topic={topic}
              />
            ) : (
              <p>{info ? l.emptyIdeas : l.emptyPlans}</p>
            )}
          </article>
        );
      })}
    </>
  );
}
