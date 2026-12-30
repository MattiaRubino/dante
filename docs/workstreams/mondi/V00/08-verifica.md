# 08 · Verifica, diagnosi e messa in esercizio

[Indice](README.md) · [Matrice di accettazione](verifiche.csv) · [Regole di test del progetto](../../../../docs/development/testing-standard.md) · [Metodo World Focus](../../../../docs/frontend/home/world-focus-delivery-methodology.md)

## 1. Cosa conta come prova

| Livello | Dimostra | Limite |
|---|---|---|
| Controllo documentale V00 | Integrità dei riferimenti, corrispondenza delle matrici e validità degli esempi secondo lo schema proposto | Nessuna esecuzione dell'applicazione |
| Modello locale Studio 11 | Effetto di regole simulate su dati artificiali | Nessuna transazione concorrente o sessione applicativa reale |
| Unità e proprietà | Regole pure di dominio, risolutore del layout e trasformazioni di dati | La persistenza e l'accesso reale restano da verificare |
| Integrazione PostgreSQL | Vincoli, concorrenza, isolamento, transazioni e migrazione | Una risposta HTTP valida e il rendering richiedono altre prove |
| API e client | Sessione, CSRF, contratto, errori e conversione dei risultati | Non dimostra focus o raggiungibilità dal prodotto |
| Browser con fixture | Stati difficili da riprodurre, input, geometria e accessibilità | Il dato può essere simulato. Non è evidenza di persistenza |
| Browser con stack reale | Percorso UI → client → applicazione → database → rilettura | Il percorso va provato anche con errori, seconde sessioni e regressioni |
| Verifica visiva | Chiarezza, coerenza con Dante e scelta di prodotto | Non sostituisce le prove dati e sicurezza |

V00 non attiva funzionalità. Le righe di verifiche.csv sono specifiche di accettazione, non voci già eseguite nel registro dei test. Quando parte il codice applicare le regole del repository per nomi, collocazione, registrazione, fixture e tracciabilità. Cercare prima le prove esistenti che coprono lo stesso gesto e la stessa regola. Integrare quelle pertinenti senza indebolire le asserzioni e aggiungere percorsi nuovi dove cambia il comportamento.

## 2. Attraversamento delle responsabilità

Esempio W03. Alla conferma rilevare una sola intenzione logica, verificare la traduzione nel client pubblico, la protezione della richiesta, il comando applicativo, la creazione atomica e la ricevuta. Dimostrare poi la nuova lettura da un secondo contesto autenticato per lo stesso account. Rimuovere cache e stato del primo browser. Verificare che un secondo account non veda quel Mondo. Provare l'interruzione dopo il commit prima della risposta.

Un ricaricamento dello stesso componente con stato conservato è insufficiente. Una verifica SQL da sola non dimostra l'esperienza utente. Per i comportamenti di sola UI, come aprire la barra, dimostrare anche l'assenza di aggiornamenti remoti non richiesti.

### Regressioni da mantenere

- [Q0](../../../../tests/prototypes/world-focus-preprod-contracts.py) controlla i contratti strutturali. [Q1](../../../../apps/web/src/features/world-focus/ui/world-focus-page.test.tsx) protegge regioni e semantica React. [Q2](../../../../apps/web/e2e/world-focus.spec.ts) protegge l'apertura dalla Home, l'accesso diretto, Esc e contenimento.
- Eseguire i percorsi Home che usano il Mondo centrato, compreso trascinamento senza apertura e attivazione da tastiera. Confrontare prima e dopo alla stessa larghezza.
- Per la chat verificare che una simulazione non invii richieste di conversazione. Controllare anche la Home autentica quando cambia un componente condiviso.
- Per il primo caso C e D ripetere le prove di serie e sessioni coinvolte. Una lettura B deve poter avvenire senza mutazioni temporali.
- Per ogni nuovo produttore ripetere revoca, fonte sconosciuta, rettifica e uso da due viste. Conservare il risultato atteso quando lo stesso fatto è presentato in due Mondi.

## 3. Prove di stress e accessibilità

Per il dettaglio esistente usare tutte le larghezze della [matrice WF0](../../../../prototypes/frontend/shared/contracts/world-focus-shell-responsive.matrix.json), con attenzione a 719, 720 e 721 px. Sulla nuova panoramica associare a ciascun carico stato vuoto, caricamento, risultati parziali, etichette lunghe e stato di errore. Combinare barra aperta, chat espansa, pannello strumenti e analisi nelle sole modalità in cui sono ammessi.

