# 45.8 · Cambiamenti, correzioni, conflitti e conoscenza incompleta

[Identità](07-identita.md) · [K31–34](../46-personal-knowledge-lld/09-tempo.md) · [Apprendimento](09-apprendimento.md)

## Tre domande che danno risposte diverse

La [ricostruzione per relazione](../../../workstreams/44-implementation-plan/registro.md#campi-tempo) distingue disponibilità, proprietà e fatti storici anche fra esemplari omonimi. Una verifica riferita a una sola abilità ha un proprio intervallo. La scadenza lascia consultabile l’esito storico nei limiti del permesso corrente.

Il 2 aprile registri la disponibilità di una fotocamera dal 1° al 12 aprile escluso. Il 9 scopri che dal 5 al 7 escluso non potevi utilizzarla e correggi l’intervallo. Il 10 ritiri il permesso di utilizzarla per i suggerimenti.

| Richiesta sulla giornata del 6 | Esito | Motivo |
|---|---|---|
| Che cosa avrebbe potuto usare il pianificatore il 6, secondo quanto sapeva il 6? | Disponibile secondo la registrazione di allora, se la storia è ancora consultabile | La rettifica del 9 non spiega una decisione precedente |
| Il 9 cosa risulta per il 6? | Indisponibile, se la correzione lo dichiara positivamente | Il solo ritiro di una prova avrebbe lasciato un’incertezza |
| E per il 7? | Di nuovo disponibile per la coda esplicitamente preservata | Il limite di destra è escluso |
| Il 10 posso usarla per un suggerimento simulando il 6? | Uso impedito | Le autorizzazioni attuali valgono anche per le letture storiche |

Ricostruire i dati disponibili a un tempo passato e dimostrare cosa sia stato davvero usato richiedono prove differenti. Per la seconda domanda serve la traccia della decisione effettiva, con versioni, scopo ed esclusioni. Se è scaduta, dichiarare il limite. Un motore aggiornato potrebbe scegliere diversamente anche con le stesse evidenze.

## Dare un significato preciso a «cambia»

| Atto | Effetto | Domanda se ambiguo |
|---|---|---|
| «Da lunedì preferisco il pomeriggio» | Cambio con decorrenza futura. Restano le decisioni già prese per altri periodi compatibili | Quale lunedì, se la data non è risolta? |
| «In quella settimana era sera» | Correggere solo il tratto indicato con storia della rettifica | Correggi quella settimana o cambi anche il futuro? |
| «Per questa settimana nessuna preferenza» | Maschera temporanea. La base torna alla scadenza | Nessuna preferenza oppure una fascia da vietare? |
| «Non sono più sicuro» | Ritirare la certezza per l’impiego richiesto | Lasciare un promemoria da rivedere o interrompere l’uso? |
| «Non ho più la fotocamera» | Cessazione del rapporto dichiarato. Una foto successiva non riapre il possesso | Se conta, fine del possesso o solo dell’accesso? |
| «Dimenticalo» | Applicare K09 per l’oggetto risolto, incluse copie e dipendenze | Precisare il bersaglio se più interpretazioni producono effetti differenti |

## Conflitto o differenza di prospettiva?

Prima allineare soggetto, relazione, grana, versione semantica, periodo e funzione. Allenarsi spesso la sera e preferire il mattino possono essere entrambi veri. «30 minuti registrati» e «40 pianificati» rispondono a domande diverse. Due misure dello stesso episodio con unità convertibili si confrontano secondo precisione dichiarata. Se la divergenza resta materiale, consultare la fonte competente per la domanda. Una dichiarazione può correggere la preferenza, mentre una durata effettiva si corregge attraverso Temporal. Conflitto irrisolto su un bene necessario blocca la proposta dipendente, lasciando disponibili le alternative verificabili.

La freschezza dipende dall’uso. «Ho superato l’esame nel 2024» resta un risultato storico. «Oggi so sostenere una conversazione» richiede una base attuale adeguata. La scadenza per un uso restringe l’azione e non smentisce il risultato. Tenere separati termine di validità, riesame, limite di conservazione e revoca. Nessuna scadenza universale dedotta da un punteggio.

## Scelta architetturale

[Fowler](https://martinfowler.com/articles/bitemporal-history.html) separa storia effettiva e storia della registrazione. Le [tabelle temporali di SQL Server](https://learn.microsoft.com/en-us/sql/relational-databases/tables/temporal-tables?view=sql-server-ver17) spiegano come il tempo transazionale possa ricostruire versioni archiviate. Occorre comunque modellare la decorrenza voluta. I [range di PostgreSQL](https://www.postgresql.org/docs/18/rangetypes.html) offrono intervalli, più segmenti e vincoli di esclusione. Una sovrapposizione è perfettamente lecita tra testimonianze o livelli differenti. Imporre esclusività solo dove il dominio definisce un unico valore risolto.

Lo studio [Zep e Graphiti](https://arxiv.org/abs/2501.13956) collega episodi e relazioni temporali. Il suo risultato di recupero non misura l’accuratezza delle modifiche di calendario di Dante. Riprendere le dipendenze temporali esplicite. Usare il risolutore del produttore per le regole operative, una storia a due tempi per i nuovi fatti rettificabili e semplici revisioni per la presentazione. Un grafo separato non è richiesto da questi casi.
