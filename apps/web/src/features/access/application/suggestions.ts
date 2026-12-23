import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  type SuggestionAction,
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
  const client = useQueryClient();
  const query = useQuery({
    queryKey: [...key, 'preferences'],
    queryFn: ({ signal }) => api.read(topic, 'preferences', signal),
    retry: false,
    gcTime: 0,
  });
  return {
    query,
    change: (action: SuggestionAction) => api.change(action),
    refresh: () => client.invalidateQueries({ queryKey: key }),
  };
}
