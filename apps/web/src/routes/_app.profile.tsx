import { createFileRoute, redirect } from '@tanstack/react-router';
export const Route = createFileRoute('/_app/profile')({
  beforeLoad: () => {
    return redirect({
      to: '/home',
      search: { settings: 'profile' },
      replace: true,
    });
  },
});
