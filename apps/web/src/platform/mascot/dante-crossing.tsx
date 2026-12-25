import {
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type PointerEvent,
} from 'react';

import { useReducedMotion } from '../use-reduced-motion';

import danteCrossingModelUrl from './assets/dante-crossing.glb?url';
import danteCrossingStillUrl from './assets/dante-crossing-still.webp?url';
import {
  advanceCrossing,
  CROSSING_MIN_WIDTH,
  crossingRepetitions,
  startCrossing,
} from './mascot-crossing';
import {
  MASCOT_FRAME_GROUND,
  MASCOT_FRAME_HEIGHT,
  MASCOT_FRAME_WIDTH,
  MASCOT_HEIGHT,
} from './mascot-frame';
import { draggedView, returningView, SIDE_VIEW } from './mascot-view';
import { mountMascot } from './mount-mascot';
import './mascot.css';

type Size = Readonly<{ width: number; height: number }>;

type DanteCrossingProps = Readonly<{
  /** Tallest cat allowed, in CSS pixels. It shrinks with the free space. */
  maxHeight: number;
  /** Below this height Dante is left out rather than drawn over the text. */
  minHeight: number;
}>;

/** Dante walking across its box and back. The box bottom is the ground. */
export function DanteCrossing({ maxHeight, minHeight }: DanteCrossingProps) {
  const boxRef = useRef<HTMLDivElement | null>(null);
  const hostRef = useRef<HTMLDivElement | null>(null);
  const viewRef = useRef(SIDE_VIEW);
  const dragRef = useRef<{ x: number; view: number } | null>(null);
  const reducedMotion = useReducedMotion();
  const [size, setSize] = useState<Size>({ width: 0, height: 0 });
  const [live, setLive] = useState(false);

  const scale = Math.min(
    Math.min(maxHeight, size.height) / MASCOT_HEIGHT,
    size.width / CROSSING_MIN_WIDTH,
  );
  const fits = scale * MASCOT_HEIGHT >= minHeight;

  useEffect(() => {
    const box = boxRef.current;
    if (!box || typeof ResizeObserver === 'undefined') {
      return;
    }
    const observer = new ResizeObserver(([entry]) => {
      if (entry) {
        const { width, height } = entry.contentRect;
        setSize({ width, height });
      }
    });
    observer.observe(box);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const host = hostRef.current;
    if (!host || !fits || reducedMotion) {
      return;
    }
    let state = startCrossing(1);
    const unmount = mountMascot({
      host,
      modelUrl: danteCrossingModelUrl,
      onLiveChange: setLive,
      driver: {
        resize(scene, width, height) {
          scene.resize(width, height);
          const repetitions = crossingRepetitions(
            (width / height) * MASCOT_FRAME_HEIGHT,
          );
          if (repetitions !== state.repetitions) {
            state = startCrossing(repetitions);
          }
        },
        advance(scene, seconds) {
          state = advanceCrossing(state, seconds);
          if (!dragRef.current) {
            viewRef.current = returningView(viewRef.current, seconds);
          }
          scene.setView(viewRef.current);
          scene.setPlacement(state.x, state.heading);
          scene.setPose(state.clip, state.seconds);
        },
      },
    });
    return () => {
      unmount();
      setLive(false);
    };
  }, [fits, reducedMotion]);

  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (!live || event.button !== 0) {
      return;
    }
    dragRef.current = { x: event.clientX, view: viewRef.current };
    event.currentTarget.setPointerCapture(event.pointerId);
  };
  const onPointerMove = (event: PointerEvent<HTMLDivElement>) => {
    const drag = dragRef.current;
    if (drag) {
      viewRef.current = draggedView(drag.view, event.clientX - drag.x);
    }
  };
  const onPointerEnd = () => {
    dragRef.current = null;
  };

  const repetitions = crossingRepetitions(size.width / scale);
  const hostStyle: CSSProperties = {
    bottom: -MASCOT_FRAME_GROUND * scale,
    width: '100%',
    height: MASCOT_FRAME_HEIGHT * scale,
  };
  const stillStyle: CSSProperties = {
    left:
      size.width / 2 +
      (startCrossing(repetitions).x - MASCOT_FRAME_WIDTH / 2) * scale,
    width: MASCOT_FRAME_WIDTH * scale,
  };

  return (
    <div ref={boxRef} className="dante-crossing" aria-hidden="true">
      {fits ? (
        <div
          ref={hostRef}
          className="dante-mascot dante-mascot--rotatable"
          style={hostStyle}
          data-live={live}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerEnd}
          onPointerCancel={onPointerEnd}
        >
          <img
            src={danteCrossingStillUrl}
            alt=""
            hidden={live}
            style={stillStyle}
          />
        </div>
      ) : null}
    </div>
  );
}
