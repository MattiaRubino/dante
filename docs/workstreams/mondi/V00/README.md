# V00 · Architettura comune dei Mondi

[Roadmap operativa](../ROADMAP.md) · [Indice degli studi](../README.md) · [Primo percorso](03-primo-percorso.md) · [Scelte da discutere](07-decisioni.md)

**Consegna di progettazione sul candidato.** Il risultato di V00 è rendere possibile progettare V01 senza dover decidere già come salvare una dieta o calcolare la correlazione fra corsa e sonno. Non ci sono nuove rotte HTTP, migrazioni o capacità AI attive in questa consegna.

## Lettura rapida per chi progetta e per chi implementa

| Domanda | Documento | Risultato da usare |
|---|---|---|
| Cosa esiste e cosa si rischia di rompere? | [01 · Ricognizione](01-base.md) | Percorsi del codice, vincoli WF0, differenze con AI |
| A chi compete ogni operazione? | [02 · HLD](02-architettura.md) | Componenti, dipendenze, identità e invarianti |
| Cosa succede dal click alla riapertura? | [03 · Primo percorso](03-primo-percorso.md) | Percorso V01, errori, stati di ripresa e compatibilità |
| Dove si salva e come si evita il doppio effetto? | [04 · Persistenza](04-persistenza.md) | Confini transazionali, concorrenza, sicurezza e migrazioni |
| Come convivono chat, lavagna e catalogo? | [05 · Frontend](05-frontend.md) | Stato, proiezioni, layout, accessibilità e prestazioni |
| Quando servono gli altri domini? | [06 · Integrazioni](06-integrazioni.md) | Casi A–D, dati, analisi, AI, dispositivi e template |
| Su cosa serve una scelta prima di scrivere codice? | [07 · Decisioni](07-decisioni.md) | Alternative, raccomandazioni e ultimo momento utile |
| Come si dimostra il funzionamento? | [08 · Verifica](08-verifica.md) | Scenari, regressioni, diagnosi, ripristino e passaggio di consegne |

## Artefatti operativi

- [Registro dei contratti](contratti.csv) — M-C01–16 conservano la numerazione degli studi. W01–06 sono dettagli proposti per colmare i vuoti del ciclo di vita, senza creare un secondo protocollo.
- [Catalogo di copertura](catalogo.csv) — una riga per ciascun ID storico, con classificazione, responsabilità e prima verifica da progettare. L'ordine di sviluppo resta da scegliere in V04.
- [Matrice delle verifiche](verifiche.csv) — per ogni prova indica azione, risultato osservabile, livello ed errore da intercettare. È un piano di accettazione.
- [Schema di esempio](esempi/comando.schema.json) e [vettori di verifica](esempi/casi.json) — modello ristretto per rendere discutibili e verificabili forma e limiti dei comandi V01.
- [Scheda di un verticale](scheda-verticale.md) — da compilare con evidenze quando parte un incremento.
- [Riferimenti tecnici](fonti.md) — percorsi del candidato e istantanee Git verificabili.

## Criterio di separazione

Il Mondo definisce come una persona ritrova e usa informazioni di uno stesso ambito. La pagina determina come sono disposte. L'elemento visuale fornisce un'interazione concreta. Una fonte è responsabile della verità che alimenta quell'interazione. Una stessa azione grafica può cambiare proprietario a seconda del gesto.

| Gesto | Scrittura | Cosa deve restare fermo |
|---|---|---|
| Trascino la bacheca su un'altra pagina | Composizione del Mondo | Stato degli oggetti della bacheca |
| Trascino un libro da “Da leggere” a “Letto” | Fonte della raccolta, se ammette la transizione | Posizione della bacheca e di ogni altra vista |
| Cambio i giorni mostrati nel grafico | Configurazione della vista se salvata, altrimenti filtro locale | Serie originaria |
| Correggo il peso di lunedì | Fonte della misura, alla revisione selezionata | Tutti i layout delle pagine |
| Apro la chat e restringo la pagina | Proiezione temporanea del frontend | Disposizione salvata e dati |
| Associo un'attività esistente | Relazione autorizzata, con un solo titolare da qualificare | Pianificazione, Life Area, sessioni e consuntivo |
| Aggiungo un programma | Configurazione del programma | Calendario finché manca una conferma di pianificazione |

## Autorità e stato

**Acquisito** indica il perimetro richiesto dall'utente. **Verificato** identifica un riscontro sul codice candidato. **Proposta** identifica una scelta tecnica o di prodotto di V00. **Aperto** indica un punto con alternative ancora possibili. Tutte le nuove strutture di dati e firme di operazione sono proposte. I contratti vigenti dei domini conservano la loro autorità. Un documento di ricerca, un ramo di sviluppo e un ambiente installato sono prove diverse.

Il metodo acquisito prevede un verticale completo per volta, uso manuale indipendente, pagina dedicata, chat visibile su richiesta, possibilità di più pagine e separazione tra uso e modifica. La forma finale, il comportamento distruttivo e la nuova superficie nelle attività restano decisioni puntuali. V00 non attribuisce a un'immagine di riferimento il valore di specifica approvata.
