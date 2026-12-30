# 05 · Frontend, lavagna e stati di interazione

[Indice](README.md) · [Vincoli di partenza](01-base.md) · [Specifica della piattaforma](../../../../docs/frontend/home/world-focus-platform-contract.md) · [Regole di importazione](../../../../dependency-cruiser.config.mjs)

## 1. Moduli proposti nel frontend esistente

| Punto di ingresso | Responsabilità | Verifica |
|---|---|---|
| Route /worlds | Stato navigabile della panoramica, selezione del figlio, ritorno | L'outlet non monta due volte workspace o chat |
| Route /worlds/$worldId | Risoluzione dell'identità, origine, destinazione di ritorno, indisponibilità principale | Il link diretto funziona senza aver aperto l'elenco |
| world-focus/index.ts o confine pubblico consentito | Esporre pagina e contratti minimi | Nessuna route importa gli interni di una feature |
| model | Tipi, invarianti pure, ordinamento, intenzioni e risolutore del layout | Eseguibile senza React, rete o DOM |
| application | Letture, convalida dei payload, operazioni e riconciliazione | Nessuna dipendenza da UI e route |
| ui | Interazioni, stato effimero, focus, grafica e accessibilità | Gli eventi passano al caso d'uso competente |
| Client pubblico e adattatore | Traduzione da DTO a modello e classificazione degli errori | Nessun import profondo del client generato |
| AppShell | Topbar e contenimento della route | Nessun duplicato locale della navigazione generale |

Evolvere la feature esistente mediante esportazioni circoscritte è la prima opzione. Valutare una feature parallela solo se l'audit dei chiamanti dimostra confini incompatibili. In quel caso aggiornare esplicitamente le regole di dipendenza e mantenere una sola risoluzione dell'identità.

## 2. A chi appartiene lo stato

| Stato | Vita | Alla chiusura o al cambio di contesto |
|---|---|---|
| ID del Mondo e destinazione navigabile | URL e router | Risolvere nuovamente senza fidarsi della cronologia |
| Titolo, pagine e disposizione pubblicati | Server e proiezioni autorizzate | Invalidate dopo il comando. Rileggere la revisione corrente |
| Filtro, ordine e selezione | Panoramica | Ripristinare se compatibili. Evitare informazioni sensibili nell'URL |
| Bozza di modifica | Editor e base identificata | Conservare su conflitto entro lo stesso contesto. Politica di persistenza da decidere |
| Stato di un'operazione | Caso d'uso e ricevuta | Riconciliare anche se il pannello originario non è più montato |
| Pannelli, focus e trascinamento | Host di interazione | Annullare il gesto incompleto. Restituire focus al controllo ancora disponibile |
| Cursore per chat | Selezione, riferimenti e generazione | Fissare al messaggio. Non riassegnare al Mondo appena selezionato |
| Valori e statistiche | Produttore e proiezione autorizzata | Revoca, rettifica o cambio account comportano invalidazione |

Per il frontend esistente vale la distinzione tra selezione primaria e riferimenti di sostegno del [cursore](../../../../apps/web/src/features/world-focus/model/world-focus-context-reference.ts). Non serializzare l'albero React, eventi DOM o dati completi della chat nel salvataggio della pagina.

### Una risposta appartiene alla richiesta che l'ha generata

Verificare, secondo il caso, contesto autenticato corrente, ID del Mondo, pagina, risorsa o vista, scopo, generazione della richiesta e revisione della base. L'uguaglianza del numero di generazione da solo non basta. Due Mondi aperti in sequenza possono avere entrambi una prima richiesta.

Annullare il lavoro di lettura non più utile. Una mutazione può essere stata confermata anche dopo l'annullamento del trasporto. Separare la registrazione dell'esito dal suo effetto grafico. Se due viste leggono la stessa fonte, condividerne la proiezione solo quando scopo, soggetto, campi, filtri e autorizzazioni coincidono. Le chiavi delle cache non includono il token di sessione in chiaro.

## 3. Barra, chat e pannelli

Proposta di interazione da mostrare in V01. Tenere un solo proprietario delle dimensioni disponibili. La barra rimane raggiungibile con la chat aperta. Su larghezze ridotte evitare la somma rigida delle larghezze dei pannelli.

| Situazione | Comportamento proposto | Da provare |
|---|---|---|
| Panoramica, barra chiusa | Comandi essenziali con etichetta accessibile e segnale di stato | Uso senza hover e navigazione da tastiera |
| Barra espansa | Conservare icona, nome e destinazione del comando, con sottolivelli pertinenti | Tornare al comando che ha aperto il livello |
| Chat aperta | Pannello a sinistra dentro l'area, barra disponibile accanto, dimensionamento limitato | Focus di apertura, riduzione e chiusura. Nessun doppio scorrimento della pagina |
| Modifica con catalogo | Comparsa del selettore accanto alla barra. La posizione di rilascio usa lo spazio effettivo della lavagna | Inserire con chat aperta e richiuderla senza spostare i vicini in modo permanente |
| Analisi dettagliata | Pannello a destra se resta spazio utile. Su schermo stretto presentazione dedicata con ritorno | Mantenere selezione e periodo. Non perdere una bozza nel passaggio |
| Conferma distruttiva | Precedenza alla conferma, origine identificata, piena gestione da tastiera | Esc annulla prima la conferma, non l'intero Mondo |

