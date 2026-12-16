import { createFileRoute } from '@tanstack/react-router';
import { useEffect, useState } from 'react';

import { AppShell } from '../app-shell';
import { observeLogout } from '../platform/auth/logout-notice';

export const Route = createFileRoute('/_app')({
  component: AppRoute,
});

function AppRoute() {
  const [signedOut, setSignedOut] = useState(false);
  useEffect(
    () =>
      observeLogout(() => {
        // Drop mounted editors and leave their request/cache lifetime behind.
        setSignedOut(true);
        window.location.replace('/');
      }),
    [],
  );
  return signedOut ? null : <AppShell />;
}
