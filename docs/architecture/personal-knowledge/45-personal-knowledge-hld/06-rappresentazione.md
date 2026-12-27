# 45.6 · Rappresentare informazioni che Dante non conosce ancora

[Ingresso dei dati](04-tre-ingressi.md) · [Specifiche K23–26](../46-personal-knowledge-lld/07-schema.md) · [Identità](07-identita.md)

**Domanda di progetto.** Se domani una persona vuole seguire la liuteria, l’allevamento di api o una collezione di fumetti, quali informazioni può registrare senza attendere una nuova versione del software? E quali conclusioni può trarne Dante senza inventare il significato dei dati?

Le dieci famiglie F01–10 classificano gli usi personali già studiati. Il catalogo degli strumenti organizza il lavoro della persona. Nessuno dei due costituisce un elenco chiuso dei contenuti possibili. La proposta lascia aperti temi e dati locali e richiede un contratto verificabile per ogni nuova operazione che abbia conseguenze.

## 1. Tre libertà diverse

| Cosa vuole fare la persona | Minimo necessario | Esempio |
|---|---|---|
| Registrare e rileggere | Autorizzazione del dominio, tipo o testo locale, identità, versione e ciclo di vita | Annotare «suono brillante» nella scheda di un violino |
| Contare, confrontare, filtrare o tracciare un andamento | Popolazione, significato, soggetto, scala, tempo e operatore compatibili | Contare le prove di quello strumento, distinguendo prove e singole esecuzioni |
| Imparare qualcosa sulla persona, cambiare un piano o avviare un’azione | Relazione esplicita col soggetto, finalità consentita, copertura e regola qualificata, più mandato per eventuali effetti | Proporre una durata tipica delle sessioni personali. La qualità sonora del violino non è una qualità dell’esecutore |

La configurazione del secondo livello può essere sufficiente per un Mondo interamente manuale. Un nuovo tema non richiede una nuova tabella centrale. Una nuova capacità con regole proprie, per esempio riconciliare crediti formativi di enti differenti, richiede invece modellazione e prove specifiche.

## 2. Cosa suggeriscono gli altri sistemi

