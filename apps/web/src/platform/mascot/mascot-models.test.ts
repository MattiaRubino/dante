import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

import { DAY_CLIPS, DAY_FPS } from './mascot-day';

type GltfDocument = {
  animations: { name: string; samplers: { input: number }[] }[];
  accessors: { max?: number[] }[];
  scenes: {
    extras: { shadows: Record<string, Record<string, number[]>> };
  }[];
};

function readModel(name: string): GltfDocument {
  const file = readFileSync(
    join(process.cwd(), 'src/platform/mascot/assets', name),
  );
  expect(file.toString('latin1', 0, 4)).toBe('glTF');
  const length = file.readUInt32LE(12);
  return JSON.parse(file.toString('utf8', 20, 20 + length)) as GltfDocument;
}

function clipSeconds(model: GltfDocument, name: string): number {
  const clip = model.animations.find((animation) => animation.name === name);
  return Math.max(
    0,
    ...(clip?.samplers ?? []).map(
      ({ input }) => model.accessors[input]?.max?.[0] ?? 0,
    ),
  );
}

describe('Dante models', () => {
  const day = readModel('dante-day.glb');
  const crossing = readModel('dante-crossing.glb');

  it.each(Object.entries(DAY_CLIPS))(
    'contains the whole clip %s of the day and its shadows',
    (clip, { frames }) => {
      expect(clipSeconds(day, clip)).toBeCloseTo(frames / DAY_FPS, 3);
      const shadows = Object.values(day.scenes[0]?.extras.shadows[clip] ?? {});
      expect(shadows).toHaveLength(5);
      for (const track of shadows) {
        expect(track).toHaveLength(frames + 1);
      }
    },
  );

  it('contains nothing that Dante is never sent to do', () => {
    expect(day.animations.map(({ name }) => name).sort()).toEqual(
      Object.keys(DAY_CLIPS).sort(),
    );
  });

  it.each([
    ['sequence', 471 / 30],
    ['turn_to_left', 4],
    ['turn_to_right', 4],
  ])('contains the crossing clip %s', (clip, seconds) => {
    expect(clipSeconds(crossing, clip)).toBeCloseTo(seconds, 3);
    expect(
      Object.keys(crossing.scenes[0]?.extras.shadows[clip] ?? {}),
    ).toHaveLength(5);
  });
});
