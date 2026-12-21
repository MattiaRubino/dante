# 16 · Economia della chat DANTE. Costi per lavoro, modelli di accesso e limiti

21 dicembre 2026 · Simulazioni in USD, senza IVA o conversioni · Nessuna API di inferenza invocata, nessun prezzo commerciale deciso

[06](06-infrastructure-and-costs.md) tratta infrastruttura e alternative locali. [09](09-intelligent-orchestration.md) tratta selezione e ipotesi commerciali. Qui si quantifica come cambia il costo mensile al variare delle richieste. I risultati sono scenari riproducibili, non telemetria di utenti reali. I crediti promozionali non riducono i costi prospettici.

## 1. Evidenza disponibile e limiti

La [baseline al commit 50c1f97b8](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/docs/architecture/dante-ai-implementation-baseline-final.md) conserva un confronto storico in cui regia adattiva e Sol raggiungono 78 turni utili su 80, con spesa rispettiva di 0,0204633 e 0,0326800 USD. La riduzione del 37,4% si accompagna a p95 peggiore per l'adattiva. I vincoli del laboratorio, le storie e le istruzioni differiscono dalla Home. Ottanta turni non stimano un abbonamento mensile né provano che ogni risposta sia equivalente. Ripetere sul percorso effettivo e contare anche quanti compiti interi arrivano all'esito corretto.

Modello contabile. Per ogni tentativo contare input normale, letture e scritture cache disgiunte, output fatturato inclusi eventuali token aggiuntivi, strumenti e altri servizi. Applicare i prezzi validi al momento dell'invio per modello, canale, regione e fascia di contesto. Se i contatori del fornitore includono già una sottocategoria, sottrarla prima di applicare il prezzo differenziato. Conservare precisione piena fino al totale. Sommare tutti i tentativi del lavoro, anche quelli falliti e pagati. Dividere per lavori conclusi utilmente per ottenere il costo per successo.

## 2. Prezzi base per riprodurre i conti

