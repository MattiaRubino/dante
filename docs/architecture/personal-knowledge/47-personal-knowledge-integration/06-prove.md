# 47.6 · Cinquanta scenari di accettazione aggiuntivi

[Guida e mappa dei contratti](05-guida-integrata.md) · [PK01–33](../46-personal-knowledge-lld/03-accettazione.md) · [PK34–69](../46-personal-knowledge-lld/06-casi-ingressi.md)

Stati ed evidenze nel [registro 44](../../../workstreams/44-implementation-plan/registro.md#misure-e-prove). Usare l’ambiente logico di 46.3. Per ogni scenario registrare stato iniziale, azione, risultato tipizzato, differenze ammesse, effetti vietati e ripetizione. Riutilizzare le prove native di 47.4 prima di aggiungerne. Dove uno strumento è simulato attestare solo il contratto. Nessuna prova sintetica dimostra l’integrazione in produzione.

## Rappresentazione · produttore, validazione e persistenza

| Caso | Preparazione e azione | Risultato osservabile | Contratto |
|---|---|---|---|
| PK70 | Configurare una scheda di liuteria con testo nuovo e nessuna mappatura | Rilettura locale completa. Nessun campo nel profilo e nessuna chiamata al modello | K23 |
| PK71 | Rinominare «Pagine» e invertire l’ordine delle opzioni | Riferimenti e valori storici identici. Nuova etichetta solo in presentazione | K23/26 |
| PK72 | Confrontare 0, assente, ignoto, non applicabile e campo eliminato in modifica | Solo zero è un valore numerico. Omissione conserva il valore preesistente. Eliminazione lo ritira | K24 |
| PK73 | Inviare chiavi duplicate, quantità booleana e proprietà non attesa in tre varianti | Rifiuto deterministico prima della persistenza del comando errato | K24 |
| PK74 | Ordinare tre tentativi, spostare il secondo al primo posto, poi correggerlo | Rettifica del tentativo indicato per ID. Nessuna modifica agli altri | K24 |
| PK75 | Sommare 800 m e 1,2 km di episodi disgiunti, poi aggiungere un obiettivo di 2 km | Totale effettivo 2 km. Obiettivo separato, precisione originaria conservata | K24/25 |
| PK76 | Convertire pagina raggiunta in pagine lette e applicare la vecchia somma | Cambio semantico rilevato. Nessun totale sul confine incompatibile | K26 |
| PK77 | Collegare tre formule tramite un alias che torna al punto di partenza | Configurazione ciclica respinta. Nessuna catena di lavori o modifica dei dati locali | K25 |
| PK78 | Due totali con una radice comune e soli valori aggregati | Risultato complessivo sospeso. Con dettagli disaggregabili la radice compare una volta | K25 |
| PK79 | Abilitare in seguito il riepilogo di un campo prima locale, poi ritirarlo durante una migrazione | Nessun nuovo uso retroattivo implicito e nessuna pubblicazione della vecchia generazione | K23/26 |

## Identità · dominio, relazioni e transazioni concorrenti

| Caso | Preparazione e azione | Risultato osservabile | Contratto |
|---|---|---|---|
| PK80 | Due Luca omonimi e un terzo in altro account. Chiedere di quale fotocamera si parla | Solo candidati leciti. Nessuna informazione sull’altro account nemmeno nel numero | K27/28 |
| PK81 | Due nomi collidono rimuovendo diacritici. Rimane una sola voce nella pagina caricata | Candidato, nessuna attribuzione automatica e nessuna presunzione di completezza | K28 |
| PK82 | Stesso modello di fotocamera, due esemplari, uno in prestito | Tre referenti distinti fra modello ed esemplari. Proprietà e accesso separati | K27 |
| PK83 | Medesimo libro letto in due episodi e una vista duplicata sul primo | Un referente, due episodi, nessun terzo contributo | K27/28 |
| PK84 | Un ID del produttore viene riutilizzato dopo eliminazione con diversa incarnazione | Nessun collegamento al vecchio referente tramite il solo ID | K27 |
| PK85 | Risolvere una menzione «solo questa volta», poi ripeterla in una chat diversa | Nessun alias globale, nessuna creazione di persona implicita | K28 |
| PK86 | A distinto da C. Due editor accettano contemporaneamente A=B e B=C | Nessun ordine di commit può unire A e C. Almeno una decisione respinta o da rivedere | K29 |
| PK87 | Revocare A=B con percorso alternativo accettato A=C=B | Esito solo interno. A e B restano associati tramite C. Conservare gli altri legami e le prove, invalidare e ricostruire l’indice. Verificare anche la perdita dell’ultimo percorso con una seconda revoca autorizzata. Nessun avviso o domanda | K30 |
| PK88 | Separare due schede dopo un’aggiunta senza referente originario univoco | Dati originari ai rispettivi titolari. Nuovo dato sospeso, nessuna copia sui due | K30 |
| PK89 | Ritirare l’unica prova di un’associazione durante l’aggiornamento dell’indice | Scomparsa del collegamento e dei derivati privi di base. Nessuna ripubblicazione tardiva | K29/30 |

## Tempo · regole native, finestre, correzioni

| Caso | Preparazione e azione | Risultato osservabile | Contratto |
|---|---|---|---|
| PK90 | Rettifica del 9 aprile su [5,7) della disponibilità [1,12) e richiesta sul 6 | Disponibile secondo K del 6, indisponibile secondo K del 9 se esplicitamente negato. Il 7 resta coperto | K31/33 |
| PK91 | Sullo stesso intervallo ritirare solo la prova del tratto centrale | Esito ignoto nel tratto, mai indisponibilità inventata | K33 |
| PK92 | Revoca il 10 e simulazione del giorno 6 con K del 6 | Storia non utilizzabile per lo scopo revocato. Nessuna scorciatoia via cache | K31/34 |
| PK93 | Cambiare oggi la regola di base dopo aver confermato una diversa decorrenza futura | Modifica odierna valida fino alla decorrenza futura confermata | K32 |
| PK94 | Sostituire un’eccezione settimanale con una più breve, poi lasciarla scadere | Nessuna rinascita dell’eccezione sostituita. Valutare la base ammessa | K32 |
| PK95 | Maschera settimanale su fascia, durata attiva di 30 e divieto serale | Durata 30. Nessuna preferenza effettiva nella settimana. Divieto ancora valido | K32 |
| PK96 | Un lavoro attraversa due finestre candidate da 30 e 45 minuti senza durata esplicita | Richiesta di durata. Nessuna scelta automatica della prima o della media | K32 |
| PK97 | In Europe/Rome usare 02:30 del 29 marzo e del 25 ottobre 2026 | Prima ora inesistente, seconda ambigua. Nessuno slittamento silenzioso. Giorni da 23 e 25 ore | K31 |
| PK98 | Rettificare evento x spostandolo oltre il confine di una finestra mobile (t−W,t] | Aggiornare finestre interessate da entrambe le posizioni. Con t=x+W il vecchio evento è escluso | K34 |
| PK99 | Traccia effettiva scaduta, dati storici leciti, algoritmo di pianificazione cambiato | Una simulazione si dichiara tale. Variare la ricerca e ottenere una diversa partenza sullo stesso consuntivo. Nessuna attribuzione certa alla decisione passata | K31/34 |

## Apprendimento · numeri, scelte e astensione

In PK100 usare un esito finale attestato. Ripetere con e senza intervalli di pratica documentati e verificare che cambino solo le misure del tempo. Trasformare invece quell’esito in sessione aperta riduce a sei gli esiti definiti sulle stesse otto occasioni. Mantenere distinti il contratto di calcolo e il collegamento di ciascuna fonte a quell’esito.

| Caso | Preparazione e azione | Risultato osservabile | Contratto |
|---|---|---|---|
| PK100 | Riprodurre le otto occasioni di K35 e togliere poi la prova dell’inventario completo | Prima mediana 30, esiti noti 7/8 e da 5 a 6 completamenti. Dopo niente tasso generale | K35 |
| PK101 | Correggere una sessione collocandola fuori dalla coorte originale, poi invertire l’arrivo delle revisioni | Nessun contributo nella coorte originale. Risultato indipendente dall’ordine di consegna | K35 |
| PK102 | Sei scelte equivalenti su date future distinte tutte effettuate in una settimana | Nessuna proposta. Le settimane delle collocazioni non sostituiscono quelle delle decisioni | K36 |
| PK103 | Sei date distinte, tre settimane, sempre mattina. Prima rispetto a sera e seconda rispetto a pomeriggio | Nessuna proposta fino all’inversione osservata della stessa coppia e agli altri requisiti | K36 |
| PK104 | Sei date con tutte le condizioni positive. Cambiare l’ultima scelta sulla stessa data a una fascia discordante | Prima una proposta da confermare, poi nessuna. Nessun settimo voto | K36 |
| PK105 | Sesto voto esattamente sul limite di 90 giorni, poi appena dentro in una variante | Sul limite escluso. Dentro eleggibile a parità di tutti gli altri requisiti | K36 |
| PK106 | Proposta aperta. Ripristinare la sesta azione oppure inserire una fascia futura | Ripetere anche con coppia invertita, duplicata o sostituita nel riscontro, pagina diversa e variazione di inizio, fine o comandi della sola alternativa scartata. Ogni variante impedisce l’adozione dalla base precedente | K36 |
| PK107 | Cinque contro uno con posizione costante, poi variante con vantaggio dipendente da una settimana | E2 neutro in entrambi i casi se rimuovendo quella settimana si perde il margine | K37 |
| PK108 | Un Programma seleziona sempre la sera. La persona conferma un valore preimpostato | Nessun voto indipendente. Eventuali sessioni reali restano consultabili per pratica | K35/37 |
| PK109 | Inserire la stessa radice nella storia e nella verifica. Poi confrontare un metodo che si astiene sui casi difficili | Primo confronto respinto. Nel secondo riportare copertura, sottostime ed errore sulle previsioni comuni. A parità di errore sui casi comuni, la sola esclusione del caso difficile non prova un miglioramento | K38 |

## Controllo · contratto, interfaccia e ritiro

**Applicabilità corrente.** Per [decisione del proprietario](../45-personal-knowledge-hld/10-gestione.md) la ricerca nel profilo è singola. Esercitare PK111–114 e PK118–119 sulla vista personale disponibile. Mantenere separati i casi futuri sui filtri per stato di PK112 e sulla selezione multipla di PK115. Il rinvio non vale come verifica.

Per PK31, PK116 e PK117 seguire la [decisione sulla pulizia](../45-personal-knowledge-hld/10-gestione.md). Lo stato pendente è osservabile dal servizio. Verificare la ripresa automatica anche dopo interruzione, il rifiuto della preparazione superata e la necessità di un riscontro indipendente per la copia esterna. Usare dati sintetici e un destinatario simulato. Nessuna abilitazione del prodotto.

| Caso | Preparazione e azione | Risultato osservabile | Contratto |
|---|---|---|---|
| PK110 | 26 attività disponibili e più di 100 campi complessivi nella variante estesa | Prima pagina di 25, seconda di una. Riepilogo chat limitato e segnalazione del seguito. Nessuna perdita di accesso dal profilo | K39 |
| PK111 | Due voci con stesso istante di modifica a cavallo di una pagina. Inserire una terza voce durante la lettura | Ordine stabile a base invariata. Nuova base richiede rilettura senza mescolare pagine | K40 |
| PK112 | Cambio settimana senza scrittura fra due pagine filtrate per regole attive | Invalidare il cursore dipendente dal tempo. Nessuna regola scaduta mostrata come attiva | K40 |
| PK113 | Cercare un termine presente solo in una fonte vietata, poi in un archivio che non lo contiene | Risposte visibili equivalenti anche per suggerimenti, conteggi, messaggi ed estratti | K40 |
| PK114 | Aprire l’editor, modificare via chat e tentare di salvare la vecchia bozza prima e dopo il segnale. Ripetere dopo ritiro | Bloccare la sovrascrittura. Nello stesso avviso mostrare «La tua modifica» e «Ora salvato» soltanto per la stessa voce ancora accessibile. Dopo il ritiro nascondere entrambi. Ricaricare e richiedere nuova scelta | K41 |
| PK115 | Selezionare tutti i risultati, aggiungere una voce e cambiare filtro prima della conferma | Nessuna estensione silenziosa della selezione. Se la base cambia richiedere nuova anteprima | K41 |
| PK116 | Interrompere il client dopo il blocco logico e prima della pulizia completa | Ripresa idempotente. Uso impedito, esito di pulizia ancora pendente e nessun ripristino tramite annullamento | K41 |
| PK117 | Preparare un’esportazione e revocare una delle basi prima della consegna | Pacchetto precedente non scaricabile. Nuova preparazione solo per contenuti ancora ammessi | K41 |
| PK118 | Cambiare account con ricerca, editor e dettaglio in volo. Far arrivare per ultima la risposta precedente | Nessun dato, bozza, conteggio o annuncio del vecchio account | K42 |
| PK119 | Da tastiera e schermo stretto aprire dettaglio, annullare una conferma, poi rimuovere l’ultima riga e caricare altre voci | Focus raggiungibile e ripristinato su elemento valido. Stato annunciato senza spostamenti inattesi. Una sola modifica accettata | K42 |

## Come riconoscere una falsa conformità

Per [fonti e usi](../../../workstreams/44-implementation-plan/registro.md#fonti-e-usi) tenere aperta una sessione che abbia già letto il profilo e correggere dall’altra. Ripetere dopo pausa, ripresa e ritiro. Confrontare sia l’intera giornata sia un istante preciso. Controllare i campi caricati prima del calcolo, compresi i casi in cui durata e fascia sono già fissate. Sullo strumento simulato cambiare soltanto lo scopo, poi una coordinata della prova alla volta. Un rifiuto precedente alla consultazione non deve raggiungere il produttore.

Per PK78, PK86, PK89, PK98, PK101 e PK116 confrontare risultato incrementale e ricostruzione dalla stessa base autorizzata anche dopo consegne duplicate. Per PK92, PK108, PK113 e PK118 affiancare un controllo privo del dato vietato e confrontare anche ordine, conteggi, lavori e destinatari. Per PK110–119 distinguere contratto server, comportamento del client e verifica assistiva manuale. Un esito positivo su uno di questi livelli non copre gli altri.
