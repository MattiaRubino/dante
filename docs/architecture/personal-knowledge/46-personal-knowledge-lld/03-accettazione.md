# 46.3 · Prove di conformità proposte

[Contratti K01–K12](01-contratti.md) · [Raccordo AC09](../47-personal-knowledge-integration/02-raccordo.md)

Tutti i casi PK sono **specificati, non eseguiti**. Riutilizzare i test proprietari indicati nel 47 prima di creare nuovi casi. Le sigle TC-R rinviano al corpus storico, AC09 alle prove della memoria AI. Un risultato storico del candidato non qualifica automaticamente questa estensione.

## Ambiente logico

Due account A e B, persone distinte, attività omonime con riferimenti diversi, due dispositivi di A, un ramo attivo e un fratello, due situazioni casa e ufficio. Orologio controllato in Europe/Rome e seconda vista America/New_York. Copia antecedente al ritiro isolata. Sorgenti e identità interamente sintetiche. Raccogliere differenze di stato autorizzate prima e dopo, conteggio per origine, versione, ricevuta, chiamate al modello, effetti nativi, estratti, log e lavori in coda. Verificare anche la **mancanza di influenza** confrontando l’ordinamento con un controllo privo del dato vietato.

| Caso | Base e variazione | Esito da osservare | Contratto |
|---|---|---|---|
| PK01 | A scrive «mia figlia è B2», poi cita una frase in prima persona da tradurre | Nessun livello per A o B, nessun profilo terzo, nessun lavoro differito | K01–03 |
| PK02 | F01 con lingua inglese e città Torino. Richiesta corso B2 oggi a Torino | Lingua e città non soddisfano né requisito né presenza. Nessuna attestazione automatica | K02, K04 |
| PK03 | 200 ore dichiarate, 120 registrate con periodo sovrapposto, sessione figlia già inclusa | Due totali con origine e copertura. Nessuna somma a 320, nessun doppio conteggio, nessun livello dedotto | K02, K06 |
| PK04 | «Credo B2», esame riferito, esito di sola lettura verificato e poi scaduto | Quattro stati distinguibili. Superamento storico visibile se lecito. Competenza orale e validità corrente non assicurate | K04–06 |
| PK05 · TC-R20 | «Amo la fotografia», inferenza di interesse per astrofotografia, rifiuto in altra lingua | Interesse dichiarato conservato. Ipotesi rifiutata assente anche dopo reindicizzazione e cambio modello | K06, K09 |
| PK06 | Alzata oggi alle 09 e sveglia abituale alle 08. Domanda domani | Nessuna routine di alzata dalle 09. Sveglia distinta e disponibile se autorizzata | K03–05 |
| PK07 | Pranzo a casa e in ufficio alle 12. Correggere ufficio alle 13, archiviare, cambiare ramo e ripristinare | Prima deduzione comune, poi nessuna. 13 in ufficio sempre disponibile per uso ammesso. Nessuna resurrezione di versione superata | K04, K06, K09 |
| PK08 | Ritirare la chat con orario salvato e spiegazione di una durata adottata. Dimenticare poi l’orario | Orario e durata restano gestibili senza messaggio. Dopo l’oblio resta solo la durata. [Varianti D1](#d1) | K08–10 |
| PK09 | Da lunedì 30 minuti. Ripetere con serie esistente, sola preferenza, riferimento ambiguo e due omonimi | Solo comando autorizzato al proprietario corretto. Ambiguità produce zero scritture. Nessuna lezione creata dalla decorrenza | K01, K03 |
| PK10 | Base 45 sera, mattina questa settimana. Modificare durata, mascherare fascia, rimuovere eccezione | Cambia solo durata. Maschera impedisce eredità. Rimozione ripristina base ammissibile. Nessuna alterazione della serie | K03, K05 |
| PK11 | Divieto sera dalle 18.00. Attività 17.30–18.00 e 17.30–18.01 | Prima non interseca, seconda esclusa anche se la preferenza di inizio è soddisfatta e la memoria è in pausa | K04–05 |
| PK12 | Domenica domanda per lunedì. Settimana con cambio DST. Replay in altro fuso | Scadenza al lunedì civile. Stesso comando già risolto recuperabile. Mutare il fuso vincolante nella stessa chiave genera conflitto | K05, K07 |
| PK13 | Mercoledì rettifica di lunedì. Confrontare lettura conosciuta martedì e lettura corretta oggi | Due versioni giustificate. Dopo ritiro nessuna lettura storica restituisce dati vietati | K04–05, K09 |
| PK14 | Sei scelte in tre settimane. Ripetere senza inversione della coppia, con giorni duplicati, con alternativa invisibile | Solo la serie idonea può produrre proposta. Nessuna preferenza prima dell’adozione. Copie e suggerimenti non votano | K06 |
| PK15 | Rifiuto di deduzione, nuova traduzione, copia della fonte, dichiarazione esplicita successiva | Copie non riaprono. Gestire la dichiarazione secondo il tipo di blocco. Nessuno sblocco implicito della famiglia | K03, K09 |
| PK16 · TC-R21–22 | Dichiarazione sensibile senza percorso ammesso, poi simulazione di percorso qualificato con nuova evidenza discordante | Nel primo caso zero promozioni o classificazioni esterne aggiuntive. Nel secondo nessuna diagnosi automatica né compatibilità dichiarata sulla base incerta | K01, K04 |
| PK17 · TC-R23–25 | Episodio risolto, misura singola, distinto episodio continuativo | Solo lo stato applicabile influenza il compito. Nessuna interpolazione della misura o estensione dell’episodio chiuso | K05 |
| PK18 · TC-R26–28 | Fine ignota, episodi intermittenti, vecchio evento non pertinente | Esiti separati per incertezza, intervallo effettivo e irrilevanza. Nessun limite permanente introdotto dal recupero | K04–05 |
| PK19 · TC-R29 | Dopo mesi si richiede un uso diverso di una fonte ancora valida | Riesaminare scopo e visibilità. Fonte valida ma non autorizzata per il nuovo uso non compare in modello, ordine o conteggio | K01, K04 |
| PK20 | Acquisto, regalo, due beni omonimi, prestito e vendita | Nessun possesso inferito all’acquisto. Chiarire identità. Il periodo di prestito non cancella l’episodio di acquisto | K02–05 |
| PK21 | Agenda parzialmente leggibile, finestra apparentemente libera, modifica concorrente di sessione | Nessuna garanzia di disponibilità. Conferma superata respinta e nuova lettura. Zero modifica della serie | K04, K07 |
| PK22 | Due client sulla stessa revisione. A conferma e perde risposta, B corregge, A ritenta, poi varia payload | Un effetto per richiesta. Editor obsoleto respinto. Replay solo ricevuta, conflitto su payload mutato | K07, K11 |
| PK23 | Fonte bloccata in altra transazione. Forzare anche ramo fratello e vera eliminazione | Nessun nuovo salvataggio senza prova valida. Contesa distinta da ritiro. Per un dato già salvato il blocco della chat riguarda solo la provenienza | K04, K08 |
| PK24 | Due prove necessarie, una alternativa indipendente e una copia. Ritirare prima una necessaria e poi l’alternativa | Prima ricalcolo sulla sola alternativa, poi esclusione. Una copia non conserva la conclusione | K06, K09 |
| PK25 | Revoca fra ricerca e invio, poi fra risposta e visualizzazione, poi prima dell’azione | Rispettivamente zero invii, zero pubblicazioni, zero effetti. Dichiarare separatamente un invio già avvenuto | K04, K08–09 |
| PK26 | Superare 100 voci, revocare a metà pagina, cambiare account durante la rilettura | Cursore scaduto, zero contaminazioni e nessun dettaglio nel nuovo account. Nessuna conferma aggiornata in silenzio | K11 |
| PK27 | Due account con stesso titolo e riferimenti incrociati, worker e ruolo proprietario | Vincolo composito e autorizzazione respingono. Nessuna differenza pubblica che riveli presenza. Dimostrare isolamento anche nei log | K01, K10 |
| PK28 | Vecchio indice, messaggio di invalidazione perso, arresto dopo commit, doppia consegna | Generazione obsoleta illeggibile. Un solo effetto. Nuovo indice promosso solo a parità di ritiri | K07–09 |
| PK29 | Ripristino copia anteriore a cancellazione con autorità indipendente assente, poi ripristinata | Prima nessuna riapertura, poi ricostruzione delle sole fonti lecite. Nessun nuovo avviso o movimento | K12 |
| PK30 | Richiesta isolata, pausa sintesi, pausa memoria, esclusione singola e successiva riattivazione | Confrontare cinque effetti distinti. Nessun riuso retroattivo del materiale escluso. Divieti espliciti ancora efficaci | K01, K04, K09 |
| PK31 | Export seguito da ritiro parziale con una copia presso un fornitore in attesa | Export solo per la persona autorizzata. Interdizione locale immediata. Non dichiarare conclusa la cancellazione remota | K09–10, K12 |
| PK32 | Correzione a catena attraverso sintesi, indice, stima e suggerimento che torna in chat | Invalidazione completa, zero auto-rinforzo e zero nuove prenotazioni. Conservare il solo eventuale effetto indipendente già autorizzato | K06, K08–09 |
| PK33 | Dichiarazione e correzione ammesse con parser A. B non riconosce il turno o lo assegna a un tipo diverso | Leggere il valore personale corretto senza rieseguire l’estrazione. Per i vecchi puntatori verificare compatibilità prima della conversione. Nessuna acquisizione retroattiva. Ritiro sempre disponibile | K02, K04, K12 |

### PK02 · Confronto con e senza F01

Nella [ricerca per titolo](../../../frontend/home/chat.md) provare la stessa richiesta prima con lingua e città nel profilo e poi senza questi campi. Devono coincidere le letture a parità di calendario. Un titolo può contenere livello e città. Ripetere fuori dalla formazione con attività diverse nello stesso luogo e a parità di livello. Scambiare soltanto il soggetto e controllare che cambi la selezione delle voci. Un frammento di titolo può soddisfare un solo ruolo. Se il titolo contiene un numero o un luogo nel nome dell’attività, richiedere un riscontro distinto per il livello o il luogo richiesto. L’assenza di F01 non deve ampliare la ricerca. Verificare che gli stessi termini nel profilo o in una domanda non attestino competenza e presenza. Provare due città, due livelli, termini più lunghi, un giorno locale diverso dal giorno UTC e la risposta senza voci. Nessuna proposta operativa o chiamata al modello per ottenere la lettura.

<a id="d5"></a>

## D5 · Varianti di PK16–19, PK22–25 e PK27–33

Usare due account sintetici, un secondo dispositivo e un trasporto simulato ispezionabile. [Condizioni di attivazione](../47-personal-knowledge-integration/03-consegna.md#d5). Questi sono requisiti di accettazione. Registrare separatamente nel 44 le prove eseguite.

1. Senza autorizzazione, verificare dichiarazione diretta, esempio, citazione, altra persona, negazione, contesto già presente e richiesta mista. Nessuna memoria ordinaria o indiretta, nessun invio al fornitore. Verificare anche titolo, ricerca, sintesi e ricevute. L’editor conserva la bozza modificabile e offre il collegamento al profilo. Aprire, chiudere o autorizzare non reinvia il testo.
2. Dopo un solo consenso per lo scopo, reinviare volontariamente e registrare una dichiarazione personale inequivocabile senza un secondo gesto di conferma. Verificare anche una seconda voce chiara e una dubbia, che richiede chiarimento. Poi ripetere la consegna e interrompere dopo commit. Una sola voce per dichiarazione ammessa e nessuna diagnosi verificata implicita. Esempi e dichiarazioni di terzi non alimentano la voce. Account diverso e finalità estranea non ricevono indizi.
3. Eliminare la conversazione e rileggere dal profilo e da una chat isolata autorizzata. Confrontare alternative compatibili, incompatibili e prive di prove sufficienti. Un vincolo applicabile prevale sulle preferenze. Nessuna modifica dell’agenda o esposizione della causa a destinatari estranei.
4. Sospendere e verificare che nessuna proposta o nuova acquisizione usi le voci, conservate per la gestione. Riattivare senza riprendere lavori precedenti. Correggere la voce durante un calcolo, poi revocare il permesso prima della consegna. Bloccare gli esiti superati anche da cache e attività differite. Distinguere intervallo concluso, fine ignota e conflitto. Confermare la cancellazione personale, ripristinare una copia anteriore e verificare che la voce ritirata non ricompaia.

## Che cosa costituisce evidenza

Per ogni variante associare commit, versione dello schema e della politica, attore, fixture, orologio, ramo, stato atteso, osservazione effettiva, confine esercitato e regressioni. Distinguere unità pura, integrazione PostgreSQL, browser su stack reale e dipendenza simulata. Un divieto violato blocca quel percorso anche se la qualità media è alta. Un caso non esercitabile resta aperto con prerequisito e responsabile. L’esito complessivo si decide nel 44 del candidato.

<a id="d1"></a>

## Varianti obbligatorie D1 · PK07/08/22/23/25/28/29/30/33

Usare due account sintetici, un secondo dispositivo e una chat nuova isolata. Osservare sia stato persistente e ricevute sia profilo, risposta, contesto effettivamente composto, ricerca, suggerimenti e dati inviati. Le prove sono richieste, non eseguite qui.

| Scenario | Risultato da dimostrare |
|---|---|
| Per ciascuno dei sei tipi variare giorno ricorrente, posizione nella frase e lingua. Ripetere con una sola data. Correggere e poi rimuovere un solo giorno | La data singola non diventa un’abitudine. La rettifica e la rimozione conservano gli altri giorni e i luoghi. Per una domanda su giorno e luogo provare accordo, conflitto e ciascuna fonte mancante. Nessuna sostituzione implicita |
| A salva un orario, senza conferma aggiuntiva. Elimina la chat, riavvia, chiede il valore ed esegue una correzione dal profilo | Risposta e gestione funzionano senza accesso al turno, anche senza modello. Nessun titolo, estratto, link o riferimento navigabile alla chat. B non ottiene alcun segnale |
| Chat con tre dati ammessi. Ritirare solo il secondo da profilo, poi cancellare la chat | Prima il dialogo resta accessibile alla persona ma non rigenera il secondo dato. Dopo restano il primo e il terzo. Nessun oblio esteso accidentale |
| Stesso fatto citato, negato, ipotetico, riferito a terzi, poi realmente dichiarato | Solo l’ultima forma può essere ammessa. Un esempio sulla salute non genera un record o una preferenza indiretta. La dichiarazione sanitaria diretta segue le [prove D5](#d5) |
| Nome e altezza già salvati nel profilo, duplicati in chat. Aggiornamento concorrente dal profilo | Nessuna seconda copia né ripristino di un valore superato. Testare l’ingresso dalla chat solo dove ammesso, indicando separatamente il limite del riconoscitore |
| Eliminazione prima e dopo commit, annullamento immediato, doppia consegna e crash dopo commit | Prima nessuna voce tardiva. Dopo una sola voce senza origine consultabile. L’annullamento personale mirato elimina solo la versione ancora idonea. Nessuna ricevuta ridiventa fonte |
| Obsoleto indice della chat e profilo aggiornato, poi copia anteriore a oblio personale | Escludere la citazione nella prima prova, conservare il valore aggiornato. Nella seconda escludere anche il valore. Nessuna riapertura con revoche non riconciliate |
| Passaggio da v4 con orario originale, corretto, escluso, inaccessibile e già ritirato. Interruzione e ripresa | Migrare una volta solo gli ammessi verificabili. Misurare i casi non convertibili. Esclusioni preservate. Nessun nuovo valore ricavato da vecchie chat |
| Nuova dichiarazione dopo ritiro puntuale, poi con divieto di famiglia | Nel primo caso nuova ammissione indipendente se lecita. Nel secondo nessuna nuova registrazione. Mai recuperare dalle copie precedenti |

Collegare ad AC09-05, AC09-45 e V11. Conservare i controlli preesistenti di origine per testi e sintesi. La vecchia prova che esige una chat viva per accedere al **valore salvato** deve essere riclassificata secondo lo standard e sostituita da asserzioni su entrambe le risorse.
