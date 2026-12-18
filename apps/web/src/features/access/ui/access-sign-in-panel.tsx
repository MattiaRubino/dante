import { useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import danteSymbolUrl from '../../../../../../assets/brand/logo/master/dante-symbol-master-v0.svg?url';
import danteWordmarkUrl from '../../../../../../assets/brand/wordmark/master/dante-wordmark-master-v0.svg?url';
import {
  appleAuthenticationEnabledFromBuild,
  googleAuthenticationEnabledFromBuild,
  passkeyAuthenticationEnabledFromBuild,
  type ProviderBrowserUnavailableError,
} from '../application/auth-ui-boundary';
import { usePasskeySignInMutation } from '../application/auth-passkey';
import { isValidAccessEmail, type AccessCondition } from '../model/access-flow';
import { AccessConditionNotice } from './access-condition-notice';
import { GoogleIdentityButton, ProviderButton } from './provider-button';

export type GoogleButtonState = Readonly<{
  clientId: string | null;
  nonce: string | null;
  pending: boolean;
  errorMessage?: string | null;
  onCredential: (credential: string) => void;
  onError: (error: ProviderBrowserUnavailableError) => void;
}>;

type AccessSignInPanelProps = Readonly<{
  condition: AccessCondition;
  onCreateAccount: () => void;
  onForgotPassword: () => void;
  onCredentialSubmit: (email: string, password: string) => void;
  google: GoogleButtonState;
  onApple: () => void;
  pending?: boolean;
}>;

type SignInErrors = {
  email?: string;
  password?: string;
};

function withoutEmailError(current: SignInErrors): SignInErrors {
  const next: SignInErrors = {};
  if (current.password !== undefined) {
    next.password = current.password;
  }
  return next;
}

function withoutPasswordError(current: SignInErrors): SignInErrors {
  const next: SignInErrors = {};
  if (current.email !== undefined) {
    next.email = current.email;
  }
  return next;
}

export function AccessSignInPanel({
  condition,
  onCreateAccount,
  onForgotPassword,
  onCredentialSubmit,
  google,
  onApple,
  pending = false,
}: AccessSignInPanelProps) {
  const { t } = useTranslation('common');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState<SignInErrors>({});
  const [showPassword, setShowPassword] = useState(false);
  const [showAlternateMethods, setShowAlternateMethods] = useState(false);
  const [passkeyError, setPasskeyError] = useState<string | null>(null);
  const passkeyMutation = usePasskeySignInMutation();
  const googleEnabled = googleAuthenticationEnabledFromBuild();
  const appleEnabled = appleAuthenticationEnabledFromBuild();
  const passkeyEnabled = passkeyAuthenticationEnabledFromBuild();
  const providerEnabled = googleEnabled || appleEnabled;
  const interactionPending =
    pending ||
    (googleEnabled && google.pending) ||
    (passkeyEnabled && passkeyMutation.isPending);
  const passwordControlLabel = showPassword
    ? t(($) => $.common.access.action.hidePassword)
    : t(($) => $.common.access.action.showPassword);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (interactionPending) {
      return;
    }

    const nextErrors: SignInErrors = {};
    const trimmedEmail = email.trim();

    if (!isValidAccessEmail(trimmedEmail)) {
      nextErrors.email = t(($) => $.common.access.validation.email);
    }
    if (!password) {
      nextErrors.password = t(
        ($) => $.common.access.validation.passwordRequired,
      );
    }

    setErrors(nextErrors);
    if (nextErrors.email || nextErrors.password) {
      return;
    }

    onCredentialSubmit(trimmedEmail, password);
  }

  function signInWithPasskey() {
    if (!passkeyEnabled || interactionPending) {
      return;
    }
    setPasskeyError(null);
    passkeyMutation.mutate(undefined, {
      onError: () =>
        setPasskeyError(t(($) => $.common.access.failure.passkeyBody)),
    });
  }

  return (
    <section
      className="access-panel access-signin-panel"
      aria-labelledby="access-signin-title"
    >
      <form className="access-panel-inner" onSubmit={handleSubmit} noValidate>
        <div className="access-signin-brand" aria-hidden="true">
          <img src={danteSymbolUrl} width={54} height={54} alt="" />
          <img src={danteWordmarkUrl} width={126} alt="" />
        </div>

        <h1 id="access-signin-title">
          {t(($) => $.common.access.signin.title)}
        </h1>

        {providerEnabled ? (
          <>
            <div className="access-provider-stack">
              <GoogleIdentityButton
                pill
                label={t(($) => $.common.access.provider.google)}
                clientId={google.clientId}
                nonce={google.nonce}
                onCredential={google.onCredential}
                onError={google.onError}
                disabled={interactionPending}
              />
              <ProviderButton
                provider="apple"
                label={t(($) => $.common.access.provider.apple)}
                onClick={onApple}
                disabled={interactionPending}
              />
            </div>

            {google.errorMessage ? (
              <p className="access-field-error" role="alert">
                {google.errorMessage}
              </p>
            ) : null}

            <div className="access-divider" aria-hidden="true">
              <span />
              <p>{t(($) => $.common.access.common.or)}</p>
              <span />
            </div>
          </>
        ) : null}

        <div className="access-field-stack">
          <div className="access-field">
            <label htmlFor="access-email">
              {t(($) => $.common.access.field.email)}
            </label>
            <input
              id="access-email"
              name="email"
              type="email"
              autoComplete="email"
              inputMode="email"
              placeholder={t(($) => $.common.access.field.emailPlaceholder)}
              value={email}
              disabled={interactionPending}
              aria-invalid={Boolean(errors.email)}
              aria-describedby={errors.email ? 'access-email-error' : undefined}
              onChange={(event) => {
                setEmail(event.target.value);
                if (errors.email) {
                  setErrors(withoutEmailError);
                }
              }}
            />
            {errors.email ? (
              <span id="access-email-error" className="access-field-error">
                {errors.email}
              </span>
            ) : null}
          </div>

          <div className="access-field">
            <div className="access-field-heading">
              <label htmlFor="access-password">
                {t(($) => $.common.access.field.password)}
              </label>
              <button
                className="access-inline-action"
                type="button"
                onClick={onForgotPassword}
                disabled={interactionPending}
              >
                {t(($) => $.common.access.signin.forgot)}
              </button>
            </div>
            <div className="access-input-wrap">
              <input
                id="access-password"
                name="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                value={password}
                disabled={interactionPending}
                aria-invalid={Boolean(errors.password)}
                aria-describedby={
                  errors.password ? 'access-password-error' : undefined
                }
                onChange={(event) => {
                  setPassword(event.target.value);
                  if (errors.password) {
                    setErrors(withoutPasswordError);
                  }
                }}
              />
              <button
                className="access-password-toggle"
                type="button"
                aria-label={passwordControlLabel}
                aria-pressed={showPassword}
                disabled={interactionPending}
                onClick={() => setShowPassword((value) => !value)}
              >
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  focusable="false"
                  aria-hidden="true"
                >
                  <path d="M2.5 12s3.4-6 9.5-6 9.5 6 9.5 6-3.4 6-9.5 6-9.5-6-9.5-6Z" />
                  <circle cx="12" cy="12" r="2.7" />
                  {showPassword ? <path d="m4 4 16 16" /> : null}
                </svg>
              </button>
            </div>
            {errors.password ? (
              <span id="access-password-error" className="access-field-error">
                {errors.password}
              </span>
            ) : null}
          </div>
        </div>

        <button
          className="access-primary-button"
          type="submit"
          disabled={interactionPending}
          aria-busy={pending}
        >
          {t(($) => $.common.access.action.signin)}
        </button>

        {passkeyEnabled ? (
          <div className="access-alternate-methods">
            <button
              className="access-inline-action access-alternate-methods-trigger"
              type="button"
              aria-expanded={showAlternateMethods}
              aria-controls="access-alternate-methods"
              disabled={interactionPending}
              onClick={() => {
                setShowAlternateMethods((value) => !value);
                setPasskeyError(null);
              }}
            >
              <span>{t(($) => $.common.access.signin.otherMethods)}</span>
              <svg
                className="access-alternate-methods-chevron"
                viewBox="0 0 20 20"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                focusable="false"
                aria-hidden="true"
              >
                <path d="m6 8 4 4 4-4" />
              </svg>
            </button>

            {showAlternateMethods ? (
              <div
                id="access-alternate-methods"
                className="access-alternate-methods-menu"
              >
                <button
                  className="access-alternate-method"
                  type="button"
                  disabled={interactionPending}
                  aria-busy={passkeyMutation.isPending}
                  onClick={signInWithPasskey}
                >
                  <svg
                    className="access-authenticator-icon"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    focusable="false"
                    aria-hidden="true"
                  >
                    <circle cx="8" cy="12" r="3" />
                    <path d="M11 12h9m-3 0v3m-3-3v2" />
                  </svg>
                  <span className="access-alternate-method-copy">
                    <strong>
                      {t(($) => $.common.access.provider.passkey)}
                    </strong>
                    <small>
                      {t(($) => $.common.access.signin.passkeyHint)}
                    </small>
                  </span>
                </button>
              </div>
            ) : null}
          </div>
        ) : null}

        {passkeyError ? (
          <p
            className="access-field-error access-authenticator-error"
            role="alert"
          >
            {passkeyError}
          </p>
        ) : null}

        <AccessConditionNotice condition={condition} />

        <div className="access-new-account">
          <span>{t(($) => $.common.access.signin.new)}</span>
          <button
            className="access-inline-action access-create-account"
            type="button"
            onClick={onCreateAccount}
            disabled={interactionPending}
          >
            {t(($) => $.common.access.action.createAccount)}
          </button>
        </div>
      </form>
    </section>
  );
}
