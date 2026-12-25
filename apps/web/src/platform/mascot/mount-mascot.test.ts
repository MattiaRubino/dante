import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { MascotScene } from './mascot-scene';
import { mountMascot } from './mount-mascot';

const createMascotScene = vi.hoisted(() => vi.fn());
vi.mock('./mascot-scene', () => ({ createMascotScene }));

type Listener = (entries: { isIntersecting: boolean }[]) => void;

let showHost: (visible: boolean) => void;
let frames: Map<number, FrameRequestCallback>;
let scene: MascotScene;
let host: HTMLElement;

function nextFrame(timestamp: number) {
  const pending = [...frames.values()];
  frames.clear();
  pending.forEach((frame) => frame(timestamp));
}

function mount() {
  const advance = vi.fn();
  const onLiveChange = vi.fn();
  const unmount = mountMascot({
    host,
    modelUrl: '/dante.glb',
    driver: { resize: vi.fn(), advance },
    onLiveChange,
  });
  return { advance, onLiveChange, unmount };
}

beforeEach(() => {
  frames = new Map();
  let id = 0;
  vi.stubGlobal('WebGL2RenderingContext', class {});
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      constructor(listener: Listener) {
        showHost = (isIntersecting) => listener([{ isIntersecting }]);
      }
      observe() {}
      disconnect() {}
    },
  );
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      disconnect() {}
    },
  );
  vi.spyOn(window, 'requestAnimationFrame').mockImplementation((frame) => {
    id += 1;
    frames.set(id, frame);
    return id;
  });
  vi.spyOn(window, 'cancelAnimationFrame').mockImplementation((frame) => {
    frames.delete(frame);
  });
  scene = {
    resize: vi.fn(),
    setPose: vi.fn(),
    setBlend: vi.fn(),
    setSize: vi.fn(),
    setPlacement: vi.fn(),
    setView: vi.fn(),
    render: vi.fn(),
    dispose: vi.fn(),
  };
  createMascotScene.mockReset().mockResolvedValue(scene);
  host = document.createElement('div');
  Object.defineProperties(host, {
    clientWidth: { value: 90 },
    clientHeight: { value: 80 },
  });
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('mounting Dante', () => {
  it('loads the model only once the host is on screen', async () => {
    const { onLiveChange } = mount();
    showHost(false);
    expect(createMascotScene).not.toHaveBeenCalled();

    showHost(true);
    await vi.waitFor(() => expect(onLiveChange).toHaveBeenCalledWith(true));
    expect(host.querySelector('canvas')).not.toBeNull();

    showHost(false);
    showHost(true);
    expect(createMascotScene).toHaveBeenCalledTimes(1);
  });

  it('stops drawing off screen and resumes without jumping ahead', async () => {
    const { advance, onLiveChange } = mount();
    showHost(true);
    await vi.waitFor(() => expect(onLiveChange).toHaveBeenCalledWith(true));
    nextFrame(1000);
    nextFrame(1020);
    expect(advance).toHaveBeenLastCalledWith(scene, 0.02);

    showHost(false);
    expect(frames.size).toBe(0);

    showHost(true);
    nextFrame(60_000);
    expect(advance).toHaveBeenLastCalledWith(scene, 0);
    nextFrame(90_000);
    expect(advance).toHaveBeenLastCalledWith(scene, 0.1);
  });

  it('keeps the still picture when the model cannot be loaded', async () => {
    createMascotScene.mockRejectedValue(new Error('offline'));
    const { onLiveChange } = mount();
    showHost(true);
    await vi.waitFor(() => expect(createMascotScene).toHaveBeenCalled());
    await Promise.resolve();

    expect(onLiveChange).not.toHaveBeenCalled();
    expect(host.querySelector('canvas')).toBeNull();
    expect(frames.size).toBe(0);
  });

  it('returns to the still picture when the browser drops the 3D context', async () => {
    const { onLiveChange } = mount();
    showHost(true);
    await vi.waitFor(() => expect(onLiveChange).toHaveBeenCalledWith(true));
    host.querySelector('canvas')?.dispatchEvent(new Event('webglcontextlost'));

    expect(onLiveChange).toHaveBeenLastCalledWith(false);
    expect(host.querySelector('canvas')).toBeNull();
    expect(frames.size).toBe(0);
  });

  it('frees a model that arrives after the page was left', async () => {
    let deliver: (value: MascotScene) => void = () => undefined;
    createMascotScene.mockReturnValue(
      new Promise<MascotScene>((resolve) => {
        deliver = resolve;
      }),
    );
    const { onLiveChange, unmount } = mount();
    showHost(true);
    await vi.waitFor(() => expect(createMascotScene).toHaveBeenCalled());
    unmount();
    deliver(scene);

    await vi.waitFor(() => expect(scene.dispose).toHaveBeenCalledTimes(1));
    expect(onLiveChange).not.toHaveBeenCalled();
    expect(host.querySelector('canvas')).toBeNull();
  });

  it('does nothing without 3D support', () => {
    vi.stubGlobal('WebGL2RenderingContext', undefined);
    const { onLiveChange, unmount } = mount();
    expect(createMascotScene).not.toHaveBeenCalled();
    expect(onLiveChange).not.toHaveBeenCalled();
    expect(unmount).not.toThrow();
  });
});