Confrontare tempi a freddo e a caldo, numero di richieste per apertura e per variazione di pannello, numero di ricalcoli e latenza di interazione. Registrare distribuzioni su ripetizioni dichiarate, dispositivo, build e quantità di dati. Non fissare prestazioni sulla base di un singolo screenshot o di una prova non ripetibile. Verificare anche zoom e sequenza completa senza mouse.

## 4. Osservabilità e arresto sicuro

| Segnale | Dove indagare | Prima azione |
|---|---|---|
| Doppia creazione con una chiave | Unicità, confine transazionale e recupero ricevuta | Sospendere la mutazione, conservare le evidenze e riconciliare prima di correggere dati |
| Perdita di una vista dopo salvataggio | Versioni, diff, client precedente e caricamento parziale | Bloccare sovrascritture complete e offrire lettura sicura |
| Dato mostrato all'account errato | Autorizzazione, cache, generazione, ritorno browser | Interrompere la superficie esposta e invalidare i risultati. Applicare la procedura di sicurezza |
| Attività doppia o scollegata | Intento, esito nativo e conferma della relazione | Sospendere nuove generazioni, riconciliare con Temporal senza cancellazione in massa |
| Totale incoerente | Inventario, unità, radici, finestra e copertura | Ritirare il derivato, mantenere le letture native ancora ammesse |
| Layout che cambia aprendo la chat | Separazione proiezione e pubblicazione | Sospendere il salvataggio automatico interessato e ripristinare l'ultima disposizione valida |
| Conflitti anomali o timeout | Revisione dell'aggregato, lock, profilo delle query e latenza | Misurare il punto di contesa prima di aumentare ritenti o dividere la revisione |

Usare conteggi per tipo di operazione, esito e durata con cardinalità controllata. Evitare ID personali nelle etichette delle metriche. Per la correlazione usare gli identificativi tecnici ammessi e sanificare i dati diagnostici. Nessun titolo, contenuto chat, misura, alimento, token o dato di terzi nei log generici.

## 5. Consegna del verticale

| Criterio | Evidenza da registrare |
|---|---|
| Tracciabilità | Requisito → gesto → regola → contratto → codice → prova con commit |
| Compatibilità | Differenze tra branch ricontrollate, lettori precedenti, regressioni dei chiamanti |
| Prodotto | Anteprima discussa, decisioni esplicite, risultato reale con stati alternativi |
| Dati | Proprietario unico, autorizzazioni, persistenza e recupero dimostrati |
| Esercizio | Limiti noti, condizione di arresto, procedura di ritorno e segnali diagnostici |
| Documentazione | Moduli applicativi, Dictionary, OpenAPI e registro test aggiornati quando pertinenti |

Un incremento dimostrabile ma con un collegamento mancante resta aperto. Le eccezioni ammesse sono delimitate nella [roadmap](../ROADMAP.md). La simulazione della chat non dà evidenza di V08 e un segnaposto della lavagna non qualifica alcuna voce del catalogo.

## 6. Riscontro documentale della prima consegna V00

Controlli effettuati sui documenti candidati prima della pubblicazione.

- Verifica della destinazione dei collegamenti relativi sull'insieme dei file Git preesistenti, nuovi e delle fonti lette nel repository. Verifica dei collegamenti fissati rispetto alle revisioni consultate. Non si tratta di una prova grafica del rendering GitHub.
- Confronto delle prime sette colonne del catalogo con lo Studio 11. Tutti i 54 identificativi sono preservati, 39 risultano aggiungibili nella classificazione proposta.
- Verifica bidirezionale fra 16 contratti logici, sei dettagli di V01 e 45 casi pianificati. Tutti i dodici invarianti sono richiamati. La presenza di un rimando non è prova di conformità dell'implementazione.
- Controllo dello schema JSON Draft 2020-12 e di 16 esempi con il validatore Python jsonschema. Sei forme ammesse, dieci rifiutate secondo le aspettative. La validità formale non dimostra l'autorizzazione del comando.

Per ripetere il controllo degli esempi dalla directory V00, in un ambiente separato con jsonschema che supporti Draft 2020-12, eseguire il seguente frammento Python.

```python
import json
from pathlib import Path

from jsonschema import Draft202012Validator

examples = Path("esempi")
schema = json.loads((examples / "comando.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)
cases = json.loads((examples / "casi.json").read_text(encoding="utf-8"))
for case in cases:
    if validator.is_valid(case["input"]) != case["formaValida"]:
        raise ValueError(case["id"])
print(len(cases))
```

Per le prove del modello precedente vedere separatamente le istruzioni dello [Studio 11](../11/README.md). Nessuna nuova prova applicativa viene dichiarata da questa consegna di documentazione.
