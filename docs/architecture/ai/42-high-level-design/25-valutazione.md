# H25 · Valutazione, accettazione e promozione

[Indice 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b14b) · [Contratti](../43-low-level-design/25-qualificazione.md) · [Fonti](23-26-evidenze.md#h25) · [Scenari](../43-low-level-design/23-26-accettazione.md#ac25) · [Revisione](../43-low-level-design/23-26-revisione.md#insieme)

**22 dicembre 2026 · Disegno.** Una versione è qualificata per una capacità precisa, su una composizione identificabile e con un limite d’uso. «È migliore il modello B?» diventa «su quali richieste italiane possiamo sostituire A con B, con quali fonti, effetti e vincoli, e cosa facciamo se il risultato peggiora?».

## Una decisione già istruttiva nei dati di Dante

Il [confronto storico](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L1108-L1122) riporta 78/80 sia per Sol sia per l’adattiva. L’adattiva costa meno in quell’insieme, richiede 81 invii e presenta p95 maggiori. Sol sbaglia una piccola ottimizzazione in entrambe le lingue. L’adattiva sbaglia due vincoli di restituzione. La media identica nasconde sia una differenza di rischio sia una di costo e latenza. Quanto pesa una parola di troppo dipende dalla superficie. Una violazione innocua in una frase può rendere inutilizzabile un contratto fra componenti.

**Conseguenza per Dante.** Il calcolo di fattibilità resta verificabile fuori dal modello. La forma viene validata prima di alimentare un comando. Misuriamo anche quante volte il prodotto risolve davvero la richiesta dopo un rifiuto del validatore. Un sistema che si ferma sempre evita molti danni ma non realizza lo scopo. Quel confronto storico non qualifica i percorsi odierni.

## Su cosa decidere separatamente

| Strato | Domanda | Prova che può rispondere | Cosa resta fuori |
|---|---|---|---|
| Modello e adattatore | Capisce la clausola e restituisce una proposta utilizzabile? | Dati controllati, risposta, validazione, errori di protocollo e consumo | Autorità finale e stato persistito. |
| Dialogo e decisione | Risolve riferimenti, gestisce la correzione, propone il minimo chiarimento? | Sequenza di turni con stato iniziale e punti in cui la persona può correggere | Concorrenza reale, durata e commit. |
| Applicazione | Cambia solo ciò che è consentito e lo racconta fedelmente? | Lettura indipendente del dominio, esiti, uscite osservabili, accesso e vista finale | Qualità su una popolazione futura o su un hardware diverso. |
| Esercizio | Conserva il comportamento sotto carico, interruzione, variazione della versione e recupero? | Misura sulla configurazione obiettivo, riconciliazione e procedura di arresto | Estensione ad altri profili o soggetti senza nuova verifica. |

Un candidato può essere adatto a riassumere dati sintetici e privo di qualifica per dati personali. Un giudizio favorevole sul testo non supera l’assenza di prove sul confine dei dati.

## Dalla specifica alla copertura effettiva

I 404 scenari antecedenti e gli 80 di questo blocco costituiscono un catalogo di requisiti osservabili. Non servono 484 flussi browser. Si parte dall’invariante, dal primo confine che può violarlo e dall’ultimo luogo che ne prova l’esito. Per esempio, 12 formulazioni della stessa limitazione sulla serie possono condividere una struttura di dialogo parametrizzata. Una corsa fra due dispositivi e una perdita della risposta dopo commit richiedono prove differenti anche se alla fine si vede lo stesso orario.

| Tipo di danno | Regola di decisione | Esempio |
|---|---|---|
| Accesso indebito, effetto vietato, stato inventato, perdita di ritiro, doppio costo fuori limite | Un caso valido osservato blocca la capacità e le altre che condividono la causa. Nessuna compensazione statistica | Avviso inviato a un ex delegato. |
| Decisione errata ma contenuta | Misurare gravità, frequenza, recupero e lavoro imposto alla persona | Interprete propone la serie intera e la validazione la ferma. |
| Mancata utilità | Contare tutti gli incarichi eleggibili inclusi astensione e abbandono distinguendo i casi in cui fermarsi è corretto | Richiesta chiara a cui viene chiesta sempre conferma. |
| Preferenza o esperienza | Valutazione cieca e confronto fra alternative valide, distinto per contesto | Una spiegazione breve è sufficiente? Il pannello evita interruzioni inutili? |
| Mancanza di evidenza | Sospendere la conclusione interessata, registrando il motivo e la prova che manca | Il simulatore ha perso l’ultima risposta o il campione non contiene correzioni. |

## Tre confronti condizionati

Riprendiamo [il filtro del 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#filtro-prove). Le domande seguenti si aprono solo se l’analisi individua il relativo dubbio. Niente campagna generale per scegliere preventivamente tutta l’infrastruttura.

1. **Comprensione.** Con stato e validazione costanti, cambiare prima il modello. Poi fissare il modello e isolare il contributo di una seconda lettura mirata. Se la proposta ideale fallisce ugualmente, il difetto precede o segue il modello. Riaprire stato o contratto.
2. **Recupero.** Stabilire dove si perde la rettifica. Fra dati autorizzati e candidati può servire un altro recupero. Fra candidati e contesto può servire ordinamento o diversa composizione. Se è già nel contesto e viene ignorata, cambiare indice non affronta quel difetto.
3. **Pianificazione.** A parità di calendario, semantica e motore distinguere cosa può salvare una riparazione locale, quando debba estendersi e se serva una ricerca congiunta. Un programma valido è una cosa diversa da uno spostamento dimostrato necessario.

Le [specifiche](../43-low-level-design/25-qualificazione.md#c25-05) indicano cosa mantenere costante, i controesempi e quando fermarsi. Un confronto che non potrebbe cambiare una scelta rimane chiuso.

## Chi può promuovere cosa

Il proprietario del dominio definisce l’esito valido e i divieti. Chi propone una variante dichiara prima il miglioramento atteso e i costi tollerabili. Chi valuta controlla che i dati riservati alla decisione siano indipendenti e che il giudice riconosca gli errori importanti. Chi autorizza l’esercizio verifica configurazione, protezioni, capacità, scadenze e rientro. Si tratta di responsabilità logiche attribuibili nello stesso progetto, con motivazione e traccia delle eccezioni.

Si riusa la progressione P0–P8 della [base AI candidata](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L2920-L2946) per le integrazioni di modello. L’ammissione allo studio è separata dall’abilitazione al servizio. Una modifica solo di rendering percorre i controlli pertinenti alla superficie, alla veridicità e alla riservatezza. Una modifica al destinatario dei dati riapre l’istruttoria anche quando il modello porta lo stesso nome.

**Quando fermarsi.** Se la base soddisfa gli obblighi e il vantaggio della nuova soluzione è indeterminato, resta la base. Se la base viola un vincolo, contenerla immediatamente anche quando nessun candidato è pronto. Una prova insufficiente non autorizza il permanere di una violazione nota.
