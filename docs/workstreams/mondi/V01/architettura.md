# Architettura e implementazione · V01

[Indice](README.md) · [Ricognizione V00](../V00/01-base.md) · [Persistenza comune](../V00/04-persistenza.md) · [Contratti V01](contratti.md)

## Candidato esaminato

[Branch Mondi alla verifica](https://github.com/MattiaRubino/dante/tree/cd90e0c49bfd2d625e55b7f900f9248c5d9c96c9) e [AI alla verifica](https://github.com/MattiaRubino/dante/tree/7de620b2612612ac30d59537706aefb8c25a2b64) condividono la base 988804ba38ccbcb6a4be180fb2d946b4bd1d7329. Il confronto remoto conta 2 commit esclusivi Mondi, documentali, e 43 esclusivi AI. Fra i 191 percorsi del lato AI non risultano file sotto apps/web o packages. Sono cambiati chat, watches, mapping, recovery e migrazioni da 241 a 244. È un confronto di percorsi a queste revisioni. L'integrazione rimane da provare.

Prima di aprire il codice confrontare nuovamente entrambe le punte e il [piano 44](../../44-implementation-plan/README.md). Riesaminare il grafo Alembic e il manifest di ripristino sul candidato riunito. Generare lì la revisione in avanti. Non assegnare qui il numero successivo. Non eseguire un merge automatico come effetto della specifica.

## HLD · confini

```mermaid
flowchart TD
    R["Router protetto"] --> G["Catalogo personale"]
    R --> I{"Identità del dettaglio"}
    I -->|storica| F["Focus dimostrativo"]
    I -->|UUIDv7| D["Dettaglio personale"]
    I -->|invalida| X["Indisponibile"]
    G --> A["Applicazione Mondi"]
    D --> A
    G --> S["Pannello chat locale"]
    D --> S
    A --> C["Client pubblico"]
    C --> B["API con sessione"]
    B --> U["Casi d'uso e autorizzazione"]
    U --> P["Transazione PostgreSQL"]
```

La raccolta e il dettaglio condividono la cache per identità verificata. La cache non decide l'accesso. Il pannello locale non importa il trasporto AI. Nessun produttore Timeline, job asincrono o indicizzazione di conoscenza personale per la creazione manuale.

| Punto del candidato | Intervento da fare | Vincolo da preservare |
|---|---|---|
| [Route panoramica](../../../../apps/web/src/routes/_app.worlds.tsx) | Sostituire AppPlaceholderPage con la pagina esportata pubblicamente. Mantenere Outlet per il figlio | Non montare contemporaneamente due pagine o due chat |
| [Route dettaglio](../../../../apps/web/src/routes/_app.worlds.$worldId.tsx) | Classificare il parametro prima della risoluzione. Per gli ID personali leggere W02 anche senza passaggio dall'elenco | Mai costruire una fixture da un titolo o un record da un URL |
| [Fixture](../../../../apps/web/src/features/world-focus/model/world-focus-fixtures.ts) | Isolare i token body, music, travel, study, finance, relationships, work, growth, routine, projects | Conservare il resolver storico e il ritorno Home. Un Mondo chiamato Music resta personale |
| [API della feature](../../../../apps/web/src/features/world-focus/index.ts) | Esportare catalogo, dettaglio e tipi personali. Isolare i tipi del vecchio descrittore che richiede descrizione | Rispettare i [confini di importazione](../../../../dependency-cruiser.config.mjs) |
| [Superficie Home](../../../../apps/web/src/features/home/ui/ai-surface/ai-surface.tsx) | Riutilizzare la presentazione solo attraverso un confine pubblico che non avvii una sessione. In alternativa usare un presentatore locale isolato | Un solo focus attivo. Nessuna chiamata a cronologia, streaming o servizi AI |
| [Runtime API](../../../../packages/api-client/src/runtime/client.ts) | Operazioni documentate nel contratto backend, client rigenerato ed esposto dall'entry point | Nessuna modifica manuale ai file generati. Validare il payload prima di accettarlo |
| [Backend](../../../../apps/backend/README.md) | Modulo Mondi con adattatore HTTP, casi d'uso, regole pure, repository e unità di lavoro | Autorità della sessione attiva, controllo CSRF, DB e gestione errori comuni |

## LLD · stato nel browser

1. Il router controlla la sessione. Assegnare una generazione volatile al contesto autenticato e una alla navigazione. Le chiavi delle letture distinguono ambito, raccolta, criterio, ordine e cursore, oppure ambito e ID del dettaglio. Vietato usare token o indirizzo email come chiave. Tenere ricerca e nomi fuori dall'URL e dalle tracce.
2. Una sola query logica W01 alimenta tutti i renderer. La vista agisce sulla proiezione. Scartare pagine di generazioni precedenti, anche dopo annullamento tardivo. Accettare solo ID univoci e ordine coerente. Con cambio filtro azzerare il cursore. Alla scadenza rileggere dalla prima pagina una volta, poi offrire ripresa esplicita.
3. Il modulo conserva base, valori editabili e stato di invio. La conferma congela il comando e la sua chiave. Una nuova conferma dopo correzione è un nuovo intento. Mantenere il comando incerto nel gestore applicativo finché il contesto resta valido, anche dopo smontaggio della modale. Non salvare i testi in localStorage. Dopo ricarica completa rileggere il catalogo prima di proporre altre scritture. Una nuova intenzione non viene deduplicata per nome.
4. Su esito W03 valido invalidare la raccolta, risolvere W02 e navigare solo se sessione e destinazione sono ancora correnti. Un errore del dettaglio offre il ritento W02. Su W04 invalidare dettaglio e collezioni interessate, comprese le ricerche in cui il titolo può entrare o uscire. Su W06 rimuovere i dati personali dalla cache e impedire che richieste precedenti li reinseriscano.
5. Ingresso effettivo nel dettaglio dopo W02 genera W08 una volta per apertura visibile. Prefetch, cambio focus della finestra, retry, rendering doppio e cambio vista non sono aperture. La scrittura di un recente fallita non blocca il dettaglio. W07 serializza le richieste per ID. Se fallisce, ripristinare lo stato confermato e rileggere.
6. Sul cambio di account smontare i pannelli, annullare query pendenti e rimuovere dati, selezione, conversazione e cache del precedente contesto. A ogni nuova consegna verificare la generazione. Su ripristino dalla cache del browser rivalidare la sessione prima di mostrare contenuti privati.

## LLD · modello fisico candidato

Seguire la [costituzione PostgreSQL](../../../development/backend-cp6-02-postgresql-persistence-constitution.md) e il [Dictionary](../../../database/README.md). I nomi sono locali alla proposta. La FK del proprietario deve utilizzare il riferimento nativo già in uso per l'account, da verificare prima del DDL. Nessuna identità utente parallela.

| Relazione logica | Chiavi e campi minimi | Operazione critica |
|---|---|---|
| world | ID nativo UUIDv7 applicativo, proprietario, nome NFC, chiave di ricerca, icona, colore, revisione positiva, pagina iniziale, creazione e modifica UTC | Lettura sempre limitata al proprietario attivo. Unicità composta proprietario e ID per le FK subordinate |
| world_page | Identità UUIDv7, proprietario, Mondo, posizione iniziale, versione del formato | FK verso il Mondo e unicità di proprietario, Mondo e pagina. Prima pagina vuota senza ulteriore modulo |
| world_catalog_generation | Una riga per proprietario, contatore crescente | Invalida i cursori dopo una modifica visibile, creazione atomica al primo inserimento |
| world_personal_state | Una riga per proprietario e Mondo, preferito, revisione della preferenza, ultimo accesso UTC facoltativo | FK composta. Creare insieme al Mondo con preferito falso e revisione 1. Nessuna modifica della revisione del contenuto |
| world_operation | Unicità su ambito, attore e operationId. Tipo, impronta, esito minimo, riferimento tecnico, data e scadenza | Nessun titolo o testo libero nella ricevuta. La cancellazione del contenuto non deve cancellare automaticamente la prova del comando |
| world_removal_preview | Riferimento opaco, proprietario, attore, ID operazione, bersaglio, revisione, impronta dell'impatto e scadenza | Solo il comando corrispondente può consumarlo. Invalidare a variazione delle dipendenze |

**Integrità.** Preassegnare gli ID e inserire world, pagina e stato personale nella stessa transazione. La FK composta da world alla propria pagina iniziale è differibile fino al commit. La FK inversa impedisce pagine orfane. Nessuna unicità sul nome. L'ora non si ricava dagli UUID. Gli indici candidati seguono proprietario, data di creazione e ID per la raccolta, proprietario e ultimo accesso più ID per Recenti. Valutare indice parziale sui preferiti e indice di ricerca soltanto con dati e piani misurati. Nessun indice duplicato per una chiave già coperta.

**Scrittura.** Verificare sessione, corpo e autorizzazione. Riservare la chiave con vincolo univoco. Su collisione attendere l'esito concorrente, verificare diritto alla ricevuta, confrontare impronta e restituire l'esito minimo prima di provare la revisione corrente. Un nuovo comando blocca in ordine stabile Mondo, pagina interessata, stato personale e anteprima se coinvolti. Validare nuovamente diritto e basi. Mutare soltanto i campi consentiti. Scrivere la ricevuta e confermare nella stessa transazione. Su errore prima del commit annullare anche la prenotazione. Gestire la cancellazione dell'account secondo il protocollo comune del titolare. Nessun commit parziale.

**Rimozione.** W05 verifica il diritto e descrive la composizione. W06 ripete il calcolo sotto i blocchi concordati con tutti gli scrittori. Se cambiano impatto o revisione, annullare. Se si sceglie rimozione definitiva, eliminare esplicitamente le sole righe possedute, rispettando i vincoli differibili. Se si sceglie cestino, definire prima durata, recupero, stato e trattamento dei link. Vietare il percorso distruttivo finché la scelta non è chiusa. Nessuna fonte Temporal, misura o registrazione è di proprietà della vista.

## Introduzione e ritorno

1. Verificare head Alembic, titolarità, dipendenze, autorizzazioni e contratto di ripristino sull'albero reale. Aggiungere schema in avanti, mapping, Dictionary e registri richiesti. Le fixture rimangono nel frontend. Nessun popolamento implicito.
2. Qualificare W01–W03 e il client generato con PostgreSQL. Abilitare in ambiente di prova la pagina personale solo con un backend compatibile. Attivare le restanti operazioni dopo la prova del relativo percorso.
3. Arrestare il rilascio su accesso incrociato, doppia creazione, perdita di aggiornamento, chiamata AI imprevista o regressione dei link Home. Disabilitare gli ingressi personali e le nuove scritture, completare o riconciliare quelle in corso. Ripristinare il codice compatibile mantenendo le tabelle e le ricevute. Gli ID personali indisponibili devono dare un esito neutro.
4. Provare il ritorno in ambiente isolato con copie sintetiche. Confrontare ID, proprietario, pagina iniziale, revisioni e ricevute prima e dopo riattivazione. Testare il vecchio URL e una nuova creazione. Un rollback di UI non autorizza il downgrade distruttivo dello schema.
