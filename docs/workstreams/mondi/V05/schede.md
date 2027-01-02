# Schede dei 54 strumenti e funzioni

[Indice](README.md) · [Architettura](architettura.md) · [Matrice](matrice.csv)

Le schede propongono un comportamento da qualificare. Raccordo indica le operazioni principali di V00 o una responsabilità ancora da specificare. Per tutte le voci componibili valgono anche M-C03, M-C04 e la verifica dei riferimenti. Le relazioni sono esempi possibili senza sincronizzazione implicita.

## Registrazioni e misure

<a id="s01"></a>

### 01 · Registro

Autonomo · Episodi · M-C07 M-C08

**Responsabilità**　Registro degli episodi

**Configurazione di partenza**　Nome, prima voce libera

**Input e vincoli**　Il widget propone giorno e registro. La persona indica cosa è accaduto, può aggiungere luogo, soggetto o quantità tipizzata. Più eventi nello stesso giorno sono leciti.

**Persistenza**　Una riga per episodio con identità propria, data effettiva, campi della versione in uso e riferimenti opzionali. Conservare l’ora di registrazione separatamente.

**Output e regola**　Lista per data effettiva. Conteggio di episodi distinti. Sommare una quantità solo per lo stesso significato e unità compatibili.

**Modifiche e recupero**　Correggere per ID. Cambiare terreno aggiorna entrambi i raggruppamenti. Una nota testuale non genera automaticamente misure.

**Esempio atteso**　Due semine identiche con intenzioni diverse valgono 2. Un nuovo invio della seconda richiesta lascia 2.

**Prova ereditata V00**　Due episodi uguali e una rettifica conservano due identità

**Possibile aiuto AI**　Trascrivi le semine dal testo separando gli episodi.

