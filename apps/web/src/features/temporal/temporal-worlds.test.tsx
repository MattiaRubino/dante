import { afterEach, expect, it, vi } from 'vitest';
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import { useState } from 'react';
import {
  CreateWorlds,
  InspectorWorlds,
  TemporalWorlds,
  useWorldLinks,
} from './temporal-worlds';
const items = Array.from({ length: 100 }, (_, i) => ({
  id: String(i),
  name: i < 2 ? 'Corsa' : 'Percorso ' + i,
  color: '#57e0d2',
  icon: 'run',
}));
function Draft({ initial = [] }: { initial?: readonly string[] }) {
  const [ids, set] = useState(initial);
  return (
    <>
      <CreateWorlds ids={ids} onChange={set} />
      <output>{ids.join(',')}</output>
    </>
  );
}
function Edit({ subject }: { subject: string }) {
  const links = useWorldLinks('activity', subject);
  return (
    <>
      <TemporalWorlds links={links} />
      <output>{JSON.stringify(links.change)}</output>
    </>
  );
}
function mock(selected: string[] = [], options = items) {
  const get = vi.fn(async () => Response.json({ items: options, selected }));
  vi.stubGlobal('fetch', get);
  return get;
}
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it('keeps homonyms distinct, searches and removes by identity and clears only the popup on Escape', async () => {
  mock();
  render(<Draft />);
  const input = screen.getByRole('combobox');
  fireEvent.change(input, { target: { value: 'cOrSa' } });
  const matches = await screen.findAllByRole('option');
  expect(matches).toHaveLength(2);
  fireEvent.keyDown(input, { key: 'ArrowDown' });
  fireEvent.keyDown(input, { key: 'Enter' });
  expect(screen.getByRole('status').textContent).toBe('1');
  fireEvent.click(matches[0]!);
  fireEvent.click(screen.getByRole('button', { name: 'Selezionati (2)' }));
  fireEvent.click(screen.getAllByRole('option')[0]!);
  fireEvent.keyDown(input, { key: 'Escape' });
  expect(screen.queryByRole('listbox')).toBeNull();
  expect(screen.getByRole('status').textContent).toBe('1');
  fireEvent.click(screen.getByRole('button', { name: 'Scollega Corsa' }));
  expect(screen.getByRole('status').textContent).toBe('');
});
it('disables only additions at 99 and allows a replacement', async () => {
  mock();
  render(<Draft initial={items.slice(0, 99).map((w) => w.id)} />);
  const input = screen.getByRole('combobox');
  fireEvent.change(input, { target: { value: 'Percorso 99' } });
  expect(
    ((await screen.findByRole('option')) as HTMLButtonElement).disabled,
  ).toBe(true);
  fireEvent.click(screen.getByRole('button', { name: 'Scollega Percorso 60' }));
  fireEvent.click(screen.getByRole('option'));
  const ids = screen.getByRole('status').textContent?.split(',');
  expect(ids).toHaveLength(99);
  expect(ids?.at(-1)).toBe('99');
  expect(ids).not.toContain('60');
});
it('distinguishes unchanged membership from clearing the last inherited world', async () => {
  mock(['1']);
  render(<Edit subject="a" />);
  fireEvent.click(
    await screen.findByRole('button', { name: 'Scollega Corsa' }),
  );
  expect(screen.getByRole('status').textContent).toBe(
    '{"expected":["1"],"refs":[]}',
  );
  fireEvent.focus(screen.getByRole('combobox'));
  fireEvent.click(screen.getAllByRole('option')[1]!);
  expect(screen.getByRole('status').textContent).toBe('null');
});
it('keeps missing draft references removable and reports an empty personal catalog', async () => {
  mock([], []);
  render(<Draft initial={['deleted']} />);
  fireEvent.click(
    await screen.findByRole('button', {
      name: 'Scollega Mondo non disponibile',
    }),
  );
  fireEvent.focus(screen.getByRole('combobox'));
  expect(screen.getByText('Non hai ancora creato Mondi')).toBeTruthy();
  expect(screen.getByRole('status').textContent).toBe('');
});
it('shows only effective links in the inspector and forgets the previous subject', async () => {
  const get = mock(['2']);
  const view = render(<InspectorWorlds kind="event" subject="a" />);
  expect(
    await screen.findByText('Percorso 2', {
      selector: '.tw-tags:not(.tw-measure) .tw-name span',
    }),
  ).toBeTruthy();
  expect(screen.queryByRole('combobox')).toBeNull();
  expect(screen.queryByRole('button', { name: /Scollega/ })).toBeNull();
  get.mockResolvedValueOnce(Response.json({ items, selected: [] }));
  view.rerender(<InspectorWorlds kind="event" subject="b" />);
  await waitFor(() => expect(get).toHaveBeenCalledTimes(2));
  expect(screen.queryByRole('region', { name: 'Mondi' })).toBeNull();
});
it('discards late responses and never turns a network failure into a deletion', async () => {
  let finish!: (response: Response) => void;
  const first = new Promise<Response>((resolve) => {
    finish = resolve;
  });
  const get = mock(['3']);
  get
    .mockReturnValueOnce(first)
    .mockResolvedValueOnce(new Response(null, { status: 503 }));
  const ui = render(<Edit subject="a" />);
  ui.rerender(<Edit subject="b" />);
  fireEvent.click(await screen.findByRole('button', { name: /Riprova/ }));
  await screen.findByRole('button', { name: 'Scollega Percorso 3' });
  finish(Response.json({ items, selected: ['2'] }));
  await first;
  expect(screen.getByRole('status').textContent).toBe('null');
  expect(
    screen.queryByRole('button', { name: 'Scollega Percorso 2' }),
  ).toBeNull();
});