Stabilire le soglie dai contenuti e dalle misurazioni del workspace. Per il dettaglio resta il confine WF0 tra 720 e 721 px. Nessun breakpoint interno può cambiare implicitamente la proprietà delle regioni esterne. Verificare anche zoom, preferenza per movimento ridotto, stringhe IT/EN lunghe e dispositivi senza puntatore preciso.

### Come riusare la chat senza accoppiare Home e Mondi

1. Censire struttura, dipendenze CSS, ID, gestione del focus e composizione della [superficie Home](../../../../apps/web/src/features/home/ui/ai-surface/ai-surface.tsx). I [parametri](../../../../apps/web/src/features/home/ui/ai-surface/surface-types.ts) includono una sessione opzionale. L'assenza di sessione, da sola, non dimostra l'assenza di chiamate.
2. Per l'anteprima isolata preferire un involucro puramente presentazionale con eventi di espansione, larghezza e chiusura. Condividere solo ciò che è realmente neutro tramite API pubblica o composizione dalla shell. Se l'estrazione richiede modifiche Home non previste, simulare localmente l'aspetto e documentare lo scarto.
3. Il mock non riceve credenziali, non carica cronologia, non invia testo e non espone pulsanti che pretendono di eseguire operazioni reali. Verificare le chiamate anche all'apertura e alla riapertura. La prova della chat reale appartiene a V08.
4. In V08 montare una sola superficie di conversazione attiva nel contesto. Risolvere l'eventuale compresenza con il compositore Focus esistente prima di aggiungere un altro destinatario di input. Prevedere un unico percorso di ripristino del focus.

## 4. Dal layout salvato alla superficie visibile

Distinguere tre livelli. **Disposizione primaria** con posizioni e ordine approvati. **Proiezione** per larghezza, pannelli e capacità di input attuali. **Anteprima** di una modifica. Solo un'azione esplicita di salvataggio aggiorna la prima.

Il compositore attuale ragiona anche per ampiezze 4, 6 e 12. Lo studio della lavagna propone 24 colonne. Un elemento largo 6 su 12 corrisponde a 12 su 24 soltanto quando il significato è davvero la metà dello spazio disponibile. Priorità, prominenza e scelta adattiva non forniscono coordinate x e y. Nessuna moltiplicazione automatica delle vecchie preferenze.

### Contratto del risolutore condiviso M-C03

**Ingressi.** Versione dell'algoritmo, revisione di base, griglia, rettangoli occupati, taglie ammesse, vincoli e intento. Il renderer descrive i propri requisiti. L'editor decide il posizionamento esterno. Le dimensioni canoniche sono indipendenti dai pixel di uno schermo.

1. Verificare ID unici, coordinate intere, larghezza e altezza positive, capacità e limiti. Escludere il vecchio rettangolo dell'elemento che si muove dal controllo contro se stesso.
2. Trasformare il puntatore in una posizione candidata tenendo conto di margine, scorrimento, spaziatura e zoom. Le aree occupate sono intervalli semiaperti. Due lati adiacenti non sono una collisione.
3. Per aggiunta automatica, proporre la prima posizione disponibile con scansione deterministica per riga e poi colonna fra le posizioni consentite. Per una destinazione esplicita non spostare silenziosamente altri elementi. In caso di impedimento mostrare un'alternativa o l'esito senza spazio.
4. Se la proiezione stretta non ha un inverso univoco, offrire riordino per destinazione logica o anteprima della disposizione primaria. Non salvare i pixel della proiezione.
5. Restituire differenze ordinate, elementi interessati, motivo di rifiuto e base. La conferma rivalida i vincoli sulla base corrente. Se l'effetto visibile cambia, serve una nuova anteprima.

**Esempio.** Su 24 colonne, A occupa da 0 incluso a 8 escluso, B da 12 a 24 nelle stesse quattro righe. Uno strumento di larghezza 4 e altezza 4 entra a x=8. Uno largo 5 non entra in quel vuoto. Se la riga successiva è disponibile da y=4, proporre x=0, y=4. L'apertura della chat può impilare A e B senza cambiare queste coordinate persistite.

### Gesti, contenuto e annullamento

In uso i controlli interni restano operativi. In modifica separare la presa per spostare il contenitore dalle azioni sul contenuto. Aggiunta con pulsante, doppio click, tastiera e trascinamento producono lo stesso tipo di intenzione. Un doppio click non deve generare anche due comandi di aggiunta singola. Ogni anteprima multipla entra in cronologia come gruppo. Annullarla preserva modifiche indipendenti successive e segnala conflitti sulle dipendenze. Annullare una posizione non annulla una sessione registrata o un pagamento.

## 5. Prestazioni da dimostrare

Raccogliere sullo stesso dispositivo apertura fino a primo uso, ritardo dell'interazione, durata di elaborazione del layout, frame durante trascinamento, occupazione memoria dopo aperture ripetute e richieste per pagina. Separare caricamento iniziale e ripetuto. Usare il riscontro già protetto in [Q2](../../../../apps/web/e2e/world-focus.spec.ts). Confrontare 0, 1, 12 e 100 Mondi e pagine con densità diverse come carichi di laboratorio, non limiti di prodotto.

Isolare le animazioni dalla persistenza. Durante il gesto usare anteprime locali e un solo comando al rilascio confermato. Caricare il grafo e le analisi pesanti solo quando servono. Valutare virtualizzazione, worker o librerie aggiuntive solo dopo aver identificato un costo riproducibile. Stabilire soglie misurate nel verticale e documentare eventuali peggioramenti rispetto alla baseline.
