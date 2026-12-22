# 44 · Consegna della protezione dai cicli

[Avvio](README.md) · [Schede B00–B14](blocchi.md) · [42 · Responsabilità](../../architecture/ai/42-high-level-design/cicli-automazioni.md) · [43 · Specifica](../../architecture/ai/43-low-level-design/cicli-automazioni.md) · [V31–V50](../../architecture/ai/43-low-level-design/raccordi-casi.md#cicli)

**Stato della consegna.** Specifica da attuare e qualificare sul ramo applicativo scelto in B00. Estende i blocchi esistenti. Non installare infrastrutture, attivare connettori o consentire catene di prodotto per dimostrare il controllo. Gli esempi A, B, C, D ed E sono regole sintetiche per la verifica.

<a id="inventario"></a>

## 1. B00 · Trovare i confini reali prima di programmare

Partire dalla [compatibilità](compatibilita.md) e dall’[inventario candidato](inventario.md). Sul commit applicativo effettivo seguire in entrambe le direzioni ciascun percorso che può creare lavoro. Cercare anche gli effetti indiretti prodotti da una modifica nativa, una scrittura in massa, una ricostruzione dell’indice, una scadenza, un turno rigenerato o una risposta tardiva. Separare ciò che esiste già dalle capacità previste.

| Percorso da ricostruire | Evidenza da registrare nell’handoff di B00 |
|---|---|
| Home, richiesta, conferma, correzione, stop | Dove si verifica l’attore, come si riconosce una ripetizione, chi possiede ricevuta e revisione |
| Comando Temporal, cambio di serie o sessione, invalidazione | Proprietario della transazione e dell’identità di effetto, tutti gli scrittori equivalenti, chi potrebbe reagire alla modifica |
| Lavoro dovuto, presa e pubblicazione privata | Chi conserva termine, generazione, contratto di avanzamento e unicità della card |
| Regia, strumenti, gateway ed esposizione economica | Primo punto che può spendere, primo che può mutare, confine da proteggere prima di entrambi |
| Memoria, indicizzazione, stime e suggerimenti | Provenienza persa o conservata, indicatore di scelta umana, percorsi di ritiro e ricostruzione |
| Connettore, sincronizzazione e recupero | Capacità reali di correlazione e attribuzione, generazioni, cursore, ritardi e zone prive di prova |

Per ogni riga annotare riferimento al codice e test proprietario se presenti, produttore, consumatore, classe ammessa, chiave canonica, punto di commit, rischio di ritorno e controllo mancante. Se la capacità è solo prevista, indicare il blocco di introduzione. Un percorso già capace di produrre effetti e privo di proprietario dimostrabile rimane escluso dall’attivazione finché non viene protetto. L’assenza di un futuro connettore non impedisce la prima capacità locale.

<a id="sequenza"></a>

## 2. Cosa consegnare insieme ai blocchi

| Fase | Responsabilità di implementazione | Condizione per avanzare sul percorso |
|---|---|---|
| [B01](blocchi.md#b01) e [B02](blocchi.md#b02) | Associare identità del comando, perimetro, versione e ricevuta. Distinguere gesto indipendente, conferma e ripetizione. Mostrare l’esito utile sul lavoro esistente. | ID di trace e valori ricevuti dal client non creano autorità. Il replay non duplica e non rivela esiti altrui. |
| [B03](blocchi.md#b03) | Rappresentare una decisione pura su fatti verificati. Classi chiuse, identità stabili, controllo degli archi, progresso dei passi e rifiuto delle storie incomplete. | Un profilo vuoto impedisce passaggi fra regole. Configurazioni di prova dimostrano sia l’ammissione sia l’arresto. |
| [B04](blocchi.md#b04) | Collegare budget della causa, previsioni, tentativi e limiti esistenti. Anticipare il controllo rispetto al gateway. | Un caso negato prima dell’inferenza effettua zero chiamate. Una ripetizione non produce un altro addebito. |
| [B05](blocchi.md#b05) | Integrare nel servizio e in PostgreSQL il minimo durevole di causa, ricevuta, lavoro, prenotazione e consumo. Documentare FK, unicità, isolamento, transazione, lettura dopo esito ignoto e migrazione. | Dimostrare con connessioni indipendenti l’esclusione sullo stesso effetto e sull’ultimo posto. Dimostrare anche la ripresa. Nessun produttore automatico attivo prima di questa protezione. |
| [B06](blocchi.md#b06) e [B07](blocchi.md#b07) | Propagare l’origine attraverso i comandi nativi interessati. Rispettare guardie, griglia, T1–T4 e identità dell’incarico H05. | Prima capacità completa senza alcun arco fra regole. Lo stesso fatto può aggiornare la vista e rendere dovuta una verifica già prevista senza aprire un incarico. |
| [B08](blocchi.md#b08), [B09](blocchi.md#b09) e [B10](blocchi.md#b10) | Propagare origine e ritiro nei derivati. Separare proposta generata, esposizione, fatto indipendente e scelta della persona. | Nessun apprendimento dalla sola copia e nessuna nuova richiesta per il solo aggiornamento di una proiezione. |
| [B11](blocchi.md#b11) e [B12](blocchi.md#b12) | Distinguere seguito obbligatorio e nuova iniziativa. Applicare regole di pianificazione, novità, attenzione e isolamento per sorgente. | L’arresto di un figlio non annulla il successo del genitore. Il completamento consentito non riapre un ramo soppresso. |
| [B13](blocchi.md#b13) | Applicare [C17 e protocollo di rientro](../../architecture/ai/43-low-level-design/cicli-automazioni.md#rientro) per ogni capacità effettivamente supportata. | Nessuna catena da origine non attribuibile. Lettura, invalidazione e riscontro restano qualificabili separatamente. |
| [B14](blocchi.md#b14) | Riunire le prove della versione reale. Riesaminare arresto, continuità, ripristino e passaggio di generazione. | Ogni variante ha un esito documentato. Ogni limite residuo individua la capacità tenuta chiusa. Nessun ampliamento implicito dei permessi. |

**Ordine minimo in B05.** Prima risolvere la proprietà dei dati e l’ordine dei lock con C19. Poi introdurre schema compatibile e lettori, vincoli e scrittori, controllo del consumatore, prove concorrenti e recupero. Usare le relazioni esistenti quando garantiscono lo stesso vincolo. Niente grafo fisico generale per H05. Un arco futuro richiede tutte le informazioni di [causa e antenati](../../architecture/ai/43-low-level-design/cicli-automazioni.md#dati) prima della sua abilitazione. Finché il collegamento non è supportato, l’esecutore deve negarlo anche se compare in una configurazione.

<a id="prove"></a>

## 3. Prove che distinguono una protezione reale da un semplice filtro

Seguire lo [standard di progetto e le verifiche di blocco](verifiche.md). Estendere il test proprietario quando conserva chiarezza. Usare orologio controllabile, dati sintetici, risposte esterne simulate e conteggio esplicito di invocazioni, scritture, decisioni e addebiti. Non serve interrogare modelli a pagamento per verificare questi invarianti.

1. **Decisione pura.** Grafo vuoto, arco valido, ritorno diretto, ciclo transitivo fra moduli, cambio di alias, profilo indecifrabile. Confrontare anche ingresso autonomo, continuazione e proposta artificiosamente marcata come gesto utente. Per ogni massimo provare il confine e il primo eccesso. Rigettare durate non finite e limiti negativi.
2. **Persistenza.** Con due transazioni e una barriera deterministica dopo la lettura preliminare, invertire il vincitore. Ripetere per stesso effetto, effetti distinti con risorsa residua unica e stessa consegna al consumatore. Verificare a transazioni concluse l’unicità di ricevute, conseguenze e lavoro e l’uguaglianza tra impegni e registri. Non basare la prova su attese casuali.
3. **Recupero.** Interrompere nei confini del [punto 5 del protocollo](../../architecture/ai/43-low-level-design/cicli-automazioni.md#transazioni). Riavviare con processo e trace differenti. Contare le uscite sia nell’adattatore sia nella base durevole. Un test della sola risposta HTTP non dimostra l’unicità dell’effetto.
4. **Percorso positivo e negativo insieme.** Preparare un H05 valido con disponibilità inizialmente insufficiente. Una modifica autorizzata libera la finestra, l’eco tenta un ricalcolo e arriva anche una modifica indipendente. Verificare la base finale alla verifica utile. Con finestra ancora valida attendere una sola pubblicazione. Con finestra rioccupata attendere nessuna card e prosecuzione secondo griglia. Con stop o scadenza vincente nessun nuovo effetto. Mai un incarico aggiuntivo dalla sola eco.
5. **Servizio degradato.** Separare duplicati di trasporto da raffiche di cause diverse. Misurare che la sorgente isolata non saturi la coda, che lo stop rimanga disponibile, che un solo controllo di rientro venga effettuato e che gli eventi diagnostici non siano consumati come ingressi.
6. **Migrazione.** Confrontare vecchio lettore, nuovo lettore, dati storici senza causa, saldi incompleti, vecchia assegnazione e prova tardiva. Nessun completamento ricostruito dal solo testo. Verificare che disabilitare l’espansione non impedisca il ritiro o la riconciliazione consentita.

Per una capacità esterna non inclusa, dimostrare il rifiuto al confine e annotare separatamente che il comportamento del provider reale non è qualificato. Una simulazione non abilita la capacità. [Mappa di copertura](copertura.md) e [specifica dei 20 casi](../../architecture/ai/43-low-level-design/raccordi-casi.md#cicli).

<a id="rilascio"></a>

## 4. Attivazione, arresto e ritorno

1. **Espandere senza attivare.** Rendere il nuovo formato leggibile. Marcare i record senza provenienza dimostrabile come storici non espandibili. Non ricostruire la causalità tramite somiglianza. Verificare che nessun esecutore precedente possa prendere in carico il nuovo formato ignorando i limiti.
2. **Collegare produttore e consumatore.** Confrontare in sola lettura le decisioni previste, senza effetti, apprendimento, notifiche o riserve economiche reali. Convalidare copertura di tutti gli scrittori, vincoli e isolamento. Su un percorso ancora privo di difesa mantenere disabilitate le nuove iniziative.
3. **Avviare la capacità necessaria.** H05 funziona con elenco di archi vuoto. Per una futura eccezione indicare obiettivo, proprietario, evento, regole, limiti misurati, revisione, indicatori, procedura di arresto e prove positive e negative. Abilitare solo quel passaggio nel perimetro qualificato.
4. **Isolare.** In presenza di doppio effetto, limite aggirato o perdita di autorità sospendere subito le espansioni coinvolte, conservare prove e verificare le uscite possibili. Se non è identificabile il perimetro, chiudere l’espansione fra regole globalmente. Proteggere stop, ritiro e riconciliazione. Niente cancellazione della coda come rimedio.
5. **Rientrare.** Prima disattivare gli archi interessati e lasciare intatti ricevute e saldi. Tornare a un esecutore precedente solo se sa interpretare i dati scritti e rispettare le stesse barriere. Altrimenti usare una correzione compatibile in avanti. Riaprire dopo riconciliazione e verifica di un percorso limitato, senza ripresentare automaticamente le decisioni negative.

**Handoff minimo aggiuntivo.** Per ciascun percorso registrare revisione applicativa e di politica, produttore e consumatore, classe di origine, vincolo dimostrato, variante, conteggi attesi e osservati, test proprietario, stato dell’espansione e primo punto ancora non qualificato. Usare riferimenti sintetici. Il riferimento Git di questa documentazione identifica la specifica, non una prova eseguita.