[Tariffe del candidato](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py), [listino OpenAI](https://developers.openai.com/api/docs/pricing) e [Google Cloud](https://cloud.google.com/model-garden/pricing). Milione di token, servizio standard, fasce brevi pertinenti, testo. Confronto di costo aritmetico, senza assumere la stessa qualità, la stessa tokenizzazione o la disponibilità nel percorso attuale.

| Percorso | Input | Output | Lettura cache |
|---|---:|---:|---:|
| GPT-6 Luna | 0,10 | 0,50 | 0,01 |
| GPT-6.1 Terra | 1,00 | 5,00 | 0,05 |
| GPT-6.2 Sol | 2,00 | 10,00 | 0,10 |
| GPT-6.3 Astra, riferimento esterno al mix | 8,00 | 40,00 | 0,40 |
| Gemini 3.5 Flash, globale, confronto opzionale | 1,50 | 7,50 | 0,15 |

Le colonne non comprendono scrittura o permanenza della cache. Verificare [OpenAI](https://developers.openai.com/api/docs/guides/prompt-caching), [Google](https://docs.cloud.google.com/gemini/platform/models/capabilities/context-caching) e [Claude](https://platform.claude.com/docs/en/about-claude/pricing) separatamente. Non assumere che una richiesta senza lettura cache sia sempre senza addebito di scrittura. Il modello seguente isola l'inferenza al prezzo base, escludendo entrambi i fenomeni. L'inferenza con provider esterni rimane una scelta distinta dal fine-tuning gestito escluso dal progetto.

## 3. Quattro profili e una formula controllabile

Unità di analisi. Un lavoro è la richiesta dell'utente fino a una risposta utile, un chiarimento appropriato o una ricevuta verificata. I token ipotizzati sono aggregati per lavoro al netto dei retry extra. Per un lavoro con più chiamate il mix rappresenta quote attese di input e output sul medesimo volume. In produzione sostituire questa approssimazione con i singoli tentativi.

| Lavoro | Input | Output | Quote Luna / Terra / Sol | Costo medio USD |
|---|---:|---:|---|---:|
| Nativo, inclusa pianificazione strutturata supportata | 0 | 0 | Nessuna chiamata | 0 |
| Conversazione breve | 900 | 150 | 85 / 13 / 2 % | 0,00042075 |
| Lettura con sintesi | 2.500 | 350 | 50 / 40 / 10 % | 0,00276250 |
| Pianificazione con interpretazione linguistica | 6.000 | 800 | 10 / 55 / 35 % | 0,01260000 |
| Lavoro complesso su documenti o Mondi | 16.000 | 2.200 | 0 / 30 / 70 % | 0,04590000 |

In questa tabella i tre modelli hanno lo stesso rapporto di cinque fra prezzo di output e input. Per ogni riga moltiplicare (input + 5 × output) per il prezzo medio di input e dividere per un milione. Per esempio 27.000 × (0,30 × 1 + 0,70 × 2) / 1.000.000 = 0,0459. In generale usare le due tariffe separatamente. La distribuzione è ipotetica e non descrive le decisioni del router esistente.

| Profilo mensile | Nativi / brevi / letture / piani / complessi | Terra fisso | Mix | Sol fisso | Mix con 10% di spesa aggiuntiva |
|---|---|---:|---:|---:|---:|
| Occasionale, 100 | 80 / 15 / 4 / 1 / 0 | 0,052 | 0,030 | 0,104 | 0,033 |
| Regolare, 500 | 225 / 150 / 90 / 30 / 5 | 1,065 | 0,919 | 2,130 | 1,011 |
| Intensivo, 2.000 | 600 / 500 / 500 / 300 / 100 | 8,650 | 9,962 | 17,300 | 10,958 |
| Molti lavori complessi, 2.000 | 400 / 400 / 400 / 400 / 400 | 17,160 | 24,673 | 34,320 | 27,141 |

I percorsi fissi lasciano comunque i lavori nativi al dominio. Il 10% è un sovraccosto ipotetico in dollari, non una frequenza misurata di errori. Un solo retry costoso può superare molti retry brevi. Il mix è più costoso di Terra sui due profili intensivi. Deve quindi dimostrare un miglioramento sui lavori completati, sui tempi o sulle correzioni necessarie. Se una risposta è pericolosa o falsa non si promuove per ragioni di prezzo.

### Effetto della coda di utenti

Per 1.000 utenti al mese, includendo il 10% illustrativo e usando valori non arrotondati:

| Distribuzione occasionale / regolare / intensivo / complesso | Inferenza mensile | Costo medio |
|---|---:|---:|
| 700 / 250 / 50 / 0 | 823,75 USD | 0,824 USD |
| 600 / 250 / 100 / 50 | 2.725,37 USD | 2,725 USD |

Nel secondo scenario il 5% più esigente pesa circa 1.357 USD, quasi metà della spesa. Non ricavare percentili reali da quattro profili inventati. Raccogliere distribuzioni per coorte e separare chi usa la chat in modo occasionale da chi importa documenti o avvia flussi multipli. Osservare anche i consumi dovuti ai processi automatici per utenti inattivi.

### Quanto pesa il lavoro invisibile

Per 1.000 utenti, trenta sintesi mensili ciascuno al prezzo della lettura con sintesi aggiungerebbero 82,875 USD. Trenta lavori complessi ciascuno costerebbero 1.377 USD. Il numero di attivazioni è identico. Una sola generazione complessa al giorno per persona costa più dell'intero scenario regolare per quella persona. Da qui la priorità del filtro di utilità del [capitolo 12](12-tool-selection-delegation-proactive-intelligence.md). Distinguere il servizio chiesto esplicitamente dall'intervento opzionale.

## 4. Quando le ottimizzazioni si ripagano

- **Cache.** Per un prefisso da 4.000 token di Terra riutilizzato cinque volte complessive, a prezzo normale sono 0,020 USD. Con una scrittura da 1,25 USD/M e quattro letture da 0,05 USD/M sono 0,0058 USD. Se non avviene alcun riuso, quella singola scrittura costa 0,005 anziché 0,004. Verificare eleggibilità, durata, ruoli e ricevute. Non ampliare la conservazione di dati personali per ottenere lo sconto.
- **Batch.** [OpenAI Batch](https://developers.openai.com/api/docs/guides/batch) documenta costi inferiori del 50% per operazioni compatibili con una finestra di completamento di 24 ore. Candidato per valutazioni sintetiche differibili. Non usarlo per una conferma in corso o un avviso che scade fra dieci minuti. Verificare endpoint, modelli e trattamento dei dati.
- **Specialista locale.** Con 10 USD incrementali al mese e un risparmio netto effettivo di 0,001 USD per lavoro occorrono 10.000 lavori mensili per il pareggio. Se il classificatore evita solo una parte delle chiamate, misurare il risparmio medio su tutte quelle analizzate. Includere latenza e RAM sottratta a PostgreSQL. Il PC personale resta un laboratorio.
- **Contesto.** Risparmiare 1.000 token non memorizzati per 100.000 invii vale 10 USD con Luna, 100 con Terra e 200 con Sol. Un riassuntore sempre attivo può erodere il guadagno. Verificare qualità delle correzioni e richieste aggiuntive causate dall'omissione.
- **Risposta nativa.** Lavori con vincoli strutturati già gestibili localmente non richiedono necessariamente una sintesi ulteriore a pagamento. Contabilizzare comunque CPU, storage, rete e manutenzione.

## 5. Che cosa potrebbe vedere l'utente

[Notion](https://www.notion.com/help/manage-your-ai-credits) distingue dotazioni e consumo aggiuntivo. [GitHub Copilot](https://docs.github.com/en/copilot/concepts/billing-and-usage/individuals/usage-limits) separa limiti di velocità e disponibilità di crediti aggiuntivi. Per DANTE l'utente deve prevedere il costo di «organizzami la settimana» anche se il software cambia modello o ripete internamente una chiamata.

| Opzione aperta | Beneficio | Rischio da verificare |
|---|---|---|
| Numero fisso di messaggi | Semplice da spiegare | Penalizza chiarimenti, ignora la differenza di 2,5 volte fra i profili da 2.000 |
| Free e un piano con quota | Accesso chiaro e confronto comprensibile | Una sola quota può essere insufficiente per alcuni e sovradimensionata per altri |
| Free, Plus e Pro | Più capacità per chi ha carichi realmente diversi | Terzo livello prematuro se i profili non emergono dai dati |
| Ricarica facoltativa | Utile per importazioni o lavori occasionali | Attrito e rischio di unità poco comprensibili |
| Quota inclusa e lavori estesi con costo preventivo | Prevedibilità per la chat ordinaria e controllo delle eccezioni | Richiede stime attendibili, annullamento e rendiconto |

Primo prototipo economico da simulare. Mantenere disponibili operazioni manuali, lettura dei dati e conferme puramente native anche al termine della quota AI. Per un lavoro esteso mostrare prima la classe di consumo, il massimo e un'alternativa più leggera. Se il limite viene raggiunto non addebitare una ricarica implicita. Distinguere quota tecnica da valore percepito. Evitare che la quota renda più debole la verifica delle scritture.

**Dal costo al ricavo minimo.** Se, a titolo illustrativo, l'inferenza deve stare entro il 30% del ricavo netto attribuibile, il profilo regolare richiede 1,01116125 / 0,30 = 3,37 USD, quello intensivo 36,53 e quello complesso 90,47. Non sono prezzi proposti. Dipendono dal mix, dalla quota e dalla decisione di sostenere alcuni utenti con altri. Per un piano reale aggiungere infrastruttura, supporto, costi delle integrazioni, costi di pagamento, cambi, tasse e utenti gratuiti. Per esempio 900 utenti gratuiti da 0,033 e 100 paganti da 1,011 spostano l'inferenza per pagante a circa 1,31 USD. Se il profilo gratuito è più pesante il risultato cambia rapidamente.

## 6. Limiti e contabilizzazione robusti

Un avviso di fatturazione può arrivare dopo l'utilizzo. [Google Cloud](https://docs.cloud.google.com/billing/docs/how-to/budgets) documenta il limite degli alert. [Stripe](https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage-api) elabora misurazioni in modo asincrono e raccomanda identificatori idempotenti. I [crediti di fatturazione](https://docs.stripe.com/billing/subscriptions/usage-based/billing-credits) distinguono saldo registrato e disponibile. Sono riferimenti tecnici, non scelte di fornitore.

1. Assegnare al lavoro un'identità distinta dai tentativi. Stimare il massimo ammissibile prima dell'invio. Verificare quota cliente, tetto interno, budget residuo per figli e limiti di frequenza.
2. Riservare atomicamente. Se restano 5 unità e due dispositivi ne chiedono 4 ciascuno, soltanto uno ottiene la prenotazione. Il secondo può scegliere un lavoro più leggero.
3. Correlare costo di ciascun ProviderAttemptId e versione tariffaria. Tenere separati tentativi pagati dal servizio, unità mostrate all'utente ed effetti sul dominio. Non consumare due volte la quota per un retry tecnico.
4. Su errore prima dell'invio rilasciare la riserva. Su esito incerto riconciliare prima di concludere. Un addebito del provider non dimostra l'avvenuta modifica del calendario. Una cancellazione tardiva può generare costo tecnico.
5. Rendicontare e liberare il residuo. Verificare rinnovo mensile, scadenza crediti, cambio piano, rimborso, doppia ricevuta, riavvio e indisponibilità del sistema di pagamento. Rifiutare nuovi invii a pagamento se il tetto non è verificabile, conservando le funzioni native ammesse.

## 7. Dati da raccogliere prima di scegliere un piano

Per lavoro sintetico registrare tipo, classe di complessità, numero di chiamate, percorso nativo, costo per componente, token effettivamente fatturati, latenza p50/p95, esito ed eventuale correzione. Per coorte stimare consumo mensile, coda estrema, quota di lavori proattivi, errori assorbiti, costo a riposo e incidenza per utente pagante. Niente testo privato in metriche e nessun dato di test mescolato alla produzione. Ripetere le simulazioni cambiando una variabile alla volta, poi con picchi simultanei, listini raddoppiati e indisponibilità del modello economico.

Nessuna tariffa al pubblico è sostenibile per definizione sulla sola base di questi conti. Prima confrontare il costo per lavoro utile di percorsi realmente disponibili alla stessa qualità. Solo dopo decidere se servono due o tre livelli e se una ricarica semplifica l'esperienza.
