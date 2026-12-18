import { useQuery } from '@tanstack/react-query';
import {
  webAuthRemote,
  WebAuthRemoteError,
  ProfileUpdate,
} from '../../../platform/auth/web-auth-remote';
import { useAuthSessionQuery } from './auth-session';

export const settingsKey = ['auth', 'account-settings'] as const;

export function useAccountSettings() {
  const { data: session } = useAuthSessionQuery();
  const account = session?.authenticated ? session.account_ref : undefined;
  return useQuery({
    queryKey: [
      ...settingsKey,
      account,
      session?.authenticated ? session.auth_session_ref : null,
    ],
    enabled: !!account,
    queryFn: async ({ signal }) => {
      const data = await webAuthRemote.getSettings(signal);
      if (data.account_ref !== account) throw new Error('Session changed');
      return data;
    },
    retry: false,
    staleTime: 30000,
    gcTime: 0,
  });
}

export type { WebAuthenticatedSession } from '../../../platform/auth/web-auth-remote';
export type AccountSettingsView = Awaited<
  ReturnType<typeof webAuthRemote.getSettings>
>;
export type DisplayPreferences = AccountSettingsView['preferences'];
export type CurrentProfile = Awaited<
  ReturnType<typeof webAuthRemote.getProfile>
>;
export const profileUpdateSchema = ProfileUpdate;
export const accountActions = {
  listSessions: (signal: AbortSignal) => webAuthRemote.listSessions(signal),
  revokeOthers: (csrf: string) => webAuthRemote.revokeOthers(csrf),
  async exportProfile(account: string) {
    const profile = await webAuthRemote.getProfile();
    const settings = await webAuthRemote.getSettings();
    if (settings.account_ref !== account) throw new Error('Session changed');
    return { profile, preferences: settings.preferences };
  },
  offerProfile: (...args: Parameters<typeof webAuthRemote.offerProfile>) =>
    webAuthRemote.offerProfile(...args),
  getProfile: (...args: Parameters<typeof webAuthRemote.getProfile>) =>
    webAuthRemote.getProfile(...args),
  saveProfile: (...args: Parameters<typeof webAuthRemote.saveProfile>) =>
    webAuthRemote.saveProfile(...args),
  savePreferences: (
    ...args: Parameters<typeof webAuthRemote.savePreferences>
  ) => webAuthRemote.savePreferences(...args),
};
export function settingsFailureStatus(reason: unknown) {
  return reason instanceof WebAuthRemoteError &&
    reason.failure.kind === 'server_problem'
    ? reason.failure.status
    : null;
}
