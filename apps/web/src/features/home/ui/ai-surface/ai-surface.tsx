import { lazy, Suspense, useRef, useLayoutEffect } from 'react';
import { useTranslation } from 'react-i18next';
import danteSymbolUrl from '../../../../../../../assets/brand/logo/master/dante-symbol-master-v0.svg?url';

const Conversation = lazy(() => import('./conversation'));
export type ChatSession = Readonly<{
  account_ref: string;
  auth_session_ref: string;
  csrf_token: string;
}>;
export type SurfaceProps = {
  collapsed: boolean;
  wide: boolean;
  session: ChatSession | undefined;
  onToggleCollapsed: () => void;
  onResize: () => void;
};

export function AISurface(props: SurfaceProps) {
  const { t } = useTranslation('common');
  const previous = useRef(props.collapsed);
  const root = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    if (previous.current !== props.collapsed)
      root.current
        ?.querySelector<HTMLButtonElement>(
          props.collapsed ? '.home-ai-rail-toggle' : '.home-ai-collapse',
        )
        ?.focus({ preventScroll: true });
    previous.current = props.collapsed;
  }, [props.collapsed]);
  return (
    <section
      ref={root}
      id="dante-chat"
      data-home-region="ai-surface"
      data-home-ai-state={props.collapsed ? 'collapsed' : 'expanded'}
      aria-label={t(($) => $.common.home.ai.label)}
    >
      {props.collapsed && (
        <button
          type="button"
          className="railtoggle home-ai-rail-toggle"
          aria-label={t(($) => $.common.home.ai.expand)}
          aria-expanded={false}
          onClick={props.onToggleCollapsed}
        >
          <img src={danteSymbolUrl} width="24" height="24" alt="" />
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            aria-hidden="true"
          >
            <path d="m9 6 6 6-6 6" />
          </svg>
          <span>DANTE</span>
        </button>
      )}
      <Suspense fallback={<span className="loading">DANTE</span>}>
        <Conversation {...props} />
      </Suspense>
    </section>
  );
}
