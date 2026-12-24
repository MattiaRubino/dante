# 43 · Dante AI — Low-Level Design e specifiche tecniche

[46 · Specifiche condivise](../../personal-knowledge/46-personal-knowledge-lld/README.md) · [Mappa C09 e condizioni di integrazione](../../personal-knowledge/47-personal-knowledge-integration/07-revisione.md). I riferimenti C09 del 43 mantengono le ancore. Per le regole comuni seguire la sede integrale nel 46. La [lettura per scopo](../../personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k46) può anche servire un consumatore privo di modello.

> **Riferimento ufficiale del candidato.** [Autorità, rettifiche e provenienza](../README.md) · [Implementazione osservata e limiti](../../../workstreams/44-implementation-plan/b00.md). Le indicazioni di revisione interne appartengono all’edizione importata.

**22 dicembre 2026 · Edizione integrata per la consegna**  
[Indice comune dei 26 capitoli](../42-high-level-design/README.md#indice) · [Decisioni concordate](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#architettura-concordata) · [Riscontri sul codice](../42-high-level-design/fonti.md)

**Integrazione con Dante.** [Conversazione, trasporto e UI](chat-home.md) · [Regia e modelli](regia-modelli.md) · [Dati e adattamento](dati-personali.md) · [Operazioni ed esercizio](operazioni.md) · [Piano 44](../../../workstreams/44-implementation-plan/README.md) · [Matrice dei contratti e delle prove](../../../workstreams/44-implementation-plan/copertura.md)

**Causalità fra automazioni.** [Protocollo completo](cicli-automazioni.md) · [V31–V50](raccordi-casi.md#cicli) · [Attuazione e rilascio](../../../workstreams/44-implementation-plan/cicli-automazioni.md).

**Consolidamento del 22 dicembre.** [Profili H01–H26](profili-operativi.md) · [Disponibilità e scrittori](protezione-temporale.md) · [Comandi e ricevute](incarichi-ricevute.md) · [Ripristino selettivo](riapertura.md) · [Esito e filtro dei confronti](../42-high-level-design/consolidamento.md)

**Revisione di convergenza.** [Risultati nel 42](../42-high-level-design/convergenza.md) · [Regole comuni](raccordi.md) · [50 varianti collegate ai casi esistenti](raccordi-casi.md) · [Riscontri sul candidato](../42-high-level-design/convergenza-fonti.md#dante)

## Cosa si può ricavare da questa edizione

Il primo percorso parte da una richiesta già interpretata, verifica una disponibilità e, solo alle condizioni previste, ammette un incarico recuperabile con una singola pubblicazione interna. Il suo scopo è rendere controllabile il passaggio più delicato fra lettura immediata e lavoro che continua sul server. L’interfaccia pubblica del candidato rimane invariata.

Il secondo percorso risale dalla frase originale alla richiesta di H05. Comprende le parti non eseguibili, la provenienza delle parole, le correzioni e la presentazione basata sui risultati dei servizi. Il profilo JSON è una proposta circoscritta a una domanda e un eventuale avviso.

Il terzo percorso specifica il contesto da cui dipendono interpretazione, lettura, correzione e risposta. La [richiesta del laboratorio](../42-high-level-design/08-contesto.md#seconda) e il caso H05 fanno da filo conduttore.

Il quarto percorso riguarda la memoria personale. Distingue ciò che può essere riconosciuto automaticamente, le regole adottate, i fatti del dominio e le condizioni per cambiare o ritirare un’informazione.

Il quinto percorso segue una proposta di attività dalla ricerca alla rivalutazione sul server. L'[esempio delle due ore](10-14-revisione.md#percorso) specifica anche dove fermarsi.

Il sesto percorso segue [una singola lezione](15-18-revisione.md#percorso) dalla simulazione alla decisione, fino al recupero dell’avviso dopo un’interruzione. Comprende la variante esterna con esito incerto e il ruolo dei modelli.

Il settimo percorso riprende [la lezione dopo la cancellazione della chat](19-22-revisione.md#percorso) e una frase con più intenzioni. Introduce 34 contratti su dati, accesso, server e risorse. Gli 80 scenari aggiuntivi portano il totale a 404 scenari proposti.

L’ottavo percorso segue [lo stesso incarico dopo un guasto o un aggiornamento](23-26-revisione.md#percorso). Aggiunge 33 contratti e 80 scenari. Il [catalogo di 484 scenari proposti](25-qualificazione.md#c25-01) distingue gli obblighi da dimostrare dalle prove da progettare.

| Lettura | Contenuto |
|---|---|
| [Raccordi fra contratti](raccordi.md) | Identità, interpretazione, fonti, tempo, esiti remoti, costo, scadenze e ripresa. |
| [Varianti di accettazione](raccordi-casi.md) | Casi trasversali riferiti agli ID esistenti senza aumentare il conteggio delle famiglie. |
| [H05 · Comportamento](../42-high-level-design/05-lavoro.md) | Cosa si impegna a fare Dante e cosa deve vedere la persona. |
| [05 · Contratti](05-contratti.md) | Responsabilità, identificatori, tipi, vincoli e risultati separati. |
| [05 · Esecuzione](05-esecuzione.md) | Algoritmo, persistenza logica, transazioni, temporizzazione, concorrenza e ripresa. |
| [05 · Accettazione](05-accettazione.md) | Dati sintetici, risultati osservabili, controesempi, verifiche e rilascio. |
| [06 · Regia](06-regia.md) | Copertura, dipendenze, indipendenza, versioni e correzioni. |
| [07 · Contratto](07-contratti.md) | Vista minima, schema JSON, esempio e trasformazione verso C05-01. |
| [07 · Esecuzione](07-esecuzione.md) | Validazione, strumenti, errori, risposta e diagnosi. |
| [06–07 · Accettazione](06-07-accettazione.md) | 32 scenari e revisione con i 20 scenari H05. |
| [06–07 · Evidenze](../42-high-level-design/06-07-fonti.md) | Tecnologie, riscontri sul codice, limiti e costo dei cambiamenti. |
| [08 · Contratti](08-contratti.md) | C08-01–04. Piano, fabbisogni, scelta delle fonti e prontezza per destinatario. |
| [08 · Composizione](08-composizione.md) | C08-05–08. Algoritmo, ordine, budget e verifica dopo la serializzazione. |
| [08 · Continuità](08-continuita.md) | C08-09–13. Viste, cache, revoca, ripresa e collegamento alla memoria. |
| [08 · Accettazione](08-accettazione.md) | 40 ulteriori scenari, copertura progettuale degli invarianti AI-03A e dipendenze aperte. |
| [09 · Ammissione](09-ammissione.md) | C09-01–04. Perimetri, candidato linguistico, famiglie, durata e conferme. |
| [09 · Regole](09-regole.md) | C09-05–08. Campi, periodi, conflitti, eredità e compatibilità. |
| [09 · Consolidamento](09-consolidamento.md) | C09-09–12. Provenienza, scritture, ripresa, uso e passaggio a H11. |
| [09 · Controllo](09-controllo.md) | C09-13–17. Ispezione, oblio, esclusioni, migrazioni e recupero. |
| [09 · Accettazione](09-accettazione.md) | 52 scenari, revisione H01–H09 e corrispondenza con AI-03B e AI-03C. |
| [10 · Prove](10-prove.md) | C10-01–07. Fonti, copertura, riscritture, fusioni, indici, localizzatori e diagnosi. |
| [11 · Stime](11-stime.md) | C11-01–06. Osservazioni, alternative esposte, stime, spareggio, rettifiche e scoperta. |
| [12 · Criteri](12-criteri.md) | C12-01–06. Misure, esiti, lacune decisive, ordinamento, sensibilità e revisione. |
| [13 · Piani](13-piani.md) | C13-01–07. Vincoli, tempo, programma, solver, necessità, verifica e confronto. |
| [14 · Contatto](14-contatto.md) | C14-01–07. Osservazione, novità, scadenze, frequenza, pubblicazione e riscontri. |
| [10–14 · Evidenze](../42-high-level-design/10-14-evidenze.md) | Ricerche, codice pubblico e confini dei due rami applicativi. |
| [10–14 · Accettazione](10-14-accettazione.md) | 100 scenari ulteriori, venti per capitolo, con riferimento ai contratti. |
| [Revisione H01–H14](10-14-revisione.md) | Percorso integrato, invalidazione, tracciabilità e limiti. |
| [15 · Autorità](15-mandati.md) | C15-01–07. Attori, effetti impliciti, conferme, deleghe, condizioni e stop. |
| [16 · Esecuzione](16-ripresa.md) | C16-01–07. Identità, stati, assegnazioni, transazioni, uscite e recupero. |
| [17 · Integrazioni](17-connettori.md) | C17-01–08. Profili, proprietà dei dati, cursori, scritture condizionali, riscontro e revoca. |
| [18 · Modelli](18-gateway.md) | C18-01–09. Selezione, contesto, invocazioni, costi, validazione, strumenti e versioni. |
| [15–18 · Evidenze](../42-high-level-design/15-18-evidenze.md) | Decisioni progettuali, fonti primarie e riscontri sul codice. |
| [15–18 · Accettazione](15-18-accettazione.md) | 80 nuovi scenari collegati ai contratti, 20 per capitolo. |
| [Revisione H01–H18](15-18-revisione.md) | Percorso integrato, interruzioni, tracciabilità e questioni residue. |
| [19 · Persistenza](19-persistenza.md) | C19-01–09. Identità, integrità, transazioni, controllo della fascia, proiezioni, ritiro e migrazione. |
| [20 · Accesso](20-accesso.md) | C20-01–08. Attori, dati ammessi, strumenti, destinazioni, revoche e superfici. |
| [21 · Capacità](21-capacita.md) | C21-01–08. Processi, connessioni, scadenze, risorse, code, GPU e rilascio. |
| [22 · Risorse](22-risorse.md) | C22-01–09. Profili, quote, tariffe, riserve concorrenti, misure e riconciliazione. |
| [19–22 · Evidenze](../42-high-level-design/19-22-evidenze.md) | Confronti, codice e differenza fra checkpoint storico, main e candidato. |
| [19–22 · Accettazione](19-22-accettazione.md) | 80 nuovi scenari collegati ai contratti, 20 per capitolo. |
| [Revisione H01–H22](19-22-revisione.md) | Casi trasversali, tracciabilità e conflitti di integrazione. |
| [23 · Osservabilità](23-osservabilita.md) | C23-01–07. Legami causali, viste, privacy, indicatori, allarmi e diagnosi. |
| [24 · Recupero](24-recupero.md) | C24-01–09. Autorità, ripristino, ritiri, uscite incerte, limiti e riapertura. |
| [25 · Qualificazione](25-qualificazione.md) | C25-01–09. Catalogo, criteri, tre confronti condizionati e attestazione. |
| [26 · Compatibilità](26-compatibilita.md) | C26-01–08. Composizione, formati, migrazioni, passaggio di responsabilità e rientro. |
| [Accettazione H23–H26](23-26-accettazione.md) | 80 scenari proposti. |
| [Revisione H01–H26](23-26-revisione.md#insieme) | Dieci requisiti, sei famiglie e dipendenze prima della convergenza. |

**Convenzioni.** H05 rinvia al capitolo logico del 42. AI-REQ identifica un requisito trasversale. C05 identifica un contratto proposto e AC05 uno scenario. I numeri non rinominano le fasi AI già esistenti, gli ADR o le revisioni R01–R10. Le denominazioni nuove del 43 sono nomi di progetto. I simboli già presenti nel repository sono collegati alle loro definizioni.

**Criterio di lettura per lo sviluppo.** Le specifiche del 43 sono vincolanti insieme al 42. I profili condizionali conservano i propri criteri di attivazione. Dove resta un contratto del proprietario da verificare, l’implementazione non può colmare il vuoto assumendo permessi, dati completi o una nuova tabella universale. La sezione interessata si considera pronta per l’attivazione nel piano 44 solo con quel punto risolto o con una limitazione esplicita del perimetro.

<a id="dipendenze"></a>

## Dipendenze tecniche da qualificare sulla base di consegna

I [profili H01–H26](profili-operativi.md) fissano il disegno iniziale. Il registro seguente distingue ciò che richiede ancora verifica sul ramo, sulle configurazioni e sull’ambiente reali. Le [sei applicazioni delle scelte concordate](../42-high-level-design/convergenza.md#decisioni) non riaprono le decisioni del 41.

| Ambito e responsabile logico | Informazione richiesta prima di sviluppare il relativo percorso | Comportamento in mancanza |
|---|---|---|
| H10, H17, H19 · Fonti e ricerca | Tradurre [C10](10-prove.md) nei lettori reali, certificare versioni, copertura, invalidazione e ricostruzione per fonte. | Sospendere la conclusione interessata o riferire il perimetro effettivamente verificato. |
| H11–15, H25 · Adattamento, scelta e autorità | Qualificare soglie per famiglie, confrontabilità, politiche di interruzione e facoltà di adozione. | Preservare i vincoli e usare un ordine neutro. Nessun effetto privo di mandato. |
| H19–20, H24 · Memoria e recupero | Riconciliare le famiglie di [C19](19-persistenza.md#c19-08) con il Dictionary di consegna. Fissare durate ammesse, ritiro selettivo e verifica dopo ripristino. | Nessuna nuova persistenza o riapertura di una famiglia senza percorso di correzione e ritiro. |
| H19–20 · Viste e autorità | Identità e durata della vista presentata, riscontro di superficie, basi di accesso e controllo delle versioni fra dispositivi. | Ripresentare alternative ammesse. Nessuna conferma su base superata. |
| H18, H21–22 · Modelli e risorse | Qualificare i profili di [C18](18-gateway.md) per versione, limiti di input e output, ripetizioni effettive, tempi, carico e costo. | Tenere indisponibile la configurazione per il profilo. Usare solo alternative già ammesse. |
| H13, H17, H19 · Temporal | Contratto che restituisce occupazioni e copertura coerenti, comprese serie, eccezioni, eventi giornalieri e inserimenti concorrenti. Completare [il censimento fino ai privilegi SQL](protezione-temporale.md#scrittori) e verificare la protezione comune di [C19-04](19-persistenza.md#c19-04). | Non attestare assenza e non pubblicare l’occasione. |
| H14–15, H20 · Pannello e autorità | Realizzare i vincoli di [C15](15-mandati.md) su identità di servizio, scadenze, stop, destinatari e accessi alla card. Fissare i limiti di frequenza. | Non attivare il monitoraggio. Nessun ripiego automatico su push, avatar o email. |
| H16, H19 · Esecuzione e database | Verificare il confine [C19-03](19-persistenza.md#c19-03) sul servizio di consegna. Mappare [vincoli e indici](incarichi-ricevute.md#dati) nel Dictionary, verificare epoche e passaggio controllato. | Nessuna promessa di recupero finché il meccanismo non è verificato. |
| H17, H19–20 · Integrazioni | Vincolare [C17](17-connettori.md) ai connettori selezionati, inclusi generazioni, cursori, permessi, prove di deduplicazione e uscita. | Mantenere indisponibili le operazioni prive di contratto o limitarsi a una lettura circoscritta ammessa. |
| H20–23 · Trasferimenti | Qualificare [i sei confini](../42-high-level-design/20-sicurezza.md) per dati, ambiente e destinazione, inclusi log e copie. | Nessun invio sulla rotta non qualificata. |
| H22 · Spesa | Prove delle unità di listino e delle ricevute, proprietà del registro e transizione da Home secondo [C22-08](22-risorse.md#c22-08). | Sospendere la nuova spesa incompatibile. Nessun doppio addebito. |
| H21–24 · Esercizio | Dimensionare [C21](21-capacita.md) su carichi reali, decidere continuità e verificare ripartenza con copie storiche. | Rifiutare lavori che non è possibile ammettere entro termine. |
| H23 · Diagnosi | Verificare [C23](23-osservabilita.md#c23-06) su segnali effettivi, volumi, rischi, copertura e destinatari. | Nessuna promozione motivata da silenzio telemetrico. |
| H24 · Ripristino | Verificare il [registro indipendente](riapertura.md#registro) e misurare perdita e tempo per famiglia. Qualificare [riapertura](24-recupero.md#c24-07) sulla versione destinataria. | Tenere isolati dati o uscite di cui manca la prova. |
| H25 · Qualificazione | Individuare composizioni, soglie, casi riservati e asserzioni esistenti secondo [C25](25-qualificazione.md#c25-01). | Nessuna dichiarazione di idoneità al rilascio. |
| H26 · Evoluzione | Inventariare lettori reali, mandati, versioni supportate e limiti di rientro secondo [C26](26-compatibilita.md#c26-08). | Nessuna sostituzione implicita di tecnologie o contratti. |

Queste dipendenze descrivono condizioni di attivazione da verificare per la capacità interessata. Non sono richieste di autorizzazione, decisioni già prese dal proprietario o obblighi di installare tecnologie candidate.

## Stato della tracciabilità

I requisiti AI-REQ-01–10 hanno almeno un esempio nel percorso H05. H08 li collega alle [sei famiglie](../42-high-level-design/08-contesto.md#famiglie) per la sola dimensione del contesto. La [revisione H09](09-accettazione.md#insieme) estende il controllo alla memoria e alle dipendenze degli altri capitoli. La [revisione H01–H14](10-14-revisione.md#insieme) collega i dieci requisiti e le sei famiglie ai nuovi contratti. La [revisione H01–H18](15-18-revisione.md#insieme) estende il controllo a conferme, riprese, connettori e gateway. La [revisione H01–H22](19-22-revisione.md#insieme) include persistenza, autorità di servizio, concorrenza, ripristino e spesa. La [revisione H01–H26](23-26-revisione.md#insieme) integra diagnosi, ripristino, qualifica e cambio di versione. Il controllo strutturale di convergenza rileva 180 contratti numerati e 484 ID di accettazione distinti. Le [varianti di raccordo](raccordi-casi.md) approfondiscono i casi senza rinumerarli. La copertura operativa end-to-end resta aperta. Per ogni revisione mantenere coerenti indice del 42, contratti, accettazione, codice applicabile e questioni residue. Se un campo cambia significato, aggiornare contestualmente esempi, versioni e lettori dello stato precedente.

L’[ordine di sostituzione delle fonti](../42-high-level-design/fonti.md#passaggio) rimane distinto dall’ordine di implementazione. Lo [stato del candidato](../../../workstreams/44-implementation-plan/b00.md) distingue il progetto adottato dalle capacità effettive. Una specifica non certifica esecuzione o rilascio.
