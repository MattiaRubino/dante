import {
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type CSSProperties,
} from 'react';
import dayRibbonBackdropUrl from 'virtual:dante-day-ribbon-backdrop';

import { DanteWalker } from '../../../../platform/mascot/dante-walker';
import { dayActivityAt } from '../../../../platform/mascot/mascot-schedule';
import { useReducedMotion } from '../../../../platform/use-reduced-motion';

import {
  createDayRouteGeometry,
  DAY_ROUTE_HEIGHT,
  DAY_ROUTE_ROAD_Y,
  DAY_ROUTE_SCENE_BOTTOM_Y,
  pointOnDayRoute,
} from './day-route-geometry';

type RouteStyle = CSSProperties & { '--day-route-x'?: string };

const DEFAULT_ROUTE_WIDTH = 900;
const RIBBON_ANIMATION_MS = 7600;
const MINUTES_PER_DAY = 24 * 60;
/** Fits between the hour label and the road without covering either. */
const DANTE_HEIGHT = 46;
const DANTE_HALF_LENGTH = 34;

function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

function useElementWidth<T extends HTMLElement>(fallback: number) {
  const ref = useRef<T | null>(null);
  const [width, setWidth] = useState(fallback);

  useEffect(() => {
    const element = ref.current;
    if (!element) {
      return;
    }

    const applyWidth = (nextWidth: number) => {
      if (Number.isFinite(nextWidth) && nextWidth > 0) {
        setWidth((current) =>
          Math.abs(current - nextWidth) < 0.5 ? current : nextWidth,
        );
      }
    };

    if (typeof ResizeObserver !== 'function') {
      const initialFrame = window.requestAnimationFrame(() =>
        applyWidth(element.getBoundingClientRect().width),
      );
      const onResize = () => applyWidth(element.getBoundingClientRect().width);
      window.addEventListener('resize', onResize);
      return () => {
        window.cancelAnimationFrame(initialFrame);
        window.removeEventListener('resize', onResize);
      };
    }

    const observer = new ResizeObserver((entries) => {
      const nextWidth = entries[0]?.contentRect.width;
      if (nextWidth !== undefined) {
        applyWidth(nextWidth);
      }
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  return [ref, width] as const;
}

export function DayRibbon({
  progress,
  nowLabel,
  routeLabel,
  listening = false,
}: Readonly<{
  progress: number | null;
  nowLabel: string;
  routeLabel: string;
  /** Dante listens to music while this is true. */
  listening?: boolean;
}>) {
  const visualId = useId().replace(/:/g, '');
  const reducedMotion = useReducedMotion();
  const [routeRef, routeWidth] =
    useElementWidth<HTMLDivElement>(DEFAULT_ROUTE_WIDTH);
  const geometry = useMemo(
    () => createDayRouteGeometry(routeWidth),
    [routeWidth],
  );
  const pulseGradientRef = useRef<SVGLinearGradientElement | null>(null);
  const nowPoint =
    progress === null ? null : pointOnDayRoute(progress, routeWidth);
  const danteX = clamp(
    nowPoint?.x ?? 0,
    DANTE_HALF_LENGTH,
    Math.max(DANTE_HALF_LENGTH, geometry.width - DANTE_HALF_LENGTH),
  );
  const roadPath = `M10.00,${DAY_ROUTE_ROAD_Y.toFixed(2)} L${Math.max(
    10,
    geometry.width - 10,
  ).toFixed(2)},${DAY_ROUTE_ROAD_Y.toFixed(2)}`;
  const roadFillPath = `${roadPath} L${Math.max(
    10,
    geometry.width - 10,
  ).toFixed(
    2,
  )},${DAY_ROUTE_HEIGHT.toFixed(2)} L10,${DAY_ROUTE_HEIGHT.toFixed(2)} Z`;
  const routeStyle: RouteStyle = {
    '--day-route-x': `${(progress ?? 0) * 100}%`,
  };

  useEffect(() => {
    if (reducedMotion) {
      return;
    }

    let raf = 0;
    let startTimestamp: number | null = null;

    const animate = (timestamp: number) => {
      startTimestamp ??= timestamp;
      const elapsed = timestamp - startTimestamp;
      const gradient = pulseGradientRef.current;
      if (gradient) {
        const p = (elapsed % RIBBON_ANIMATION_MS) / RIBBON_ANIMATION_MS;
        const span = Math.max(240, geometry.width * 0.62);
        const center = -span * 0.35 + p * (geometry.width + span * 0.7);
        gradient.setAttribute('x1', (center - span / 2).toFixed(2));
        gradient.setAttribute('x2', (center + span / 2).toFixed(2));
        gradient.setAttribute('y1', '0');
        gradient.setAttribute('y2', '0');
      }

      raf = window.requestAnimationFrame(animate);
    };

    raf = window.requestAnimationFrame(animate);
    return () => window.cancelAnimationFrame(raf);
  }, [geometry.width, reducedMotion]);

  return (
    <div
      ref={routeRef}
      className="home-day-route day-context-route"
      style={routeStyle}
      role="img"
      aria-label={`${routeLabel} · ${nowLabel}`}
    >
      <svg
        className="day-ribbon-svg"
        viewBox={geometry.viewBox}
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id={`${visualId}-wave`} x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#9c77ff" />
            <stop offset="23%" stopColor="#ff997f" />
            <stop offset="49%" stopColor="#ffe498" />
            <stop offset="77%" stopColor="#86d6ff" />
            <stop offset="100%" stopColor="#aa89ff" />
          </linearGradient>
          <linearGradient
            id={`${visualId}-road`}
            gradientUnits="userSpaceOnUse"
            x1="0"
            y1="0"
            x2={geometry.width}
            y2="0"
          >
            <stop offset="0%" stopColor="#7a68df" />
            <stop offset="40%" stopColor="#ffbc62" />
            <stop offset="60%" stopColor="#ffd86f" />
            <stop offset="85%" stopColor="#65c8ff" />
            <stop offset="100%" stopColor="#9579ef" />
          </linearGradient>
          <linearGradient
            ref={pulseGradientRef}
            id={`${visualId}-pulse`}
            gradientUnits="userSpaceOnUse"
            x1="-300"
            y1="0"
            x2="0"
            y2="0"
          >
            <stop offset="0%" stopColor="#fff8df" stopOpacity="0" />
            <stop offset="42%" stopColor="#fff8df" stopOpacity="0" />
            <stop offset="47%" stopColor="#fff8df" stopOpacity=".08" />
            <stop offset="50%" stopColor="#fff8df" stopOpacity=".92" />
            <stop offset="53%" stopColor="#fff8df" stopOpacity=".08" />
            <stop offset="58%" stopColor="#fff8df" stopOpacity="0" />
            <stop offset="100%" stopColor="#fff8df" stopOpacity="0" />
          </linearGradient>
          <filter
            id={`${visualId}-glow`}
            x="-20%"
            y="-100%"
            width="140%"
            height="300%"
          >
            <feGaussianBlur stdDeviation="3.5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <linearGradient
            id={`${visualId}-mask-gradient`}
            x1="0"
            y1="0"
            x2="1"
            y2="0"
          >
            <stop offset="0%" stopColor="#fff" stopOpacity="0" />
            <stop offset="4%" stopColor="#fff" stopOpacity="1" />
            <stop offset="96%" stopColor="#fff" stopOpacity="1" />
            <stop offset="100%" stopColor="#fff" stopOpacity="0" />
          </linearGradient>
          <mask id={`${visualId}-mask`}>
            <rect
              x="0"
              y="0"
              width={geometry.width}
              height={geometry.height}
              fill={`url(#${visualId}-mask-gradient)`}
            />
          </mask>
        </defs>

        <g mask={`url(#${visualId}-mask)`}>
          <image
            href={dayRibbonBackdropUrl}
            x="0"
            y="-2"
            width={geometry.width}
            height={DAY_ROUTE_SCENE_BOTTOM_Y + 4}
            preserveAspectRatio="none"
          />
          <rect
            x="0"
            y="0"
            width={geometry.width}
            height={DAY_ROUTE_SCENE_BOTTOM_Y}
            fill="rgba(4,8,18,.012)"
          />
          <rect
            x="0"
            y={DAY_ROUTE_SCENE_BOTTOM_Y}
            width={geometry.width}
            height={Math.max(
              0,
              DAY_ROUTE_ROAD_Y - DAY_ROUTE_SCENE_BOTTOM_Y - 1,
            )}
            fill="rgba(4,8,18,.015)"
          />

          <path d={roadFillPath} fill="rgba(0,0,0,0)" stroke="none" />
          <path
            d={roadPath}
            fill="none"
            stroke={`url(#${visualId}-road)`}
            strokeWidth="4.2"
            strokeLinecap="round"
            opacity=".52"
            filter={`url(#${visualId}-glow)`}
          />
          <path
            d={roadPath}
            fill="none"
            stroke={`url(#${visualId}-road)`}
            strokeWidth="1.8"
            strokeLinecap="round"
          />

          <path
            d={geometry.path}
            fill="none"
            stroke={`url(#${visualId}-wave)`}
            strokeWidth="7.5"
            strokeLinecap="round"
            opacity=".26"
            filter={`url(#${visualId}-glow)`}
          />
          <path
            d={geometry.path}
            fill="none"
            stroke={`url(#${visualId}-wave)`}
            strokeWidth="2.25"
            strokeLinecap="round"
          />

          {!reducedMotion ? (
            <>
              <path
                d={geometry.path}
                fill="none"
                stroke={`url(#${visualId}-pulse)`}
                strokeWidth="7.2"
                strokeLinecap="round"
                opacity=".36"
                filter={`url(#${visualId}-glow)`}
              />
              <path
                d={geometry.path}
                fill="none"
                stroke={`url(#${visualId}-pulse)`}
                strokeWidth="2.8"
                strokeLinecap="round"
                opacity=".82"
              />
            </>
          ) : null}

          {nowPoint ? (
            <>
              <line
                x1={nowPoint.x}
                x2={nowPoint.x}
                y1={nowPoint.y}
                y2={DAY_ROUTE_ROAD_Y}
                stroke="rgba(255,234,164,.26)"
                strokeWidth="5"
                filter={`url(#${visualId}-glow)`}
              />
              <line
                x1={nowPoint.x}
                x2={nowPoint.x}
                y1={nowPoint.y}
                y2={DAY_ROUTE_ROAD_Y}
                stroke="rgba(255,243,188,.86)"
                strokeWidth="1.1"
              />
              <circle
                cx={nowPoint.x}
                cy={nowPoint.y}
                r="7.8"
                fill="rgba(255,223,117,.20)"
                filter={`url(#${visualId}-glow)`}
              />
              <circle
                cx={nowPoint.x}
                cy={nowPoint.y}
                r="4.5"
                fill="#ffd95a"
                stroke="#fff1b7"
                strokeWidth="1.2"
              />
            </>
          ) : null}
        </g>
      </svg>

      {nowPoint ? (
        <>
          <DanteWalker
            height={DANTE_HEIGHT}
            left={`${danteX.toFixed(2)}px`}
            bottom={`${(100 * (1 - DAY_ROUTE_ROAD_Y / DAY_ROUTE_HEIGHT)).toFixed(2)}%`}
            roomAhead={geometry.width - danteX}
            activity={dayActivityAt(
              Math.round((progress ?? 0) * MINUTES_PER_DAY),
            )}
            listening={listening}
            still={reducedMotion}
          />
          <span className="home-day-now day-context-now">{nowLabel}</span>
        </>
      ) : null}
    </div>
  );
}
