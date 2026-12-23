import { useTranslation } from 'react-i18next';

import { Suggestions } from './suggestions';
import type { ChatSession } from '../ai-surface/surface-types';
export function Orientation({ session }: { session: ChatSession | undefined }) {
  const { t } = useTranslation('common');

  return (
    <section
      className="home-orientation"
      data-home-region="orientation"
      aria-label={t(($) => $.common.home.orientation.title)}
    >
      <h1 className="home-visually-hidden">
        {t(($) => $.common.home.orientation.title)}
      </h1>

      <article
        className="home-orientation-now"
        data-home-orientation="now-next"
      >
        <div className="home-orientation-kicker-row">
          <span>{t(($) => $.common.home.orientation.nowNext)}</span>
          <span className="home-orientation-status-dot" aria-hidden="true" />
        </div>
        <strong>14:57</strong>
        <p>Studio · grammatica avanzata</p>
        <div className="home-orientation-progress" aria-hidden="true">
          <span />
        </div>
        <footer>
          <span>fino alle 15:00</span>
          <span>15:15 · Ideazione concept</span>
        </footer>
      </article>

      <Suggestions key={session?.auth_session_ref} session={session} />
    </section>
  );
}
