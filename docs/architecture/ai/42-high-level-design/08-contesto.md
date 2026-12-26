# H08 · Come Dante decide quali informazioni usare

[Indice 42](README.md#indice) · [Scelte e fonti](08-evidenze.md) · [Contratti](../43-low-level-design/08-contratti.md) · [Composizione](../43-low-level-design/08-composizione.md) · [Continuità e ritiro](../43-low-level-design/08-continuita.md) · [Accettazione](../43-low-level-design/08-accettazione.md)

**Disegno del 22 dicembre 2026.** Il contesto è l’insieme di informazioni che un componente può utilizzare per una precisa decisione, in una determinata revisione del lavoro. La domanda di progetto è «se tolgo questa informazione, quale conclusione, limite o possibilità di correzione cambia?». Se la risposta è nessuna, l’informazione rimane fuori da quella vista. Se è decisiva ma non utilizzabile, Dante rende esplicito il limite e cerca una strada ammessa.

<a id="seconda"></a>

## Una richiesta che occupa quattro parole e richiede cinque verifiche

Giovedì 14 gennaio 2027 Dante propone due alternative per una sessione di inglese. La prima è una lezione individuale, la seconda un laboratorio di conversazione di 45 minuti. La persona aveva scritto «non spostare gli impegni esistenti». In seguito chiede quanto ha studiato a ottobre. Quando torna al piano scrive «la seconda, ma venerdì». Nel frattempo la disponibilità è cambiata e il catalogo ha invertito l’ordine delle proposte.

| Domanda | Dove cercare | Conseguenza |
|---|---|---|
| A che cosa si riferisce «seconda»? | Lista effettivamente presentata nel ramo autorizzato, eventuale selezione e domanda rimasta aperta. | Risolvere il laboratorio tramite l’identità dell’opzione mostrata. L’ordine attuale del catalogo è irrilevante. |
| Che cosa resta del lavoro precedente? | Scopo, durata, divieti, eccezioni e stato della proposta. | Conservare i 45 minuti se ancora applicabili. Mantenere il divieto anche se non compare nel turno recente. |
| Quale venerdì? | Istante del turno, fuso applicabile e settimana di riferimento del piano. | Se la vista riguarda questa settimana, il 15 gennaio. Se la persona stava confrontando due settimane e il giorno resta dubbio, chiedere quale data. |
| Il laboratorio è disponibile e compatibile? | Versione attuale dell’offerta e disponibilità del calendario per la nuova data. | Ricalcolare la fattibilità. La vecchia verifica di giovedì non dimostra niente su venerdì. |
| Che cosa si può affermare o fare? | Mandato attuale, risultato verificato e destinatario. | Restituire una nuova proposta, segnalare l’incompatibilità o chiedere il dato mancante. Nessuna prenotazione ereditata. |

Se il venerdì il laboratorio è offerto alle 16 e la fascia è libera, una risposta adeguata è «La seconda proposta era il laboratorio di conversazione. Venerdì 15 puoi farlo dalle 16 alle 16.45 senza spostare nulla. Vuoi tenere questa proposta?». Se esistono due liste plausibili, chiedere prima «Intendi la seconda lezione o il secondo orario?». Il totale di ottobre entra nel calcolo solo se una regola del piano dipende da quel totale.

Il seguito «anzi 30, solo questa volta» è ancora più istruttivo. Un laboratorio a durata fissa di 45 minuti potrebbe essere incompatibile con la nuova richiesta. Ridurre la durata dell’attività locale senza verificare l’offerta produrrebbe una proposta impossibile. Rileggere la condizione del corso, mantenere la preferenza di base e chiedere se cercare una sessione diversa. Questo collega H08 alla regia di [H06](06-orchestrazione.md#dialogo), alla decisione H12 e ai vincoli H13.

<a id="struttura"></a>

## Scelta per Dante

Una lettura distribuita su più pagine può sostenere la risposta solo se tutte le parti conservano lo stesso significato. Se il produttore cambia definizione o interprete durante la lettura, scartare i risultati provvisori. Anche un conflitto fra copie di una revisione ormai superata rende inaffidabile quella lettura. [Verifiche](../../../workstreams/44-implementation-plan/registro.md#fonti-identita).

Userei **stato esplicito del lavoro, cronologia mirata e letture progressive delle fonti**. Il coordinamento resta nel monolite modulare sul server. L’applicazione conosce mandato, significato delle fonti e stato corrente. Gli adattatori preparano soltanto ciò che serve a ciascun destinatario. PostgreSQL rimane il riferimento dei domini che possiedono i dati. Nessun servizio separato, archivio universale di prompt o indice vettoriale obbligatorio per risolvere una posizione già identificata.

```mermaid
flowchart TD
    A["Turno e perimetro ammesso"] --> B{"Comando già risolto?"}
    B -->|Sì| C["Dominio e verifiche dirette"]
    B -->|No| D["Vista iniziale con vincoli e riferimenti"]
    D --> E["P1 o P2 riconosce le parti"]
    E --> F{"Quale premessa manca?"}
    F -->|Dato identificabile| G["Lettura o ricerca autorizzata"]
    F -->|Scelta della persona| H["Chiarimento mirato"]
    F -->|Nessuna| I["Verifica la vista per il destinatario"]
    G --> J{"Nuova prova utilizzabile?"}
    J -->|Sì| K["P3 aggiorna le parti dipendenti"]
    K --> F
    J -->|No| L["Limita o ferma la parte"]
    I -->|Ammessa| C
    I -->|Insufficiente| L
    C --> M["Verifica esiti e destinatario finale"]
    L --> M
    H --> M
```

La figura rappresenta una decisione alla volta. Anche P2 riceve una vista verificata prima dell’invio. Il ritorno P3 richiede progresso, autorizzazione, tempo e risorse disponibili. Una vista pronta per interpretare «venerdì» può essere insufficiente per sostenere «venerdì è libero». Una successiva revoca può rendere inutilizzabile ciò che prima era pronto.

### Dove si conserva ogni cosa

| Oggetto | Responsabilità | Durata logica e confine |
|---|---|---|
| Stato di turno | Canale e regia H06. Richiesta, revisione, modalità e obiettivo attuale. | Fino alla chiusura o riconciliazione del turno nel perimetro ammesso. |
| Stato di lavoro | Proprietario della proposta o dell’incarico. Vincoli, basi, decisioni aperte e termini. | Può attraversare turni e dispositivi se il servizio lo prevede. Un incarico autonomo ha regole proprie. |
| Vista presentata | Superficie e servizio che ha emesso le opzioni. Versione, ordine e porzione esposta. | Riferibile finché autorizzata e necessaria alla scelta. Il riferimento non mantiene in vita una fonte ritirata. |
| Cronologia | Chat. Scambi, ramo, citazioni e correzioni consultabili. | Utile per ricostruire il perché. Recupero di un altro ramo subordinato ad ambito e accesso. |
| Dati operativi | Temporal, obiettivi e altri proprietari. | Lettura canonica e validità secondo il dominio. Un vecchio messaggio non aggiorna un evento. |
| Memoria e apprendimento | H09 e H11. Fatti candidati, regole adottate, osservazioni e stime. | Ammissibilità separata per conservare, usare o ritirare. Un dato corretto può essere irrilevante oggi. |
| Vista del destinatario | Componente di contesto di Intelligence. Solo informazioni ammesse per quello scopo. | Ricostruibile per tentativo nei limiti delle fonti superstiti. Nessun salvataggio integrale per impostazione iniziale. |
| Riscontri | Servizio proprietario, gateway e verifica. | Distinguere ciò che è stato esposto, ciò che fonda il risultato e ciò che è realmente avvenuto. |

<a id="progressione"></a>

## Come si evita il circolo fra comprensione e recupero

**Prima di interpretare.** Il server determina l’identità e l’ambito consentito. Raccoglie il turno, la distinzione tra istruzione e dati riportati, gli eventuali vincoli applicabili e gli indizi strettamente necessari a risolvere la continuità. Un riferimento esplicito a una bozza può giustificarne subito la lettura mirata. Una domanda autonoma di cultura generale non giustifica la ricerca nel diario.

**Dopo avere riconosciuto lo scopo.** Si descrive il vuoto da colmare. «A che ora è la lezione?» richiede il calendario. «A che ora preferisco studiare?» richiede un riferimento personale autorizzato. «Quando studio meglio?» richiede risultati comparabili, condizioni e incertezza. Una preferenza, una prenotazione e un rendimento osservato possono indicare tre orari diversi senza contraddirsi.

**Prima di delegare.** Al pianificatore possono bastare blocchi occupati e flessibilità, al lettore del regolamento il passaggio pertinente e la sua edizione. Il coordinatore ricompone le due risposte. Se il motivo privato di un’assenza è irrilevante, nessuno dei due deve conoscerlo. Anche la combinazione di due dati innocui può rivelare un’informazione sensibile. La valutazione va ripetuta sull’insieme effettivo.

**Prima della risposta.** Si verifica cosa si può ancora affermare, su quale base e a chi. Se la persona passa da una conversazione privata a una condivisa, ripartire dalle fonti utilizzabili in quella destinazione. Oscurare due nomi nella risposta privata potrebbe lasciare una conclusione ricavata da informazioni escluse.

<a id="h05"></a>

## Il percorso H05 con il minimo necessario

Nel [caso dell’avviso](05-lavoro.md#caso) l’obiettivo è trovare 45 minuti consecutivi fra le 15 e le 18 e, sotto condizione, monitorare fino a prima delle 14.

| Fase | Informazioni sufficienti | Informazioni da tenere fuori | Cosa cambia se mancano |
|---|---|---|---|
| Interpretazione | Tre segmenti originali, loro modalità e categorie del [profilo H07](../43-low-level-design/07-contratti.md#c07-01). | Titoli e partecipanti agli eventi, biografia, credenziali. | Il segmento col divieto assente impedisce di considerare integra la richiesta. |
| Risoluzione | Istante, fuso, soggetto, durata, continuità, termine, significato dell’avviso. | Preferenze di pianificazione se la domanda è solo di disponibilità. | Un dubbio sul tipo di avviso lascia disponibile la lettura autonoma. |
| Lettura | Ambito calendario, intervallo, durata, regola di occupazione, autorizzazione e copertura. | Testo completo della chat e contenuti privati estranei al calcolo. | Una fonte incompleta produce UNKNOWN per H05, anche se compare uno spazio candidato. |
| Ammissione | Risultato NO_WINDOW attuale, base coerente, richiesta risolta, destinatario, cadenza, termine e mandato. | Prompt e cronologia del modello. | Se manca la capacità di assolvere l’incarico, nessuna promessa. |
| Controllo sul server | Identità e revisione dell’incarico, stato, limiti, diritti e nuova lettura della fascia. | Chat originale quando il mandato è autonomo. | Se una dipendenza essenziale è ritirata, fermare il passaggio interessato secondo H05. |
| Pubblicazione | Finestra verificata, orario del controllo, stato dell’incarico e accesso del destinatario. | Ragioni per cui gli altri intervalli erano occupati. | Rileggere se la fascia è cambiata. Vietata una seconda card per compensare l’incertezza. |

Il caso mostra un risparmio strutturale. Una volta risolta la richiesta e ammesso l’incarico autonomo, i controlli periodici possono procedere senza ripassare dal modello e senza mantenere una sessione del provider. L’ammissibilità effettiva del servizio resta soggetta a H14–H16.

<a id="famiglie"></a>

## Verifica sulle sei famiglie di prodotto

| Famiglia di H01 | Che cosa deve entrare | Confine oltre il quale cambierebbe la risposta |
|---|---|---|
| Riprendere un’altra conversazione e fermarsi | Ramo indicato, decisioni adottate, proposte ancora aperte, citazioni decisive e rettifiche. | La ricerca parziale consente un riepilogo delimitato. «Poi ti dico io» impedisce di proseguire una procedura. |
| Interpretare un programma | Edizione, tabella e intestazioni, eccezioni, nota collegata e testo originale se si cita. | Un estratto privo della nota sui prerequisiti limita l’interpretazione. L’ingresso di documenti rimane condizionato al perimetro H10. |
| Decidere se iniziare | Criteri della persona, tempo disponibile, alternative concretamente praticabili, stime e limiti. | Una preferenza non scarta di nascosto alternative migliori. Separare vincoli rigidi e ordinamento suggerito. |
| Spostare solo se indispensabile | Oggetti protetti, eccezioni di serie, sessioni già registrate, spazio di ricerca e prova di fattibilità. | Una ricerca interrotta non dimostra necessità di spostamento. |
| Avvisare entro un termine | Condizione, stato di lavoro, copertura, scadenza, canale e riscontro. | Disponibilità verificata, pubblicazione e lettura della persona sono eventi distinti. |
| Capire se si sta migliorando | Registrazioni effettive, occasioni, criteri comparabili, circostanze e qualità della prova. | Tempo programmato, registrazione di zero minuti, attività non svolta e dato da verificare hanno significati diversi. H11 decide l’inferenza. |

## Cosa ho scelto e che cosa potrebbe cambiare

- **Stato del lavoro come riferimento principale per la continuità.** La cronologia resta utile per parole esatte, motivazioni e disambiguazione. Una ricostruzione dalla sola chat diventa fragile quando cambiano ramo, dispositivo o ordine di esposizione.
- **Lettura strutturata prima della ricerca libera se l’oggetto è noto.** Considerare ricerca lessicale e semantica combinate per brani non identificati. Il vantaggio deve emergere sui casi privi di corrispondenza letterale. Un indice non decide l’autorità.
- **Composizione controllata da Dante per conseguenze operative.** L’eventuale compattazione remota è un’ottimizzazione di continuità soggetta a qualificazione. Il costo di cambiare fornitore rimane contenuto se le premesse decisive restano ricostruibili localmente.
- **Nessun numero universale di messaggi o token.** I limiti operativi dipendono da modello, adattatore, capacità, scopo e prove di qualificazione. Le quote commerciali possono cambiare risorse e percorsi ammessi, senza attenuare un divieto o ampliare diritti.
- **Conservazione minima delle dipendenze.** Per una decisione correggibile serve poter risalire alle fonti ammesse. Se il contenuto è stato legittimamente rimosso, accettare che il risultato non sia più riproducibile e impedire il riuso incompatibile.

Il [percorso di riuso in H09](09-memoria.md#automatico) applica questi confini a una dichiarazione personale ripresa in un’altra conversazione. La [specifica di ritiro](../43-low-level-design/09-controllo.md#c09-16) chiarisce quando una prova indipendente è ancora sufficiente.

Le [evidenze](08-evidenze.md) spiegano il peso di ciascuna alternativa. I [criteri tecnici](../43-low-level-design/08-accettazione.md#uscita) precisano le condizioni ancora necessarie prima dello sviluppo.
