import type { Page } from '@playwright/test';

// Observe browser traffic only. Independent API probes can still verify 404.
export function trackDeletedSubjectReads(
  page: Page,
  kind: 'activities' | 'events',
  ref: string,
) {
  const subject = `/api/v1/temporal/${kind}/${ref}`;
  const command =
    kind === 'events' ? `/api/v1/temporal/hard-deletion/${ref}` : subject;
  const reads: string[] = [];
  let confirmed = false;
  page.on('response', (response) => {
    if (
      response.request().method() === 'DELETE' &&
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
