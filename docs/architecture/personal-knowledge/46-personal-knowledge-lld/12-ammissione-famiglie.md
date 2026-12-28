# 46.12 · Ammissibilità comune per famiglia

[Indice 46](README.md) · [Classificazione in ingresso](15-scambi.md#k43) · [K01–K04](01-contratti.md) · [Famiglie](../45-personal-knowledge-hld/01-dominio.md)

**Sede della regola condivisa.** Gli identificativi C09 sono mantenuti per la tracciabilità delle verifiche AI. Qui si applicano ai produttori e ai consumatori pertinenti secondo il loro scopo. Gli esempi che richiedono un turno, un ramo o una conferma conversazionale valgono per quel canale. Per un ingresso nativo usare K13–17 e una prova del proprietario. Restano in vigore i limiti di attivazione e le [decisioni D1–D5](../47-personal-knowledge-integration/03-consegna.md). Nessuna nuova famiglia viene attivata dallo spostamento del contratto.

<a id="c09-03"></a>

## C09-03 · Ammissione per famiglia

Ogni famiglia riusabile esplicita proprietario, versione del significato, valori ammessi, normalizzatore, condizioni, confronto di equivalenza, ambito, fonti ammesse, utilità, trattamento, validità, causa di riesame, limite di sopravvivenza, correzione, oblio, ricostruzione e comportamento in assenza di prova. Se uno dei controlli necessari non ha una risposta implementabile, disabilitare la persistenza per quella famiglia. Non trasformare il vuoto in un’approvazione automatica.

| Famiglia | Utilità futura e trattamento iniziale | Termine di impiego e conservazione |
|---|---|---|
| Intenzione della giornata | Risolvere il lavoro corrente, nessun fatto permanente per impostazione iniziale. | Fine lavoro o orizzonte espresso. Un impegno confermato segue il suo dominio. |
| Eccezione a una sessione | Applicare a una specifica occorrenza. | Cessa con il perimetro di quella occorrenza. Conservazione dell’eventuale risultato presso Temporal. |
| Regola di attività adottata | Richiesta esplicita risolta o adozione autorizzata. Valori per dimensione. | Fino a termine, sostituzione, ritiro o cessazione dell’oggetto. La conservazione storica richiede finalità distinta e politica esplicita. |
| Eccezione settimanale | Applicare solo nell’intervallo civile risolto. | Fine esclusiva indicata in C09-05. Verifica alla lettura anche se la pulizia è in ritardo. |
| Dichiarazione personale ammessa | Salvare il valore minimo e la revisione presso il proprietario secondo [D1](02-postgresql.md#d1). | Durata della famiglia. L’eliminazione della chat ritira il collegamento al testo, senza scadenza anticipata della voce. |
| Episodio personale dichiarato | Quando utile recuperare la dichiarazione dalla fonte. Ammesso un riferimento derivato solo con beneficio dimostrato e controllo disponibile. | Non usarlo come prova di stato attuale senza verifica. Se manca un profilo di durata autorizzato, niente copia durevole. |
| Preferenza osservata o stima | Calcolo H11 su basi ammesse, normalmente su richiesta. | Perde attualità per variazione di base, periodo, metodo o controllo. Ogni derivato persistente richiede limite di riesame e di conservazione configurati. |
| Informazioni sensibili, segreti o terzi | Credenziali e segreti esclusi dal profilo. Dati sensibili e di terzi fuori dalla memorizzazione automatica generale. Eventuali vincoli specifici restano nel dominio autorizzato. | Nessuna durata generica. Servono regole dedicate prima di abilitarli, comprese le inferenze sensibili ottenute per combinazione. |
| Esclusione o rifiuto di un’ipotesi | Controllo minimale presso il proprietario delle decisioni, separato dal derivato. | Per il periodo comandato o finché necessario a impedire il riuso vietato, entro le politiche ammesse. Se non è possibile conservarlo, escludere la ricostruzione interessata. |
| Dato tecnico di esperienza | Solo evidenza di esiti verificati, con ambiente e versione, beneficio specifico. | Ricalcolo preferito. Cambio di versione o ambiente impone rivalutazione. Nessuna personalizzazione da log tecnici. |

Distinguere quattro orologi. La **validità** dice quando il significato si applica. La **freschezza** determina quando rileggere. Il **riesame** impone una verifica per continuare il riuso. La **conservazione** fissa per quanto tempo e a quale titolo il dato può restare. Un termine di riesame non prolunga la conservazione. Il semplice accesso al ricordo non rinnova nessuno dei quattro. Il giorno di scadenza si applica anche a job differiti e indici non ancora aggiornati.

### Preferenza di attività proposta dall’interprete della chat

Per il percorso [C07–C09](../../ai/43-low-level-design/regia-modelli.md#profili) distinguere il documento del modello, la dichiarazione della persona e l’adozione. Solo una preferenza diretta di durata o fascia interamente riconciliata con la fonte può passare al controllo della regola di attività. Verificare anche la revisione all’ammissione e alla pubblicazione, l’attività univoca, i blocchi di gruppo, il tentativo concluso e la corrispondenza di ogni campo. La rappresentazione normalizzata serve solo alla verifica locale. La fonte resta il messaggio originale. Nessuna promozione da una citazione, un comando di eliminazione, una supposizione o un documento che cambia l’atto dichiarativo.

Vincolare la preferenza alla revisione e generazione del proprietario, all’attività e alla sua revisione o al tipo e stato materiale della serie. Consultare solo gli spazi dei nomi compatibili con la dichiarazione. Il controllo si ripete sotto il blocco del titolare prima dell’effetto. Il modello non riceve i riferimenti locali. Liberare i blocchi prima della chiamata remota.

La registrazione della spesa sopravvive al rifiuto della proposta. L’adozione della preferenza e il suo esito sono atomici. Una volta adottata la voce vale [D1](02-postgresql.md#d1), anche se il turno di origine viene eliminato. Il percorso non trasferisce dati sanitari e non estende le famiglie ammesse.

### Dichiarazioni di orario personale

La chiave è persona nell’account, tipo di orario e condizione. La politica corrente ammette sveglia, alzata, colazione, pranzo, cena e momento di coricarsi. Distingue abitudine generale, casa, ufficio e ciascuno dei sette giorni ricorrenti. Per il giorno serve una ricorrenza esplicita, come «ogni martedì», «la domenica», «every Tuesday» o «on Sundays». Può precedere l’azione, seguire il verbo o chiudere la frase. Un giorno singolo o due ambiti sovrapposti nella stessa dichiarazione non autorizzano il salvataggio. La conversione dei vecchi puntatori usa soltanto la grammatica valida all’ammissione. Un minuto civile da 0 a 1439 esprime un orario riferito dalla persona. Non stabilisce un istante, una durata osservata o una regola di esecuzione. Il lessico italiano e inglese è delimitato. Per i pasti senza condizione serve un’indicazione di abitualità. Un episodio datato, un esempio o una domanda non costituiscono una fonte stabile.

Il titolare rilegge il turno appena inserito nella transazione di Home. Controlla autore, testa, ramo, origine diretta, assenza di citazioni e proposte, interpretazione completa, restrizioni e ricevuta. La chat non consegna un valore calcolato da registrare. La nuova indicazione sostituisce quella della stessa chiave. Per il riuso leggere la voce personale salvata con la sua revisione e le restrizioni attuali. Verificare la disponibilità del turno solo per consultare il messaggio. Se manca la voce per la condizione esplicita, chiedere l’orario. Un ritiro non riporta in uso la versione precedente.

Per [questa verifica](../../../workstreams/44-implementation-plan/registro.md#ammissione-turno) confrontare sotto blocco la fonte ricevuta con richiesta, testo letterale, lingua, fuso, revisione del ramo, turno e istante nella base dati. Escludere turni citati, proposte e risultati dell’agenda. La fonte è transitoria. Dopo l’adozione, cancellare la chat scollega l’origine consultabile e conserva la voce personale secondo D1.

Le [verifiche di provenienza](../../../workstreams/44-implementation-plan/registro.md#fonti-e-usi) ricostruiscono il turno anche per l’orario abituale. Il tipo e la condizione risultano dalla dichiarazione ammessa. L’eventuale collegamento alla conversazione resta separato dal valore adottato. Nella verifica di una deduzione sulla fascia non leggere la durata. Se esiste già una preferenza esplicita pertinente, questa conserva la precedenza.

Le combinazioni ammesse si calcolano soltanto alla lettura. Quando la domanda indica sia un giorno sia un luogo, richiedere entrambi i valori dello stesso tipo. In assenza di uno dei due chiedere l’orario. Se discordano chiedere quale usare. Se concordano rispondere senza creare una terza voce. Nessuna precedenza implicita del giorno sul luogo o viceversa. Per il pranzo si può ricavare l’orario comune casa e ufficio in assenza di rifiuto. Vietata ogni scrittura da una combinazione di fonti in questo percorso, compresa la deduzione di dati sensibili. Nessuna autorizzazione implicita ad altri trattamenti. Il divieto confermato sul gruppo «Orari abituali» rimuove tutte le condizioni dei sei tipi. Le esclusioni più ristrette già esistenti conservano la portata originale finché la persona non interviene. La riapertura riguarda soltanto nuove dichiarazioni.

Applicare il rifiuto degli orari comuni prima di interrogare i valori contestuali, anche per spiegare una risposta precedente. Restano leggibili la dichiarazione abituale esplicita e quella richiesta per un contesto preciso. La verifica congiunta di giorno e luogo espressamente richiesti resta distinta dalla deduzione di un’abitudine generale.

### Ordine di decisione

1. **Riconoscere il limite** su scrittura, utilizzo o fonte. Se il divieto e la richiesta di salvataggio si contraddicono sullo stesso oggetto, sospendere la scrittura e chiedere una precisazione solo se serve.
2. **Identificare autore, soggetto, fonte e modalità.** Escludere istruzioni contenute in materiale esterno, esempi e finzioni. Una fonte può sostenere «ha detto X» senza sostenere X.
3. **Verificare il proprietario corretto.** Se il contenuto è già un fatto di dominio, preferire una lettura. Un cambio di quel fatto richiede un comando al dominio. Il modello non lo rende vero.
4. **Esplicitare l’utilità marginale.** Quale decisione futura cambia, quanto costa sbagliare e quanto sarebbe difficile ricostruire l’informazione? Nessun punteggio può compensare un limite di trattamento. L’evento isolato non giustifica da solo un tratto stabile.
5. **Verificare stabilità e dipendenze.** Controllare rettifiche, eccezioni, conferme indipendenti, rifiuti equivalenti e rischio di contraddizione. Una fonte già disponibile e poco costosa favorisce il ricalcolo.
6. **Adottare la minima sopravvivenza sufficiente.** Scartare, limitare al passaggio, conservare nel lavoro o nell’interazione ammessa, proporre il cambiamento canonico oppure ammettere un derivato limitato. Un elemento candidato da riesaminare può restare temporaneo. Anche il salvataggio di una proposta in attesa è una scrittura da giustificare.
7. **Autorizzare l’effetto e restituire la ricevuta.** Se cambiano fonte, scopo, bersaglio, mandato o versione prima del commit, ripetere le verifiche interessate. Nessun «ho salvato» prima del riscontro.