| Fonte pubblica | Idea recuperata | Limite e decisione per Dante |
|---|---|---|
| [Obsidian Properties](https://help.obsidian.md/properties) | Proprietà tipizzate, leggibili accanto al contenuto. L’editor documenta limiti sulle proprietà annidate | Ottimo modello per attributi semplici. Una serie di tentativi con tempi e correzioni richiede righe autonome |
| [ODK, gruppi ripetibili](https://docs.getodk.org/form-repeats/) | Ripetizioni con conteggio e vincoli configurabili | La terza serie rimane identificabile dopo il riordino. Il numero di riga non è una chiave |
| [Wikidata, statements](https://www.wikidata.org/wiki/Help:Statements) | Un’affermazione può avere qualificatori, riferimenti e rango | Riprendere contesto e fonti. Un rango alto non concede diritti e non rende vera un’asserzione |
| [W3C SKOS, §10](https://www.w3.org/TR/skos-reference/) | Relazioni strette e approssimative tra concetti hanno implicazioni diverse | Un sinonimo utile alla ricerca non basta per convertire valori o unificare identità |
| [W3C SHACL](https://www.w3.org/TR/shacl/) e [JSON Schema](https://json-schema.org/understanding-json-schema/reference/object) | Struttura della validazione separata dai dati, vincoli e proprietà inattese | Usare schemi dichiarativi limitati e verificatori di dominio. Uno schema valido non prova che la persona abbia eseguito il piano |
| [PostgreSQL JSON](https://www.postgresql.org/docs/18/datatype-json.html) | Documenti indicizzabili con differenze tra rappresentazione testuale e binaria | Un contenitore flessibile risolve parte della memorizzazione. Non sostituisce vincoli di identità, semantica ed eliminazione selettiva |

Il modello storico di [Subject](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/subject.md) considera il soggetto un ruolo. [Quantity](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/quantity.md) distingue valore, misura e contesto. [Modello D](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/evidence-knowledge-history-v1.md) esclude una radice universale di fatti. La composizione proposta rispetta queste tre decisioni.

## 3. Anatomia di un’informazione

Seguire la [regola linguistica comune](../../ai/42-high-level-design/18-modelli.md#lingua-modelli). L’identità del soggetto, la proprietà e il valore tipizzato restano stabili se cambia la lingua di presentazione. Tradurre un’etichetta non produce una nuova osservazione. Conservare solo le evidenze ammesse e rispettare i limiti di conservazione della fonte.

Una [correzione di versione](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) mantiene distinta la presentazione dal significato. Un dato storico può essere leggibile anche se la sua opzione non è più selezionabile. Un passaggio esatto di unità conserva l’originale. Una categoria suddivisa in due non assegna da sola una nuova categoria ai valori precedenti. Per conteggiare le prove distinguere la dimensione osservata, l’episodio e le copie della stessa registrazione.

Nel [conteggio delle quantità](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) la stessa misura può avere un valore finale e più componenti. Solo il produttore può attestare quali componenti coprono insieme l’episodio senza sovrapporsi. Un totale e i suoi parziali concordi valgono una volta. Se manca un parziale necessario, conservare distinta la parte verificata. La correzione di una misura richiede un nuovo controllo dei collegamenti.

Separare il contenuto originale autorizzato dalla sua interpretazione. Una stessa registrazione può produrre più letture senza moltiplicare le prove. Esempio «Ho usato per due ore il violino di Luca in sala prove».

- Il bene è uno strumento fisico. La persona che lo usa non è automaticamente proprietaria. La menzione di Luca non crea una scheda personale di terzi.
- «Due ore» descrive durata riferita. Non autorizza a inventare orari, pause, prestazione verificata o prenotazione della sala.
- L’uso passato non dimostra disponibilità domani. Un eventuale prestito ha periodo, condizioni e prova propri.
- La frase può essere sufficiente per rispondere alla conversazione. Acquisizione durevole, aggiornamento della pratica e creazione di una sessione sono decisioni distinte.

| Forma | Domanda discriminante | Esempio e operazione lecita |
|---|---|---|
| Attributo | Quale valore descrive ora l’oggetto? | Edizione del manuale. Mostrare e filtrare |
| Appartenenza | A quale insieme appartiene nel periodo? | Brano in due repertori. Contare per identità del brano |
| Relazione qualificata | Quale ruolo lega due oggetti e da quando? | Strumento in prestito. Verificare finestra e autorizzazione |
| Episodio | Che cosa è accaduto una volta? | Prova in sala, anche senza appuntamento |
| Osservazione | Che cosa è stato rilevato, in che modo? | Metronomo a 90 bpm per un esercizio identificato |
| Vincolo o regola | Che cosa è ammesso, preferito o vietato? | Esclusa la sera per quella prova |
| Valutazione | Quale criterio è stato applicato e con quale esito? | Brano eseguito senza errori nel metodo indicato |
| Stima o ipotesi | Quali basi la sostengono, quanto è incerta e cosa la smentisce? | Durata attesa, valida solo per sessioni comparabili |
| Artefatto o nota | Serve conservare il significato originale senza ridurlo a un valore? | Commento soggettivo. Ricerca e visualizzazione circoscritte |

«Aperto» non è una proprietà globale. Nella Raccolta può essere lo stato di un libro, nella Timeline una sessione in corso, in una checklist una voce incompleta. Si possono cercare insieme per testo. Non si può produrre un indicatore comune di completamento senza un criterio dichiarato.

## 4. Come configurare un campo senza obbligare l’utente a progettare un database

Questa configurazione riguarda gli strumenti dei Mondi quando saranno abilitati. Account → Profilo → Conoscenza personale mantiene le famiglie già disponibili. Il titolare ha escluso l’aggiunta di voci generiche con nome e valore nel Profilo.

Il [contratto di lettura e modifica](../../../workstreams/44-implementation-plan/registro.md#campi-tempo) separa anche la presentazione delle opzioni dalla loro identità. Un valore locale privo di qualificazione resta consultabile nello strumento autorizzato. La successiva qualificazione di un campo non autorizza automaticamente i record precedenti.

Mostrare una domanda alla volta solo se cambia le operazioni disponibili. Il template precompila le risposte note. Per «Livello» chiedere anzitutto «Di cosa indica il livello?». Se riguarda l’acqua di un acquario, offrire misura e unità. Se riguarda una lingua, offrire autovalutazione o risultato di una prova. Se indica il livello interno di un gioco, consentire una scala locale. La somiglianza linguistica non attiva equivalenze.

Prima di confermare presentare due inserimenti di esempio, un valore mancante e una correzione. Dichiarare cosa apparirà nel riepilogo, quali usi personali sono abilitati e cosa rimane soltanto nello strumento. Un’opzione «Per ora solo qui» conserva l’utilità della configurazione. Il suo significato va rispettato anche durante future reindicizzazioni.

### Quando creare una famiglia aggiuntiva

Un tema nuovo resta una configurazione finché usa operatori, diritti, ciclo di vita e prove esistenti. Separare un proprietario quando cambia almeno una responsabilità sostanziale che i proprietari esistenti non possono assumere. Esempi sono una rettifica con controregistrazione contabile, un titolo che richiede verifica presso un emittente o un diritto condiviso su una risorsa scarsa. Una semplice differenza di etichetta, grafico o unità compatibile non basta.

## 5. Confronto delle alternative fisiche

| Opzione | Vantaggio | Costo e limite |
|---|---|---|
| Una colonna per ogni possibile proprietà | Vincoli e interrogazioni dirette | Migrazioni per temi locali arbitrari. Riservare alle strutture stabili dei domini |
| Archivio universale entità-attributo-valore | Inserimento facile di proprietà nuove | Join, autorizzazioni e significato distribuiti su righe generiche. Scartato come fonte comune |
| Documento JSON unico per persona | Prima lettura semplice | Contesa, revisioni incompatibili, cancellazione e provenienza poco circoscritte. Scartato |
| Documento per scheda con definizione versionata | Conserva bene una compilazione atomica e la forma originale | Da separare quando righe autonome devono essere corrette, collegate o ritirate |
| Grafo canonico unico | Navigazione libera tra concetti | Costo di migrazione e rischio di elevare correlazioni a identità. Valutabile in futuro come indice derivato |
| Proprietari tipizzati, configurazione validata e collegamenti mirati | Riuso dei dati esistenti e libertà locale | Richiede registrazione dei contratti e gestione esplicita dei casi sconosciuti. Direzione proposta |

Il confine da verificare è semplice. Un nuovo strumento deve poter introdurre una misura mai vista, mantenerla per anni, rinominarla e correggerla senza cambiare la conoscenza personale finché nessun uso ulteriore è stato giustificato.
