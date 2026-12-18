// @vitest-environment jsdom
import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import type { TemporalCreateObjectiveDraft } from '../model/temporal-create-u2-authoring';
import {
  objectiveFieldIssue,
  objectiveFieldIssues,
} from '../model/temporal-objective-validation';
import { sessionUnit } from '../../temporal/objective-measure';
import { TemporalObjectiveEditorRow } from './temporal-objective-editor-row';

const objective: TemporalCreateObjectiveDraft = {
  id: 'local-objective',
  label: 'Corsa',
  resultKind: 'quantity',
  comparatorCode: 'gte',
  targetValue: '5',
  targetMin: '',
  targetMax: '',
  unitCode: 'km',
};

function show(variant: 'create' | 'edit', disabled = false) {
  const update = vi.fn();
  const changeKind = vi.fn();
  const move = vi.fn();
  const remove = vi.fn();
  const result = render(
    <TemporalObjectiveEditorRow
      objective={objective}
      index={0}
      total={2}
      variant={variant}
      italian
      disabled={disabled}
      update={update}
      changeKind={changeKind}
      move={move}
      remove={remove}
    />,
  );
  return { ...result, update, changeKind, move, remove };
}

afterEach(cleanup);

describe('shared Objective row presentation', () => {
  it.each(['create', 'edit'] as const)(
    'marks only the missing name in the %s Objective row',
    (variant) => {
      const missing = { ...objective, label: '' };
      const view = render(
        <TemporalObjectiveEditorRow
          objective={missing}
          index={0}
          total={1}
          variant={variant}
          italian
          issue={objectiveFieldIssue(missing)}
          update={vi.fn()}
          changeKind={vi.fn()}
          move={vi.fn()}
          remove={vi.fn()}
        />,
      );
      const name = view.container.querySelector<HTMLInputElement>(
        '.temporal-create-objective__title',
      );
      expect(name?.getAttribute('aria-invalid')).toBe('true');
      expect(name?.closest('[data-field-invalid]')).not.toBeNull();
      expect(
        view.container.querySelectorAll('[data-field-invalid="true"]'),
      ).toHaveLength(1);
      expect(view.container.querySelector('[role="alert"]')).toBeNull();
    },
  );

  it.each(['create', 'edit'] as const)(
    'keeps Min intact and identifies Max for an equal %s interval',
    (variant) => {
      const equal = {
        ...objective,
        resultKind: 'range' as const,
        comparatorCode: 'between' as const,
        targetMin: '2.5',
        targetMax: '2.5',
      };
      const view = render(
        <TemporalObjectiveEditorRow
          objective={equal}
          index={0}
          total={1}
          variant={variant}
          italian
          issue={objectiveFieldIssue(equal)}
          update={vi.fn()}
          changeKind={vi.fn()}
          move={vi.fn()}
          remove={vi.fn()}
        />,
      );
      const min = screen.getByRole('spinbutton', { name: 'Minimo obiettivo' });
      const max = screen.getByRole('spinbutton', { name: 'Massimo obiettivo' });
      expect(min.getAttribute('aria-invalid')).toBeNull();
      expect(max.getAttribute('aria-invalid')).toBe('true');
      expect((max as HTMLInputElement).value).toBe('2.5');
      expect(screen.getByRole('alert').textContent).toBe('Max > Min.');
      expect(
        max
          .closest('label')
          ?.querySelector(
            '.temporal-create-objective__field-heading [role="alert"]',
          ),
      ).toBe(screen.getByRole('alert'));
      expect(max.closest('label')?.lastElementChild).toBe(max);
      expect(
        view.container.querySelectorAll('[data-field-invalid="true"]'),
      ).toHaveLength(1);
    },
  );

  it('identifies both missing name and numeric target without extra visible messages', () => {
    const incomplete = { ...objective, label: '', targetValue: '' };
    const view = render(
      <TemporalObjectiveEditorRow
        objective={incomplete}
        index={0}
        total={1}
        italian
        issues={objectiveFieldIssues(incomplete)}
        update={vi.fn()}
        changeKind={vi.fn()}
        move={vi.fn()}
        remove={vi.fn()}
      />,
    );
    expect(
      view.container.querySelectorAll('[data-field-invalid="true"]'),
    ).toHaveLength(2);
    expect(view.container.querySelectorAll('[role="alert"]')).toHaveLength(0);
  });

  it('explains an invalid numeric target at that field only', () => {
    expect(
      objectiveFieldIssues({ ...objective, targetValue: 'parole' }),
    ).toEqual([{ field: 'targetValue', message: 'Solo numeri.' }]);
    expect(
      objectiveFieldIssues({
        ...objective,
        resultKind: 'range',
        comparatorCode: 'between',
        targetMin: '5',
        targetMax: '4',
      }),
    ).toEqual([{ field: 'targetMax', message: 'Max > Min.' }]);
  });

  it.each(['create', 'edit'] as const)(
    'keeps Unit optional and omits the qualitative hint in %s',
    (variant) => {
      expect(objectiveFieldIssues({ ...objective, unitCode: '' })).toEqual([]);
      render(
        <TemporalObjectiveEditorRow
          objective={{ ...objective, resultKind: 'qualitative', unitCode: '' }}
          index={0}
          total={1}
          variant={variant}
          italian
          update={vi.fn()}
          changeKind={vi.fn()}
          move={vi.fn()}
          remove={vi.fn()}
        />,
      );
      expect(screen.queryByText(/Alla verifica:/)).toBeNull();
    },
  );
  it('uses one identical structure for Advanced Create and Activity Edit', () => {
    const create = show('create');
    const structure = (root: HTMLElement) =>
      Array.from(
        root.querySelectorAll(
          '.temporal-create-objective__row, .temporal-create-objective__definition, .temporal-create-objective__actions',
        ),
      ).map((element) => element.className);
    const createStructure = structure(create.container);
    const labels = create.container.querySelectorAll(
      '.temporal-create-objective__definition label',
    ).length;
    create.unmount();

    const edit = show('edit');
    expect(structure(edit.container)).toEqual(createStructure);
    expect(
      edit.container.querySelectorAll(
        '.temporal-create-objective__definition label',
      ),
    ).toHaveLength(labels);
    expect(
      screen.getByRole('textbox', { name: 'Nome obiettivo' }),
    ).toBeTruthy();
    expect(
      screen.getByRole('combobox', { name: 'Tipo obiettivo' }),
    ).toBeTruthy();
    expect(
      screen.getByRole('spinbutton', { name: 'Valore obiettivo' }),
    ).toBeTruthy();
    expect(
      screen.getByRole('button', { name: 'Rimuovi obiettivo Corsa' }),
    ).toBeTruthy();
  });

  it('leaves create editing, kind changes, order and removal to owner callbacks', () => {
    const control = show('create');
    fireEvent.change(screen.getByRole('textbox', { name: 'Obiettivo 1' }), {
      target: { value: 'Camminare' },
    });
    expect(control.update).toHaveBeenCalledWith('local-objective', {
      label: 'Camminare',
    });
    fireEvent.change(
      screen.getByRole('combobox', { name: 'Tipo risultato obiettivo 1' }),
      { target: { value: 'range' } },
    );
    expect(control.changeKind).toHaveBeenCalledWith('local-objective', 'range');
    fireEvent.click(
      screen.getByRole('button', { name: 'Sposta obiettivo giù' }),
    );
    expect(control.move).toHaveBeenCalledWith(0, 1);
    fireEvent.click(screen.getByRole('button', { name: 'Rimuovi obiettivo' }));
    expect(control.remove).toHaveBeenCalledWith('local-objective');
  });

  it.each(['create', 'edit'] as const)(
    'keeps manual criteria independent of retired verification prompts in %s',
    (variant) => {
      show(variant);
      expect(
        screen.queryByRole('combobox', { name: 'Verifica obiettivo 1' }),
      ).toBeNull();
      expect(
        screen.getByRole('combobox', { name: 'Confronto obiettivo' }),
      ).toHaveProperty('value', 'gte');
      expect(screen.queryByRole('option', { name: 'Sessione' })).toBeNull();
    },
  );

  it('renders without i18next context for Activity Edit', () => {
    const view = show('edit');
    expect(
      screen.getByRole('textbox', { name: 'Nome obiettivo' }),
    ).toBeTruthy();
    expect(
      screen.getByRole('button', { name: 'Rimuovi obiettivo Corsa' }),
    ).toBeTruthy();
    view.unmount();
  });

  it('disables edit controls during a pending Activity mutation', () => {
    const result = show('edit', true);
    const row = result.container.querySelector<HTMLElement>(
      '[data-objective-id="local-objective"]',
    );
    expect(row).not.toBeNull();
    if (!row) return;
    for (const element of within(row).getAllByRole('button')) {
      expect(element.hasAttribute('disabled')).toBe(true);
    }
    expect(
      screen.getByRole('textbox', { name: 'Nome obiettivo' }),
    ).toHaveProperty('disabled', true);
    expect(
      screen.getByRole('combobox', { name: 'Tipo obiettivo' }),
    ).toHaveProperty('disabled', true);
  });
});

