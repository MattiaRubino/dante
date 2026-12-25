import type { MascotScene } from './mascot-scene';

/** A tab left in the background must not make Dante jump ahead on return. */
const MAX_STEP_SECONDS = 0.1;

export type MascotDriver = Readonly<{
  resize: (scene: MascotScene, width: number, height: number) => void;
  advance: (scene: MascotScene, elapsedSeconds: number) => void;
}>;

type MountOptions = Readonly<{
  host: HTMLElement;
  modelUrl: string;
  driver: MascotDriver;
  /** False until the first frame is on screen, and again if 3D is lost. */
  onLiveChange: (live: boolean) => void;
}>;

/**
 * Loads the 3D code and model the first time the host is on screen, then draws
 * only while it stays there. Without 3D support nothing happens and the still
 * picture remains.
 */
export function mountMascot({
  host,
  modelUrl,
  driver,
  onLiveChange,
}: MountOptions): () => void {
  if (
    typeof window.WebGL2RenderingContext === 'undefined' ||
    typeof IntersectionObserver === 'undefined' ||
    typeof ResizeObserver === 'undefined'
  ) {
    return () => undefined;
  }

  const abort = new AbortController();
  const canvas = document.createElement('canvas');
  let scene: MascotScene | null = null;
  let requested = false;
  let visible = false;
  let raf = 0;
  let previous: number | null = null;

  const draw = (timestamp: number) => {
    if (!scene) {
      return;
    }
    const elapsed =
      previous === null
        ? 0
        : Math.min(MAX_STEP_SECONDS, (timestamp - previous) / 1000);
    previous = timestamp;
    driver.advance(scene, elapsed);
    scene.render();
    raf = window.requestAnimationFrame(draw);
  };
  const pause = () => {
    window.cancelAnimationFrame(raf);
    previous = null;
  };
  const resume = () => {
    pause();
    if (scene && visible) {
      raf = window.requestAnimationFrame(draw);
    }
  };
  const fit = () => {
    if (scene && host.clientWidth > 0 && host.clientHeight > 0) {
      driver.resize(scene, host.clientWidth, host.clientHeight);
      // Resizing clears the canvas: redraw now, before the browser paints.
      driver.advance(scene, 0);
      scene.render();
    }
  };
  const release = () => {
    pause();
    resizeObserver.disconnect();
    scene?.dispose();
    scene = null;
    canvas.remove();
  };
  const onContextLost = () => {
    if (scene) {
      release();
      onLiveChange(false);
    }
  };

  const load = async () => {
    try {
      const { createMascotScene } = await import('./mascot-scene');
      abort.signal.throwIfAborted();
      scene = await createMascotScene(canvas, modelUrl, abort.signal);
      abort.signal.throwIfAborted();
      canvas.addEventListener('webglcontextlost', onContextLost);
      host.append(canvas);
      resizeObserver.observe(host);
      fit();
      onLiveChange(true);
      resume();
    } catch {
      // Decorative: the still picture stays in place of the 3D model.
      release();
    }
  };

  const resizeObserver = new ResizeObserver(fit);
  const visibilityObserver = new IntersectionObserver((entries) => {
    visible = entries.at(-1)?.isIntersecting ?? false;
    if (visible && !requested) {
      requested = true;
      void load();
    }
    resume();
  });
  visibilityObserver.observe(host);

  return () => {
    abort.abort();
    visibilityObserver.disconnect();
    canvas.removeEventListener('webglcontextlost', onContextLost);
    release();
  };
}
