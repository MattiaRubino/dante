# 33 · Come nasce, cambia e decade un'ipotesi personale

21 dicembre 2026 · Ricerca esterna e lettura statica · [Indice](README.md) · [Quadro della memoria](31-memory-lifecycle-review.md)


Il [confronto dei sistemi](32-personal-adaptation.md) mostra come si possa adattare una risposta con metodi molto diversi. Qui ricostruiamo una possibile logica di decisione. È una sintesi ragionata delle fonti, senza valori di soglia approvati, nuovi contratti o prove eseguite.

## 1. La differenza fra una preferenza e un buco nell'agenda

Caso didattico. Una persona ha studiato otto volte la sera su dieci sessioni. In sette delle dieci occasioni il mattino era impossibile. Supponendo che tutte e sette siano state collocate la sera, rimane una scelta serale su tre occasioni libere. Il primo conteggio descrive quando si è svolto lo studio. Il secondo descrive un insieme piccolo di scelte. Nessuno dei due giustifica da solo «preferisci sempre la sera».

La stessa agenda ammette spiegazioni incompatibili. Lavoro diurno, durata insufficiente delle altre finestre, primo suggerimento dell'assistente, disponibilità del docente, preferenza autentica. L'informazione più utile potrebbe essere l'eccezione «nei giorni in cui vado in sede», impossibile da ottenere da un semplice istogramma.

| Livello | Cosa si può sapere | Cosa resta ignoto |
|---|---|---|
| Possibilità | Quali intervalli erano compatibili coi vincoli conosciuti | Vincoli privati mai comunicati |
| Esposizione | Quali alternative sono state presentate, in quale ordine e con quale valore iniziale | Se la persona le abbia lette tutte |
| Decisione | Scelta, modifica manuale, rifiuto o rinvio | Motivazione, salvo dichiarazione |
| Comportamento | Sessione registrata, pause, stato esplicito, orario effettivo | Attività non registrate |
| Risultato | Esito inserito o misurato nel perimetro previsto | Se un esito mancante sia negativo |
| Valutazione personale | Correzione, gradimento o richiesta di evitare un suggerimento | Estensione della richiesta ad altri ambiti |

Sono distinzioni concettuali. Non implicano raccogliere o conservare ogni dettaglio. Se manca il dato sulle alternative si può comunque riferire l'orario osservato, evitando una spiegazione delle preferenze.

## 2. Quando la storia cresce

