import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import {
  IconX,
  IconEdit,
  IconArchive,
  IconPin,
  IconMessageCircle,
  IconSearch,
  IconArrowLeft,
  IconChevronRight,
  IconChevronLeft,
} from '@tabler/icons-react';
import { useEffect, useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import type { ChatItem, ChatChange } from '@dante/api-client';
import type { Api } from './remote';
import symbol from '../../../../../../../assets/brand/logo/master/dante-symbol-master-v0.svg?url';

export function useLabels() {
  const { i18n } = useTranslation('common');
  const it = i18n.language.startsWith('it');
  return (italian: string, english: string) => (it ? italian : english);
}
export function Icon({
  label,
  children,
  run,
  disabled = false,
  extra = '',
}: {
  label: string;
  children: ReactNode;
  run: () => void;
  disabled?: boolean;
  extra?: string;
}) {
  return (
    <button
      type="button"
      className={'ic ' + extra}
      title={label}
      aria-label={label}
      onClick={run}
      disabled={disabled}
    >
      {children}
    </button>
  );
}
export function Library({
  overlay,
  api,
  current,
  within,
  pick,
  close,
  create,
}: {
  overlay: boolean;
  api: Api;
  current: string;
  within: boolean;
  pick: (item: ChatItem) => void;
  close: () => void;
  create: () => void;
}) {
  const t = useLabels();
  const [value, setValue] = useState('');
  const [query, setQuery] = useState('');
  const [archived, archive] = useState(false);
  const [offset, setOffset] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const timer = setTimeout(() => {
      setQuery(value.trim());
      setOffset(0);
    }, 225);
    return () => clearTimeout(timer);
  }, [value]);
  useEffect(() => {
    if (overlay || within) input.current?.focus({ preventScroll: true });
  }, [overlay, within]);
  const results = useQuery({
    queryKey: ['library', query, archived, offset, within ? current : null],
    queryFn: ({ signal }) =>
      api.library(
        { query, archived, offset, within: within ? current : null },
        signal,
      ),
    enabled: !within || !!query,
    gcTime: 0,
    refetchInterval: (state) =>
      state.state.data?.items.some((i) => i.pending) ? 2000 : false,
  });
  const placeholder = within
    ? t('Cerca in questa chat', 'Find in this chat')
    : t('Cerca nelle chat', 'Search chats');
  const items = results.data?.items ?? [];
  return (
    <aside
      className={'panel' + (overlay ? ' overlay' : '')}
      aria-label={t('Cronologia chat', 'Chat history')}
    >
      <div className="ptop">
        <img src={symbol} alt="" />
        <strong>DANTE</strong>
        <span className="grow" />
        <Icon label={t('Chiudi elenco', 'Close list')} run={close}>
          <IconX />
        </Icon>
      </div>
      <button type="button" className="newBtn" onClick={create}>
        <IconEdit />
        {t('Nuova chat', 'New chat')}
      </button>
      <label className="finder">
        <IconSearch />
        <input
          ref={input}
          type="search"
          autoComplete="off"
          maxLength={120}
          placeholder={placeholder}
          aria-label={placeholder}
          value={value}
          onChange={(e) => setValue(e.target.value)}
        />
      </label>
      <div className="items">
        {results.isError ? (
          <button className="link" onClick={() => void results.refetch()}>
            {t('Riprova', 'Try again')}
          </button>
        ) : within && !query ? null : results.isPending ||
          query !== value.trim() ? (
          <p className="noresults">…</p>
        ) : items.length === 0 ? (
          <p className="noresults">
            {t('Nessuna conversazione', 'No conversations')}
          </p>
        ) : (
          items.map((item, k) => (
            <div key={item.id + (item.match ?? '')}>
              {(k === 0 ||
                (!query && item.pinned !== items[k - 1]?.pinned)) && (
                <div className="group">
                  {query
                    ? t('Risultati', 'Results')
                    : archived
                      ? t('Archiviate', 'Archived')
                      : item.pinned
                        ? t('Fissate', 'Pinned')
                        : t('Recenti', 'Recent')}
                </div>
              )}
              <button
                type="button"
                aria-current={item.id === current ? 'true' : undefined}
                className={'it' + (item.id === current ? ' sel' : '')}
                onClick={() => pick(item)}
              >
                {item.archived ? (
                  <IconArchive />
                ) : item.pinned ? (
                  <IconPin />
                ) : (
                  <IconMessageCircle />
                )}
                <span>
                  {item.title}
                  {item.excerpt && <small>{item.excerpt}</small>}
                </span>
                {item.unread && (
                  <i role="img" aria-label={t('Da leggere', 'Unread')} />
                )}{' '}
                {item.pending && '…'}
              </button>
            </div>
          ))
        )}
        {!!offset && (
          <Icon
            label={t('Precedenti', 'Previous')}
            run={() => setOffset(offset - 30)}
          >
            <IconChevronLeft />
          </Icon>
        )}
        {results.data?.more && (
          <Icon
            label={t('Successive', 'Next')}
            run={() => setOffset(offset + 30)}
          >
            <IconChevronRight />
          </Icon>
        )}
      </div>
      {!within && (
        <div className="arch">
          <button
            className="it"
            type="button"
            onClick={() => {
              archive(!archived);
              setOffset(0);
              setValue('');
              setQuery('');
            }}
          >
            {archived ? (
              <>
                <IconArrowLeft />
                {t('Tutte le chat', 'All chats')}
              </>
            ) : (
              <>
                <IconArchive />
                {t('Archiviate', 'Archived')}
              </>
            )}
          </button>
        </div>
      )}
    </aside>
  );
}

