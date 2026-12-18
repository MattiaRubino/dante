import './first-profile-panel.css';

import { useEffect, useRef, useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import {
  profileUpdateSchema,
  type CurrentProfile,
  settingsFailureStatus,
  accountActions,
} from '../application/account-settings';

type Offer = Awaited<ReturnType<typeof accountActions.offerProfile>>;

export function FirstProfilePanel({
  csrfToken,
  onSaved,
}: {
  csrfToken: string;
  onSaved?: () => void;
}) {
  const request = useRef<Promise<Offer> | null>(null);
  const dismissed = useRef(false);
  const [offer, setOffer] = useState<Offer | null>(null);
  useEffect(() => {
    if (dismissed.current) return;
    let active = true;
    // Replay the same claim across React strict effect re-mounts.
    request.current ??= accountActions.offerProfile(csrfToken);
    void request.current
      .then((result) => {
        if (active && result.show) setOffer(result);
      })
      .catch(() => {
        request.current = null;
      });
    return () => {
      active = false;
    };
  }, [csrfToken]);
  return offer ? (
    <ProfileDialog
      onSaved={() => onSaved?.()}
      offer={offer}
      csrfToken={csrfToken}
      dismiss={() => {
        dismissed.current = true;
        setOffer(null);
      }}
    />
  ) : null;
}

export function ProfileDialog({
  onSaved,
  embedded = false,
  onBusy,
  onDirty,
  offer,
  csrfToken,
  dismiss,
}: {
  offer: Pick<
    Offer,
    'given_name' | 'family_name' | 'picture_url' | 'revision'
  > &
    Partial<Omit<CurrentProfile, keyof Offer>>;
  onSaved: () => void | Promise<void>;
  embedded?: boolean;
  onBusy?: (value: boolean) => void;
  onDirty?: (value: boolean) => void;
  csrfToken: string;
  dismiss: () => void;
}) {
  const { t } = useTranslation('common');
  const dialog = useRef<HTMLDialogElement>(null);
  const extended = useRef<HTMLDetailsElement>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [photoFailed, setPhotoFailed] = useState(false);
  const today = new Date().toISOString().slice(0, 10);

  useEffect(() => {
    const element = dialog.current;
    element?.showModal();
    return () => element?.close();
  }, []);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    const text = (key: string) => {
      const value = data.get(key);
      return typeof value === 'string' ? value.trim() || null : null;
    };
    const measure = (key: string) =>
      text(key) === null ? null : Number(text(key));
    const input = profileUpdateSchema.safeParse({
      revision: offer.revision ?? 0,
      given_name: text('given_name'),
      family_name: text('family_name'),
      alias: text('alias'),
      birth_date: text('birth_date'),
      sex: text('sex'),
      nationality: text('nationality'),
      residence_country: text('residence_country'),
      city: text('city'),
      height_cm: measure('height_cm'),
      weight_kg: measure('weight_kg'),
      occupation: text('occupation'),
      languages: text('languages'),
    });
    if (!input.success) {
      const field = form.elements.namedItem(
        String(input.error.issues[0]?.path?.[0]),
      );
      if (field instanceof HTMLElement) {
        if (extended.current?.contains(field)) extended.current.open = true;
        field.focus();
      }
      setError(t(($) => $.common.shell.account.firstProfile.invalid));
      return;
    }
    onBusy?.(true);
    setSaving(true);
    setError(null);
    try {
      await accountActions.saveProfile(csrfToken, input.data);
      await onSaved();
      if (!embedded) dismiss();
    } catch (reason) {
      const status = settingsFailureStatus(reason);
      setError(
        status === 409
          ? t(($) => $.common.shell.account.firstProfile.conflict)
          : status === 422
            ? t(($) => $.common.shell.account.firstProfile.invalid)
            : t(($) => $.common.shell.account.firstProfile.error),
      );
    } finally {
      onBusy?.(false);
      setSaving(false);
    }
  }

  const Extra = embedded ? 'div' : 'details';
  const form = (
    <form
      onChange={() => onDirty?.(true)}
      onSubmit={(event) => void save(event)}
      aria-busy={saving}
      onFocus={
        embedded
          ? (event) => {
              if (event.target.closest('fieldset'))
                event.target.scrollIntoView({ block: 'nearest' });
            }
          : undefined
      }
      onInvalidCapture={(event) => {
        if (
          event.target instanceof Node &&
          extended.current?.contains(event.target)
        )
          extended.current.open = true;
      }}
    >
      {!embedded && (
        <header>
          {offer.picture_url && !photoFailed ? (
            <img
              className="first-profile-avatar"
              src={offer.picture_url}
              alt=""
              referrerPolicy="no-referrer"
              onError={() => setPhotoFailed(true)}
            />
          ) : (
            <svg
              className="first-profile-avatar"
              viewBox="0 0 48 48"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              aria-hidden="true"
            >
              <circle cx="24" cy="17" r="7" />
              <path d="M10 38c0-14 28-14 28 0" strokeLinecap="round" />
            </svg>
          )}
          <h2 id="first-profile-title">
            {t(($) => $.common.shell.account.firstProfile.title)}
          </h2>
        </header>
      )}
      <fieldset disabled={saving}>
        {embedded && (
          <h3>{t(($) => $.common.shell.account.preferences.identity)}</h3>
        )}
        <div className="first-profile-fields">
          <label>
            {t(($) => $.common.shell.account.firstProfile.given)}
            <input
              name="given_name"
              autoComplete="given-name"
              maxLength={128}
              required
              pattern=".*\S.*"
              defaultValue={offer.given_name ?? ''}
            />
          </label>
          <label>
            {t(($) => $.common.shell.account.firstProfile.family)}
            <input
              name="family_name"
              autoComplete="family-name"
              maxLength={128}
              defaultValue={offer.family_name ?? ''}
            />
          </label>
          <label className="first-profile-wide">
            {t(($) => $.common.shell.account.firstProfile.alias)}
            <input
              name="alias"
              defaultValue={offer.alias ?? ''}
              maxLength={128}
              autoComplete="nickname"
            />
          </label>
          <label>
            {t(($) => $.common.shell.account.firstProfile.birth)}
            <input
              type="date"
              name="birth_date"
              defaultValue={offer.birth_date ?? ''}
              autoComplete="bday"
              min="0001-01-01"
              max={today}
            />
          </label>
          <label>
            {t(($) => $.common.shell.account.firstProfile.sex)}
            <select name="sex" defaultValue={offer.sex ?? ''}>
              <option value="">—</option>
              <option value="male">
                {t(($) => $.common.shell.account.firstProfile.male)}
              </option>
              <option value="female">
                {t(($) => $.common.shell.account.firstProfile.female)}
              </option>
              <option value="other">
                {t(($) => $.common.shell.account.firstProfile.other)}
              </option>
              <option value="undisclosed">
                {t(($) => $.common.shell.account.firstProfile.undisclosed)}
              </option>
            </select>
          </label>
        </div>
        <Extra
          ref={(element: HTMLElement | null) => {
            extended.current =
              element instanceof HTMLDetailsElement ? element : null;
          }}
        >
          {embedded ? (
            <h3>{t(($) => $.common.shell.account.preferences.location)}</h3>
          ) : (
            <summary>
              {t(($) => $.common.shell.account.firstProfile.more)}
            </summary>
          )}
          <div className="first-profile-fields">
            <label>
              {t(($) => $.common.shell.account.firstProfile.nationality)}
              <input
                name="nationality"
                defaultValue={offer.nationality ?? ''}
                maxLength={128}
              />
            </label>
            <label>
              {t(($) => $.common.shell.account.firstProfile.country)}
              <input
                name="residence_country"
                defaultValue={offer.residence_country ?? ''}
                autoComplete="country-name"
                maxLength={128}
              />
            </label>
            <label className={embedded ? 'first-profile-wide' : undefined}>
              {t(($) => $.common.shell.account.firstProfile.city)}
              <input
                name="city"
                defaultValue={offer.city ?? ''}
                autoComplete="address-level2"
                maxLength={128}
              />
            </label>
            {embedded && (
              <h3 className="first-profile-wide">
                {t(($) => $.common.shell.account.preferences.about)}
              </h3>
            )}
            <label className={embedded ? 'first-profile-wide' : undefined}>
              {t(($) => $.common.shell.account.firstProfile.occupation)}
              <input
                name="occupation"
                defaultValue={offer.occupation ?? ''}
                maxLength={128}
              />
            </label>
            <label>
              {t(($) => $.common.shell.account.firstProfile.height)}
              <input
                name="height_cm"
                defaultValue={offer.height_cm ?? ''}
                type="number"
                step="0.01"
                min="0.01"
                max="9999.99"
                inputMode="decimal"
              />
            </label>
            <label>
              {t(($) => $.common.shell.account.firstProfile.weight)}
              <input
                name="weight_kg"
                defaultValue={offer.weight_kg ?? ''}
                type="number"
                step="0.01"
                min="0.01"
                max="9999.99"
                inputMode="decimal"
              />
            </label>
            <label className="first-profile-wide">
              {t(($) => $.common.shell.account.firstProfile.languages)}
              <input
                name="languages"
                defaultValue={offer.languages ?? ''}
                maxLength={256}
              />
            </label>
          </div>
        </Extra>
      </fieldset>
      {error && <div role="alert">{error}</div>}
      <footer>
        <button type="button" disabled={saving} onClick={dismiss}>
          {embedded
            ? t(($) => $.common.shell.account.preferences.cancel)
            : t(($) => $.common.shell.account.firstProfile.close)}
        </button>
        <button type="submit" disabled={saving}>
          {t(($) => $.common.shell.account.firstProfile.save)}
        </button>
      </footer>
    </form>
  );
  if (embedded)
    return <div className="first-profile settings-profile">{form}</div>;
  return (
    <dialog
      className="first-profile"
      ref={dialog}
      aria-labelledby="first-profile-title"
      onCancel={(event) => {
        event.preventDefault();
        if (!saving) dismiss();
      }}
    >
      {form}
    </dialog>
  );
}
