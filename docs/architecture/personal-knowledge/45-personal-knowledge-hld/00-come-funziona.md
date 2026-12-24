# Come Dante conosce la persona

**Conversazione e conoscenza personale sono separate.** Se dici «mi chiamo Mattia» e il nome viene salvato nel profilo, puoi cancellare la chat e chiedere in un’altra come ti chiami. Dante può rispondere «Mattia» dal profilo, ma non ricostruire cosa avevi scritto nella chat eliminata. Vale anche per una misura salvata. Le informazioni sulla salute seguono regole dedicate prima di poter essere raccolte. [Decisione e limiti](02-decisioni.md#d1).

[Indice 45](README.md) · [Disegno dei tre ingressi](04-tre-ingressi.md) · [Guida tecnica](../47-personal-knowledge-integration/04-guida-codex.md)

Questa è la lettura di prodotto del progetto. Le schermate e le risposte che seguono illustrano il comportamento proposto. I Mondi sono ancora in progettazione. Gli esempi non descrivono il profilo reale di chi legge.

## Una corsa vista da tre posti

Lunedì prepari una corsa di 3 km. Mercoledì, dopo aver corso, registri 3,5 km. Guardi lo stesso risultato nel Mondo Sport e nel Mondo Preparazione gara. In chat scrivi «Oggi ho fatto tre chilometri e mezzo».

Alla domanda «Quanto ho corso questa settimana?» la risposta attesa, se quella è l’unica uscita e il periodo è coperto, è **3,5 km in una corsa**. Puoi aprire il risultato che giustifica il totale. I 3 km erano un obiettivo. Le due schermate mostrano la stessa registrazione. La frase in chat potrebbe raccontare lo stesso episodio. Non basta per aggiungerne un altro.

Ti accorgi che il valore giusto era 3,2 km e lo correggi dalla schermata che stai guardando. Il comando raggiunge chi conserva il risultato originale. Alla lettura successiva il totale deve essere 3,2 oppure indicare che è in aggiornamento. Un riepilogo di ieri non può ripristinare il vecchio numero.

Se invece dici «Ho fatto anche una seconda corsa da 3,5 km», la seconda uscita è plausibile. Dante può chiedere «Vuoi aggiungerla come seconda uscita o stai correggendo quella di oggi?». Una risposta solo descrittiva può distinguere il totale registrato da quanto hai raccontato senza modificare nulla. Se chiedi di registrarla, il comando segue le regole del punto in cui si conserva l’uscita.

## Un Mondo può insegnare qualcosa a Dante anche senza calendario

Nel Mondo Lettura prepari una lista di dieci libri. Ne possiedi tre, ne hai cominciato uno e vuoi comprarne due. Per gli altri non hai ancora specificato nulla. Alla domanda «Quanti libri ho letto?» una risposta corretta è «Non trovo libri contrassegnati come terminati in questa lista». Dire che non hai mai letto un libro sarebbe una conclusione arbitraria.

Se il tuo strumento salva **posizione attuale**, inserire 40 e poi 80 significa che sei a pagina 80. Se salva **pagine lette nella sessione**, gli stessi due inserimenti, riferiti a due sessioni diverse, fanno 120. Se rappresenta **obiettivo di lettura**, 80 è una meta. Il tipo numerico è uguale. Cambia la domanda alla quale può rispondere.

Quando configuri lo strumento dovrebbe bastare scegliere fra frasi comprensibili come «A che pagina sono?», «Quante pagine ho letto oggi?» e «Quante ne voglio leggere?». Un modello pronto può proporre la scelta. Un campo libero chiamato «Pagine» rimane utilizzabile anche se decidi di non precisarlo. In quel caso Dante evita di usarlo in un calcolo personale ambiguo.

## L’esempio di Inglese

| Cosa fai | Cosa si può dire | Cosa resta aperto |
|---|---|---|
| Inserisci «Arrivare a B2» nel Percorso | Hai definito una meta per quel percorso | Il livello attuale |
| Pianifichi 45 minuti ogni martedì | Esiste una programmazione | Quanto hai studiato davvero |
| Registri una sessione di 45 minuti con 10 di pausa | Risultano 35 minuti attivi nel periodo coperto | Il progresso linguistico |
| Nella Scheda indichi 16 risposte corrette su 20 | Hai ottenuto l’80% in quella prova | Il livello complessivo e le altre abilità |
| Scrivi «Credo di essere B2» | Puoi registrare un’autovalutazione | L’esistenza di una certificazione |
| Indichi di aver superato un esame | Hai riferito un risultato | Emittente, ambito e verifica indipendente |

Una spiegazione utile sarebbe «Ho trovato 35 minuti di studio effettivo e 16 risposte corrette su 20. B2 è il tuo obiettivo. Vuoi vedere le prove di ascolto o anche quelle di lettura?». I dati dello strumento sono già utili senza dedurre una caratteristica permanente.

## Quando una frase resta una frase

«Oggi mi sono alzato alle nove» può spiegare la giornata. «Di solito mi alzo alle nove» descrive un’abitudine. «Domani svegliami alle nove» chiede un’azione. «Traduci “di solito mi alzo alle nove”» è un esercizio. Lo stesso orario svolge quattro funzioni.

Dante dovrebbe chiedere chiarimenti quando la differenza cambia una decisione, per esempio se «da lunedì 30 minuti» può modificare una serie o aggiornare una preferenza. Se la persona vuole soltanto sapere quanto ha fatto, si può rispondere con quanto è verificabile e rendere visibili i limiti.

## Cosa vedo e cosa posso cambiare

In **Account → Profilo → Conoscenza personale** la proposta è organizzare le voci per domanda, senza esporre tutte le righe originali. Una scheda di esempio potrebbe essere organizzata così.

- **Tempo di studio** · 35 minuti attivi mercoledì, 45 minuti programmati.
- **Da dove arriva** · sessione di Inglese. Il riepilogo della Scheda mostra la stessa sessione.
- **Ultima modifica** · la pausa è stata rettificata. Il totale è stato ricalcolato.
- **Come viene usato** · riepilogo del periodo. Nessun aggiornamento automatico della durata preferita.
- **Azioni** · apri la registrazione, segnala un doppione, limita un uso facoltativo, consulta le conseguenze prima di eliminare.

| Gesto | Risultato previsto |
|---|---|
| Togli un grafico o una vista | Sparisce quella rappresentazione. La fonte resta |
| Scolleghi un risultato da un Mondo | Si interrompe quel collegamento. Se era l’unica via autorizzata per un uso, anche quell’uso si ferma |
| Correggi la registrazione | Cambia il risultato effettivo e si aggiornano i calcoli che ne dipendono |
| Escludi una famiglia dall’apprendimento | Dante smette di ricavarne le deduzioni vietate. La gestione dei dati nativi rimane distinta |
| Elimini una chat | Elimini la conversazione. Le informazioni già salvate nel profilo restano disponibili. Dante non può più aprire o citare i messaggi eliminati |
| Dimentichi una voce personale | Si elimina la voce e si impedisce che torni dalle vecchie conversazioni. Le chat restano nel tuo archivio |
| Elimini lo strumento proprietario | Prima distinguere dati propri, collegamenti e copie. Se non è chiara la sorte dei dati propri, chiedere una decisione prima della rimozione distruttiva |

La sezione **Account → Impostazioni → Memoria** resta dedicata alle sintesi delle chat. Il profilo rimane utilizzabile manualmente. Anche una persona che non apre mai la chat deve poter registrare, consultare e correggere i propri dati.

## Il limite dei tre ingressi

Mondi, chat e Timeline contribuiscono alla conoscenza personale. Configurare una metrica, compilare una lista o scrivere una frase non equivale a rendere tutto il contenuto disponibile a qualsiasi uso. Questo studio descrive l’ingresso e il governo delle informazioni. L’eventuale accesso di uno strumento ai dati di altri ambiti richiederebbe una decisione distinta.

## Una fotocamera raccontata nel tempo

Immagina di creare una raccolta chiamata «Fotografia» e di aggiungere una fotocamera. Dante può ritrovarla nella lista. Se la lista raccoglie idee regalo, inserirla non significa averla comprata. Se la scheda contiene «in prestito fino al 15», Dante sa qualcosa di più, ma prima di consigliarti di portarla in viaggio deve sapere per quali giorni è disponibile e se può usare quel dato.

In chat scrivi «ieri ho usato la Canon di Luca». Potrebbero esserci due Canon uguali o due persone chiamate Luca. Per rispondere a «quanto tempo ho dedicato a fotografia?» può bastare la registrazione di una sessione. Chiederti il cognome di Luca sarebbe inutile. Per restituire l’oggetto giusto, invece, distinguere i due esemplari conta.

Il 12 scopri che il prestito era terminato il 10. Correggi la data nella scheda. Se un suggerimento per il 14 dipendeva dal prestito, Dante deve riesaminarlo. L’uscita fotografica già fissata rimane in calendario. Prima di modificarla serve una decisione sull’appuntamento.

Dopo alcune settimane vedi «Hai praticato soprattutto la sera». Può essere vero anche se preferisci la mattina. Se quasi tutte le sere erano imposte dal corso, Dante non ha visto una vera scelta. Se invece hai scelto più volte liberamente fra orari equivalenti, potresti trovare una proposta nel profilo e decidere se adottarla.

Aprendo la voce puoi distinguere i fatti registrati, quello che Dante ti sta proponendo e quello che hai già deciso. Puoi risalire alla fonte quando è disponibile, correggere la data, togliere una preferenza o interrompere una deduzione. Prima di un’azione ampia devi vedere anche quello che resterà. Togliere una preferenza di orario non dovrebbe cancellare i tuoi mesi di pratica.

[Come rappresentare i dati](06-rappresentazione.md) · [Riconoscere gli oggetti](07-identita.md) · [Seguire i cambiamenti](08-tempo.md) · [Imparare dalle scelte](09-apprendimento.md) · [Controllare il profilo](10-gestione.md)
