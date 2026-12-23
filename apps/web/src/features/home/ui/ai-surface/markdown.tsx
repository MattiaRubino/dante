import Markdown from 'react-markdown';
import gfm from 'remark-gfm';
import { memo, useEffect, useRef } from 'react';
import type { PresentationV1 } from '@dante/api-client';

export function safeUrl(value: string) {
  try {
    const u = new URL(value);
    if (u.protocol === 'https:' && !u.username && !u.password) return u.href;
  } catch {
    /* Incomplete or relative links stay plain text. */
  }
  return '';
}

const plugins = [gfm];
export default memo(function ResponseText({
  text,
  presentation,
  presented,
}: {
  text: string;
  presentation?: PresentationV1 | null | undefined;
  presented?: (event: PresentationV1, signal: AbortSignal) => void;
}) {
  const root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!presentation || !presented || !root.current) return;
    // The full page is rendered as one immutable Markdown document. Neither
    // a network response nor the lazy fallback constitutes presentation.
    const element = root.current;
    const controller = new AbortController();
    let visible = false;
    let sent = false;
    const report = () => {
      if (
        sent ||
        !visible ||
        document.visibilityState !== 'visible' ||
        controller.signal.aborted ||
        !element.isConnected
      )
        return;
      // Numbered plans and courses each have one strong heading per option.
      // Refuse a partial, filtered or reordered document. The headings can
      // veto a report but cannot create options, ids or confirmations.
      const headings = Array.from(element.querySelectorAll('strong'))
        .map(
          (node) =>
            node.textContent?.match(
              /^(?:Piano|Plan|Corso|Course) ([12])$/u,
            )?.[1],
        )
        .filter(Boolean);
      if (
        headings.length !== presentation.ordered_options.length ||
        headings.some((label, index) => label !== String(index + 1))
      )
        return;
      sent = true;
      presented(presentation, controller.signal);
    };
    if (typeof IntersectionObserver === 'undefined') return;
    const observer = new IntersectionObserver(([entry]) => {
      visible = !!entry?.isIntersecting && entry.intersectionRatio > 0;
      report();
    });
    observer.observe(element);
    document.addEventListener('visibilitychange', report);
    return () => {
      controller.abort();
      observer.disconnect();
      document.removeEventListener('visibilitychange', report);
    };
  }, [text, presentation, presented]);
  return (
    <div className="response" ref={root}>
      <Markdown
        skipHtml
        remarkPlugins={plugins}
        urlTransform={safeUrl}
        components={{
          img: ({ alt }) => <span>{alt}</span>,
          a: ({ href, children }) =>
            href ? (
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer nofollow"
                referrerPolicy="no-referrer"
              >
                {children}
              </a>
            ) : (
              <span>{children}</span>
            ),
        }}
      >
        {text}
      </Markdown>
    </div>
  );
});
