# H14 · Proattività e attenzione

**Decisione di superficie B12.** Per le iniziative facoltative la consultazione privata avviene nella [Home](../../../frontend/home/suggestions.md#superfici). «Per te» ospita le opportunità informative, «In evidenza» le proposte concrete. Le [autorizzazioni](../../../frontend/home/suggestions.md#impostazioni) sono indipendenti dagli avvisi concordati. La dicitura pannello privato per H05 conserva il significato seguente.

**Profilo H05.** Il pannello privato corrisponde al [centro Notifiche globale](../../../frontend/app-shell/notifications.md). La conferma esplicita avviene in Monitoraggi. Le risposte di presa in carico presuppongono la conferma e il commit del servizio.

[Mappa 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#iniziativa-canali) · [Contratti](../43-low-level-design/14-contatto.md) · [Fonti e codice](10-14-evidenze.md#h14) · [Scenari](../43-low-level-design/10-14-accettazione.md#ac14) · [Revisione](../43-low-level-design/10-14-revisione.md)

**22 dicembre 2026 · Architettura.** Principio di prodotto concordato in 2.3. Dante può prepararsi prima della richiesta, scoprire opportunità e avvisare quando serve. La capacità di trovare qualcosa di utile e la facoltà di interrompere la persona hanno condizioni diverse. Il sistema può lavorare bene anche rimanendo in silenzio.

## Quattro forme di iniziativa

| Forma | Innesco e risultato | Condizione di arresto |
|---|---|---|
| A · Risposta su richiesta | «Cosa potrei recuperare oggi?» Calcolo sul contesto corrente. | Fine della risposta, salvo mandato ulteriore distinto. |
| B · Alla visita | Aprendo il pannello, recuperare ciò che è ancora utile e ordinare per scadenza e rilevanza. | Nessun impegno fra due visite. Evitare di presentare come attuale un risultato precalcolato e superato. |
| C · Analisi anticipata | Monitorare una condizione esplicita o riesaminare una categoria abilitata quando cambiano i dati. | Scadenza, stop, revoca, stato terminale o disabilitazione della politica pertinente. |
| D · Scoperta autonoma | Cercare opportunità nei temi e nei cataloghi consentiti, confrontarle con disponibilità e obiettivi. | Limiti di fonte, scopo, costo e attenzione. Una scoperta non autorizza un’iscrizione. |

Una visita può visualizzare una proposta preparata autonomamente. L’origine resta D e il canale resta pannello. Un mandato esplicito può richiedere soltanto una card silenziosa. Origine, tempistica, canale e potere di azione sono dimensioni indipendenti.

## Un solo coordinamento per tutta l’applicazione

L’identità di un’occasione evita il doppio contatto. La [causa dell’iniziativa](cicli-automazioni.md#confine) impedisce anche che la pubblicazione, il suo riscontro o la sua indicizzazione avviino un’altra regola. Una verifica già richiesta mantiene il proprio calendario.

1. **Rilevatori.** Segnali di cambiamento del calendario, tempo trascorso, nuove opportunità o visita. Il segnale può invalidare una lettura. Non prova da solo che ci sia qualcosa da dire.
2. **Verifica.** H10 acquisisce le prove necessarie. H11 fornisce solo le stime ammesse. H12 e H13 verificano valore, fattibilità e differenza rispetto a quanto già esposto. Impiegare un calcolo minore quando basta, per esempio per l’avviso di sola disponibilità H05.
3. **Coordinatore dell’attenzione.** Riunisce le occasioni concorrenti della persona, compresi altri moduli del server. Applica mandato, soppressioni, scadenze, politiche e budget. Può decidere di astenersi.
4. **Pubblicazione.** Una card, un riepilogo o una notifica leggono un'identità logica comune. Il destinatario, il contenuto consentito e la forma possono differire per superficie. La ricevuta distingue decisione, accettazione del fornitore e fatti osservati sul dispositivo.
5. **Ritorno.** Rinvio, rifiuto, apertura e modifica hanno semantiche proprie. Una scelta modifica le altre superfici pertinenti. Il mancato clic non alimenta una regola di disinteresse.

Il pannello privato è il primo canale proposto. Un avatar futuro può mostrare la stessa occasione autorizzata. Se richiama l’attenzione con voce, movimento o sovrapposizione, conta come interruzione. Un badge prominente non può essere classificato come silenzioso solo perché vive nel pannello.

## Politica iniziale che proporrei

| Situazione | Comportamento |
|---|---|
| Suggerimento utile senza urgenza | Pannello consultabile con motivazione, scadenza e comando di gestione. Niente interruzione spontanea per impostazione iniziale. |
| Opportunità che potrebbe scadere prima della prossima consultazione | Interruzione solo se esplicitamente ammessa per tema e superficie, con margine per agire, utilità verificata e budget. Se la prossima visita è ignota, non simulare urgenza certa. |
| Avviso concordato | Seguire il contratto. Nessuna retrocessione silenziosa da push promesso a card. Separare le risorse degli impegni accettati dalle iniziative facoltative. |
| Fascia di silenzio | Bloccare le interruzioni salvo eccezione specificamente autorizzata e compatibile col dispositivo. Una card privata senza richiamo può aggiornarsi se la politica lo consente. |
| Persona occupata, in sessione o in modalità concentrazione | Evitare interruzioni facoltative. Non inviare tutte le occasioni alla fine della sessione. Rivalutare e aggregare. |
| Proposta scartata o tema disabilitato | Bloccare i duplicati alla radice. Un nuovo testo, una nuova fonte equivalente o una nuova superficie non costituiscono novità. |
| Fonti superate o non più autorizzate | Nascondere il contenuto non più lecito. Mostrare, se consentito, solo lo stato gestibile dell'incarico. |

La proposta iniziale azzera le interruzioni **facoltative** senza abilitazione. Per una politica abilitata definire limiti per persona, classe e intervallo prima di consentirle. Nessun valore numerico viene presentato come ottimale per tutti. Un mandato già assunto deve essere compatibile con le restrizioni al momento dell’accettazione e deve rispettare anche le revoche successive.

## Come chiudere il caso delle due ore

«Se cambia qualcosa» non precisa se contano il cambio di titolo, il guasto di un calendario o una vera alternativa. Una domanda utile sarebbe «Vuoi che ti segnali nel pannello, una volta prima delle 14 di venerdì, se puoi finire in due sedute senza usare la sera e senza spostare niente?». La risposta immediata sulle tre sedute rimane già disponibile. Questo è un nuovo profilo di monitoraggio proposto. Il contratto attuale di H05 riguarda un'altra condizione.

Se la persona accetta e il percorso è qualificato, memorizzare l’obbligo autonomo e verificare lo stato iniziale. Giovedì si amplia lo spazio del sabato da 50 a 70 minuti. Con venerdì pomeriggio e sabato mattina entrambi da 70, due sedute da 60 attivi sono adesso possibili. Un cambio di solo titolo non sarebbe bastato.

> Puoi liberare la domenica. Venerdì dalle 16 alle 17.10 e sabato dalle 10 alle 11.10 bastano per le due ore di esercizio, preparazione inclusa negli orari. L’agenda è rimasta invariata.

La card è una pubblicazione. Se il sabato si rioccupa prima dell’apertura, invalidare la proposta e impedire l’adozione. Se era già stata pubblicata, non emettere un secondo avviso sotto lo stesso limite. Il sistema può mantenere una ricevuta consultabile che spieghi la perdita di attualità nei limiti del riuso consentito.

## Tecnologia ed evoluzione

PostgreSQL e worker sul server sono la base concordata per incarichi duraturi. Segnali interni possono anticipare una verifica. Una scansione di riconciliazione serve a recuperare lavori non presi in carico. Non promettere la cattura di ogni apparizione transitoria se il servizio può solo campionare lo stato. Un timer sul dispositivo rimane utile per avvisi locali con contratto proprio. Non è il coordinatore globale.

Per il primo profilo è sufficiente una politica deterministica leggibile. Una futura ottimizzazione potrebbe confrontare utilità, rischio di scadenza e costo di interruzione solo dopo aver distinto copertura, rifiuti, errori, mancata consegna ed effetti reali. Il miglioramento di un punteggio non cambia i permessi di contatto. Il costo di introdurre un altro canale include ricevute, revoca, privacy, sincronizzazione e controllo dei duplicati.
