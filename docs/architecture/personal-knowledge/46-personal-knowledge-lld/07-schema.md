# 46.7 · Definizioni aperte e operazioni ammesse

[HLD](../45-personal-knowledge-hld/06-rappresentazione.md) · [K13–22](04-acquisizione.md) · [Prove PK70–79](../47-personal-knowledge-integration/06-prove.md)

## K23 · Risoluzione della definizione

Nel [contratto di configurazione](04-acquisizione.md#k13--dichiarare-la-semantica-alla-configurazione) distinguere la revisione della politica dalla versione della colonna. Non riaprire una versione ritirata. Un aggiornamento della politica, da solo, non può cambiare unità, soggetto, relazione, conservazione o dipendenze.

Il [contratto di configurazione](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) associa la mappatura al concetto, soggetto, ruolo, grana, base temporale, rettifica, trattamento, convertitore, perdite, dipendenze e usi massimi. La qualificazione vale per una sola finalità e operazione. Anche una corrispondenza esatta con perdite non abilita riepilogo o apprendimento.

Chiave interna composta da proprietario, ambito verificato U, identificatore stabile della definizione, campo e versione. Separare **versione di presentazione** (etichetta, disposizione, lingua) e **versione semantica** (soggetto, forma, unità, stadio, ripetizione, uso). Le relazioni non usano il percorso testuale di una colonna. Rinomine e spostamenti non cambiano l’identità. Una definizione rimossa resta interpretabile per i record storici ancora leciti.

Per ciascuna versione registrare forma del valore, cardinalità, regola di unicità, opzioni con identificativi stabili, ammissibilità di assenza, unità e precisione, grana, aggregatori disponibili, dipendenze, effetto della correzione e operazioni massime consentite. Una mappatura aggiunge il concetto bersaglio, la relazione esatta, più ampia, più stretta o approssimativa, la versione del convertitore e le perdite note. Una corrispondenza approssimativa consente al massimo un suggerimento o una ricerca autorizzata.

| Stato della definizione | Lettura | Scrittura e passaggio |
|---|---|---|
| Bozza | Anteprima locale | Solo configurazione. Nessuna promozione |
| Locale valida | Funzione nativa autorizzata | Registro nello strumento. Nessuna interpretazione ulteriore |
| Mappata | Uso candidato verificabile su esempi | Confrontare risultati senza effetti. La mappatura da sola non abilita la persona |
| Qualificata per uso | Intersezione di usi del produttore, autorizzazioni correnti e condizioni per la specifica versione | Sola operazione richiesta. Un cambio di policy può limitarla senza cambiare la definizione |
| Sospesa o incompatibile | Lettore storico lecito oppure indisponibilità | Nessuna promozione. Correzione e ritiro rimangono accessibili |
| Ritirata | Solo storia ammessa, se ancora prevista | Bloccare nuovi ingressi. Ripulire proiezioni invalide |

Lo stato di qualificazione è per coppia definizione–uso. Un campo può essere valido per riepilogo e sospeso per apprendimento.

## K24 · Validazione prima del calcolo

Per il [comando con più valori](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) controllare minimo, massimo, unicità, stati mancanti ammessi e precisione esatta. Un obbligo alla creazione non impone una compilazione retroattiva. Per le righe ripetute vincolare l’ammissione a esecuzione, riga, ripetizione, radice e revisione. Nella distribuzione ordinale contare una sola volta la radice copiata e rifiutare contraddizioni. Con dati mancanti o due ranghi centrali diversi non attribuire una mediana.

Nel [contratto scalare](../../../workstreams/44-implementation-plan/registro.md#campi-tempo) le chiavi del comando sono ID canonici. La revisione attesa è quella dell’intero record. Sono ammessi testo, opzione per ID e quantità decimale esatta senza esponente. L’assenza esplicita distingue ignoto, non rilevato, non applicabile, sospeso e ritirato. Convalidare i vincoli del record risultante prima del passaggio al produttore. Negli usi derivati l’autorità deve coprire lo scopo e la versione del record, anche a fine lettura. Il calcolo delle dipendenze comprende gli alias e non esegue espressioni libere.

1. Decodificare secondo schema dichiarato con limiti espliciti su byte, campi, cardinalità, profondità e complessità delle formule. Se il profilo tecnico non dichiara limiti, non autorizzare l’esecuzione di formule utente. Rifiutare chiavi duplicate prima della conversione a JSONB, proprietà inattese nei comandi e tipi impliciti come booleano per quantità.
2. Distinguere campo omesso in modifica, valore esplicitamente eliminato, valore noto zero, ignoto, non rilevato, non applicabile e sospeso. Un valore nascosto per permesso non è uno stato del dato. Non restituire al chiamante un marcatore che riveli la presenza di materiale vietato.
3. Per quantità confrontare prima significato e soggetto, poi unità e base di conversione. Per scale ordinali consentire ordinamento interno alla stessa versione. Per liste di opzioni usare identificativi, mai posizione o etichetta tradotta. Un’opzione ritirata rimane leggibile nello storico senza renderla selezionabile.
4. Per righe ripetibili verificare esecuzione, riga del modello e identità del tentativo. Ogni riferimento deve stare nel perimetro ammesso. Duplicare la struttura non copia la storia. Una copia dei valori dichiara origine e non produce un secondo voto indipendente.
5. Convalidare i vincoli tra campi sul risultato della modifica, compresi quelli non modificati. Due correzioni disgiunte possono produrre intervalli o denominatori impossibili. Se non è dimostrabile la compatibilità richiedere nuova lettura.
6. Restituire motivi chiusi e traducibili come unità incompatibile, scala assente, periodo incompleto, campo non abilitato. Una violazione strutturale blocca il comando interessato. Se il salvataggio locale è indipendente e valido, il mancato riuso personale non lo annulla.

## K25 · Calcoli e campi derivati

Il [profilo di esecuzione interno](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) applica l’operatore nativo alle misure di una finestra semiaperta. Può poi sommare incrementi compatibili e confrontare il risultato con una soglia versionata. I limiti su profondità, consegne incluse le copie e scadenza valgono anche a esecuzione. Riconvalidare l’intera combinazione fino alla consegna. In configurazione associare i campi versionati ai rispettivi nodi e percorsi di alias e calcolare l’ordine. A esecuzione ricostruire il grafo con i limiti attuali, confrontare con il piano approvato e rivalidare anche le associazioni e la generazione. Rifiutare ordini o riferimenti sostituiti anche se il valore sarebbe lo stesso. Il profilo eseguibile è chiuso e non interpreta formule testuali.

Nel [contratto di lettura](../../../workstreams/44-implementation-plan/registro.md#misure-e-prove) la somma fra produttori è ammessa solo per incrementi della stessa grandezza e per lo stesso scopo autorizzato. Convertire sulla scala esatta dichiarata dalla versione dell’unità. Con una radice o un episodio in comune richiedere i dettagli e riconciliare prima di sommare. Una revisione discordante o l’assenza del dettaglio necessario impedisce il totale. Ripetere il controllo dell’autorizzazione composta prima della consegna.

Un operatore riceve una firma tipizzata con grana, insieme delle radici, finestra, comportamento dei mancanti, unità d’uscita, precisione, versione e classe di trattamento. Funzioni iniziali ammissibili se previste dal produttore — conteggio distinto, ultimo valore con spareggio esplicito, somma, rapporto, unione di intervalli, confronto con soglia. Nessuna esecuzione diretta di codice o SQL liberamente forniti.

Costruire le dipendenze dalle identità dei campi, risolvendo anche alias e collegamenti ad altre viste. Rifiutare in configurazione dipendenze circolari, anche indirette. A esecuzione verificare di nuovo profondità, numero di contributi, limite temporale e generazione. Calcolo in ordine delle dipendenze. Separare l’errore di una derivazione da un ingresso nativo riuscito. Non produrre risultati parziali etichettati come completi.

Esempio — un campo «pratica netta» deriva da durata e pause già escluse dal contatore nativo. Il contratto della durata dichiara se è già attiva. Sottrarre le pause una seconda volta deve essere respinto. Una somma fra aggregati con radici parzialmente comuni richiede disaggregazione o prova di disgiunzione. Se manca, risultato non calcolabile. Le autorizzazioni si verificano anche sul risultato combinato prima di renderlo disponibile.

## K26 · Evoluzione dello schema

Il [confronto di versione](../../../workstreams/44-implementation-plan/registro.md#versioni-personali) richiede autorizzazione congiunta prima e dopo la conversione sulla medesima riga. Mantiene separati valore originario e convertito e non scrive nella nuova colonna. Per la prova di migrazione richiedere lo stesso inventario completo. Confrontare destinatari, episodi, esclusioni e finestre. Per il proprietario registrare solo il numero di righe esaminate e il riferimento alla prima divergenza in ordine stabile. Se manca il permesso interrompere senza restituire il riferimento. Nessuna conversione se la precisione richiederebbe un arrotondamento, cambia il significato o manca la corrispondenza esatta di un’opzione.

| Cambiamento | Trattamento | Verifica |
|---|---|---|
| Titolo, ordine, icona | Aggiornare presentazione | Stesse chiavi e aggregati |
| Nuova colonna facoltativa | Nuova definizione compatibile in lettura | Record storico con campo assente, nessun valore di comodo |
| Campo obbligatorio per i nuovi record | Vincolo dalla nuova versione | Non trasformare il passato in errore. Correzione di altra dimensione ancora disponibile |
| Metri → km per distanza effettiva | Conversione dichiarata e tracciabile con precisione originale | Confronto esatto prima dell’arrotondamento |
| Pagine raggiunte → pagine lette | Nuova serie o nuova identità semantica | Nessuna somma fra i periodi incompatibili |
| Suddivisione di una voce in più categorie | Nuove chiavi. Eventuale riclassificazione esplicita | Conservare «non distinguibile» per le voci storiche ambigue |
| Cancellazione o riclassificazione protetta | Interdizione prima della migrazione | Nessuna esposizione tramite indice, nome, suggerimento o vecchia formula |

Prima della promozione confrontare su copie autorizzate le due interpretazioni per episodi, esclusioni, periodi e destinatari. Non rendere valida retroattivamente una nuova finalità. Registrare la prima divergenza e mantenere il vecchio lettore solo se applica anche i nuovi divieti. Se un lettore storico non è sicuro, sospendere quel riuso senza impedire l’esercizio del ritiro.

### Esempio di compatibilità tra versioni

Una Misura ha definizione D, campo F, soggetto persona in ruolo di esecutore, stadio svolto, valore decimale in metri, aggiornamento per singolo episodio e uso ammesso di riepilogo. La riga R1 registra 1250 m. La versione successiva permette km con tre decimali. Per un episodio indipendente R2 da 0,850 km il riepilogo può mostrare 2,100 km mantenendo le due grandezze originali. Se R2 è invece una rettifica di R1, la lettura aggiornata è 0,850 km. La riaggregazione dipende dalla radice e dalla revisione, non solo dalla conversione.

Passare da distanza svolta a distanza obiettivo apre una diversa definizione. L’equivalenza dell’unità fisica non rende compatibili gli stadi. Se l’utente chiede un rapporto di completamento, richiedere un legame fra obiettivo e contributi, denominatore positivo, stessa finestra e copertura dichiarata. Un rapporto superiore a uno è possibile. Non troncarlo al 100% nel dato, anche se una barra grafica è piena.
