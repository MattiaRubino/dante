# 31 · Memoria e contesto, quadro per riprendere la progettazione

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Mappa precedente](26-research-decisions.md)


**Conclusione.** Il sistema deve poter ricordare una preferenza, leggere un calendario aggiornato e spiegare una proposta senza confondere le tre fonti. La scelta più importante riguarda quale fonte ha autorità sulla domanda e quali usi della risposta sono consentiti. La scelta di un database o di un modello viene dopo.

La numerazione 27–31 identifica gli approfondimenti sulla memoria richiesti prima di riprendere l'orchestrazione. Le ipotesi verticali su router, escalation e ottimizzazione restano rinviate. Questo documento non assegna nuove fasi di prodotto.

## 1. Dove trovare le evidenze

| Domanda | Lettura consigliata | Risultato principale |
|---|---|---|
| Che cosa mostrano gli assistenti personali? | [27 · ChatGPT, Claude, Gemini, Copilot e Notion](27-memory-products.md) | Cronologia, sintesi, memorie salvate e fonti correnti hanno controlli diversi |
| Una pagina ricercabile diventa una memoria? | [28 · Notion](28-notion-knowledge.md) | Connettori e ricordi personali hanno origini e tempi diversi. L'agente condiviso può avere propri permessi |
| La memoria può decidere sul calendario? | [29 · Reclaim, Motion, Notion, Google, Microsoft e Nextcloud](29-calendar-memory.md) | Una preferenza guida la proposta. La delega e la conferma restano decisioni autonome |
| Perché un dato salvato non torna quando serve? | [30 · WeKnora, OpenClaw, LangMem e LangGraph](30-retrieval-in-code.md) | Il risultato dipende da copertura, selezione, ordinamento, scadenza e spazio disponibile |
| Come arriva la frase all'archivio? | [19](19-mixed-utterances.md), [21](21-personal-facts.md), [22](22-memory-selection.md), [23](23-open-source-traces.md) | Un messaggio può contenere più fatti e nessuna richiesta di persistenza |
| Cosa succede mentre la persona cambia idea? | [24](24-background-consolidation.md) e [25](25-cross-system-consistency.md) | Un risultato tardivo può essere già superato prima del salvataggio |
| Come si distinguono pattern e preferenze? | [04B](04b-user-modeling-and-adaptive-learning.md) e [14](14-personal-intelligence.md) | Conta quali alternative esistevano davvero, chi le ha proposte e cosa è stato eseguito |
| Come si prepara un singolo invio? | [04](04-memory-and-knowledge.md) e [13](13-context-engineering.md) | Recupero, validità, minimizzazione e budget sono decisioni distinte |

## 2. Un ciclo completo, dalla frase alla revoca

Caso sintetico. Una persona vuole migliorare l'inglese prima di un viaggio. Preferisce 45 minuti la sera. Questa settimana può studiare soltanto al mattino. Carica un programma del corso, poi lo ritira. La palestra resta fissa. Il docente cambia una lezione. Un riepilogo è destinato a un gruppo.

| Momento | Informazione utile | Responsabile plausibile | Cosa evitare |
|---|---|---|---|
| «Voglio cavarmela a Londra» | Obiettivo espresso, livello e data ancora incerti | Conversazione e, solo se richiesto, progetto personale | Inventare una partenza o un livello linguistico |
| «Di solito preferisco 45 minuti la sera» | Durata e fascia, limitate all'inglese | Preferenza personale ammessa nel relativo ambito | Trasferire la regola al lavoro o allo sport |
| «Questa settimana al mattino» | Eccezione sulla fascia, con settimana e fuso | Stato corrente ed eventuale eccezione autorizzata | Cancellare la durata o sostituire per sempre la sera |
| «Usa il programma che ho caricato» | Contenuti pertinenti del corso e relativa versione | Documento e indice autorizzati | Trasformare tutte le frasi del docente in tratti dell'utente |
| «Cercami due spazi senza spostare palestra» | Disponibilità ricalcolata e vincolo protetto | Calendario e pianificatore | Trasferire al lettore del corso i motivi degli impegni privati |
| «La seconda, ma senza mercoledì» | Riferimento alla lista giusta e nuovo divieto | Stato del dialogo e nuova proposta | Applicare una conferma precedente |
| Il docente sposta una lezione | Revisione dell'occorrenza | Fonte operativa del calendario | Affidarsi al giorno rimasto nella sintesi |
| Viene ritirato il programma | Cessa l'uso dei derivati dipendenti dalla fonte ritirata | Gestione delle fonti e lavori in corso | Ripresentare il testo revocato da un riassunto già pronto |
| «Condividi soltanto gli orari» | Intervalli scelti e destinatario | Canale di condivisione | Includere il profilo, la palestra o le motivazioni |
| Termina la settimana | Scade l'eccezione | Validità della preferenza | Prorogarla perché richiamata ieri |
| Manca una registrazione | Risultato sconosciuto | Storico delle esecuzioni | Interpretare l'assenza come insuccesso o abbandono |
| «Dimentica la preferenza serale» | Cessa la regola mirata, da precisare se ambigua | Controllo della memoria e derivati | Cancellare anche lezioni, durata e attività passate |

In questa sequenza il documento può scomparire senza annullare una lezione già inserita. Una preferenza può smettere di valere senza rendere falsa la frase originaria. Una citazione può restare storicamente vera e non essere più ammessa nel contesto. È questo il motivo per cui una sola colonna “ultimo aggiornamento” non basta a descrivere ogni cambiamento.

## 3. Alternative architetturali e condizioni che le rendono utili

