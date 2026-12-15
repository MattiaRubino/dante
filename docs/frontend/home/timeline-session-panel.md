# Timeline — pannello delle Sessioni live

**Stato:** riferimento tecnico corrente della candidata Timeline.

Le regole complete sono nel
[contratto ufficiale Activity e Session](../../domain/decisions/activity-session-operational-lifecycle-v2.md#live-panel-availability-and-directional-controls).
Le secondarie configurate sono parti di esecuzione dell’Activity senza propri
orari/reminder o card Timeline. Le vecchie aggiunte B14 non governano il presente.

## Superficie e aggiornamento

Il controllo Sessioni è nella testata della Timeline. Il pannello non modale
resta entro i suoi limiti, senza modificare le colonne riservate della Home.
Raggruppa per Activity e mostra la principale solo se prevista, poi le secondarie
ammissibili. Nessuna principale sintetica per Activity con sole secondarie.
Il contatore riguarda le righe disponibili. X/Escape chiudono, ripristinando il
focus; il trigger consente di riaprire. La chiusura non ferma cronometri.

`GET /api/v1/temporal/session-panel` è una lettura aggregata self-scoped.
`list_self_session_panel_inputs` fornisce struttura/esecuzioni;
`list_self_activity_session_visuals` i tempi e le pause reali per la proiezione.
Sono letture, non scritture guidate dall’orologio e non una richiesta per riga.
Il controller si riallinea al boundary server, con riconciliazione limitata a
30 secondi, focus/visibility/online e invalidazioni canoniche. Il clock visivo
può avanzare tra letture senza creare fatti nel database.

Se un salvataggio nella Timeline o una modifica di Sessione invalida una
lettura in corso, il pannello scarta sia le righe sia gli errori di quella
lettura. Una sola rilettura in coda recupera lo stato aggiornato. Se questa
fallisce, restano visibili gli ultimi dati disponibili con i comandi
disabilitati e il pulsante «Riprova».

Il lead di cinque minuti si riferisce agli intervalli precisi dell’Activity;
per date/periodi grossolani non viene inventata una soglia al minuto.
Principale live, Pause/Resume/Stop, intervalli separati, periodo scaduto e
ammissione delle secondarie seguono il contratto centrale. La proiezione
visiva non modifica mai Schedule o tempi fattuali.

## Proprietari e prova

- UI: `timeline-session-panel.tsx` e relativo CSS; `use-session-panel.ts`.
- Backend: `session_panel_api.py`, runtime e capability PostgreSQL della gerarchia.
- Prove: `test_session_panel.py`, integrazione `test_session_panel.py` /
  `test_session_hierarchy.py`, test del controller e della UI vicini ai proprietari.
- [Da registrare e Cronologia](timeline-context-rail.md) sono superfici separate;
  [registrazioni retroattive](timeline-session-recording-editor.md) riusano la
  stessa verità, senza simulare Play/Pause/Stop.

Le evidenze 135–142 e i relativi gate restano nel ledger e in
`timeline-session-live-local-gate-2026-10-10.md`; non descrivono il confine attuale
né attestano un nuovo gate completo. I test nuovi/estesi vanno eseguiti sul loro
SHA nell’ambiente dell’owner.
