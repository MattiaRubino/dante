import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useSuggestionLifetime } from '../../../platform/api/use-suggestion-lifetime';
import {
  suggestionKey,
  suggestionsApi,
  type SuggestionSession,
  type SuggestionSubject,
} from '../../../platform/api/web-suggestions-remote';

export {
  changeInterval,
  intervalSeconds,
  type SuggestionSession,
  type SuggestionSubject,
} from '../../../platform/api/web-suggestions-remote';

export function useSuggestionPreferences(
  session: SuggestionSession,
  topic: SuggestionSubject,
) {
  const api = suggestionsApi(session.csrf_token);
  const key = suggestionKey(session, topic);
  const lifetime = useSuggestionLifetime(session);
  const client = useQueryClient();
  const query = useQuery({
    queryKey: [...key, 'preferences'],
    queryFn: ({ signal }) => api.read(topic, 'preferences', signal),
    retry: false,
    gcTime: 0,
  });
  return {
    query,
    lifetime,
    change: api.change,
    refresh: () => client.invalidateQueries({ queryKey: key }),
  };
}