**Collegamenti da valutare**　[51 Tabella](#s51) · [50 Storico](#s50) · [46 Riepilogo](#s46)

<a id="s02"></a>

### 02 · Diario

Autonomo · Episodi · M-C07 M-C08

**Responsabilità**　Diario per data

**Configurazione di partenza**　Titolo

**Input e vincoli**　Dalla pagina del giorno si scrive testo, con titolo e riferimenti facoltativi. Il giorno scelto rimane esplicito quando si scrive dopo mezzanotte.

**Persistenza**　Voce autonoma con giorno civile, contesto di zona e revisione del testo. Eventuale bozza distinta dalla voce confermata. Riferimenti a file separati.

**Output e regola**　Pagine per giorno e anteprima dell’ultima autorizzata. Ordinare le voci dello stesso giorno con chiave stabile. Contare pagine e giorni separatamente.

**Modifiche e recupero**　Uno spostamento di data invalida entrambi i giorni. Una modifica concorrente conserva la bozza locale. Nessuna indicizzazione AI implicita.

**Esempio atteso**　Due note di lunedì danno 2 pagine e 1 giorno. Spostarne una a martedì dà 2 giorni e sempre 2 pagine.

**Prova ereditata V00**　Cambio data e fuso con diario già compilato

**Possibile aiuto AI**　Proponi un titolo e raccogli i punti da ricordare.

**Collegamenti da valutare**　[20 Nota fissa](#s20) · [26 Allegato](#s26) · [50 Storico](#s50)

<a id="s03"></a>

### 03 · Misura

Autonomo · Misure · M-C07 M-C08

**Responsabilità**　Serie di misure

**Configurazione di partenza**　Nome, unità

**Input e vincoli**　Il widget conosce soggetto, dimensione e unità. Si inserisce un decimale e si può retrodatare l’istante. Rifiutare unità di dimensione diversa.

**Persistenza**　Campione con valore esatto, unità originale, istante effettivo, riferimento alla definizione e revisione. Conservare la regola di conversione se applicata.

**Output e regola**　Ultimo valore per istante, differenza dal precedente e curva. In caso di parità usare un criterio stabile esplicito. Vietare la somma di misure di peso.

**Modifiche e recupero**　Una rettifica conserva l’identità. Se cambia la data, ricalcolare i vicini in entrambe le posizioni. Le viste collegate rileggono lo stesso campione.

**Esempio atteso**　Lunedì 72,4 kg, martedì 72,0. Correggendo lunedì a 72,1 l’ultimo resta 72,0 e lo scarto diventa −0,1 kg.

**Prova ereditata V00**　Ultima misura per data reale dopo rettifica retroattiva

**Possibile aiuto AI**　Leggi il valore e l’unità. Verifica una misura ambigua.

**Collegamenti da valutare**　[47 Andamento](#s47) · [48 Confronto](#s48) · [40 Obiettivo](#s40) · [50 Storico](#s50)

<a id="s04"></a>

### 04 · Contatore

Autonomo · Misure · M-C07 M-C08

**Responsabilità**　Registro degli incrementi

**Configurazione di partenza**　Nome, quantità per tocco

**Input e vincoli**　Un tocco usa il passo corrente, l’inserimento esteso specifica quantità e giorno. La definizione indica se sono previste frazioni o diminuzioni.

**Persistenza**　Un incremento per gesto intenzionale con quantità effettiva, unità e periodo. Conservare la configurazione del passo separata dai contributi.

**Output e regola**　Base ammessa più somma degli incrementi validi nella finestra. Mostrare su quale periodo opera il pulsante. Le posizioni assolute sono escluse.

**Modifiche e recupero**　Annullare il gesto selezionato con riferimento specifico. Cambiare il passo vale solo per i gesti successivi. Un nuovo periodo riparte senza cancellare il precedente.

**Esempio atteso**　Due tocchi da 1 e uno da 10 danno 12 pagine. Il ritento del terzo resta 12. Annullarlo lascia 2.

**Prova ereditata V00**　Passo da uno a dieci senza alterare gli incrementi già registrati

**Possibile aiuto AI**　Distingui «ho letto venti pagine» da «sono a pagina venti».

**Collegamenti da valutare**　[46 Riepilogo](#s46) · [40 Obiettivo](#s40) · [50 Storico](#s50)

<a id="s05"></a>

### 05 · Posizione raggiunta

Configurazione · Misure · M-C07 M-C08

**Responsabilità**　Serie di posizioni con unità e riferimento

**Configurazione di partenza**　Nome, eventuale fine

**Input e vincoli**　Si sceglie oggetto o edizione e si indica la posizione assoluta, con unità ed eventuale limite noto. Un ritorno indietro può essere intenzionale.

**Persistenza**　Punto di lettura per riferimento, edizione e istante. Il limite totale appartiene alla versione dell’oggetto. Non creare incrementi fittizi.

**Output e regola**　Posizione corrente e, se confrontabile, frazione sul totale. Massimo raggiunto separato. Una sequenza di posizioni non misura tutte le pagine lette.

**Modifiche e recupero**　Un cambio edizione crea un nuovo riferimento o richiede una mappatura verificata. Una correzione ricalcola ultima posizione e massimo.

**Esempio atteso**　Pagina 80 e poi 65 su 160. Corrente 65, massimo 80. Non sono state lette 145 pagine.

**Prova ereditata V00**　Cambio edizione del riferimento senza fondere posizioni incompatibili

**Possibile aiuto AI**　Individua il riferimento e la posizione raggiunta.

**Collegamenti da valutare**　[10 Raccolta](#s10) · [49 Avanzamento](#s49) · [50 Storico](#s50)

<a id="s06"></a>

### 06 · Valutazione

Configurazione · Misure · M-C07 M-C08

**Responsabilità**　Serie con scala versionata

**Configurazione di partenza**　Nome, scala proposta

**Input e vincoli**　La persona seleziona un livello su una scala dichiarata. Etichette, ordine e valori ammessi dipendono dalla versione. Saltare è distinto dal livello minimo.

**Persistenza**　Scelta con codice del livello, versione della scala, momento e soggetto. Il colore del widget è un attributo della vista.

**Output e regola**　Distribuzione delle risposte valide, ultima scelta e dati assenti. Una scala solo ordinale non autorizza automaticamente medie o differenze numeriche.

**Modifiche e recupero**　Correggere all’interno della scala originaria. Al cambio di scala segmentare la serie o esplicitare la trasformazione, conservando il dato di partenza.

**Esempio atteso**　Tre risposte 2, 4, 4 e una mancante danno due scelte di livello 4 su tre valide. Non quattro risposte.

**Prova ereditata V00**　Scala da cinque a dieci senza ricalcolo implicito dello storico

**Possibile aiuto AI**　Chiedi il valore se manca. Evita di dedurlo dal tono.

**Collegamenti da valutare**　[47 Andamento](#s47) · [48 Confronto](#s48) · [46 Riepilogo](#s46)

<a id="s07"></a>

### 07 · Rilevazione multipla

Configurazione · Misure · M-C07 M-C08

**Responsabilità**　Gruppo di misure con identità comune

**Configurazione di partenza**　Nomi e unità delle misure

**Input e vincoli**　Prima risolvere l’esecuzione. Mostrare campi già noti e fonte. Chiedere solo le misure mancanti, con unità, obbligatorietà e cardinalità per campo.

**Persistenza**　Un riferimento di episodio con singoli contributi tipizzati o rimandi a risultati nativi. Per i campi locali obbligatori proporre conferma atomica. Ogni altro titolare conserva il proprio esito.

**Output e regola**　Un episodio, più metriche. Sommare i km unici e distinguere durata effettiva e dislivello. Segnalare le lacune per singolo campo.

**Modifiche e recupero**　Cambiare distanza nel suo titolare. Una nuova misura di dislivello non duplica la corsa. Risultati discordanti richiedono riconciliazione esplicita.

**Esempio atteso**　Temporal conosce 5 km e 28 minuti. Il widget aggiunge 40 m di salita. Il risultato è una sola corsa di 5 km.

**Prova ereditata V00**　Rifiuto di un campo obbligatorio e nessun gruppo parziale invisibile

**Possibile aiuto AI**　Riconosci l’uscita esistente e proponi solo i dati mancanti.

**Collegamenti da valutare**　[09 Tempo dedicato](#s09) · [40 Obiettivo](#s40) · [46 Riepilogo](#s46) · [48 Confronto](#s48) · [50 Storico](#s50)

<a id="s08"></a>

### 08 · Conferma datata

Configurazione · Episodi · M-C07 M-C08

**Responsabilità**　Registro delle conferme

**Configurazione di partenza**　Cosa confermare

**Input e vincoli**　Selezionare data e soggetto, oppure l’occorrenza autorizzata. Proporre fatto o saltato. La mancanza di risposta resta distinguibile.

**Persistenza**　Quando vale una volta al giorno, chiave fonte, soggetto e giorno civile. Per più appuntamenti usare l’occorrenza. Conservare lo stato esplicito e le revisioni.

**Output e regola**　Calendario di esiti con conteggio dei giorni confermati. Non convertire il semplice passaggio di una data in insuccesso.

**Modifiche e recupero**　Il secondo tocco sullo stesso giorno propone una modifica controllata. Ritirare la risposta riapre il giorno senza inventare uno stato saltato.

**Esempio atteso**　Confermata lunedì due volte e saltata martedì. Un giorno fatto, uno saltato, mercoledì ancora sconosciuto.

**Prova ereditata V00**　Ritento di una conferma singola e distinzione dal giorno successivo

**Possibile aiuto AI**　Chiedi se il gesto è stato eseguito o soltanto previsto.

**Collegamenti da valutare**　[15 Soggetto seguito](#s15) · [41 Abitudine](#s41) · [46 Riepilogo](#s46)

<a id="s09"></a>

### 09 · Tempo dedicato

Vista · Lettura nativa · M-C05 M-C12 · lettura nativa

**Responsabilità**　Lettura sessioni Temporal

**Configurazione di partenza**　Attività esistente

**Input e vincoli**　Selezionare attività, perimetro e intervallo. Richiedere a Temporal le sessioni autorizzate con le sue regole per pause, figli e sovrapposizioni.

**Persistenza**　In Mondi si salva solo la selezione, il fuso e la metrica. Tempi, correzioni e stato operativo rimangono in Temporal. Nessun secondo cronometro.

**Output e regola**　Durata effettiva, copertura e rimandi alle sessioni. Tenere separati tempo previsto e tempo in corso. Se manca una durata qualificata, segnalarlo.

**Modifiche e recupero**　Aprire la correzione nativa e rileggere. Usare l’aggregato nativo quando disponibile. Non sommare in parallelo il totale del padre e le sue parti.

**Esempio atteso**　Sessione di 60 minuti con pausa di 10 e 20 minuti già inclusi di sottoattività. Durata netta 50, senza aggiungere altri 20.

**Prova ereditata V00**　Pausa e intervalli sovrapposti secondo la semantica Temporal

**Possibile aiuto AI**　Mostra quali sessioni contribuiscono al totale e quali sono escluse.

**Collegamenti da valutare**　[46 Riepilogo](#s46) · [48 Confronto](#s48) · [40 Obiettivo](#s40) · [54 Agenda del Mondo](#s54)

## Raccolte e soggetti

<a id="s10"></a>

### 10 · Raccolta

Autonomo · Raccolte · Comando di dominio su elemento

**Responsabilità**　Raccolta e suoi elementi

**Configurazione di partenza**　Nome

**Input e vincoli**　Da Aggiungi si sceglie elemento esistente o nuovo, con tipo, titolo e campi del tipo. Il nome uguale può suggerire un candidato.

**Persistenza**　Identità dell’elemento separata dalle appartenenze alle raccolte. Conservare attributi comuni sull’elemento e quelli del legame solo sull’appartenenza.

**Output e regola**　Elenco filtrabile. Esplicitare se si contano elementi unici o appartenenze. Le immagini sono riferimenti autorizzati.

**Modifiche e recupero**　Rimuovere da una raccolta elimina il legame. Per eliminare l’oggetto verificare prima le altre dipendenze. Modificare un attributo comune aggiorna tutte le viste.

**Esempio atteso**　Stesso libro tra Preferiti e Da leggere. Due appartenenze e un libro. Togliendolo da Preferiti rimane in Da leggere.

**Prova ereditata V00**　Stesso oggetto in due insiemi, distinguere appartenenza e identità

**Possibile aiuto AI**　Proponi un libro già presente prima di creare una copia.

**Collegamenti da valutare**　[13 Elementi con stato](#s13) · [14 Scheda oggetto](#s14) · [51 Tabella](#s51) · [52 Bacheca](#s52) · [53 Galleria](#s53)

<a id="s11"></a>

### 11 · Checklist

Autonomo · Liste · Comando di dominio su elemento

**Responsabilità**　Checklist e relative spunte

**Configurazione di partenza**　Titolo, prima riga

**Input e vincoli**　Riga con testo e identità stabile. Un comando distinto modifica la spunta. Le righe omonime sono ammesse. Decidere quali voci sono applicabili.

**Persistenza**　Lista, righe con ordine e stato, momento della spunta se richiesto. Riferimento all’uso in caso di lista compilata da modello.

**Output e regola**　Completate su applicabili. Una lista senza righe è vuota. L’ordine delle righe è indipendente dalla posizione della lista sulla lavagna.

**Modifiche e recupero**　Riaprire una riga cambia l’esito di quella riga. Riordinare conserva tutte le spunte. Cambiare le voci applicabili ricalcola il denominatore.

**Esempio atteso**　Tre righe, due spunte. Dopo il riordino restano 2 su 3. Riaprendo una riga completata diventano 1 su 3.

**Prova ereditata V00**　Riordinare senza modificare gli stati di completamento

**Possibile aiuto AI**　Suggerisci gli essenziali senza spuntarli.

**Collegamenti da valutare**　[12 Lista riutilizzabile](#s12) · [49 Avanzamento](#s49) · [51 Tabella](#s51)

<a id="s12"></a>

### 12 · Lista riutilizzabile

Configurazione · Liste · Comando di dominio su elemento

**Responsabilità**　Modello di lista e compilazione distinta

**Configurazione di partenza**　Checklist da riusare

**Input e vincoli**　Selezionare una versione della lista e avviare un nuovo utilizzo, eventualmente per una data. Si può scegliere un utilizzo già iniziato.

**Persistenza**　Modello versionato e compilazione con identità propria. Le righe della compilazione rinviano alle righe della versione e conservano gli esiti locali.

**Output e regola**　Stato della singola preparazione e storico degli utilizzi. Le spunte della volta scorsa non sono valori iniziali del nuovo utilizzo.

**Modifiche e recupero**　Modificare il modello influenza i nuovi usi. Migrare una compilazione aperta richiede anteprima. I risultati storici mantengono le vecchie righe.

**Esempio atteso**　Prima escursione 3 su 3. La seconda riparte da 0 su 3. Una nuova voce nel modello non cambia la prima.

**Prova ereditata V00**　Secondo utilizzo indipendente dal primo

**Possibile aiuto AI**　Prepara una variante in base alla destinazione.

**Collegamenti da valutare**　[11 Checklist](#s11) · [27 Usa oggi](#s27) · [49 Avanzamento](#s49)

<a id="s13"></a>

### 13 · Elementi con stato

Configurazione · Raccolte · Comando di dominio su elemento

**Responsabilità**　Raccolta per cambio stato, layout per posizione

**Configurazione di partenza**　Raccolta, fasi suggerite

**Input e vincoli**　Dall’elemento o dalla bacheca scegliere stato di destinazione. Controllare versione e transizioni consentite. Una posizione grafica non basta.

**Persistenza**　Identità e stato corrente presso la raccolta. Conservare il cambio con origine, destinazione e istante se si vuole la durata in fase. Ordine visivo separato.

**Output e regola**　Elementi per stato e transizioni effettive. Calcolare il tempo in una fase conclusa solo con ingresso e uscita affidabili.

**Modifiche e recupero**　Trascinare nella stessa colonna cambia solo l’ordine. Un passaggio concorrente ormai incompatibile richiede rilettura e nuova scelta.

**Esempio atteso**　Una candidatura passa da Inviata a Colloquio. Le due colonne cambiano di una unità, il totale candidature resta invariato.

**Prova ereditata V00**　Spostamento fra stati distinto da posizione della vista

**Possibile aiuto AI**　Suggerisci il passaggio di fase in base a una risposta esplicita.

**Collegamenti da valutare**　[10 Raccolta](#s10) · [52 Bacheca](#s52) · [50 Storico](#s50)

<a id="s14"></a>

### 14 · Scheda oggetto

Configurazione · Raccolte · Comando di dominio su elemento

**Responsabilità**　Raccolta e campi della scheda

**Configurazione di partenza**　Nome dell’oggetto

**Input e vincoli**　Scegliere l’oggetto. Distinguere modifica di un attributo stabile da registrazione di un evento, per esempio una manutenzione.

**Persistenza**　Identità dell’oggetto, valori dei campi e revisione. Gli interventi sono episodi riferiti all’oggetto, ciascuno con data e attributi propri.

**Output e regola**　Scheda corrente, ultima manutenzione per data e cronologia. Un chilometraggio letto dal contachilometri è una posizione assoluta.

**Modifiche e recupero**　Correggere il modello dell’auto aggiorna la scheda comune. Correggere una manutenzione cambia solo quell’episodio e i dati derivati.

**Esempio atteso**　Tagliando a 32.800 km, poi cambio olio a 36.000. Due interventi e 3.200 km di differenza, se il contatore è continuo.

**Prova ereditata V00**　Correzione del campo comune da due schede

**Possibile aiuto AI**　Collega l’intervento al veicolo corretto.

**Collegamenti da valutare**　[01 Registro](#s01) · [05 Posizione raggiunta](#s05) · [16 Documenti](#s16) · [50 Storico](#s50)

<a id="s15"></a>

### 15 · Soggetto seguito

Configurazione · Raccolte · Comando di dominio su elemento

**Responsabilità**　Raccolta, soggetto con perimetro di accesso

**Configurazione di partenza**　Nome visualizzato

**Input e vincoli**　Indicare il soggetto seguito con identità esplicita. Aggiungere una misura o un’osservazione soltanto se autorizzati alla specifica operazione.

**Persistenza**　Riferimento al soggetto e alle serie separate. Una persona autenticata può registrare per un soggetto distinto. Vincolare le autorizzazioni al contesto.

**Output e regola**　Riepilogo dell’ultimo stato disponibile e storico per soggetto. Escludere altri soggetti dal calcolo anche quando hanno lo stesso nome.

**Modifiche e recupero**　Alla revoca rimuovere derivati, anteprime e suggerimenti dipendenti. Cambiare soggetto nel widget non trasferisce lo storico.

**Esempio atteso**　Due piante chiamate Monstera. Confermare l’acqua per la prima aggiorna solo la sua scheda.

**Prova ereditata V00**　Revoca di accesso al soggetto e ritiro dei derivati

**Possibile aiuto AI**　Identifica il soggetto prima di proporre la registrazione.

**Collegamenti da valutare**　[03 Misura](#s03) · [08 Conferma datata](#s08) · [50 Storico](#s50) · [53 Galleria](#s53)

<a id="s16"></a>

### 16 · Documenti

Autonomo · Documenti · Comando di dominio su elemento

**Responsabilità**　Registro documentale e servizio file

**Configurazione di partenza**　Nome, file o link

**Input e vincoli**　Inserire titolo, tipo e data se pertinente. Collegare un file solo quando disponibile. Un promemoria è un’azione ulteriore.

**Persistenza**　Metadati e riferimento al file con versione. Il servizio file possiede i byte. Un eventuale impegno conserva il proprio riferimento Temporal.

**Output e regola**　Elenco per documento e data. Mostrare separatamente validità, disponibilità del file e presenza di un promemoria.

**Modifiche e recupero**　Sostituire il file mantiene il legame alla revisione usata in passato se leggibile. Una revoca ritira anteprima e accesso. Rivedere eventuali date collegate.

**Esempio atteso**　Garanzia con scadenza e nessun promemoria. Esiste una data ma l’agenda rimane invariata.

**Prova ereditata V00**　Riferimento cancellato o non più autorizzato

**Possibile aiuto AI**　Estrai la scadenza soltanto da contenuti autorizzati.

**Collegamenti da valutare**　[26 Allegato](#s26) · [44 Scadenze](#s44) · [53 Galleria](#s53)

<a id="s17"></a>

### 17 · Risorse e riferimenti

Configurazione · Raccolte · Comando di dominio su elemento

**Responsabilità**　Raccolta di riferimenti

**Configurazione di partenza**　Titolo e link

**Input e vincoli**　Scegliere un riferimento interno ammesso o inserire titolo e indirizzo esterno. Validare tipo e schema dell’indirizzo senza scaricare automaticamente il contenuto.

**Persistenza**　Risorsa con destinazione, tipo e appartenenze. Annotazioni specifiche sull’uso restano sul legame. Evitare copie del contenuto e credenziali nell’indirizzo.

**Output e regola**　Elenco delle fonti utilizzabili e apertura esplicita. Disponibilità sconosciuta diversa da riferimento invalidato.

**Modifiche e recupero**　Rimuovere una citazione non cancella la risorsa. Ricontrollare l’accesso prima di mostrare un titolo interno. Evitare recuperi di rete impliciti.

**Esempio atteso**　Lo stesso corso compare in due programmi. Togliere una citazione ne lascia una e preserva il corso.

**Prova ereditata V00**　Risorsa condivisa da due raccolte e rimozione di una

**Possibile aiuto AI**　Proponi in quale capitolo inserire la risorsa.

**Collegamenti da valutare**　[10 Raccolta](#s10) · [25 Elemento collegato](#s25) · [51 Tabella](#s51)

<a id="s18"></a>

### 18 · Confronto fra versioni

Rinviato · Rinviato · Rinviato

**Responsabilità**　Nessuna capacità attiva

**Configurazione di partenza**　Funzione da approfondire

**Input e vincoli**　Ipotesi di confronto tra due revisioni autorizzate dello stesso materiale. Mancano ancora regole per testo, file e registrazioni.

**Persistenza**　Nessun nuovo dato persistito. Eventuali versioni devono già essere leggibili nel titolare. Non introdurre copie solo per consentire il confronto.

**Output e regola**　Nessun risultato esposto. Una prova futura dovrà separare differenza strutturale, cambiamento di significato e confronto fra allegati.

**Modifiche e recupero**　Rivalutare dopo aver qualificato versioni confrontabili, accesso storico e comportamento se una delle due è stata rimossa.

**Esempio atteso**　Con una sola versione accessibile non offrire il confronto e non suggerire il contenuto della versione assente.

**Prova ereditata V00**　Definire quali versioni confrontare prima di abilitare la capacità

**Possibile aiuto AI**　Nessuna capacità attiva

**Collegamenti da valutare**　[19 Scheda](#s19) · [50 Storico](#s50)

## Contenuti e utilizzi

<a id="s19"></a>

### 19 · Scheda

Autonomo · Contenuti · Revisione del contenuto e riferimenti

**Responsabilità**　Scheda e revisione del contenuto

**Configurazione di partenza**　Titolo e primo contenuto

**Input e vincoli**　Titolo e primo contenuto. Aggiungere solo se necessari sezioni, righe con quantità, alternative o riferimenti. Esplicitare modifica del modello o del singolo utilizzo.

**Persistenza**　Scheda identificata, revisione pubblicata e struttura con ID stabili per sezione e riga. Piano ed esecuzione puntano alla versione assegnata.

**Output e regola**　Vista consultabile e dati strutturati per l’utilizzo. Mostrare quale versione viene usata. Possibile avvio del flusso di pianificazione se qualificato.

**Modifiche e recupero**　Una variante del pranzo non riscrive il modello. Una nuova revisione propone separatamente l’aggiornamento degli utilizzi futuri idonei.

**Esempio atteso**　La ricetta v3 prevede 90 g. La v4 passa a 100 g. Un pranzo già svolto sulla v3 continua a mostrare 90 g previsti.

**Prova ereditata V00**　Nuova versione della struttura con lettura del vecchio contenuto

**Possibile aiuto AI**　Struttura ingredienti e alternative lasciando visibili le quantità incerte.

**Collegamenti da valutare**　[21 Sezione](#s21) · [22 Elenco con quantità](#s22) · [23 Righe ripetibili](#s23) · [24 Alternativa](#s24) · [25 Elemento collegato](#s25) · [26 Allegato](#s26) · [27 Usa oggi](#s27) · [37 Programma](#s37)

<a id="s20"></a>

### 20 · Nota fissa

Autonomo · Contenuti · Revisione del contenuto e riferimenti

**Responsabilità**　Contenuto della nota

**Configurazione di partenza**　Testo

**Input e vincoli**　Testo modificabile dal widget e, facoltativamente, titolo. Distinguere il contenuto della nota dalla visualizzazione in una posizione fissa.

**Persistenza**　Nota e revisione del testo presso il titolare del contenuto. Posizione, colore e fissaggio sulla pagina appartengono alla composizione.

**Output e regola**　Estratto e testo integrale autorizzato. Testo libero senza effetti automatici su agenda, obiettivi o rilevazioni.

**Modifiche e recupero**　Una modifica concorrente mostra la versione aggiornata preservando il testo locale. Scollegare una vista non deve sovrascrivere il testo comune.

**Esempio atteso**　Due finestre leggono la revisione 5. La prima salva la 6. La seconda può recuperare il proprio testo evitando una sovrascrittura cieca.

**Prova ereditata V00**　Aggiornamento concorrente della nota senza sovrascrittura

**Possibile aiuto AI**　Riscrivi una copia e lascia scegliere quale testo tenere.

**Collegamenti da valutare**　[02 Diario](#s02) · [19 Scheda](#s19) · [50 Storico](#s50)

<a id="s21"></a>

### 21 · Sezione

Azione interna · Contenuti · Revisione del contenuto e riferimenti

**Responsabilità**　Struttura della scheda

**Configurazione di partenza**　Titolo facoltativo

**Input e vincoli**　Aggiungere un gruppo nominato in una scheda e scegliere posizione e righe figlie. Per iniziare basta un livello di raggruppamento.

**Persistenza**　ID di sezione, ordinamento e appartenenze dentro la revisione della scheda. Nessuna fonte autonoma per il titolo della sezione.

**Output e regola**　Gruppi ordinati, eventualmente richiudibili. I valori appartengono alle righe sottostanti. Un gruppo non costituisce un nuovo contributo.

**Modifiche e recupero**　Prima di togliere il gruppo distinguere spostamento delle righe ed eliminazione dei contenuti. Rifiutare riferimenti orfani.

**Esempio atteso**　Sciogliere la sezione Contorno con due righe lasciandole nella scheda mantiene due righe e le quantità iniziali.

**Prova ereditata V00**　Rimozione della sezione con figli e conferma della portata

**Possibile aiuto AI**　Raggruppa i passaggi in sezioni brevi.

**Collegamenti da valutare**　[19 Scheda](#s19) · [22 Elenco con quantità](#s22) · [23 Righe ripetibili](#s23)

<a id="s22"></a>

### 22 · Elenco con quantità

Azione interna · Contenuti · M-C11 se assegnato · azione locale

**Responsabilità**　Righe della scheda con unità

**Configurazione di partenza**　Prima voce, quantità, unità

**Input e vincoli**　Indicare ingrediente, quantità decimale, unità e base di riferimento, per esempio per porzione o per preparazione. Accettare righe qualitative esplicite.

**Persistenza**　Riga della versione con riferimento, quantità esatta, dimensione e base. Nell’uso salvare porzioni e scostamenti effettivamente confermati.

**Output e regola**　Quantità prevista per uso, calcolata dalla base. Aggregare solo ingredienti equivalenti con unità compatibili. Tenere separato il consumato.

**Modifiche e recupero**　Una modifica della porzione ricalcola il previsto. Una correzione del consumato aggiorna il solo uso. Passare da g a ml richiede una regola specifica.

**Esempio atteso**　90 g per porzione per 2 fanno 180 g previsti. L’utente registra 160 g consumati. Nessun movimento di magazzino implicito.

**Prova ereditata V00**　Quantità decimale e rifiuto di dimensione incompatibile

**Possibile aiuto AI**　Scala solo quantità con unità compatibili.

**Collegamenti da valutare**　[19 Scheda](#s19) · [24 Alternativa](#s24) · [27 Usa oggi](#s27) · [30 Inventario](#s30)

<a id="s23"></a>

### 23 · Righe ripetibili

Azione interna · Contenuti · M-C11 se assegnato · azione locale

**Responsabilità**　Gruppo ripetibile della scheda

**Configurazione di partenza**　Prima riga con ripetizioni e kg

**Input e vincoli**　Inserire una riga ripetibile con i campi previsti, ad esempio ripetizioni intere e carico decimale. Il valore precedente è un suggerimento.

**Persistenza**　Gruppo e righe identificate con ordine. Nell’uso, valori eseguiti con riferimento opzionale alla riga pianificata. Distinguere aggiunta e sostituzione.

**Output e regola**　Serie svolte e metriche compatibili. Per lo stesso esercizio con carico omogeneo calcolare eventualmente la somma di ripetizioni per carico.

**Modifiche e recupero**　Riordinare preserva gli ID e le varianti. Correggere una serie svolta non cambia il piano. Una riga saltata non conta come svolta.

**Esempio atteso**　8 ripetizioni a 50 kg e 6 a 50 danno 14 ripetizioni e 700 kg di volume. Una terza serie solo prevista è esclusa.

**Prova ereditata V00**　Riordino di righe omonime mantenendo identità e varianti

**Possibile aiuto AI**　Proponi i valori precedenti come riferimento.

**Collegamenti da valutare**　[19 Scheda](#s19) · [27 Usa oggi](#s27) · [46 Riepilogo](#s46) · [50 Storico](#s50)

<a id="s24"></a>

### 24 · Alternativa

Azione interna · Contenuti · M-C11 se assegnato · azione locale

**Responsabilità**　Varianti della scheda

**Configurazione di partenza**　Voce da sostituire, altra scelta

**Input e vincoli**　Scegliere una delle alternative ammesse nella versione assegnata. Identificare data, singolo utilizzo e riga sostituita.

**Persistenza**　Scelta locale con ID della riga originaria, alternativa e valori specifici dell’uso. L’insieme delle opzioni rimane sul modello.

**Output e regola**　Mostrare originale e selezione effettiva. Se è solo una scelta preventiva, attendere il consuntivo prima di presentare il consumo.

**Modifiche e recupero**　Annullare la variante ripristina la base dell’assegnazione. Un cambiamento successivo del modello richiede verifica della compatibilità.

**Esempio atteso**　Martedì sostituisco pasta con riso. Il modello continua a prevedere pasta. Il martedì successivo resta invariato.

**Prova ereditata V00**　Selezione locale senza modifica del modello

**Possibile aiuto AI**　Elenca solo alternative previste dalla scheda.

**Collegamenti da valutare**　[19 Scheda](#s19) · [22 Elenco con quantità](#s22) · [27 Usa oggi](#s27) · [38 Settimana tipo](#s38)

<a id="s25"></a>

### 25 · Elemento collegato

Azione interna · Contenuti · Revisione del contenuto e riferimenti

**Responsabilità**　Riferimento nella scheda con nuova verifica accessi

**Configurazione di partenza**　Selezione da raccolta

**Input e vincoli**　Dalla scheda scegliere un oggetto, una risorsa o una voce accessibile. Indicare il ruolo del legame ed eventualmente se si usa una versione specifica.

**Persistenza**　Legame tipizzato tra origine e destinazione, con revisione fissata solo se il significato lo richiede. Nessuna copia integrale del destinatario.

**Output e regola**　Anteprima e apertura risolte dopo il controllo accessi. Evitare espansioni ricorsive e conteggio ripetuto dello stesso elemento.

**Modifiche e recupero**　Scollegare elimina il riferimento locale. Alla revoca o eliminazione mostrare uno stato neutro senza titolo riservato. Bloccare collegamenti ciclici di composizione.

**Esempio atteso**　La scheda di un’uscita cita un treppiede della raccolta. Rimuovere la citazione lascia il treppiede disponibile.

**Prova ereditata V00**　Ritiro della destinazione durante la lettura

**Possibile aiuto AI**　Proponi il riferimento già presente evitando copie.

**Collegamenti da valutare**　[10 Raccolta](#s10) · [14 Scheda oggetto](#s14) · [17 Risorse e riferimenti](#s17) · [19 Scheda](#s19)

<a id="s26"></a>

### 26 · Allegato

Azione interna · Documenti · Revisione del contenuto e riferimenti

**Responsabilità**　Servizio file e legame al contenuto

**Configurazione di partenza**　File o link

**Input e vincoli**　Scegliere un file autorizzato o attendere la conclusione del caricamento. Indicare destinazione e versione del contenuto che lo utilizza.

**Persistenza**　Il servizio file mantiene byte, stato e versione. La scheda mantiene il legame al file. Nessun URL temporaneo nella struttura persistente.

**Output e regola**　Anteprima ammessa oppure stato di attesa o indisponibilità. Accesso al file verificato al momento dell’apertura.

**Modifiche e recupero**　Se il file è pronto ma il collegamento fallisce, riprovare il legame. Per rimuovere i byte verificare tutti gli utilizzi e la politica del titolare.

**Esempio atteso**　Una ricevuta è collegata a due interventi. Togliere il primo allegato non invalida il secondo.

**Prova ereditata V00**　File mancante o accesso revocato prima della visualizzazione

**Possibile aiuto AI**　Leggi il documento solo per lo scopo indicato.

**Collegamenti da valutare**　[16 Documenti](#s16) · [19 Scheda](#s19) · [53 Galleria](#s53)

<a id="s27"></a>

### 27 · Usa oggi

Azione interna · Esecuzioni · M-C11 se assegnato · azione locale

**Responsabilità**　Esecuzione distinta dalla scheda originale

**Configurazione di partenza**　Scheda e data proposta

**Input e vincoli**　Partire da versione della scheda, contesto e data o occorrenza. Se esiste già un uso compatibile proporre ripresa o nuovo uso ove consentito.

**Persistenza**　Esecuzione identificata con versione di partenza, riferimento di assegnazione, stato, differenze locali e riferimenti ai risultati dei singoli titolari.

**Output e regola**　Previsto e svolto affiancati. Una bozza aperta non prova l’esecuzione. Un eventuale tempo registrato arriva da Temporal.

**Modifiche e recupero**　Riprendere la stessa esecuzione dopo interruzione. Correggere un risultato tramite il proprietario. Ricostruire il passato anche dopo revisione del modello.

**Esempio atteso**　Aprire due volte lo stesso pranzo assegnato riprende un uso. Un pranzo libero aggiuntivo richiede una nuova intenzione.

**Prova ereditata V00**　Due utilizzi in giorni diversi conservano il rispettivo contenuto

**Possibile aiuto AI**　Risolvi l’occorrenza di oggi prima di aprirla.

**Collegamenti da valutare**　[19 Scheda](#s19) · [22 Elenco con quantità](#s22) · [23 Righe ripetibili](#s23) · [24 Alternativa](#s24) · [37 Programma](#s37) · [42 Attività ed eventi](#s42)

## Risorse e movimenti

<a id="s28"></a>

### 28 · Movimenti

Autonomo · Risorse · M-C07 M-C08

**Responsabilità**　Registro dei movimenti

**Configurazione di partenza**　Nome, unità o valuta

**Input e vincoli**　Selezionare risorsa, verso, importo positivo, valuta e data effettiva. Categoria e collegamento a pagamento sono opzionali. Accettare più movimenti uguali intenzionali.

**Persistenza**　Movimento con importo esatto, verso, risorsa e riferimenti. Distinguere data di competenza e momento di registrazione. Evitare arrotondamenti binari.

**Output e regola**　Uscite ed entrate per valuta e periodo, movimenti sottostanti, effetto su saldo e budget. I trasferimenti interni hanno una classe distinta.

**Modifiche e recupero**　Rettifica tracciata o storno collegato secondo politica del registro. In caso di cambio mese aggiornare entrambe le finestre. Nessuna seconda registrazione per il ritento.

**Esempio atteso**　Due biglietti da 30 € sono 60 €. Ripetere l’invio del secondo lascia 60 €. Cambiare la categoria aggiorna la ripartizione.

**Prova ereditata V00**　Due movimenti uguali intenzionali e un ritento

**Possibile aiuto AI**　Distingui una previsione da un pagamento avvenuto.

**Collegamenti da valutare**　[31 Trasferimento](#s31) · [33 Saldo](#s33) · [34 Budget](#s34) · [36 Da incassare](#s36) · [46 Riepilogo](#s46)

<a id="s29"></a>

### 29 · Disponibilità attuale

Configurazione · Misure · M-C07 M-C08

**Responsabilità**　Serie di valori puntuali separata dai flussi

**Configurazione di partenza**　Oggetto, quantità

**Input e vincoli**　Il widget chiede la quantità disponibile in questo momento e, se presente, la capacità. Il valore può essere zero.

**Persistenza**　Campione assoluto di una risorsa e unità con istante. La capacità, se serve, proviene dalla configurazione o dall’oggetto versionato.

**Output e regola**　Ultimo valore e rapporto sulla capacità valida. Se il valore atteso viene dai movimenti, mostrare la differenza in attesa di riconciliazione.

**Modifiche e recupero**　Rettificare il campione selezionato. Nessuna entrata o uscita creata dal semplice confronto tra due misure successive.

**Esempio atteso**　Da 4 a 5 batterie cariche. Risultato 5 disponibili. Il sistema non conosce il motivo della variazione.

**Prova ereditata V00**　Saldo dichiarato distinto da nuovo movimento

**Possibile aiuto AI**　Distingui disponibilità dichiarata e variazione.

**Collegamenti da valutare**　[30 Inventario](#s30) · [32 Rettifica](#s32) · [47 Andamento](#s47)

<a id="s30"></a>

### 30 · Inventario

Autonomo · Risorse · M-C07 M-C08

**Responsabilità**　Registro inventariale e riconciliazioni

**Configurazione di partenza**　Prima risorsa e unità

**Input e vincoli**　Configurare articolo, unità e ubicazione. Distinguere apertura, carico, scarico, trasferimento e verifica fisica. Definire la politica sulle quantità negative.

**Persistenza**　Articolo e ubicazione, base iniziale datata, movimenti e rettifiche riferiti alla stessa unità. Ogni conteggio fisico resta riconoscibile.

**Output e regola**　Quantità attesa per articolo e luogo, ultimo conteggio verificato e stato della soglia. Mostrare eventuale disaccordo fra atteso e osservato.

**Modifiche e recupero**　Prima di applicare uno scarto verificare se sono entrati movimenti nel frattempo. Una modifica retroattiva rivaluta i conteggi successivi interessati.

**Esempio atteso**　1,5 kg di riso più 0,5 kg danno 2 kg attesi. Un conteggio di 1,8 richiede uno scarto esplicito di −0,2 kg.

**Prova ereditata V00**　Conteggio fisico e scarto senza consumo inventato

**Possibile aiuto AI**　Segnala differenze tra conteggio e quantità attesa.

**Collegamenti da valutare**　[29 Disponibilità attuale](#s29) · [31 Trasferimento](#s31) · [32 Rettifica](#s32) · [35 Soglia di scorta](#s35) · [51 Tabella](#s51)

<a id="s31"></a>

### 31 · Trasferimento

Azione interna · Risorse · Comando di dominio con più effetti

**Responsabilità**　Registro movimenti con gambe collegate

**Configurazione di partenza**　Origine, destinazione, importo

**Input e vincoli**　Origine e destinazione diverse, stessa unità e importo positivo. Mostrare saldo prima e dopo. Rinviare cambi valutari e trasferimenti tra titolari incompatibili.

**Persistenza**　Trasferimento con identità comune, uscita e ingresso collegati in una transazione del registro. Vietare la conferma di un solo lato.

**Output e regola**　Delta negativo e positivo sulle due risorse. Effetto netto zero sul perimetro che comprende entrambe. Escludere dalle spese di consumo.

**Modifiche e recupero**　Storno o correzione su entrambe le parti. Un ritento risolve il trasferimento originario. Se il secondo lato fallisce, nessun saldo parziale confermato.

**Esempio atteso**　Conto 810 €, contanti 80 €. Prelievo 50 €. Risultato 760 e 130, totale sempre 890 €.

**Prova ereditata V00**　Gambe del trasferimento complete e riconciliabili

**Possibile aiuto AI**　Mostra gli effetti su entrambi i conti prima dell’invio.

**Collegamenti da valutare**　[28 Movimenti](#s28) · [30 Inventario](#s30) · [33 Saldo](#s33) · [34 Budget](#s34)

<a id="s32"></a>

### 32 · Rettifica

Azione interna · Risorse · Comando di dominio con più effetti

**Responsabilità**　Registro delle rettifiche

**Configurazione di partenza**　Quantità contata

**Input e vincoli**　Indicare articolo, data del conteggio e quantità verificata. Mostrare atteso, osservato e differenza prima della conferma dello scarto.

**Persistenza**　Riferimento alla base letta, conteggio fisico, motivo se richiesto e rettifica collegata. Un conteggio già riconciliato non genera un secondo scarto.

**Output e regola**　Nuova disponibilità e traccia della riconciliazione. Uno scarto non prova né consumo né vendita. Ricalcolare soglia e saldi coinvolti.

**Modifiche e recupero**　Se nel frattempo cambia l’atteso, ripresentare la differenza. Per correggere un errore sul conteggio rivedere la rettifica precedente, senza sommarla due volte.

**Esempio atteso**　Attesi 2 kg, rilevati 1,8. Prima della conferma entra un carico di 0,1 già compreso nel conteggio. Nuovo scarto −0,3.

**Prova ereditata V00**　Correzione del valore scelto preservando la provenienza

**Possibile aiuto AI**　Spiega lo scarto senza applicarlo da solo.

**Collegamenti da valutare**　[29 Disponibilità attuale](#s29) · [30 Inventario](#s30) · [35 Soglia di scorta](#s35) · [50 Storico](#s50)

<a id="s33"></a>

### 33 · Saldo

Vista · Proiezione · M-C05 M-C12

**Responsabilità**　Lettura movimenti e base di apertura

**Configurazione di partenza**　Fonte e saldo iniziale se noto

**Input e vincoli**　Scegliere risorsa, valuta e data limite. L’apertura viene dal registro. Per più risorse esplicitare il perimetro di consolidamento.

**Persistenza**　Solo criteri della vista e riferimenti. Base iniziale e movimenti appartengono alla fonte. Un saldo accelerato è ricostruibile dalla sua base.

**Output e regola**　Per valuta, apertura una sola volta più movimenti con segno successivi alla base e fino al limite. Se manca la base, esporre la variazione nota.

**Modifiche e recupero**　Per correggere un saldo aprire l’originale responsabile. Ricalcolare dalla prima data modificata oppure invalidare i saldi intermedi interessati.

**Esempio atteso**　Apertura 1.200 €, spese 390 €, nessun altro movimento. Saldo 810 €. Con un’uscita di 30 € diventa 780 €.

**Prova ereditata V00**　Valute distinte e saldo di apertura contato una volta

**Possibile aiuto AI**　Ricostruisci il calcolo e indica eventuali basi mancanti.

**Collegamenti da valutare**　[28 Movimenti](#s28) · [31 Trasferimento](#s31) · [34 Budget](#s34) · [46 Riepilogo](#s46)

<a id="s34"></a>

### 34 · Budget

Autonomo · Regole · Regola o percorso · M-C12

**Responsabilità**　Budget per periodo, consuntivi dai movimenti

**Configurazione di partenza**　Uscite da includere, tetto, periodo

**Input e vincoli**　Definire limite positivo, valuta, intervallo, zona, risorse e categorie incluse. Dichiarare come trattare rimborsi. Escludere trasferimenti interni.

**Persistenza**　Regola di budget versionata e criteri di inclusione. Gli importi restano nel registro. Eventuali modifiche di periodo hanno efficacia esplicita.

**Output e regola**　Residuo uguale limite meno spesa ammessa. Superamento espresso anche in valore assoluto. Un euro in due budget sovrapposti resta un solo movimento.

**Modifiche e recupero**　Cambiare limite aggiorna il calcolo nel periodo concordato. Una rettifica della data di spesa aggiorna vecchio e nuovo budget, senza mutare il limite.

**Esempio atteso**　Limite 600 €, uscite 390 €. Altri 30 € portano il residuo da 210 a 180 €. Un prelievo interno non lo cambia.

**Prova ereditata V00**　Limite di periodo e spesa a cavallo del mese

**Possibile aiuto AI**　Evidenzia le spese che incidono sul margine.

**Collegamenti da valutare**　[28 Movimenti](#s28) · [33 Saldo](#s33) · [46 Riepilogo](#s46) · [48 Confronto](#s48)

<a id="s35"></a>

### 35 · Soglia di scorta

Azione interna · Regole · Regola o percorso · M-C12

**Responsabilità**　Regola inventariale

**Configurazione di partenza**　Risorsa e minimo

**Input e vincoli**　Scegliere articolo, luogo, unità, soglia e regola di confronto inclusiva o esclusiva. Rendere esplicito se si usa quantità attesa o verificata.

**Persistenza**　Regola versionata collegata alla fonte. Conservare una transizione solo se serve per un comportamento approvato. Nessun movimento generato.

**Output e regola**　Stato sopra soglia, sotto soglia oppure sconosciuto. La visualizzazione del segnale non autorizza notifiche o acquisti.

**Modifiche e recupero**　Una soglia modificata invalida il segnale. La quantità sottostante rimane intatta. Una nuova lettura identica non ripete gli effetti.

**Esempio atteso**　Con regola ≤ 1,2 kg e quantità 1,2 il segnale è attivo. Portando la soglia a 1,0 si spegne senza modificare la scorta.

**Prova ereditata V00**　Cambio di soglia senza variazione della quantità

**Possibile aiuto AI**　Spiega quando scatta il limite.

**Collegamenti da valutare**　[30 Inventario](#s30) · [32 Rettifica](#s32) · [46 Riepilogo](#s46)

<a id="s36"></a>

### 36 · Da incassare

Autonomo · Risorse · Comando di dominio con più effetti

**Responsabilità**　Crediti e attribuzioni ai pagamenti da qualificare

**Configurazione di partenza**　Importo atteso e incassi associati

**Input e vincoli**　Definire il credito in una valuta e collegare incassi confermati, anche parziali. Se manca il movimento, crearne uno con intenzione distinta o coordinata.

**Persistenza**　Credito con dovuto, valuta e scadenza facoltativa. Allocazioni esplicite tra credito e pagamento, con importo e identità proprie. Controllo concorrente dei limiti.

**Output e regola**　Residuo per credito e quota del pagamento ancora libera. Il credito previsto non aumenta il saldo. L’assegnazione di un pagamento esistente non crea entrate.

**Modifiche e recupero**　Revocare l’allocazione ripristina i residui. Lo storno del pagamento invalida le attribuzioni interessate. Vietare allocazioni oltre il disponibile senza politica dedicata.

**Esempio atteso**　Un pagamento da 350 € copre 200 € di un credito e 150 € di un altro. Quota libera zero. Il saldo aumenta soltanto di 350 €.

**Prova ereditata V00**　Pagamento di 350 ripartito in 200 e 150 senza doppia attribuzione

**Possibile aiuto AI**　Suggerisci l’abbinamento a un pagamento già registrato.

**Collegamenti da valutare**　[28 Movimenti](#s28) · [33 Saldo](#s33) · [44 Scadenze](#s44) · [50 Storico](#s50)

## Programmi e traguardi

<a id="s37"></a>

### 37 · Programma

Autonomo · Piani · M-C09 M-C10 M-C11 · piano

**Responsabilità**　Programma versionato

**Configurazione di partenza**　Nome e primo contenuto

**Input e vincoli**　Scegliere versione, data iniziale, passi, contenuti e ripetizioni. Separare Salva programma da Pianifica. Chiedere quale tipo di impegno creare o riusare.

**Persistenza**　Programma versionato, passi identificati e associazioni tra assegnazioni e riferimenti Temporal. Esito per intenzione. Temporal governa attività, eventi, ricorrenze e occorrenze.

**Output e regola**　Anteprima delle date con conflitti e corrispondenze. Dopo conferma mostrare riusciti, rifiutati e incerti. I risultati si leggono dalle esecuzioni.

**Modifiche e recupero**　Una modifica genera differenze sul futuro autorizzato. Preservare passato ed eccezioni. Risolvere gli esiti incerti prima di riprovare.

**Esempio atteso**　42 assegnazioni previste. 39 confermate, 2 rifiutate, 1 senza risposta. Se la verifica trova l’ultima, rimangono soltanto 2 da risolvere.

**Prova ereditata V00**　Quarantadue assegnazioni, errore parziale e ripresa senza duplicati

**Possibile aiuto AI**　Componi una rotazione e mostra un’anteprima delle occorrenze.

**Collegamenti da valutare**　[19 Scheda](#s19) · [27 Usa oggi](#s27) · [38 Settimana tipo](#s38) · [42 Attività ed eventi](#s42) · [43 Routine](#s43) · [54 Agenda del Mondo](#s54)

<a id="s38"></a>

### 38 · Settimana tipo

Configurazione · Piani · M-C09 M-C10 M-C11 · piano

**Responsabilità**　Programma ricorrente e sue varianti

**Configurazione di partenza**　Giorni e primo pasto

**Input e vincoli**　Selezionare un ciclo settimanale, giorno di partenza, zona e contenuti per fascia. In modifica scegliere tra modello e singola settimana.

**Persistenza**　Schema del ciclo con identificatori per giorno e fascia, revisione ed eccezioni datate. Eventuali occorrenze concrete mantengono gli ID nativi.

**Output e regola**　Risolvere data locale, regola applicabile, eventuale eccezione e contenuto assegnato. La settimana esiste anche senza pubblicazione in agenda.

**Modifiche e recupero**　Copiare una fascia crea un nuovo slot. Cambiare soltanto oggi conserva la settimana di base. Per modificare appuntamenti pubblicati passare da Temporal.

**Esempio atteso**　Il pranzo del lunedì viene sostituito soltanto il 12 aprile. La settimana successiva usa la base finché non viene modificato il ciclo.

**Prova ereditata V00**　Eccezione in una settimana senza modifica delle altre

**Possibile aiuto AI**　Distribuisci le ricette nei giorni scelti senza pubblicare impegni.

**Collegamenti da valutare**　[19 Scheda](#s19) · [24 Alternativa](#s24) · [37 Programma](#s37) · [43 Routine](#s43) · [54 Agenda del Mondo](#s54)

<a id="s39"></a>

### 39 · Percorso

Autonomo · Percorsi · Regola o percorso · M-C12

**Responsabilità**　Percorso e stati delle tappe

**Configurazione di partenza**　Nome e prima tappa

**Input e vincoli**　Titolo, tappe identificate e ordine. Per ciascuna definire completamento manuale o evidenza richiesta. Pesi e prerequisiti solo quando necessari.

**Persistenza**　Definizione versionata con tappe, stato di avanzamento, collegamenti alle prove e storia delle riaperture. L’ordine non identifica la tappa.

**Output e regola**　Tappa corrente, prossime azioni e quota completata secondo la regola scelta. Le ore di lavoro da sole non certificano la competenza.

**Modifiche e recupero**　Riaprire conserva le prove precedenti. Se cambia la struttura riportare l’impatto sul totale. Non cancellare implicitamente tappe successive.

**Esempio atteso**　Tre tappe su cinque equivalenti danno 60%. Riaprendone una si torna al 40%. La prova di ascolto rimane consultabile.

**Prova ereditata V00**　Riapertura di una tappa senza perdita delle prove

**Possibile aiuto AI**　Suggerisci la tappa successiva usando i prerequisiti.

**Collegamenti da valutare**　[09 Tempo dedicato](#s09) · [40 Obiettivo](#s40) · [49 Avanzamento](#s49) · [50 Storico](#s50)

<a id="s40"></a>

### 40 · Obiettivo

Autonomo · Regole · Regola o percorso · M-C12

**Responsabilità**　Obiettivi, verificare riuso del titolare esistente

**Configurazione di partenza**　Risultato, fonte ed eventuale periodo

**Input e vincoli**　Distinguere obiettivo persistente da risultato richiesto per un’attività. Selezionare metrica, direzione, criterio, soggetto, finestra e fonti idonee.

**Persistenza**　Riusare il titolare del traguardo compatibile. Memorizzare riferimento e criterio di valutazione versionato dove competente. I risultati restano alle fonti. Qualificare i casi non coperti.

**Output e regola**　Valore osservato, obiettivo, scarto, copertura e riferimenti. Una percentuale ha senso solo con una regola definita. Per intervallo o limite mostrare la condizione.

**Modifiche e recupero**　Rettificare il risultato nel suo titolare. Una modifica del target richiede data di efficacia e decisione sul passato. La disposizione non cambia il traguardo.

**Esempio atteso**　74 km validi più una corsa di 5 danno 79 su 100. Correggendo quella corsa a 6 diventano 80. Nessuna seconda uscita.

**Prova ereditata V00**　Contributo effettivo distinto dal target

**Possibile aiuto AI**　Proponi il criterio e mostra quali uscite contribuiscono.

**Collegamenti da valutare**　[07 Rilevazione multipla](#s07) · [09 Tempo dedicato](#s09) · [39 Percorso](#s39) · [46 Riepilogo](#s46) · [49 Avanzamento](#s49)

<a id="s41"></a>

### 41 · Abitudine

Autonomo · Regole · Regola o percorso · M-C12

**Responsabilità**　Definizione di abitudine e fatti associati

**Configurazione di partenza**　Gesto e frequenza

**Input e vincoli**　Stabilire comportamento, periodo civile e frequenza. Specificare se contano giorni distinti o singole esecuzioni. Scegliere prove compatibili e gestione delle eccezioni.

**Persistenza**　Regola di frequenza e finestra con zona, più riferimenti agli episodi validi. Eventuali conferme manuali appartengono al registro. Una routine è opzionale.

**Output e regola**　Giorni validi o episodi validi rispetto al target. Distinguere saltato, sconosciuto, futuro ed escluso. Per un periodo aperto evitare un fallimento prematuro.

**Modifiche e recupero**　Correggere una prova ricalcola la finestra pertinente. Cambiare fuso o frequenza richiede una regola esplicita per i periodi passati.

**Esempio atteso**　Due corse lunedì e una mercoledì. Target tre giorni diversi. Risultato 2 su 3 giorni, anche se le uscite sono 3.

**Prova ereditata V00**　Giorno saltato diverso da dato assente

**Possibile aiuto AI**　Proponi una frequenza e verifica se esiste già una sessione.

**Collegamenti da valutare**　[08 Conferma datata](#s08) · [09 Tempo dedicato](#s09) · [40 Obiettivo](#s40) · [43 Routine](#s43) · [49 Avanzamento](#s49)

<a id="s42"></a>

### 42 · Attività ed eventi

Comando Timeline · Temporal · M-C09 M-C10 · percorso nativo

**Responsabilità**　Temporal per attività ed eventi

**Configurazione di partenza**　Tipo di impegno, titolo ed eventuale data

**Input e vincoli**　Scegliere impegno esistente o nuovo e tipo nativo. Per una nuova occorrenza passare i valori noti al flusso di creazione, lasciando a Temporal la validazione.

**Persistenza**　Temporal conserva l’impegno. La relazione registra Mondo, riferimento nativo, portata ed eventuale assegnazione distinta. Il proprietario del legame è da confermare.

**Output e regola**　Riferimento autorizzato e anteprima nel Mondo. Una sezione dedicata compare soltanto se esiste contenuto assegnato. Mantenere separata Life Area.

**Modifiche e recupero**　Spostamento e modifica seguono le regole del titolare. Alla perdita dell’ultimo Mondo chiedere cosa fare degli impegni futuri idonei.

**Esempio atteso**　La stessa attività di corsa appartiene a Sport e Salute. Un’unica occorrenza e un unico risultato. Eliminare Sport lascia l’impegno a Salute.

**Prova ereditata V00**　Collegamento all'oggetto nativo, Life Area invariata

**Possibile aiuto AI**　Prepara una bozza nel flusso nativo e attendi conferma.

**Collegamenti da valutare**　[07 Rilevazione multipla](#s07) · [27 Usa oggi](#s27) · [37 Programma](#s37) · [54 Agenda del Mondo](#s54)

<a id="s43"></a>

### 43 · Routine

Comando Timeline · Temporal · M-C09 M-C10 · percorso nativo

**Responsabilità**　Temporal per routine

**Configurazione di partenza**　Regola della serie in Crea avanzata

**Input e vincoli**　Selezionare la routine nativa e il contesto dell’intervento. Distinguere routine, regola di ripetizione, singola occorrenza e ambito della modifica.

**Persistenza**　Il titolare nativo mantiene routine, regole, segmenti ed eccezioni. Il Mondo registra solo l’associazione con portata esplicita e i riferimenti di contenuto pertinenti.

**Output e regola**　Agenda delle occorrenze risolte dal dominio nativo. Una routine pianificata non dimostra l’esecuzione di un’abitudine.

**Modifiche e recupero**　Rileggere la serie dopo uno spostamento o un taglio. Aggiornare le associazioni interessate senza inventare le date dal lato widget.

**Esempio atteso**　Spostando soltanto la sessione di martedì a mercoledì cambia una voce. La ricorrenza successiva rimane nel giorno nativo.

**Prova ereditata V00**　Eccezione di una singola occorrenza di routine

**Possibile aiuto AI**　Distingui eccezione e modifica della serie.

**Collegamenti da valutare**　[37 Programma](#s37) · [38 Settimana tipo](#s38) · [41 Abitudine](#s41) · [54 Agenda del Mondo](#s54)

<a id="s44"></a>

### 44 · Scadenze

Comando Timeline · Temporal · M-C09 M-C10 · percorso nativo

**Responsabilità**　Temporal per scadenze

**Configurazione di partenza**　Data o elemento temporale

**Input e vincoli**　Partire da una data relativa a documento, credito o attività. Chiedere se associare un impegno esistente o aprire il flusso nativo compatibile.

**Persistenza**　La data del documento resta un suo attributo. Solo la scadenza pianificata o il promemoria confermato appartengono al dominio nativo supportato. Salvare la relazione.

**Output e regola**　Data di riferimento, eventuale anticipo e stato del collegamento. Se la capacità richiesta manca, conservare solo la data e dichiararlo.

**Modifiche e recupero**　Al cambio di validità proporre aggiornamento dell’impegno collegato. Non crearne un secondo. La revoca del documento non deve rivelarne il titolo.

**Esempio atteso**　Garanzia fino al 12 settembre con avviso 7 giorni prima. Il 5 è il giorno dell’avviso, il 12 rimane il termine.

**Prova ereditata V00**　Modifica nel titolare nativo senza doppia scadenza

**Possibile aiuto AI**　Proponi una data leggibile dall’originale.

**Collegamenti da valutare**　[16 Documenti](#s16) · [36 Da incassare](#s36) · [42 Attività ed eventi](#s42) · [54 Agenda del Mondo](#s54)

<a id="s45"></a>

### 45 · Ripianificazione automatica

Rinviato · Rinviato · Rinviato

**Responsabilità**　Nessuna capacità attiva

**Configurazione di partenza**　Funzione da approfondire

**Input e vincoli**　Servirebbero piano e impegni identificati, vincoli rigidi e preferenze, regole di spostamento, finestra e consenso esplicito.

**Persistenza**　Nessun nuovo piano attivo e nessuna coda di esecuzione. Resta disponibile la modifica manuale tramite Temporal.

**Output e regola**　Un futuro confronto dovrebbe spiegare ogni spostamento e gli elementi bloccati. Nessun aggiornamento automatico in questo studio.

**Modifiche e recupero**　Prima di attivare, qualificare anteprima, nuova verifica al momento dell’azione, gestione degli effetti parziali e ritiro della proposta.

**Esempio atteso**　Una sessione già iniziata tra proposta e accettazione rende obsoleta la parte interessata. Nessuno spostamento silenzioso.

**Prova ereditata V00**　Fissare prima la politica di conferma degli effetti futuri

**Possibile aiuto AI**　Nessuna capacità attiva

**Collegamenti da valutare**　[37 Programma](#s37) · [42 Attività ed eventi](#s42) · [43 Routine](#s43)

## Viste e letture

<a id="s46"></a>

### 46 · Riepilogo

Vista · Proiezione · M-C05 M-C12

**Responsabilità**　Proiezione delle fonti ammesse

**Configurazione di partenza**　Fonte, periodo

**Input e vincoli**　Scegliere fonte o insieme, metrica, periodo e grana. Accettare solo contributi conformi alla definizione. Richiedere i riferimenti alle evidenze.

**Persistenza**　Salvare selezione, regole e presentazione. Il totale è derivato. Una proiezione facoltativa deve indicare versione, finestra e dipendenze invalidabili.

**Output e regola**　Indicatori con unità e copertura. Conteggio di episodi distinto dal totale delle misure. Mostrare quando manca una parte delle fonti utilizzabili.

**Modifiche e recupero**　Aprire le righe originali. Se un contributo cambia, aggiornare solo gli aggregati dipendenti. Una copia della vista non aggiunge una riga di origine.

**Esempio atteso**　La stessa uscita di 5 km compare in tre widget e due pagine. Il riepilogo del Mondo conta 1 uscita e 5 km.

**Prova ereditata V00**　Riepilogo con contributi ripetuti in più pagine

**Possibile aiuto AI**　Riassumi solo le grandezze con fonti disponibili.

**Collegamenti da valutare**　[07 Rilevazione multipla](#s07) · [09 Tempo dedicato](#s09) · [28 Movimenti](#s28) · [40 Obiettivo](#s40) · [50 Storico](#s50)

<a id="s47"></a>

### 47 · Andamento

Vista · Proiezione · M-C05 M-C12

**Responsabilità**　Serie ordinata, lettura

**Configurazione di partenza**　Misura e periodo

**Input e vincoli**　Serie, intervallo, fuso, granularità e regola coerente con la metrica. Per un andamento del peso scegliere ultimo valore o media dichiarata per giorno.

**Persistenza**　Persistono solo riferimento alla serie, raggruppamento e opzioni. Campioni originali presso la fonte. Eventuali punti ridotti sono ricostruibili.

**Output e regola**　Punti ordinati, unità e intervalli senza copertura. Nessuno zero sintetico fra due misure. Dal punto si risale ai campioni che lo compongono.

**Modifiche e recupero**　Rettificare spostando un punto invalida entrambe le finestre, il confronto e i valori dipendenti. Il grafico non modifica direttamente i campioni.

**Esempio atteso**　Lunedì 72 kg e mercoledì 71,8. Martedì è assente. Se arriva una misura tardiva si inserisce tra i due punti.

**Prova ereditata V00**　Rettifica retroattiva e ricalcolo della finestra interessata

**Possibile aiuto AI**　Descrivi tendenza e lacune senza inventare campioni.

**Collegamenti da valutare**　[03 Misura](#s03) · [06 Valutazione](#s06) · [48 Confronto](#s48) · [50 Storico](#s50)

<a id="s48"></a>

### 48 · Confronto

Vista · Proiezione · M-C05 M-C12

**Responsabilità**　Proiezioni comparabili, lettura

**Configurazione di partenza**　Stessa grandezza, due intervalli

**Input e vincoli**　Scegliere due periodi o gruppi comparabili con stessa unità, soggetto e regola di aggregazione, salvo differenze esplicite. Dichiarare la copertura.

**Persistenza**　Riferimenti alle due popolazioni e politica di confronto. Non duplicare gli insiemi come nuove serie modificabili.

**Output e regola**　Differenza assoluta e, solo con base adeguata, relativa. Indicare periodo parziale o copertura disuguale. Evitare giudizi automatici sulla direzione.

**Modifiche e recupero**　Rivalutare entrambe le parti da una base coerente. Se manca un lato, mostrare indisponibilità senza rivelare dati non autorizzati.

**Esempio atteso**　74 contro 62 km danno +12 km e circa +19,35%. Con base zero mostrare lo scarto assoluto e omettere il relativo.

**Prova ereditata V00**　Periodi comparabili e indicazione di copertura differente

**Possibile aiuto AI**　Confronta periodi della stessa durata e indica la copertura.

**Collegamenti da valutare**　[07 Rilevazione multipla](#s07) · [34 Budget](#s34) · [46 Riepilogo](#s46) · [47 Andamento](#s47)

<a id="s49"></a>

### 49 · Avanzamento

Vista · Proiezione · M-C05 M-C12

**Responsabilità**　Obiettivo e contributi, lettura

**Configurazione di partenza**　Percorso o obiettivo

**Input e vincoli**　Scegliere una checklist, un percorso o un obiettivo compatibile. Il denominatore e il criterio dei pesi provengono dal titolare della regola.

**Persistenza**　Solo la sorgente di avanzamento e la variante grafica. Una vista non possiede un secondo stato di completamento.

**Output e regola**　Numeratore, denominatore, quota e prossima tappa se applicabile. Per pesi usare completati su applicabili ponderati. Se il totale è nullo, quota assente.

**Modifiche e recupero**　Una riapertura, un’esclusione o una nuova versione del percorso aggiorna il prospetto. I cambi di criterio rendono esplicita la discontinuità.

**Esempio atteso**　Tre tappe equivalenti su cinque danno 60%. Se non esistono tappe applicabili, mostrare «Da definire» invece di 0%.

**Prova ereditata V00**　Denominatore non disponibile e assenza di percentuale falsa

**Possibile aiuto AI**　Spiega cosa manca al completamento.

**Collegamenti da valutare**　[11 Checklist](#s11) · [39 Percorso](#s39) · [40 Obiettivo](#s40) · [41 Abitudine](#s41)

<a id="s50"></a>

### 50 · Storico

Vista · Proiezione · M-C05 · lettura e rinvio al titolare

**Responsabilità**　Cronologia del produttore

**Configurazione di partenza**　Oggetto o strumento

**Input e vincoli**　Scegliere soggetto, tipo di record e periodo. Distinguere cronologia per data del fatto e revisioni disponibili per data di registrazione.

**Persistenza**　Preferenze di ordinamento e filtri. Le revisioni rimangono nel dominio competente. Un cursore di lettura non è un duplicato dello storico.

**Output e regola**　Sequenza paginata con ordinamento stabile, valori effettivi e rettifiche consultabili se autorizzate. Separare revisione precedente da evento aggiuntivo.

**Modifiche e recupero**　Correggere alla fonte con revisione attesa. Se il permesso è cambiato ritirare anche i dettagli già aperti. Se il cursore è superato riavviare la lettura.

**Esempio atteso**　Tagliando registrato a marzo ma svolto a febbraio. Compare a febbraio per data del fatto e a marzo nella storia delle modifiche.

**Prova ereditata V00**　Vecchia revisione leggibile solo se ancora autorizzata

**Possibile aiuto AI**　Ricostruisci la sequenza distinguendo le correzioni.

**Collegamenti da valutare**　[01 Registro](#s01) · [03 Misura](#s03) · [14 Scheda oggetto](#s14) · [28 Movimenti](#s28)

<a id="s51"></a>

### 51 · Tabella

Vista · Proiezione · M-C05 · lettura e rinvio al titolare

**Responsabilità**　Produttore della riga se modificabile

**Configurazione di partenza**　Fonte e colonne visibili

**Input e vincoli**　Scegliere fonte, colonne ammesse, filtri e ordinamento. Per ogni colonna indicare se il titolare consente la modifica e quale operazione usa.

**Persistenza**　Configurazione delle colonne e ordinamento. Ogni riga rinvia all’originale e alla revisione letta. Evitare una copia tabellare scrivibile.

**Output e regola**　Righe paginabili con unità e ordinamento deterministico. I totali sull’intera ricerca devono essere calcolati sull’insieme completo, non sulle righe visibili.

**Modifiche e recupero**　Modificare una cella invoca il comando della fonte. Se il nuovo valore non soddisfa più il filtro, spiegare perché la riga lascia la vista.

**Esempio atteso**　Filtrando Orto A si vedono 4 semine. Una viene corretta in Orto B. Ora il filtro mostra 3, il registro totale è invariato.

**Prova ereditata V00**　Filtro e ordinamento non mutano l'originale

**Possibile aiuto AI**　Proponi filtri e colonne, lasciando intatte le righe originali.

**Collegamenti da valutare**　[01 Registro](#s01) · [10 Raccolta](#s10) · [30 Inventario](#s30) · [50 Storico](#s50)

<a id="s52"></a>

### 52 · Bacheca

Vista · Proiezione · M-C05 · lettura e rinvio al titolare

**Responsabilità**　Raccolta per cambio stato, layout per posizione

**Configurazione di partenza**　Raccolta con stati

**Input e vincoli**　Scegliere raccolta e campo di raggruppamento. Trascinamento o comando accessibile indicano posizione o nuovo stato. Verificare che il campo sia modificabile.

**Persistenza**　Configurazione e ordine visivo per vista. Lo stato dell’elemento rimane in raccolta. Un filtro di sola lettura non accetta transizioni.

**Output e regola**　Colonne con conteggi e azioni ammesse. Mostrare lo spostamento come provvisorio finché la raccolta non lo conferma.

**Modifiche e recupero**　Se la transizione viene rifiutata, ripristinare lo stato attestato. Una modifica concorrente richiede riconciliazione. Riordino locale senza effetti sul dato.

**Esempio atteso**　Trascinare la prima candidatura sotto la seconda lascia lo stato invariato. Portarla in Colloquio aggiorna anche la vista tabellare.

**Prova ereditata V00**　Cambio colonna soggetto alle regole della raccolta

**Possibile aiuto AI**　Evidenzia gli elementi fermi senza cambiare stato.

**Collegamenti da valutare**　[10 Raccolta](#s10) · [13 Elementi con stato](#s13) · [51 Tabella](#s51)

<a id="s53"></a>

### 53 · Galleria

Vista · Proiezione · M-C05 · lettura e rinvio al titolare

**Responsabilità**　Raccolta o documenti, lettura

**Configurazione di partenza**　Fonte con immagini

**Input e vincoli**　Selezionare raccolta, campo dell’immagine, ordinamento e didascalia ammessa. Controllare i permessi sia per l’elemento sia per il file.

**Persistenza**　Riferimenti e preferenze della vista. Byte e anteprime restano nel servizio competente. Ogni accesso temporaneo ha durata limitata.

**Output e regola**　Miniature visibili con alternativa testuale, apertura dell’originale ammesso e stato neutro per immagini non disponibili.

**Modifiche e recupero**　Invalidare miniature e cache al cambio file o alla revoca. Non mostrare la vecchia immagine mentre si verifica una nuova autorizzazione.

**Esempio atteso**　Una raccolta contiene 3 foto. Se si ritira l’accesso a una, le altre restano disponibili senza rivelare il file revocato.

**Prova ereditata V00**　Elemento senza anteprima e permesso ritirato

**Possibile aiuto AI**　Proponi gruppi di immagini accessibili.

**Collegamenti da valutare**　[10 Raccolta](#s10) · [16 Documenti](#s16) · [26 Allegato](#s26)

<a id="s54"></a>

### 54 · Agenda del Mondo

Vista · Lettura nativa · M-C05 M-C11 · lettura nativa

**Responsabilità**　Temporal per eventuali azioni sulle occorrenze

**Configurazione di partenza**　Attività ed eventi collegati

**Input e vincoli**　Selezionare Mondi, finestra temporale, tipi di impegno e fuso. Risolvere tramite Temporal serie, eccezioni, eventi tutto il giorno e occorrenze spostate.

**Persistenza**　Configurazione della vista e riferimenti. Gli orari e gli stati restano nativi. Nessuna serie di appuntamenti materializzata dal widget.

**Output e regola**　Agenda ordinata per istante o giorno civile. Una riga per occorrenza nativa con i collegamenti visibili. Distinguere previsione, sessione e consuntivo.

**Modifiche e recupero**　Aprire la destinazione nativa per modifiche. Dopo cambio di ora o appartenenza ricalcolare le finestre interessate senza perdere eccezioni.

**Esempio atteso**　Un pranzo è collegato a due Mondi ed è stato spostato alle 14. L’agenda combinata mostra una sola voce alle 14.

**Prova ereditata V00**　Sessione o evento collegato da due pagine visualizzato una volta

**Possibile aiuto AI**　Riepiloga la giornata e segnala le sovrapposizioni.

**Collegamenti da valutare**　[09 Tempo dedicato](#s09) · [37 Programma](#s37) · [42 Attività ed eventi](#s42) · [43 Routine](#s43) · [44 Scadenze](#s44)