[PrefEval](https://arxiv.org/abs/2502.09597) separa preferenze esplicite e implicite, classificazione e generazione. In conversazioni lunghe conoscere una preferenza quando viene chiesta direttamente non garantisce di rispettarla mentre si risolve altro. La risposta «so che preferisci la sera» e un piano costruito interamente al mattino possono convivere nello stesso sistema.

[PREFINFER, Findings of EMNLP](https://aclanthology.org/2026.findings-emnlp.700/) studia l'inferenza mirata alla richiesta corrente a partire da storie lunghe, variabili e rumorose. Il corpus PREFMINE-15K è sintetico. La distinzione trasferibile è fra creare una descrizione generale una volta per tutte e chiedersi quale preferenza sia rilevante adesso. Una regola sul tono delle email di lavoro può essere sbagliata per un messaggio a un amico.

[DynamicMem](https://arxiv.org/abs/2606.22877), preprint, costruisce quindici mesi sintetici di attività su sedici applicazioni. Gli autori separano attributi, abitudini e preferenze, con controlli a intervalli trimestrali. Riportano che la ricostruzione del profilo può peggiorare mentre l'esito dei compiti di servizio resta stabile. Questo limita il valore di un'unica metrica. Il loro dato sulle cause di fallimento riguarda i cinque sistemi e le tracce sintetiche esaminate. Non misura l'affidabilità di un assistente italiano in uso reale.

[CAPTURE](https://arxiv.org/abs/2609.02265), preprint, distingue cambiamenti reali, condizioni temporanee, ambiguità e informazioni estranee alla volontà della persona. La conseguenza pratica è che né l'ultima menzione né la sola provenienza bastano a decidere. Una frase dell'utente può essere una citazione di come viveva prima.

## 3. Come trattare gli aggiornamenti senza chiedere continuamente conferma

| Nuova evidenza | Interpretazione cauta | Reazione proporzionata |
|---|---|---|
| «Oggi facciamo mezz'ora» | Vincolo del turno | Adattare la proposta di oggi |
| «Per le prossime due settimane solo al mattino» | Eccezione temporanea sulla fascia | Conservare la durata ordinaria e chiarire il termine solo se necessario |
| «Da ora in poi preferisco la mattina» | Possibile sostituzione della regola | Applicare il percorso di modifica previsto per la preferenza mirata |
| «Ti avevo detto sera, ma intendevo dopo il lavoro» | Rettifica semantica | Conservare la relazione con l'orario di uscita, se noto, evitando un'ora fissa inventata |
| Tre spostamenti di fila | Segnale di attrito | Cercare un vincolo comune prima di proporre il cambio di regola |
| «Non sono io, è mia sorella» | Attribuzione errata | Ritirare l'ipotesi personale e le conseguenze dipendenti |
| «Non suggerirmelo più» | Rifiuto del suggerimento | Distinguere il tema, il singolo avviso e l'eventuale cancellazione dei dati |
| Nessuna risposta | Segnale ambiguo | Non rafforzare né smentire la preferenza |

Un'ipotesi può rimanere effimera. Quando scegliere fra due orari diventa necessario, una domanda capace di cambiare il piano è «Ti conviene la sera solo quando lavori in sede?». Se il mattino è già impossibile non è necessario interrompere la persona per classificare una preferenza che non cambierebbe la scelta.

Una deduzione smentita non dovrebbe rientrare dal riassunto di un'altra chat. Il [percorso WeKnora](23-open-source-traces.md) mostra un controllo di rifiuto alla scrittura. Il [quadro della memoria](31-memory-lifecycle-review.md) spiega perché servono controlli anche sul riuso. Una nuova affermazione esplicita, distinta dalla vecchia prova, può invece rendere legittima la riapertura del tema.

## 4. Durate e abitudini sono problemi diversi

Per «quanto spazio mi serve?» è utile distinguere durata attiva e intervallo occupato. Un compito con 35 minuti attivi e una pausa di 15 può aver richiesto una finestra di 50. Una stima del lavoro e una stima dello spazio da difendere possono divergere. Con sessioni interrotte, la parte osservata non rappresenta necessariamente il lavoro completo. Una registrazione in corso è ancora aperta e una sessione esplicitamente non svolta non equivale a una normale sessione di durata zero.

Per «a che ora mi riesce meglio?» serve un esito confrontabile. Raggruppare lavori diversi mescola difficoltà e fascia. Se la sera si fanno solo esercizi brevi e al mattino quelli difficili, il maggior tasso di completamento serale può dipendere dalla selezione del materiale. L'esempio [Birdbrain](https://blog.duolingo.com/learning-how-to-help-you-learn-introducing-birdbrain/) mostra il valore di tenere separata la difficoltà del compito.

Per «a che ora preferisco farlo?» prevale la dichiarazione pertinente. La persona può preferire allenarsi il sabato anche se completa più attività il lunedì. Un consiglio che massimizza soltanto le attività chiuse può peggiorare la qualità della settimana percepita.

## 5. Che cosa dovrebbe imparare il sistema da un rifiuto

Uno stesso pulsante “no” non distingue fra orario sbagliato, suggerimento già noto, canale inadatto e rifiuto dell'intera idea. La correzione in linea di Gmail è utile perché l'oggetto del feedback è circoscritto. Per un assistente personale, tenere separate tre conseguenze rende il cambiamento comprensibile.

- **Sul contenuto.** «Il mercoledì non posso» corregge un vincolo o un'occorrenza.
- **Sull'intervento.** «Non avvisarmi mentre studio» cambia il momento opportuno.
- **Sul futuro.** «Non apprendere questa abitudine» limita l'uso dei dati anche quando la proposta corrente viene accettata.

Il silenzio su una notifica potrebbe derivare da un canale disattivato. Il completamento del compito potrebbe essere indipendente dall'avviso. La sola apertura potrebbe essere necessaria per cancellare una proposta fastidiosa. L'apprendimento dell'utilità dell'assistente richiede pertanto una storia distinta dalla conoscenza personale. Il [capitolo 34](34-proactive-assistants.md) segue i meccanismi che portano alla proposta.