it.each(['create', 'edit'] as const)(
  'configures only Session metrics on a selected source in %s',
  (variant) => {
    const update = vi.fn();
    const props = {
      index: 0,
      total: 1,
      italian: true,
      variant,
      update,
      changeKind: vi.fn(),
      move: vi.fn(),
      remove: vi.fn(),
      sessions: [
        { slot: 0, name: 'Sessione attività' },
        { slot: 4, name: 'Corsa' },
      ],
    };
    const view = render(
      <TemporalObjectiveEditorRow {...props} objective={objective} />,
    );
    expect(screen.queryByLabelText('Sessione associata')).toBeNull();
    fireEvent.change(
      screen.getByRole('combobox', {
        name:
          variant === 'create'
            ? 'Tipo risultato obiettivo 1'
            : 'Tipo obiettivo',
      }),
      { target: { value: 'session' } },
    );
    expect(update).toHaveBeenCalledWith(
      objective.id,
      expect.objectContaining({
        unitCode: sessionUnit('active', 0),
        targetValue: '',
      }),
    );
    view.rerender(
      <TemporalObjectiveEditorRow
        {...props}
        objective={{ ...objective, unitCode: sessionUnit('active', 4) }}
      />,
    );
    expect(screen.getByLabelText('Sessione associata')).toHaveProperty(
      'value',
      '4',
    );
    expect(
      within(screen.getByLabelText('Misura')).getAllByRole('option'),
    ).toHaveLength(6);
    const target = within(screen.getByRole('group', { name: 'Target' }));
    expect(target.getAllByRole('textbox')).toHaveLength(3);
    update.mockClear();
    const seconds = target.getByRole('textbox', { name: 'Target: secondi' });
    fireEvent.change(seconds, { target: { value: '99' } });
    expect(seconds).toHaveProperty('value', '05');
    expect(update).not.toHaveBeenCalled();
    fireEvent.click(
      target.getByRole('button', { name: 'Target: aumenta 1 secondo' }),
    );
    expect(update).toHaveBeenLastCalledWith(objective.id, { targetValue: '6' });
    fireEvent.change(screen.getByLabelText('Misura'), {
      target: { value: 'performed' },
    });
    expect(update).toHaveBeenLastCalledWith(
      objective.id,
      expect.objectContaining({
        unitCode: sessionUnit('performed', 4),
        comparatorCode: 'eq',
        targetValue: '1',
      }),
    );
    view.rerender(
      <TemporalObjectiveEditorRow
        {...props}
        objective={{
          ...objective,
          unitCode: sessionUnit('performed', 4),
          targetValue: '1',
          comparatorCode: 'eq',
        }}
      />,
    );
    expect(screen.queryByLabelText('Regola')).toBeNull();
    expect(screen.queryByRole('spinbutton')).toBeNull();
  },
);

