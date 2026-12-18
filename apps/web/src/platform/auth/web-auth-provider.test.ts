import { afterEach, describe, expect, it, vi } from 'vitest';

import { downloadGoogleReport } from './google-uat-report';
import {
  appleAuthenticationEnabledFromBuild,
  googleAuthenticationEnabledFromBuild,
  googleClientIdFromBuild,
  passkeyAuthenticationEnabledFromBuild,
  ProviderBrowserUnavailableError,
  redirectToAppleAuthorization,
  renderGoogleIdentityButton,
} from './web-auth-provider';

afterEach(() => {
  Reflect.deleteProperty(window, 'google');
  document.getElementById('dante-google-identity-services')?.remove();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe('Web Auth provider browser boundary', () => {
  it('exports opt-in UAT callback metadata and all Google claims without credentials', async () => {
    const encode = (data: unknown) =>
      btoa(
        String.fromCharCode(...new TextEncoder().encode(JSON.stringify(data))),
      )
        .replaceAll('+', '-')
        .replaceAll('/', '_')
        .replace(/=+$/, '');
    const credential = [
      encode({ alg: 'RS256', kid: 'public-id' }),
      encode({
        name: 'Zoë 李',
        nonce: 'nonce-value',
        extra: { roles: ['member'], access_token: 'sensitive-value' },
        email_verified: false,
      }),
      'signature-value',
    ].join('.');
    const response = { credential, select_by: 'btn', other: 123 };
    const create = vi
      .spyOn(URL, 'createObjectURL')
      .mockReturnValue('blob:local');
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, 'click')
      .mockImplementation(() => {});
    const origin = 'https://uat.dantearc.com';
    downloadGoogleReport(response, { origin, hash: '' });
    downloadGoogleReport(response, {
      origin: 'https://example.org',
      hash: '#google-report',
    });
    downloadGoogleReport(
      { credential: 'invalid' },
      { origin, hash: '#google-report' },
    );
    expect(create).not.toHaveBeenCalled();
    downloadGoogleReport(response, { origin, hash: '#google-report' });
    expect(click).toHaveBeenCalledOnce();
    const blob = create.mock.calls[0]![0] as Blob;
    const json = await blob.text();
    expect(JSON.parse(json)).toMatchObject({
      callback: { credential: '[redacted]', select_by: 'btn', other: 123 },
      header: { alg: 'RS256', kid: 'public-id' },
      claims: {
        name: 'Zoë 李',
        nonce: '[redacted]',
        extra: { roles: ['member'], access_token: '[redacted]' },
        email_verified: false,
      },
    });
    expect(json).not.toContain(credential);
    expect(json).not.toMatch(/nonce-value|sensitive-value|signature-value/);
  });
  it('derives presentation availability only from public build configuration', () => {
    vi.stubEnv('VITE_DANTE_GOOGLE_CLIENT_ID', ' google-client-id ');
    vi.stubEnv('VITE_DANTE_APPLE_ENABLED', 'true');
    vi.stubEnv('VITE_DANTE_PASSKEY_ENABLED', '1');

    expect(googleClientIdFromBuild()).toBe('google-client-id');
    expect(googleAuthenticationEnabledFromBuild()).toBe(true);
    expect(appleAuthenticationEnabledFromBuild()).toBe(true);
    expect(passkeyAuthenticationEnabledFromBuild()).toBe(true);

    vi.stubEnv('VITE_DANTE_GOOGLE_CLIENT_ID', '   ');
    vi.stubEnv('VITE_DANTE_APPLE_ENABLED', 'false');
    vi.stubEnv('VITE_DANTE_PASSKEY_ENABLED', 'off');

    expect(googleAuthenticationEnabledFromBuild()).toBe(false);
    expect(appleAuthenticationEnabledFromBuild()).toBe(false);
    expect(passkeyAuthenticationEnabledFromBuild()).toBe(false);
  });

  it('only redirects Apple authorization to the canonical HTTPS authority', () => {
    const assign = vi.fn();

    redirectToAppleAuthorization(
      'https://appleid.apple.com/auth/authorize?client_id=dante',
      { assign },
    );

    expect(assign).toHaveBeenCalledWith(
      'https://appleid.apple.com/auth/authorize?client_id=dante',
    );

    expect(() =>
      redirectToAppleAuthorization('http://appleid.apple.com/auth/authorize', {
        assign,
      }),
    ).toThrow(ProviderBrowserUnavailableError);
    expect(() =>
      redirectToAppleAuthorization(
        'https://appleid.apple.com.evil.example/auth/authorize',
        { assign },
      ),
    ).toThrow(ProviderBrowserUnavailableError);
    expect(assign).toHaveBeenCalledTimes(1);
  });

  it('initializes the official Google button with DANTE nonce and no auto-select', async () => {
    const initialize = vi.fn();
    const renderButton = vi.fn();
    const onCredential = vi.fn();
    const onError = vi.fn();

    Object.defineProperty(window, 'google', {
      configurable: true,
      value: {
        accounts: {
          id: { initialize, renderButton },
        },
      },
    });

    let resize!: () => void;
    const disconnect = vi.fn();
    vi.stubGlobal(
      'ResizeObserver',
      class {
        constructor(callback: () => void) {
          resize = callback;
        }
        observe = vi.fn();
        disconnect = disconnect;
      },
    );
    const controller = new AbortController();
    const container = document.createElement('div');
    const bounds = vi.spyOn(container, 'getBoundingClientRect');
    bounds.mockReturnValue(new DOMRect(0, 0, 360, 40));
    await renderGoogleIdentityButton({
      signal: controller.signal,
      pill: true,
      container,
      clientId: 'google-client-id',
      nonce: 'dante-nonce',
      onCredential,
      onError,
    });

    expect(initialize).toHaveBeenCalledWith(
      expect.objectContaining({
        client_id: 'google-client-id',
        nonce: 'dante-nonce',
        auto_select: false,
        button_auto_select: false,
        cancel_on_tap_outside: true,
        use_fedcm_for_button: true,
      }),
    );
    expect(renderButton).toHaveBeenCalledWith(
      container,
      expect.objectContaining({
        type: 'standard',
        shape: 'pill',
        logo_alignment: 'center',
        width: 360,
        text: 'continue_with',
      }),
    );

    resize();
    expect(renderButton).toHaveBeenCalledTimes(1);
    bounds.mockReturnValue(new DOMRect(0, 0, 276, 40));
    resize();
    expect(renderButton).toHaveBeenLastCalledWith(
      container,
      expect.objectContaining({ width: 276 }),
    );
    expect(initialize).toHaveBeenCalledTimes(1);
    controller.abort();
    expect(disconnect).toHaveBeenCalledOnce();

    const configuration = initialize.mock.calls[0]?.[0] as {
      callback: (response: { credential?: string }) => void;
    };
    configuration.callback({ credential: 'provider-credential' });
    expect(onCredential).toHaveBeenCalledWith('provider-credential');

    configuration.callback({});
    expect(onError).toHaveBeenCalledWith(
      expect.any(ProviderBrowserUnavailableError),
    );
  });

  it('rejects Google rendering when build configuration or DANTE nonce is missing', async () => {
    const container = document.createElement('div');
    const onCredential = vi.fn();
    const onError = vi.fn();

    await expect(
      renderGoogleIdentityButton({
        container,
        clientId: '   ',
        nonce: 'nonce',
        onCredential,
        onError,
      }),
    ).rejects.toThrow('not configured');

    await expect(
      renderGoogleIdentityButton({
        container,
        clientId: 'client-id',
        nonce: '',
        onCredential,
        onError,
      }),
    ).rejects.toThrow('did not receive a DANTE nonce');
  });
});
