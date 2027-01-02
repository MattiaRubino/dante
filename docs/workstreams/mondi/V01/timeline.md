# V01 · Rendere disponibili gli elementi della Timeline nei Mondi

[Indice](README.md) · [Eliminazione](eliminazione.md) · [Database](database.md) · [Relazione](../../../database/dictionary/tables/world_timeline_link.json)

## Cosa può fare l’utente

Sotto Area, in Crea rapido, Crea avanzato e Modifica, il campo Mondi offre la stessa ricerca e lo stesso elenco per Attività ed Eventi. Accetta da zero a 99 Mondi personali esistenti, con l’ordine scelto dall’utente. Il nome non identifica il Mondo. Due nomi uguali rimangono due opzioni distinte. Icona e colore provengono dal catalogo e la Life Area continua a governare l’aspetto dell’impegno.

Il menu rimane aperto tra le selezioni. Tutti e Selezionati filtrano la stessa lista. Frecce e Invio cambiano la selezione, Esc chiude il menu. Fine chiude la lista senza inviare il modulo. Al limite si possono rimuovere elementi. La X rimuove un’associazione dalla bozza. Solo il salvataggio del modulo la rende effettiva.

Le etichette vanno a capo intere, con ellissi per i nomi lunghi, nome completo nel titolo e scorrimento oltre tre righe. L’inspector mostra solo le associazioni effettive, anche in assenza di Area. Il pulsante +N espande l’elenco, Mostra meno torna alla prima riga. Senza associazioni la sezione è assente.

## Contratto di disponibilità

| Percorso | Lettura | Scrittura |
|---|---|---|
| Crea rapido e avanzato | GET /api/v1/temporal/worlds | world_refs opzionale nel comando di creazione |
| Attività ed Evento singoli | subject_kind activity o event con subject_ref nativo | worlds nel salvataggio atomico |
| Solo questa istanza | occurrence con riferimento dell’occorrenza oppure activity materializzata | sostituzione locale, compreso l’insieme vuoto |
| Questa e le successive, dalla prossima | series con riferimento dell’occorrenza selezionata | stessa selezione nella richiesta di anteprima e nella conferma |

Il contesto autenticato determina account e persona. La risposta contiene items con id, name, icon e color e selected con i riferimenti ordinati. Nessun campo di configurazione della lavagna è richiesto. Una risposta tardiva di un altro elemento viene ignorata. Il catalogo è ricaricato all’apertura. Una bozza ripresa dal Vault conserva gli ID e permette di rimuovere i riferimenti diventati indisponibili.

In modifica, omettere worlds conserva la selezione. Per modificarla inviare expected con l’elenco letto e refs con quello desiderato. Un elenco vuoto esplicito rimuove l’ultimo legame. Il server controlla appartenenza, identità, duplicati, limite e concorrenza. Un riferimento indisponibile o una selezione superata richiedono una nuova lettura. Le modifiche avvengono nella transazione Temporal insieme agli altri campi. Un rifiuto annulla anche gli altri effetti. L’identità del comando di creazione include la selezione quando presente. Un replay non ripristina collegamenti rimossi successivamente.

## Persistenza e serie

La [migrazione 255](../../../../apps/backend/migrations/versions/20270115_255_world_timeline.py) aggiunge world_timeline_link. Una sola delle cinque chiavi native deve coincidere con il destinatario. Le posizioni 1–99 contengono i Mondi e lo slot 0 è riservato all’eccezione di un’occorrenza. L’eccezione sopravvive alla rimozione dell’ultimo Mondo per evitare che ricompaiano associazioni ereditate. Il controllo delle istanze protette riconosce l’eccezione locale anche quando nessun altro campo cambia.

Una nuova serie scrive sullo stato di ricorrenza. L’istanza eredita dal proprio stato finché non viene modificata localmente. La conversione di un impegno esistente trasferisce la selezione al nuovo stato. La revisione della serie copia i riferimenti precedenti, oppure li sostituisce se il comando lo richiede. Gli stati storici rimangono distinti. Per il primo Evento convertito vale il puntatore alla struttura effettiva. L’anteprima è vincolata alla scelta inviata e una nuova selezione invalida la conferma aperta.

## Eliminazione e confini

Le chiavi esterne rimuovono i soli collegamenti quando scompare uno dei due estremi. Eliminare o scollegare un impegno non elimina il Mondo. Eliminare un Mondo lascia intatti gli altri collegamenti e i dati Temporal. Le bozze non confermate non diventano collegamenti. Le identità storiche che Temporal mantiene non vanno conteggiate come impegni futuri attivi.

Questo verticale abilita l’uso da parte dei Mondi. Nessun dato viene trasferito automaticamente agli strumenti. Non sono introdotti comandi di creazione o rimozione del Mondo nella Timeline. La [scelta sugli impegni futuri](eliminazione.md) appartiene alla futura conferma W05/W06. Deve conservare il passato, escludere gli impegni condivisi, ricontrollare l’impatto e richiedere una scelta per gli ultimi legami futuri idonei. Nessuna cancellazione di impegni tramite cascata SQL.

## Verifica

- [PostgreSQL](../../../../apps/backend/tests/integration/database/test_world_catalog.py) copre vincoli, ambito personale, accessi, rollback, rimozione selettiva e selezione superata.
- [Componente](../../../../apps/web/src/features/temporal/temporal-worlds.test.tsx) e [creazione](../../../../apps/web/src/features/temporal-create/ui/temporal-create-entry-authoring.test.tsx) coprono ricerca, omonimi, tastiera, limite, bozze, errori di rete e passaggio rapido/avanzato.
- [Playwright](../../../../apps/web/e2e/auth/temporal-worlds.spec.ts) usa gli account sintetici 641–658 dello stack autenticato, sei per browser. Il catalogo è predisposto solo nel database effimero dei test.

Dalla radice del progetto, con i prerequisiti dello stack di test installati, eseguire

```sh
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --project=chromium --workers=1 temporal-worlds.spec.ts
```

