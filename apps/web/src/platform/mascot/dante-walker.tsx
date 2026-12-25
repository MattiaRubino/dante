import { useEffect, useRef, useState, type CSSProperties } from 'react';

import danteDayModelUrl from './assets/dante-day.glb?url';
import danteListeningStillUrl from './assets/dante-listening-still.webp?url';
import danteRibbonStillUrl from './assets/dante-ribbon-still.webp?url';
import {
  createDaySequence,
  DAY_FPS,
  type DayActivity,
  type DaySequence,
} from './mascot-day';
import {
  MASCOT_FRAME_GROUND,
  MASCOT_FRAME_HEIGHT,
  MASCOT_FRAME_WIDTH,
  MASCOT_HEIGHT,
} from './mascot-frame';
import { SIDE_VIEW } from './mascot-view';
import { YARN_RADIUS, yarnAhead, yarnTurn } from './mascot-yarn';
import { mountMascot } from './mount-mascot';
import './mascot.css';

type DanteWalkerProps = Readonly<{
  /** Height of the cat in CSS pixels. */
  height: number;
  /** Where the paws stand, measured from the containing block. */
  left: string;
  bottom: string;
  /** Free ground ahead of the paws in CSS pixels: the yarn rolls off there. */
  roomAhead: number;
  activity: DayActivity;
  /** Dante stops, sits down and nods along until this is false again. */
  listening?: boolean;
  still: boolean;
}>;

/** Dante greets once per opening of the app, not at every visit to the page. */
let hasGreeted = false;

function placeYarn(
  yarn: SVGSVGElement | null,
  frame: number | null,
  scale: number,
  roomAhead: number,
): void {
  if (!yarn) {
    return;
  }
  yarn.style.visibility = frame === null ? 'hidden' : 'visible';
  if (frame === null) {
    return;
  }
  const radius = YARN_RADIUS * scale;
  const ahead = yarnAhead(frame, roomAhead / scale + 1);
  yarn.style.width = `${2 * radius}px`;
  yarn.style.height = `${2 * radius}px`;
  yarn.style.transform = `translate(${ahead * scale - radius}px, 0) rotate(${yarnTurn(ahead)}rad)`;
}

/** Dante moving on the spot. Whoever places it decides where that spot is. */
export function DanteWalker({
  height,
  left,
  bottom,
  roomAhead,
  activity,
  listening = false,
  still,
}: DanteWalkerProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const yarnRef = useRef<SVGSVGElement | null>(null);
  const scale = height / MASCOT_HEIGHT;
  const wishRef = useRef({ activity, listening, scale, roomAhead });
  const [live, setLive] = useState(false);
  const style: CSSProperties = {
    left,
    bottom,
    width: MASCOT_FRAME_WIDTH * scale,
    height: MASCOT_FRAME_HEIGHT * scale,
    transform: `translate(-50%, ${MASCOT_FRAME_GROUND * scale}px)`,
  };

  useEffect(() => {
    wishRef.current = { activity, listening, scale, roomAhead };
  }, [activity, listening, scale, roomAhead]);

  useEffect(() => {
    const host = hostRef.current;
    if (!host || still) {
      return;
    }
    let sequence: DaySequence | null = null;
    const unmount = mountMascot({
      host,
      modelUrl: danteDayModelUrl,
      onLiveChange: setLive,
      driver: {
        resize(scene, width, frameHeight) {
          scene.resize(width, frameHeight);
          scene.setView(SIDE_VIEW);
          scene.setPlacement(0, 'right');
        },
        advance(scene, seconds) {
          const wish = wishRef.current;
          if (!sequence) {
            sequence = createDaySequence(
              wish.activity,
              hasGreeted ? null : 'greet',
            );
            hasGreeted = true;
          }
          sequence.advance(seconds, wish);
          const pose = sequence.pose();
          if (pose.from) {
            scene.setBlend(pose.from, pose, pose.weight);
          } else {
            scene.setPose(pose.clip, pose.seconds);
          }
          scene.setSize(pose.size);
          placeYarn(
            yarnRef.current,
            pose.clip === 'play' ? pose.seconds * DAY_FPS : null,
            wish.scale * pose.size,
            wish.roomAhead,
          );
        },
      },
    });
    // Petting is a pointer-only extra on a decorative picture: it carries no
    // information and no function that the keyboard would be missing.
    const pet = () => sequence?.request('cuddle');
    host.addEventListener('click', pet);
    return () => {
      host.removeEventListener('click', pet);
      unmount();
      setLive(false);
    };
  }, [still]);

  return (
    <div
      ref={hostRef}
      className="dante-mascot dante-mascot--pettable"
      style={style}
      data-live={live}
      aria-hidden="true"
    >
      <img
        src={listening ? danteListeningStillUrl : danteRibbonStillUrl}
        alt=""
        hidden={live}
      />
      {live ? (
        <svg
          ref={yarnRef}
          className="dante-mascot-yarn"
          viewBox="-12 -12 24 24"
        >
          <circle r="11" />
          <path d="M-9-4Q0-11 9-4M-10 0Q0-6 10 0M-9.500 4Q0-1 9.500 4" />
          <path d="M-6 8Q-3 2 2 9M-2 9.500Q2 4 7 7" />
          <path d="M-5-9Q0-7 5-9" />
        </svg>
      ) : null}
    </div>
  );
}
