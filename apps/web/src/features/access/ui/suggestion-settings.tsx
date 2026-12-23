import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import type { SuggestionSubject } from '@dante/api-client';
import {
  changeInterval,
  intervalSeconds,
  suggestionKey,
  suggestionsApi,
  type SuggestionSession,
} from '../../../platform/api/web-suggestions-remote';

type Props = {
  session: SuggestionSession;
  onBusy: (busy: boolean) => void;
  onSaved: () => void;
};
function useLabels() {
  return useTranslation('common').t(($) => $.common.home.suggestions, {
    returnObjects: true,
  });
}

function Topic({
  topic,
  session,
  onBusy,
  onSaved,
}: { topic: SuggestionSubject } & Props) {
  const l = useLabels();
  const api = suggestionsApi(session.csrf_token);
  const key = suggestionKey(session, topic);
  const client = useQueryClient();
  const query = useQuery({
    queryKey: [...key, 'preferences'],
    queryFn: ({ signal }) => api.read(topic, 'preferences', signal),
    retry: false,
    gcTime: 0,
  });
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const data = query.data;
  const labels = {
    visit: l.allowVisit,
    review: l.allowReview,
    discovery: l.allowDiscovery,
  };
  async function toggle(origin: keyof typeof labels) {
    if (!data || busy) return;
    setFailed(false);
    setBusy(true);
    onBusy(true);
    try {
      const origins = data.origins.includes(origin)
        ? data.origins.filter((o) => o !== origin)
        : [...data.origins, origin];
      await api.change({
        topic,
        version: data.version,
        policy_ref: data.policy_ref,
        origins,
      });
      onSaved();
    } catch {
      setFailed(true);
    } finally {
      await client.invalidateQueries({ queryKey: key });
      setBusy(false);
      onBusy(false);
    }
  }
  return (
    <fieldset disabled={busy || query.isFetching}>
      <legend>{l[topic]}</legend>
      {failed && <p role="alert">{l.error}</p>}
      {query.isError ? (
        <button type="button" onClick={() => void query.refetch()}>
          {l.retry}
        </button>
      ) : !data ? (
        <p>{l.loading}</p>
      ) : data.available.length === 0 ? (
        <p>{l.noSources}</p>
      ) : (
        data.available.map((origin) => (
          <label key={origin}>
            <input
              type="checkbox"
              checked={data.origins.includes(origin)}
              onChange={() => void toggle(origin)}
            />
            {labels[origin]}
          </label>
        ))
      )}
    </fieldset>
  );
}

export function SuggestionSettings(
  props: Props & { onDirty: (value: boolean) => void },
) {
  const l = useLabels();
  const account = props.session.account_ref;
  const [enabled, setEnabled] = useState(() => intervalSeconds(account) > 0);
  const [seconds, setSeconds] = useState(() =>
    String(intervalSeconds(account) || 10),
  );
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [dirty, setDirty] = useState(false);
  const mark = (value: boolean) => {
    setDirty(value);
    props.onDirty(value);
  };
  return (
    <div className="idea-settings">
      <p>{l.help}</p>
      <fieldset disabled={busy || dirty}>
        {(['interests', 'courses'] as const).map((topic) => (
          <Topic
            key={topic}
            {...props}
            topic={topic}
            onBusy={(v) => {
              props.onBusy(v);
              setBusy(v);
            }}
          />
        ))}
      </fieldset>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          try {
            changeInterval(account, enabled ? Number(seconds) : 0);
            setFailed(false);
            mark(false);
            props.onSaved();
          } catch {
            setFailed(true);
          }
        }}
      >
        <fieldset disabled={busy}>
          <label>
            <input
              type="checkbox"
              checked={enabled}
              onChange={(event) => {
                setEnabled(event.currentTarget.checked);
                mark(true);
              }}
            />
            {l.automatic}
          </label>
          <label>
            {l.seconds}
            <input
              type="number"
              step={1}
              min={1}
              max={2147483}
              disabled={!enabled}
              required
              value={seconds}
              onChange={(event) => {
                setSeconds(event.currentTarget.value);
                mark(true);
              }}
            />
          </label>
          <p>{l.device}</p>
          {failed && <p role="alert">{l.error}</p>}
          <button type="submit" disabled={!dirty}>
            {l.save}
          </button>
        </fieldset>
      </form>
    </div>
  );
}
