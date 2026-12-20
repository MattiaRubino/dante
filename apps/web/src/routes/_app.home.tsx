import { DisplayContext } from '../platform/display-preferences';
import {
  FirstProfilePanel,
  useAccountSettings,
  AccountSettingsDialog,
  useAuthSessionQuery,
} from '../features/access';
import { createFileRoute, Navigate } from '@tanstack/react-router';

import { HomePage, type HomeWorldOpenIntent } from '../features/home';
import {
  HOME_PROTOTYPE_IDENTITY_FIXTURE,
  normalizeHomeDateSearch,
} from '../features/home/route-contract';
import {
  primeWorldFocusEntry,
  resolveWorldFocusWorldByLabel,
} from '../features/world-focus';

type HomeSearch = Readonly<{
  date?: string;
  settings?: 'general' | 'profile';
}>;

function createHomeSearch(date: string | undefined): HomeSearch {
  return date === undefined ? {} : { date };
}

export const Route = createFileRoute('/_app/home')({
  validateSearch: (search: Record<string, unknown>): HomeSearch => ({
    ...createHomeSearch(normalizeHomeDateSearch(search.date)),
    ...(search.settings === 'profile' || search.settings === 'general'
      ? { settings: search.settings }
      : {}),
  }),
  component: HomeRoute,
});

function HomeRoute() {
  const session = useAuthSessionQuery();
  const settings = useAccountSettings();
  const search = Route.useSearch();
  const navigate = Route.useNavigate();

  const onViewedDateChange = (isoDate: string | undefined) => {
    void navigate({
      search: createHomeSearch(isoDate),
      resetScroll: false,
    });
  };

  const onOpenWorldFocus = (intent: HomeWorldOpenIntent) => {
    const world = resolveWorldFocusWorldByLabel(intent.label);
    if (world === undefined) {
      return;
    }

    primeWorldFocusEntry({
      worldId: world.id,
      source: 'home',
      origin: intent.origin,
    });

    void navigate({
      to: '/worlds/$worldId',
      params: { worldId: world.id },
      resetScroll: false,
    });
  };

  const user = session.data;
  if (import.meta.env.MODE !== 'test' && !user?.authenticated) {
    return session.isPending ? null : <Navigate to="/" replace />;
  }
  return (
    <>
      <DisplayContext.Provider value={settings.data?.preferences}>
        <HomePage
          chatSession={user?.authenticated ? user : undefined}
          viewedDateIso={search.date}
          preferredName={
            user?.authenticated
              ? undefined
              : HOME_PROTOTYPE_IDENTITY_FIXTURE.preferredName
          }
          onViewedDateChange={onViewedDateChange}
          onOpenWorldFocus={onOpenWorldFocus}
        />
      </DisplayContext.Provider>
      {user?.authenticated && search.settings && (
        <AccountSettingsDialog
          key={user.account_ref}
          initial={search.settings}
          session={user}
          onClose={() =>
            void navigate({
              search: createHomeSearch(search.date),
              replace: true,
              resetScroll: false,
            })
          }
        />
      )}
      {user?.authenticated && !search.settings && (
        <FirstProfilePanel
          key={user.auth_session_ref}
          onSaved={() => void settings.refetch()}
          csrfToken={user.csrf_token}
        />
      )}
    </>
  );
}