it.each(['create', 'edit'] as const)(
  'keeps duplicate Session names distinct and requires reassignment for a missing source in %s',
  (variant) => {
    const update = vi.fn();
    const props = {
      index: 0,
      total: 1,
      variant,
      italian: true,
      update,
      changeKind: vi.fn(),
      move: vi.fn(),
      remove: vi.fn(),
      objective: {
        ...objective,
        unitCode: sessionUnit('pauses', 4),
        comparatorCode: 'lte' as const,
        targetValue: '0',
      },
    };
    const first = { slot: 1, name: 'Corsa' };
    const second = { slot: 4, name: 'Corsa' };
    const view = render(
      <TemporalObjectiveEditorRow {...props} sessions={[second, first]} />,
    );
    const source = screen.getByLabelText('Sessione associata');
    expect(source).toHaveProperty('value', '4');
    expect(screen.getByRole('spinbutton', { name: 'Target' })).toHaveProperty(
      'value',
      '0',
    );
    expect(screen.queryByRole('group', { name: 'Target' })).toBeNull();
    view.rerender(
      <TemporalObjectiveEditorRow
        {...props}
        sessions={[first, { ...second, name: 'Salita' }]}
      />,
    );
    expect(source).toHaveProperty('value', '4');
    expect(
      within(source).getByRole('option', { name: '4 · Salita' }),
    ).toHaveProperty('selected', true);
    view.rerender(<TemporalObjectiveEditorRow {...props} sessions={[first]} />);
    expect(source.getAttribute('aria-invalid')).toBe('true');
    expect(
      within(source).getByRole('option', { name: 'Scegli una Sessione' }),
    ).toHaveProperty('selected', true);
    expect(update).not.toHaveBeenCalled();
    fireEvent.change(source, { target: { value: '1' } });
    expect(update).toHaveBeenCalledWith(objective.id, {
      unitCode: sessionUnit('pauses', 1),
    });
  },
);

