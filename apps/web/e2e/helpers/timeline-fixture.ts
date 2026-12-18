import { expect, test as base } from '@playwright/test';

const emptyLists = new Set([
  '/api/v1/temporal/drafts',
  '/api/v1/temporal/home/objective-work',
  '/api/v1/temporal/life-areas',
  '/api/v1/temporal/life-area-assignments',
  '/api/v1/temporal/life-area-assignments/unassigned',
  '/api/v1/temporal/tags',
  '/api/v1/temporal/tags/assignments',
  '/api/v1/temporal/routines',
]);

// Only the non-auth Timeline suite uses this synthetic Home. Keep accidental
// API calls visible instead of depending on a server on the developer's port.
export const test = base.extend({
  page: async ({ page, baseURL }, use) => {
    const unexpected: string[] = [];
    await page.route('**/api/v1/**', async (route) => {
      const request = route.request();
      const { origin, pathname } = new URL(request.url());
      if (
        baseURL &&
        origin === new URL(baseURL).origin &&
        request.method() === 'GET'
      ) {
        if (pathname === '/api/v1/auth/session')
          return route.fulfill({ json: { authenticated: false } });
        if (emptyLists.has(pathname)) return route.fulfill({ json: [] });
        if (pathname === '/api/v1/temporal/resolution-queue')
          return route.fulfill({ json: { items: [], count: 0 } });
      }
      unexpected.push(`${request.method()} ${pathname}`);
      await route.abort();
    });
    page.on('response', (response) => {
      if (response.status() >= 400) {
        unexpected.push(
          `${response.status()} ${new URL(response.url()).pathname}`,
        );
      }
    });
    await use(page);
    expect(
      unexpected,
      'Timeline fixture HTTP failures or unexpected API calls',
    ).toEqual([]);
  },
});
