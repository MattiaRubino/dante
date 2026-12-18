// Owner-requested UAT inspection only. Decoded data never drives authentication.
const sensitive =
  /credential|nonce|token|secret|password|signature|assertion|proof|authorization|^code$|^state$|^jti$|^sid$|^jwk$|^private_key$/i;

function decodePart(part: string): unknown {
  const raw = atob(part.replaceAll('-', '+').replaceAll('_', '/'));
  const bytes = Uint8Array.from(raw, (char) => char.charCodeAt(0));
  return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes));
}

export function downloadGoogleReport(
  response: Readonly<{ credential?: string }>,
  location: Pick<Location, 'origin' | 'hash'> = window.location,
): void {
  if (
    location.origin !== 'https://uat.dantearc.com' ||
    location.hash !== '#google-report'
  )
    return;
  const token = response.credential;
  if (!token) return;
  const parts = token.split('.');
  if (parts.length !== 3 || !parts[0] || !parts[1] || !parts[2]) return;

  const report = JSON.stringify(
    {
      receivedAt: new Date().toISOString(),
      stage: 'browser-before-server-validation',
      callback: response,
      header: decodePart(parts[0]),
      claims: decodePart(parts[1]),
      signature: '[redacted]',
    },
    (key, value: unknown) => {
      if (
        sensitive.test(key) ||
        (typeof value === 'string' && value.includes(token))
      )
        return '[redacted]';
      return value;
    },
    2,
  );
  const url = URL.createObjectURL(
    new Blob([report], { type: 'application/json' }),
  );
  try {
    const link = document.createElement('a');
    link.href = url;
    link.download = 'dante-google-uat.json';
    link.click();
  } finally {
    window.setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
}
