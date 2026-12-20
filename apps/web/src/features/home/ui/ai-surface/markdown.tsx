import Markdown from 'react-markdown';
import gfm from 'remark-gfm';
import { memo } from 'react';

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
export default memo(function ResponseText({ text }: { text: string }) {
  return (
    <div className="response">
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
