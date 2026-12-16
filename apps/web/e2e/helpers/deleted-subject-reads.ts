import type { Page } from '@playwright/test';

// Observe browser traffic only. Independent API probes can still verify 404.
export function trackDeletedSubjectReads(
  page: Page,
  kind: 'activities' | 'events',
  ref: string,
  operation: 'delete' | 'recurring-delete' | 'move-to-vault' = 'delete',
) {
  const subject = `/api/v1/temporal/${kind}/${ref}`;
  const deletion =
    kind === 'events' || operation === 'recurring-delete'
      ? `/api/v1/temporal/hard-deletion/${ref}`
      : subject;
  const move = operation === 'move-to-vault';
  const command = move ? `/api/v1/temporal/drafts/move/${ref}` : deletion;
  const reads: string[] = [];
  let confirmed = false;
  page.on('response', (response) => {
    if (
      response.request().method() === (move ? 'POST' : 'DELETE') &&
      new URL(response.url()).pathname === command &&
      response.status() === 200
    ) {
      confirmed = true;
    }
  });
  page.on('request', (request) => {
    if (!confirmed || request.method() !== 'GET') return;
    const path = new URL(request.url()).pathname;
    if (path === subject || path.startsWith(subject + '/')) reads.push(path);
  });
  return () => ({ confirmed, reads });
}