it.each(['create', 'edit'] as const)(
  'rejects a typed reserved unit and clears old numeric thresholds on a duration switch in %s',
  (variant) => {
    const { update } = show(variant);
    const input = screen.getByRole('textbox', {
      name: variant === 'edit' ? 'Unità di misura' : 'Unità obiettivo',
    });
    fireEvent.change(input, {
      target: { value: ' @dante/v1/session/active/0' },
    });
    expect(update).toHaveBeenLastCalledWith(objective.id, { unitCode: 'km' });
    fireEvent.change(
      screen.getByRole('combobox', {
        name:
          variant === 'edit' ? 'Tipo obiettivo' : 'Tipo risultato obiettivo 1',
      }),
      { target: { value: 'duration' } },
    );
    expect(update).toHaveBeenLastCalledWith(objective.id, {
      unitCode: '@dante/v1/seconds',
      resultKind: 'quantity',
      comparatorCode: 'gte',
      targetValue: '',
      targetMin: '',
      targetMax: '',
    });
  },
);

it.each([
  ['@dante/v1/session/active/101', '1', 'unitCode'],
  ['@dante/v1/session/km/0', '1', 'unitCode'],
  ['@dante/v1/session/pauses/1', '0.5', 'targetValue'],
  ['@dante/v1/seconds', '-1', 'targetValue'],
  ['@dante/v1/seconds', '9007199254740992', 'targetValue'],
])(
  'rejects invalid measured definition %s with target %s at the responsible field',
  (unitCode, targetValue, field) => {
    expect(
      objectiveFieldIssues({ ...objective, unitCode, targetValue }),
    ).toEqual([expect.objectContaining({ field })]);
  },
);
