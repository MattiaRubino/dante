# 25 · Coerenza tra conversazione, servizi e memoria

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Sintesi e decisioni aperte](26-research-decisions.md)


Una risposta apparentemente unica può contenere quattro affermazioni con prove diverse. «Mi hai detto che pranzi alle 12» si appoggia alla chat. «Sei libero alle 11» richiede copertura del calendario. «Ho aggiunto il nuoto» richiede un effetto registrato. «Lo terrò presente in futuro» richiede memoria disponibile nel perimetro promesso. Non si può usare il successo di una di queste operazioni come prova delle altre.

## 1. Cosa documentano i calendari

[Gemini in Google Calendar](https://support.google.com/calendar/answer/15985129) descrive la ricerca di orari compatibili considerando calendari, orari di lavoro, fusi e viaggi. La [API Freebusy](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query) restituisce occupazioni e possibili errori. La [creazione di eventi](https://developers.google.com/workspace/calendar/api/guides/create-events) usa un calendario e valori temporali espliciti. La [risorsa evento](https://developers.google.com/workspace/calendar/api/v3/reference/events) distingue l'identificatore dell'evento da quello iCalendar e definisce proprietà specifiche delle ricorrenze. L'[implementazione MCP indipendente](https://github.com/nspady/google-calendar-mcp/blob/52654341ed1a48c235562f61a8d17982bf2bc175/src/handlers/core/CreateEventHandler.ts#L56-L95) illustra controlli aggiuntivi su duplicati e conflitti. Le quattro fonti documentano livelli diversi. Non rivelano la sequenza interna di Gemini.

Per una domanda sulla disponibilità può bastare un'unione degli intervalli occupati. Per «senza spostare la visita» è necessario identificare quale impegno è protetto. Per «sposta solo quella di giovedì» occorre la singola occorrenza. Recuperare sempre il calendario completo è eccessivo nel primo caso. Recuperare soltanto busy/free è insufficiente negli altri due.

## 2. Un dialogo lungo e gli effetti consentiti

Esempio esplicativo. In ogni riga cambia una sola parte del lavoro. Non è la trascrizione di un servizio.

| Passaggio | Ciò che cambia | Ciò che resta separato |
|---|---|---|
| «Oggi nuoterei, pranzo alle 12 e ho preso una fotocamera» | Tre contenuti disponibili nella conversazione | Nessuna prenotazione, regola ricorrente o voce di inventario automatica |
| «Cercami 40 minuti prima di pranzo» | Diventa pertinente la lettura delle disponibilità autorizzate | La fotocamera non serve alla richiesta |
| «La seconda, ma anticipala di un quarto d'ora» | Si risolve il riferimento alla lista precedente e cambia l'intervallo | Una proposta precedente non autorizza quella aggiornata |
| Un altro dispositivo aggiunge una visita | La disponibilità originaria può essere superata | La correttezza dell'interpretazione linguistica rimane invariata |
| «Lascia stare il nuoto, ricorda solo che la fotocamera è in prestito» | Si interrompe la proposta e si valuta una richiesta di memoria delimitata | Se qualcosa era già stato applicato occorre distintamente stabilire se e come annullarlo |
| «La restituisco venerdì» | Data prevista di restituzione, con giorno locale da risolvere | Il venerdì non dimostra una restituzione effettiva |
| «Venerdì l'ho tenuta un altro giorno» | Una nuova osservazione modifica l'aspettativa | Nessuna deduzione automatica che sia diventata proprietà personale |

## 3. Guasti che richiedono parole diverse

| Evidenza disponibile | Formulazione compatibile con l'evidenza | Motivo |
|---|---|---|
| Calendario di lavoro irraggiungibile | «Sul calendario personale hai spazio. Non ho potuto controllare quello di lavoro.» | Fonte incompleta |
| Due oggetti con uguale titolo | «Intendi quello delle 10 o quello delle 16?» | Ambiguità rilevante per l'effetto |
| Proposta valida soltanto nella vecchia revisione | «Quell'orario ora è occupato. Posso cercarne un altro.» | Disponibilità cambiata |
| Conferma inviata, risposta persa | «Non riesco ancora a confermare se l'evento sia stato creato.» | Esito indeterminato, prima riconciliare |
| Evento presente, memoria non salvata | «L'evento è in agenda. La preferenza non è stata salvata.» | Due esiti indipendenti |
| Memoria sospesa, evento nel calendario | «La preferenza è sospesa. L'evento già inserito resta in agenda.» | La sospensione non opera retroattivamente sul servizio |
| Unico documento sorgente revocato | «Non dispongo più della fonte per verificarlo.» | Un vecchio riassunto non ripristina il diritto di accesso |

## 4. Perché la ripetizione del messaggio non basta

Il ritorno dello strumento può mancare prima dell'invio, dopo la ricezione del servizio o dopo la scrittura. In tutti e tre i casi l'interfaccia può vedere lo stesso timeout. Un identificatore di correlazione individua il dialogo fra componenti. Un identificatore stabile dell'operazione aiuta il servizio a riconoscere una replica. Una revisione descrive quale versione dell'oggetto si intende modificare. Le tre funzioni non sono intercambiabili.

Una lettura aggiornata può riconciliare un risultato se l'oggetto è identificabile in modo univoco. Due lezioni con titolo uguale non bastano. Le [indicazioni Google sugli errori](https://developers.google.com/workspace/calendar/api/guides/errors) distinguono fra conflitti, precondizioni fallite e problemi transitori. Una richiesta nuova dopo un conflitto deve rispettare lo stato corrente e l'ambito effettivamente approvato.

«Salva la preferenza e inserisci la lezione solo se riesci a fare entrambe le cose» è più impegnativo di due comandi indipendenti. Se i servizi non offrono una transazione comune, annullare a posteriori può lasciare notifiche già spedite. Una risposta corretta chiarisce il limite prima di produrre effetti parziali. Nessun formato del modello garantisce da solo questa proprietà.

## 5. Che cosa dovrebbe arrivare alla risposta

Distinguere esplicitamente fatti dichiarati, risultati letti con copertura, ipotesi, effetti applicati e domande ancora aperte. Per una somma o una ricevuta basta spesso la presentazione applicativa. Una composizione linguistica ha valore quando spiega compromessi o unisce risultati diversi. Il modello incaricato di spiegare non ha bisogno di ricevere credenziali, intere conversazioni o poteri di modifica per descrivere l'esito.
