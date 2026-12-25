import { cleanup, render } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { DayRibbon } from './day-ribbon';

// jsdom has no layout: the ribbon keeps its default width.
const RIBBON_WIDTH = 900;

function dantePosition(progress: number | null): number | null {
  const { container } = render(
    <DayRibbon progress={progress} nowLabel="10:00" routeLabel="Giornata" />,
  );
  const dante = container.querySelector<HTMLElement>('.dante-mascot');
  const left = dante ? Number.parseFloat(dante.style.left) : null;
  cleanup();
  return left;
}

beforeEach(() => {
  vi.stubGlobal(
    'matchMedia',
    vi.fn(() => ({
      matches: true,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    })),
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('Dante on the day ribbon', () => {
  it('stands at the current time of day', () => {
    expect(dantePosition(0.25)).toBeCloseTo(RIBBON_WIDTH * 0.25, 1);
    expect(dantePosition(0.5)).toBeCloseTo(RIBBON_WIDTH * 0.5, 1);
    expect(dantePosition(0.75)).toBeCloseTo(RIBBON_WIDTH * 0.75, 1);
  });

  it('stays whole at the beginning and at the end of the day', () => {
    expect(dantePosition(0)).toBeCloseTo(34, 1);
    expect(dantePosition(1)).toBeCloseTo(RIBBON_WIDTH - 34, 1);
  });

  it('is absent when the ribbon has no current time', () => {
    expect(dantePosition(null)).toBeNull();
  });

  it('shows a decorative still picture when motion is reduced', () => {
    const { container, getByRole } = render(
      <DayRibbon progress={0.5} nowLabel="12:00" routeLabel="Giornata" />,
    );
    const dante = container.querySelector('.dante-mascot');
    expect(dante?.getAttribute('aria-hidden')).toBe('true');
    expect(dante?.querySelector('img')?.hidden).toBe(false);
    expect(dante?.querySelector('canvas')).toBeNull();
    expect(getByRole('img', { name: 'Giornata · 12:00' })).toBeTruthy();
  });
});