| Alternativa | Quando ha valore | Limite che cambia la scelta |
|---|---|---|
| Dati operativi correnti e stato breve della chat | Orari, durata, risultati, scelta fra proposte recenti | Non garantisce continuità fra chat |
| Profilo esplicito, regole ed eccezioni | Preferenze stabili che la persona vuole vedere e correggere | Campi fissi poco adatti a interessi aperti o vicende articolate |
| Episodi con riferimento alla fonte | Decisioni storiche, ragioni di una modifica, citazioni | Richiedono controllo della conservazione e gestione di versioni contraddittorie |
| Sintesi personale più recupero mirato | Dialoghi lunghi e riduzione delle domande ripetute | Può perdere divieti, dipendere da fonti revocate o apparire più completa di quanto sia |
| Ricerca lessicale e semantica combinata | Più documenti, sinonimi, lingue diverse, molti ricordi | Indici da mantenere, filtri, costo di aggiornamento e selezione |
| Grafo con validità temporale | Domande su persone, oggetti e relazioni che cambiano | Fusione errata di identità, gestione delle contraddizioni e propagazione delle correzioni |
| Regole attivate da eventi | Riepiloghi richiesti, conflitti, revisione periodica | Necessitano di mandato, sospensione e destinatari. Una preferenza non basta |

**Ipotesi di sintesi, da discutere.** Per una chat quotidiana partire concettualmente da dati operativi riletti, continuità del lavoro corrente e poche preferenze verificabili. Lasciare distinti documenti e ricordi. Usare il recupero semantico quando il lessico ostacola il ritrovamento. Considerare sintesi e grafi quando la durata o la complessità delle relazioni lo giustificano. Nessuna di queste opzioni è selezionata o esclusa con questo studio.

## 4. Cosa dicono gli studi sui limiti

[LoCoMo, ACL 2024](https://aclanthology.org/2024.acl-long.747/) parte da persone simulate e grafi temporali degli eventi con verifica e revisione umana. È utile per studiare conversazioni lunghe e continuità. Un dialogo costruito intorno a un grafo noto offre una verità di riferimento che nella vita reale può mancare.

[LongMemEval, ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/d813d324dbf0598bbdc9c8e79740ed01-Abstract-Conference.html) separa estrazione, ragionamento fra sessioni, tempo, aggiornamenti e astensione. Gli autori analizzano indicizzazione, recupero e lettura su 500 domande. Fra le tecniche discusse ci sono segmentazione delle sessioni, arricchimento delle chiavi tramite fatti e ricerca sensibile al tempo. Se la chiave contiene una deduzione sbagliata, la ricerca rischia di favorirla. Il valore dell'arricchimento va separato dall'affidabilità della fonte.

[TimlMemBench, Findings of EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.507/) affronta un problema ancora più vicino a un assistente personale. Il lavoro distingue un archivio già preparato e uguale per tutti da un percorso che parte dalle sessioni grezze. Descrive 208 campioni in cinese e inglese, 1.566 sessioni, 1.715 domande e 1.821 casi relativi a governo e attivazione delle memorie. Gli autori segnalano minore stabilità quando il sistema deve gestire direttamente aggiornamenti, provenienza, ambito e astensione. Un sistema capace di rispondere con le prove giuste già a disposizione può comunque sbagliare quando deve costruirsele. Non estrapolare la qualità sull'italiano.

Le analisi di [OP-Bench e MemCtrl](22-memory-selection.md) completano il quadro. Ricordare di più può aumentare personalizzazioni indesiderate. Correggere una nota, vietare una nuova acquisizione e impedirne l'uso in una singola risposta richiedono scelte diverse. Non si può classificare l'intero sistema con la sola percentuale di ricordi recuperati.

## 5. Che cosa manca al quadro generale dell'AI

I temi seguenti sono collegamenti ancora da approfondire a livello di prodotto. Sono separati dalle ottimizzazioni tecniche sospese.

1. **Apprendimento personale.** Come distinguere una preferenza da una necessità, un cambiamento stabile da un viaggio, una scelta libera da un orario imposto dall'assistente. Il punto delicato è quando mostrare un'ipotesi alla persona e come evitare che il sistema rafforzi le sue stesse proposte.
2. **Iniziativa e attenzione.** Quando tacere, preparare una scheda per la prossima visita, produrre un riepilogo richiesto o interrompere. Separare i controlli economici su eventi da una generazione costosa. Rivalutare contenuto e destinatario prima della consegna.
3. **Pianificazione fra obiettivi e ambiti di vita.** Quando cambiare un piano alla luce di nuovi dati, come proporre compromessi e cosa fare se tutti gli obiettivi non entrano nella settimana. Distinguere il piano simulato dalle modifiche approvate.
4. **Continuità fra superfici.** Cosa può vedere o dire la chat su telefono, voce, notifiche, riepiloghi e aree condivise. Un'informazione ammessa nella chat privata può essere inadatta a uno schermo bloccato o a una risposta vocale.

Il prossimo collegamento più diretto è l'apprendimento personale. Una volta chiarito come nasce un'ipotesi affidabile, sarà più semplice discutere se valga la pena usarla per una proposta proattiva.

## 6. Perimetro dell'evidenza

Ricognizione esterna del 21 dicembre 2026. Guide online soggette ad aggiornamento, resoconti tecnici dei produttori, articoli scientifici e lettura di codice fissato a revisione. Le guide descrivono funzioni osservabili e le sorgenti mostrano percorsi possibili. Non risultano da questa ricerca gli algoritmi privati completi, i tempi reali di propagazione su ogni account o la soluzione ottimale per DANTE. Nessuna prova, simulazione eseguita, chiamata ai modelli, modifica applicativa o decisione di prodotto.
