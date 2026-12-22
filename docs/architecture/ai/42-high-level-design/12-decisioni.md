# H12 · Decisioni, criteri e risultati

[Mappa 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r04) · [Contratti](../43-low-level-design/12-criteri.md) · [Fonti e codice](10-14-evidenze.md#h12) · [Scenari](../43-low-level-design/10-14-accettazione.md#ac12) · [Revisione](../43-low-level-design/10-14-revisione.md)

**22 dicembre 2026 · Architettura.** H12 traduce «mi conviene?» in una decisione che la persona possa controllare. Specifica cosa confrontare e quali differenze meritano di essere mostrate. Il dominio conserva l’autorità sulle misure, H13 restituisce piani verificati, H15 disciplina eventuali azioni.

## Dal desiderio al criterio

Nel [corso di inglese](10-ricerca.md#caso) distinguere lavoro aggiuntivo, obiettivo settimanale e apprendimento della lingua. Il primo chiede 120 minuti nuovi. Il secondo può essere già parzialmente soddisfatto. Il terzo richiede indicatori diversi dal tempo trascorso. Prima di fare un piano verificare quale domanda sia stata posta. Se l’obiettivo settimanale è noto e la persona chiede il residuo, usare il consuntivo del dominio. Se resta un dubbio che cambia il piano, mostrare la differenza o chiedere solo quel dato.

| Strato | Decisione | Chi può cambiarla |
|---|---|---|
| Mandato | Mostrare possibilità, agenda invariata. | Istruzione autorizzata successiva. Una preferenza appresa non amplia mai il mandato. |
| Criterio di riuscita | 120 minuti di esercizio valido entro la settimana. | Proprietario dell’obiettivo con nuova revisione e decorrenza. |
| Metodo | Sedute di 30–60 minuti, preparazione aggiuntiva e al massimo una seduta al giorno. | Versione di metodo applicabile. Una variante va esplicitata. |
| Vincoli | Finestre effettive e impegni intoccabili. | Dominio e titolare secondo le facoltà disponibili. |
| Preferenze | Preservare le serate, ridurre preparazioni, evitare frammentazione. | La persona può ordinarle. H11 interviene solo nello spazio residuo. |
| Qualità dell’evidenza | Copertura di calendario, incertezza della durata, compatibilità dei risultati. | Nuove osservazioni o nuova verifica. Un punteggio non crea una prova mancante. |

## Fare emergere la vera scelta

Fissiamo quattro finestre sintetiche di martedì sera, venerdì pomeriggio, sabato mattina e domenica mattina, rispettivamente di 70, 70, 50 e 40 minuti. Tutte le altre sono escluse. Le 120 unità sono minuti di esercizio aggiuntivo e la persona ha definito la sera dalle 18. Le opzioni seguenti sono esempi verificabili a mano. La [specifica H13](../43-low-level-design/13-piani.md#c13-03) precisa tempi e limiti.

| Piano | Minuti attivi in ordine di finestra | Occupazione | Serate | Differenza utile |
|---|---|---|---|---|
| A | 60, 60, 0, 0 | 140 min | 1 | Due giorni liberi nel fine settimana. |
| B | 0, 50, 40, 30 | 150 min | 0 | Conserva la sera, usa entrambi i giorni del fine settimana. |
| C | 30, 30, 30, 30 | 160 min | 1 | Sedute brevi, quattro preparazioni. |
| D | 0, 60, 40, 0 | 120 min | 0 | Restano 20 minuti attivi. Non soddisfa la richiesta completa. |

Se preservare le serate è il primo criterio flessibile, consiglierei B. A è utile da mostrare perché risparmia dieci minuti di preparazione e libera il fine settimana. C ha valore se il carico per seduta conta più della frammentazione. D è un eventuale piano parziale. Se il metodo richiede esattamente due sedute, B e C escono dall’insieme. Se la sera è vietata e i giorni sono al massimo due, il problema cambia ancora.

**Risposta leggibile.** «Sì, senza spostare nulla. Per tenerti libera la sera puoi fare 50 minuti venerdì, 40 sabato e 30 domenica. Con la preparazione occuperesti due ore e mezza. Se vuoi il weekend libero, c’è anche la soluzione di martedì sera e venerdì, un’ora di esercizio per volta». Nessuna registrazione o attivazione è deducibile da questa risposta.

## Procedura di decisione

1. **Filtro di ammissibilità.** Classificare piani verificati, esclusi, condizionati e ignoti. Separare le alternative che cambiano mandato o metodo.
2. **Risultato e scadenza.** A parità di obiettivo valutare lavoro valido, requisiti rimasti e dipendenze. I passi obbligatori prevalgono sulla somma di attività facoltative.
3. **Confronto fra alternative valide.** Eliminare duplicati di significato. Individuare alternative dominate solo rispetto ai criteri noti e comparabili. Conservare scelte che esprimono compromessi materiali.
4. **Ordine e sensibilità.** Usare prima le priorità esplicite. Se l’ordine fra due criteri ignoti inverte il consiglio, mostrare entrambe le possibilità. Chiedere prima di scegliere per conto della persona quando quel conflitto eccede la delega.
5. **Presentazione a H07.** Collegare la raccomandazione a una ragione controllabile e all’alternativa sacrificata. Rendere visibile il limite che può rovesciare il risultato. Una lista breve è una selezione, salvo prova di esaustività.

## Perché evitare un voto universale

Un’ora libera nel fine settimana, due spostamenti, un prerequisito e la probabilità di completare un corso non sono unità sommabili. La soluzione iniziale combina regole di dominio, livelli di priorità e confronti fra alternative non dominate. I pesi hanno senso solo fra criteri realmente compensabili con scale stabili e preferenze motivate. Un obiettivo numerico nascosto creerebbe scambi che la persona non ha scelto.

Il calcolo avviene in funzioni deterministiche del servizio, con SQL per contributi e finestre. Se il numero di piani cresce usare H13 per ottenere estremi e rappresentanti diversi anziché ordinare il prodotto cartesiano in memoria. Un generatore linguistico può spiegare gli esiti e presentare un’ipotesi alternativa. Le quantità pubblicate provengono dai risultati controllati.

## «Riesco a mantenerlo?» e «Sto migliorando?»

Una settimana fattibile è evidenza limitata per un corso di due mesi. Richiedere periodi rilevanti, appuntamenti protetti, variazioni plausibili, recuperi disponibili e soglia oltre cui il metodo cambia. Per B, perdere la domenica lascia 100 minuti sulle due finestre diurne residue. La sera di martedì è un recupero reale solo prima che sia trascorsa. A calendario avanzato un’alternativa storica non salva il piano.

Per valutare il progresso distinguere quantità programmata, eseguita, risultato dichiarato e risultato validato. Con più minuti di studio e nessuna misura comparabile del livello, Dante può dire che l’impegno è aumentato. Per affermare che l’inglese è migliorato servono evidenze comparabili. Per attribuirlo a Dante servirebbe un disegno ulteriore. Le tre affermazioni hanno soglie di prova diverse.