export function Options({
  item,
  change,
  search,
  close,
}: {
  item: ChatItem;
  change: (action: ChatChange['action'], title?: string) => void;
  search: () => void;
  close: () => void;
}) {
  const [mode, set] = useState<'base' | 'rename' | 'delete'>('base');
  const [name, rename] = useState(item.title);
  const t = useLabels();
  const popup = useRef<HTMLDivElement>(null);
  useEffect(() => {
    popup.current
      ?.querySelector<HTMLElement>('input,button')
      ?.focus({ preventScroll: true });
    const outside = (e: PointerEvent) => {
      if (
        !popup.current?.contains(e.target as Node) &&
        !(e.target as Element).closest('.head .name')
      )
        close();
    };
    document.addEventListener('pointerdown', outside);
    return () => document.removeEventListener('pointerdown', outside);
  }, [mode, close]);
  return (
    <div
      className="popup"
      ref={popup}
      role="group"
      aria-label={t('Opzioni della chat', 'Chat options')}
      onBlur={(e) => {
        if (
          e.relatedTarget &&
          !e.currentTarget.contains(e.relatedTarget) &&
          !(e.relatedTarget as HTMLElement).closest('.head .name')
        )
          close();
      }}
    >
      {mode === 'base' ? (
        <>
          <button onClick={search}>
            <IconSearch />
            {t('Cerca in questa chat', 'Find in this chat')}
          </button>
          <button onClick={() => set('rename')}>
            <IconEdit />
            {t('Rinomina', 'Rename')}
          </button>
          <button onClick={() => change(item.pinned ? 'unpin' : 'pin')}>
            <IconPin />
            {item.pinned
              ? t('Rimuovi dalle fissate', 'Unpin')
              : t('Fissa', 'Pin')}
          </button>
          <button
            onClick={() => change(item.isolated ? 'unisolate' : 'isolate')}
          >
            {item.isolated
              ? t('Rimuovi isolamento', 'Remove isolation')
              : t('Isola chat', 'Isolate chat')}
          </button>
          <button onClick={() => change(item.archived ? 'restore' : 'archive')}>
            <IconArchive />
            {item.archived
              ? t('Ripristina', 'Restore')
              : t('Archivia', 'Archive')}
          </button>
          <button className="danger" onClick={() => set('delete')}>
            {t('Elimina', 'Delete')}
          </button>
        </>
      ) : mode === 'rename' ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (name.trim()) change('rename', name.trim());
          }}
        >
          <input
            aria-label={t('Titolo', 'Title')}
            maxLength={120}
            value={name}
            onChange={(e) => rename(e.target.value)}
          />
          <button type="submit" disabled={!name.trim()}>
            {t('Salva', 'Save')}
          </button>
        </form>
      ) : (
        <>
          <p>
            {t(
              'Eliminare anche tutte le versioni di',
              'Delete all versions of',
            )}{' '}
            «{item.title}»?
          </p>
          <button className="danger" onClick={() => change('delete')}>
            {t('Elimina definitivamente', 'Permanently delete')}
          </button>
        </>
      )}
      {mode !== 'base' && (
        <button onClick={close}>{t('Annulla', 'Cancel')}</button>
      )}
    </div>
  );
}
