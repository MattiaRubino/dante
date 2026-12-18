import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react';
import {
  afterEach,
  beforeAll,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest';
import { i18n } from '../../../bootstrap/i18n';
import { accountActions } from '../application/account-settings';
import { FirstProfilePanel } from './first-profile-panel';

beforeAll(async () => {
  await i18n.changeLanguage('it');
});

const offer = vi.fn<typeof accountActions.offerProfile>();
const save = vi.fn<typeof accountActions.saveProfile>();
beforeEach(() => {
  // jsdom has no native modal top layer.
  Object.defineProperties(HTMLDialogElement.prototype, {
    showModal: {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.open = true;
      },
    },
    close: {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.open = false;
      },
    },
  });
  vi.spyOn(accountActions, 'offerProfile').mockImplementation(offer);
  vi.spyOn(accountActions, 'saveProfile').mockImplementation(save);
  offer.mockReset().mockResolvedValue({
    show: true,
    given_name: 'Ada',
    family_name: null,
    revision: 0,
    picture_url: 'https://lh3.googleusercontent.com/portrait',
  });
  save.mockReset().mockResolvedValue(undefined);
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  Reflect.deleteProperty(HTMLDialogElement.prototype, 'showModal');
  Reflect.deleteProperty(HTMLDialogElement.prototype, 'close');
});

describe('First Home profile', () => {
  it('discards the draft on close and falls back when the Google picture is unavailable', async () => {
    render(<FirstProfilePanel csrfToken="token" />);
    const dialog = await screen.findByRole('dialog');
    const img = dialog.querySelector('img');
    expect(img?.getAttribute('referrerpolicy')).toBe('no-referrer');
    if (!img) throw new Error('Missing profile image');
    fireEvent.error(img);
    expect(dialog.querySelector('img')).toBeNull();
    expect(dialog.querySelector('svg')).not.toBeNull();
    expect(screen.getByLabelText<HTMLInputElement>('Nome').value).toBe('Ada');
    expect(screen.getByLabelText<HTMLInputElement>('Cognome').value).toBe('');
    fireEvent.change(screen.getByLabelText('Alias'), {
      target: { value: 'Edit' },
    });
    fireEvent.click(screen.getByText('Chiudi'));
    expect(save).not.toHaveBeenCalled();
    expect(screen.queryByRole('dialog')).toBeNull();
  });
  it('submits the complete profile once even after collapsing optional details', async () => {
    render(<FirstProfilePanel csrfToken="token" />);
    await screen.findByRole('dialog');
    const details = screen.getByText('Altre informazioni');
    fireEvent.click(details);
    for (const [label, value] of [
      ['Cognome', ' Lovelace '],
      ['Alias', ' A '],
      ['Data di nascita', '2000-02-29'],
      ['Sesso', 'undisclosed'],
      ['Paese di residenza', 'Italia'],
      ['Città', 'Roma'],
      ['Altezza (cm)', '165.5'],
      ['Peso (kg)', '60.25'],
      ['Lingue conosciute', 'IT, EN'],
    ] as const) {
      fireEvent.change(screen.getByLabelText(label), { target: { value } });
    }
    fireEvent.click(details);
    fireEvent.click(screen.getByText('Salva'));
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
    expect(save).toHaveBeenCalledTimes(1);
    expect(save).toHaveBeenCalledWith('token', {
      given_name: 'Ada',
      family_name: 'Lovelace',
      alias: 'A',
      birth_date: '2000-02-29',
      sex: 'undisclosed',
      nationality: null,
      residence_country: 'Italia',
      city: 'Roma',
      occupation: null,
      languages: 'IT, EN',
      height_cm: 165.5,
      weight_kg: 60.25,
      revision: 0,
    });
  });
  it('requires a nonblank name and preserves the draft if a save fails', async () => {
    offer.mockResolvedValue({
      show: true,
      given_name: null,
      family_name: null,
    });
    save.mockRejectedValueOnce(new Error('offline'));
    render(<FirstProfilePanel csrfToken="token" />);
    await screen.findByRole('dialog');
    const name = screen.getByLabelText<HTMLInputElement>('Nome');
    expect(name.required).toBe(true);
    fireEvent.change(name, { target: { value: '   ' } });
    fireEvent.click(screen.getByText('Salva'));
    expect(save).not.toHaveBeenCalled();
    fireEvent.change(name, { target: { value: '李' } });
    fireEvent.click(screen.getByText('Salva'));
    expect((await screen.findByRole('alert')).textContent).toContain(
      'Salvataggio non riuscito',
    );
    expect(name.value).toBe('李');
    fireEvent.click(screen.getByText('Salva'));
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
  });
  it('does not reopen an already claimed panel', async () => {
    offer.mockResolvedValue({
      show: false,
      given_name: null,
      family_name: null,
    });
    render(<FirstProfilePanel csrfToken="token" />);
    await waitFor(() => expect(offer).toHaveBeenCalledWith('token'));
    expect(screen.queryByRole('dialog')).toBeNull();
  });
});
