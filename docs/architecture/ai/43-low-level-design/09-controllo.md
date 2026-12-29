# H09 · Ispezione, correzione, oblio e recupero

[HLD](../42-high-level-design/09-memoria.md) · [Regole](09-regole.md) · [Transazioni](09-consolidamento.md) · [Revoca H08](08-continuita.md#c08-12) · [Accettazione](09-accettazione.md)

<a id="c09-13"></a>

## C09-13 · Cosa deve poter vedere e cambiare la persona

Per una preferenza riferita alla serie mostrare «Serie · [titolo]». Ricerca e modifica devono conservare il tipo e l’identità del bersaglio attraverso il cambio di pagina o revisione. A parità di nome l’attività rimane indipendente. [Regole personali](../../personal-knowledge/46-personal-knowledge-lld/13-regole-personali.md#c09-05).

In chat il riepilogo generale delle preferenze elenca solo le attività. La consultazione esplicita di una singola serie resta disponibile. «Cosa ricordi delle mie preferenze?» ha precedenza su una possibile ricerca per titolo. La richiesta del motivo riguarda il turno appena letto nella stessa diramazione. Per la risposta sulla durata o sulla fascia indicare solo il valore che ha determinato la risposta e l’eventuale ambito settimanale. [Prove congiunte](../../../workstreams/44-implementation-plan/registro.md#preferenze-verificabili).

Per una serie esistente la dichiarazione chiara si applica direttamente. Se manca un riscontro univoco chiedere «Quale serie intendi? Indica il tipo e la data di inizio.» («Which series do you mean? Specify the type and start date.»). Ambito, tipo e data possono arrivare in risposte successive. Ogni precisazione deve conservare i vincoli precedenti, la durata, la fascia e la decorrenza della preferenza. Rifiutare la sostituzione del destinatario al salvataggio.

Per una richiesta di disponibilità aggiuntiva rendere giorno, intervallo locale, durata e fuso. In caso di ambiguità dell’ora mostrare anche gli scarti UTC. Se mancano sia una durata richiesta sia un valore personale utilizzabile, riprendere la domanda sui minuti consecutivi. La risposta completa la lettura solo nel contesto della domanda. Nessun comando di agenda e nessuna nuova preferenza derivano dalla lettura.

La vista privata [Account → Profilo → Conoscenza personale](../../../frontend/app-shell/memory.md) resta raggiungibile anche senza la chat originale. Le modifiche nella vista e in chat usano lo stesso proprietario e la stessa revisione. Una modifica preserva le dimensioni omesse e supera il solo valore concorrente nello stesso ambito. Un’eccezione temporanea conserva la propria scadenza. La cancellazione di una voce adottata richiede riepilogo e conferma esplicita sul perimetro mostrato. Il ripensamento immediato su una dichiarazione segue [C09-14](#c09-14).

**Account → Impostazioni → Memoria** gestisce le sintesi tra chat. L’apertura di questa vista non deve richiedere l’inventario personale. Il permesso per le sintesi riguarda soltanto la proiezione degli argomenti ammessi. [C09-01](09-ammissione.md#c09-01) distingue la chat isolata dalla conversazione temporanea.

| Domanda | Fonti della vista e contenuto richiesto |
|---|---|
| «Che cosa ricordi di me?» | Inventario delle famiglie riusabili accessibili, distinte fra regole adottate, dichiarazioni, osservazioni e stime. Mostrare ambito, data, stato e presenza di ulteriori risultati. Una sintesi generata è orientativa. |
| «Che cosa applichi per inglese venerdì?» | Vista risolta per dimensione, giorno, condizione, priorità e provenienza. Rendere distinguibile una sospensione dall’assenza di una regola. |
| «Perché mi hai suggerito quell’orario?» | Base della decisione quando disponibile e ancora accessibile. Distinguere opzioni praticabili, offerte, preferenza, vincolo, stima e criterio di spareggio. |
| «Dove è usata questa informazione?» | Ambiti autorizzati, dipendenze operative note, suggerimenti pendenti e destinazioni tecniche ricostruibili. Non promettere visibilità interna su un elaboratore remoto opaco. |
| «Che cosa rimane se elimino questa chat?» | Elencare le voci personali salvate che restano, gli oggetti operativi indipendenti e le ipotesi o sintesi che richiedono il dialogo. Non esporre contenuto escluso. |
| «Posso correggerlo o toglierlo?» | Azioni per la famiglia, conseguenza, periodo, eventuali altri oggetti coinvolti e stato dell’operazione richiesta. |

Ogni voce riusabile presenta valore comprensibile, tipo, soggetto, scopo, provenienza ancora consultabile, data di validità, eventuale conflitto e controllo. Una stima riporta l’incertezza in termini significativi, ad esempio «basata su tre sessioni confrontabili, due registrazioni incomplete». Non introdurre percentuali prive di calibrazione. Distinguere «questa fonte era disponibile al modello» da «questa regola ha determinato il risultato».

**Deduzione di fascia.** Nel dettaglio di una sola attività e nella conferma, limitare le prove al suo identificativo nativo fin dalla lettura. Il Profilo conserva l’inventario delle deduzioni ammesse. Usare lo stesso criterio e la stessa base di prova sia per il dettaglio sia per l’inventario. Se la fonte manca o la prova cambia, la vecchia conferma perde validità anche con revisione del Profilo invariata. [Gestione della deduzione](../../personal-knowledge/46-personal-knowledge-lld/11-gestione.md).

**Inventario e paginazione.** Una domanda esaustiva usa un elenco completo nel perimetro dichiarato, con cursore opaco legato a titolare, filtri, ordinamento e versione. Una pagina parziale dichiara che esistono altre voci. Una revoca invalida il permesso di mostrare le relative voci anche a metà navigazione. Riesaminare il cursore su una vista nuova se il vecchio perimetro non è più valido. Una pagina vuota a causa di un guasto non equivale a «non ricordo niente». L’esportazione, se disponibile, deve rispettare lo stesso controllo sui contenuti e sulle eventuali copie presso altri sistemi.

Il riepilogo delle attività e il Profilo selezionano le versioni settimanali con il [criterio di appartenenza del 46](../../personal-knowledge/46-personal-knowledge-lld/11-gestione.md). Un campo superato non occupa un posto nella pagina. Il controllo della provenienza di una dichiarazione interpretata riguarda il collegamento al turno. Per il ritiro di una fonte seguire il [contratto di consolidamento](../../personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md).

**Durante la pausa** restano accessibili l’ispezione e la rimozione delle preferenze. Mostrare lo stato sospeso e impedire che un intervento amministrativo riattivi la personalizzazione. Le dichiarazioni personali dirette restano soggette ai propri controlli di pertinenza, origine e ritiro. I divieti orari già adottati continuano a vincolare le proposte settimanali.

<a id="c09-14"></a>

## C09-14 · Significato dei comandi

[Decisione D1](../../personal-knowledge/45-personal-knowledge-hld/02-decisioni.md#d1) · [Scrittura e revoca](../../personal-knowledge/46-personal-knowledge-lld/02-postgresql.md#d1). Distinguere oggetto, autorizzazione, operazione e ricevuta della chat da quelli della voce personale. «Elimina questa chat» non equivale a «dimentica quello che sai su di me». Per «cancella tutto» con più bersagli plausibili chiedere il perimetro.

**Decisione del titolare.** «Anzi, non salvare questo» riferito senza ambiguità al messaggio immediatamente precedente ritira senza conferma tutte e sole le informazioni personali salvate da quel messaggio e ancora invariate, anche se comprende insieme orari abituali e preferenze. Conservare cronologia e calendario. Il ripensamento è circoscritto alla dichiarazione diretta appena ricevuta. [Stato del raccordo fra famiglie](../../../workstreams/44-implementation-plan/registro.md#dichiarazioni-congiunte). Per ogni voce verificare identità, revisione originale e collegamento alla stessa fonte diretta ancora attiva alla testa del ramo. Una correzione o sostituzione esclude dal ritiro solo la voce interessata. Vedi [dichiarazioni composte](../../personal-knowledge/46-personal-knowledge-lld/04-acquisizione.md). Per le preferenze, rimuovere soltanto le versioni introdotte dal messaggio. Se il valore precedente è ancora disponibile e applicabile, torna in vigore secondo le regole ordinarie. Non ricreare dati eliminati né prolungare una scadenza. Gli orari personali mantengono soltanto il valore corrente. La cancellazione di un comportamento già adottato richiede invece riepilogo e conferma.

| Espressione | Perimetro da risolvere | Conseguenza |
|---|---|---|
| «Non memorizzare quello che sto per dirti» | Solo il prossimo messaggio ammesso nella stessa chat. | Eseguire il comando in silenzio. Conservare la cronologia ed escludere quel messaggio da profilo, sintesi, apprendimento ed estrazioni successive. [Ammissione](09-ammissione.md#c09-01). |
| «Per questa risposta non tenerne conto» | Singolo uso, inclusi ricerca e ordinamento. | Ricomporre senza il dato. La regola rimane per le richieste successive ammesse. |
| «Isola chat» | Sintesi in entrata e in uscita per la sola chat. | Tenere il dialogo separato. Le informazioni personali ammesse restano disponibili anche fra due chat isolate. |
| «Sospendi la memoria» | Sintesi, uso e salvataggio di preferenze, apprendimento e lavorazioni differite interessate dalla pausa. | Bloccare le nuove dipendenze in questo perimetro. Riesaminare il lavoro in corso prima della pubblicazione. Conservare i controlli, le dichiarazioni personali ammesse e i divieti espliciti. Gli incarichi autonomi mantengono il proprio ciclo di vita. |
| «Riattiva memoria» | Usi sospesi ancora validi. | Verificare di nuovo diritti, scadenze e rifiuti. Non importare materiale escluso, riaprire proposte scadute o attivare sintesi prive del relativo permesso. |
| «Quella conclusione è sbagliata» | Affermazione, ambito e base respinta. | Ritirare l’inferenza e impedire una sua riproposizione equivalente dalla medesima base. Non cancellare sessioni veritiere. |
| «Non ricavare mai dai miei orari quando preferisco studiare» | Famiglia di inferenza e fonti indicate. | Escludere anche nuove basi entro quel perimetro finché il divieto opera. Restano possibili conteggi per uno scopo ammesso. |
| «Annulla il cambio di durata per Inglese da lunedì» | Attività, campo e data del cambio ancora futuro. | Mostrare il valore e la decorrenza. Dopo conferma rimuovere soltanto quel cambio, comprese le sue correzioni. Preservare valore corrente, altri campi e altre date. |
| «Dimentica la preferenza di inglese» | Una proprietà, eccezione o insieme identificato. | Rimuovere la voce richiesta e bloccare la sua ricostruzione dalla stessa origine. Se base ed eccezione hanno conseguenze diverse, risolvere il perimetro prima della rimozione ampia. |
| «Dimentica tutto quello che sai su questo argomento» | Oggetto, famiglie, fonti, derivati, usi ed eventuali destinazioni. | Rendere visibile il perimetro esteso. Applicare ritiro e protezione dalla ricostruzione. Distinguere esplicitamente le fonti operative ancora esistenti. |
| «Elimina la chat» | Solo conversazione selezionata e derivati che ne dipendono. | Recidere i collegamenti esplicativi e ricalcolare i derivati misti. Nessun ritiro delle informazioni già salvate nel profilo, incluse rettifiche e voci automatiche. Nessun cambiamento dell’agenda. |
| «Ferma anche l’avviso» | Incarico identificato e revisione. | Usare stop_watch e riferire lo stato effettivo secondo [C05-03](05-contratti.md#c05-03). |

La [matrice delle fonti e degli scopi](raccordi.md#fonti) precisa la differenza tra sospensione della memoria, esclusione puntuale e ritiro della fonte, inclusa la ricostruzione delle giustificazioni alternative. L’archiviazione di una chat non equivale automaticamente a ritiro. L’applicazione deve precisare le fonti ancora consultabili nella modalità scelta. Un comando ambiguo di larga portata non deve causare una cancellazione indiscriminata. Quando si riconosce con certezza una richiesta restrittiva, bloccare intanto l’uso interessato nel lavoro corrente e chiedere la sola distinzione necessaria per l’effetto permanente.

<a id="c09-15"></a>

## C09-15 · Impedire che una deduzione rifiutata ritorni

[Specifica comune nel 46](../../personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md#c09-15) · Escludere le derivazioni vietate prima della ricerca, dell’ordinamento e della composizione del contesto, anche in altra lingua e nei lavori differiti.

<a id="c09-16"></a>

## C09-16 · Ritiro selettivo e prove alternative

[Specifica comune nel 46](../../personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md#c09-16) · Alla perdita di un turno applicare il ritiro della base. Rileggere prima di usare o spiegare la voce. Nessuna cancellazione implicita di un impegno Temporal già accettato.

<a id="c09-17"></a>

## C09-17 · Ricostruzione, migrazioni e recupero

[Specifica comune nel 46](../../personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md#c09-17) · Durante il recupero sospendere le proiezioni non riconciliate. Riaprire l’uso in chat solo dopo verifica degli stessi controlli correnti applicati al profilo.

La ricerca in chat e la ricostruzione delle origini nel Profilo richiedono lo stesso [controllo di continuità](../../personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md#c09-17). Un ramo leggibile sul database di origine può restare indisponibile durante il recupero se manca il riscontro corrente della copia.
