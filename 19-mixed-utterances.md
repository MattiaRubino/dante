# 19 · Una frase, più significati, anche nessuna richiesta

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Sintesi e decisioni aperte](26-research-decisions.md)


Il [capitolo 18](18-structured-communication.md) distingue formati, validazione e servizi. Qui seguiamo il passaggio precedente. Prima di scegliere uno strumento occorre capire **che cosa il parlante sta facendo con le parole**. Un desiderio, un vincolo e un racconto possono convivere nello stesso turno. Anche una descrizione ricca può richiedere soltanto una risposta sociale.

## 1. Seguire la stessa frase in contesti diversi

Esempio sintetico ricorrente. «Oggi mi piacerebbe nuotare, pranzo a mezzogiorno e ho preso una fotocamera». La variante è costruita per il dossier. Non rappresenta dati del proprietario, una traccia reale o il risultato di una chiamata.

| Turno precedente | Lettura plausibile | Minima informazione necessaria | Cosa eccederebbe la richiesta |
|---|---|---|---|
| «Come va la giornata?» | Racconto, possibile invito a conversare | Il turno stesso | Scandagliare l'agenda o creare una voce di spesa |
| «Ti cerco uno spazio per fare sport. Quali vincoli hai?» | Risposta a un lavoro di pianificazione già aperto | Giorno locale, sport, pranzo, eventuale durata concordata, disponibilità autorizzata | Mandare al calendario il dettaglio dell'acquisto |
| «Quale attrezzatura potrai portare alla lezione?» | La fotocamera è probabilmente il centro del messaggio | Capire se l'apparecchio sarà disponibile | Dedurre proprietà duratura, abilità o interesse professionale |
| «Copia il testo seguente nel mio diario» | Il messaggio intero è il contenuto dell'operazione | Destinazione del diario e testo fedele | Eseguire i comandi eventualmente citati nel testo |
| «Quali informazioni estrarresti da questa frase inventata?» | Analisi di un esempio | La frase e lo scopo didattico | Attribuire al parlante qualsiasi fatto dell'esempio |

Una classificazione globale come “sport” perde le altre componenti. Spezzare meccanicamente sulla congiunzione perde i legami. «Nuoto e pranzo con Sara» non dice inequivocabilmente che Sara sia presente a entrambi. «Non nuoto e non pranzo prima delle dodici» richiede di assegnare la negazione e il limite temporale. «Ho preso una fotocamera e una custodia per mia sorella» lascia aperto a quale oggetto si applichi il destinatario.

## 2. Cosa isolano gli studi

[GL-GIN, ACL 2021](https://aclanthology.org/2021.acl-long.15/) studia il riconoscimento congiunto di più intenti e l'assegnazione dei parametri. Il grafo locale collega i parametri, quello globale fa interagire intenti e parametri. È utile quando più operazioni hanno valori dello stesso tipo. In «porta nuoto alle 18 e anticipa cena alle 19» trovare due ore è facile. Invertirne i destinatari produce due operazioni plausibili e sbagliate. Il lavoro riguarda domini etichettati. Non risolve la decisione di conservare una biografia.

[BlendX, LREC-COLING 2024](https://aclanthology.org/2024.lrec-main.218/) mette in discussione la semplicità delle frasi create concatenando richieste. Studia formulazioni fuse e controlla anche lunghezza, congiunzioni e pronomi. Una conseguenza pratica è distinguere «sposta la visita e cancella la riunione» da «quella di ieri invece lasciala, l'altra falla dopo». Nel secondo caso la soluzione dipende dagli oggetti mostrati prima. La fluidità di una parafrasi non garantisce di aver conservato i riferimenti.

[Knowing but Not Showing](https://arxiv.org/abs/2605.25284), preprint, separa il riconoscimento dell'ambiguità dalla domanda effettivamente posta. Nei compiti di risposta studiati, ulteriore contesto può rendere meno frequenti i chiarimenti. Un sistema che recupera più dati può quindi sembrare più sicuro pur avendo scelto il referente errato. Il risultato riguarda domande e risposte, non una misura degli errori di calendario.

[π-Bench](https://arxiv.org/abs/2605.14678), preprint, considera 100 compiti su cinque profili con intenzioni latenti, dipendenze e continuità fra sessioni. Distingue completamento e proattività. Intuire che potrebbe essere utile preparare lo zaino è una capacità diversa dall'avere il permesso di acquistare attrezzatura. L'intenzione nascosta di un benchmark è definita dagli autori. Nella vita reale spesso resta sconosciuta.

## 3. Quattro famiglie di interpretazione da mantenere distinte

| Approccio | Prodotto intermedio | Dove è prezioso | Punto debole |
|---|---|---|---|
| Classificazione multipla e parametri | Etichette e intervalli di testo | Operazioni ripetitive con vocabolario stabile | Nuovi concetti e rapporti fra frasi lontane |
| Riscrittura in richieste autonome | Più frasi complete con riferimenti risolti | Ricerca o pianificazione indipendente | Può inventare soggetti, trasformare un desiderio in ordine o duplicare una condizione |
| Aggiornamento dello stato | Comandi incrementali su una proposta esistente | Correzioni, annullamenti, «la seconda» | Uno stato iniziale sbagliato trascina l'errore |
| Generazione di una struttura con riferimenti | Affermazioni, relazioni, alternative e condizioni | Richieste miste e motivazioni verificabili | Costi di rappresentazione e tentazione di riempire campi ignoti |

Le famiglie si combinano. Per «cercami posto dopo pranzo e prenota solo se è gratis», la ricerca può partire se consentita. Il prezzo governa la prenotazione, non la ricerca. Separando le frasi si deve conservare il collegamento. “Gratis” ignoto lascia in sospeso la prenotazione. Il resto della conversazione può continuare.

## 4. Come scegliere la domanda successiva

Una domanda ha valore quando la risposta modifica il prossimo passo. Se servono solo alternative, si possono distinguere due ipotesi e mostrarle senza fissarne una. Se manca la durata per stabilire se uno spazio è sufficiente, chiedere «Quanto tempo vuoi dedicargli?» può sbloccare il lavoro. Chiedere marca della fotocamera, prezzo e proprietario durante la pianificazione sportiva aumenta l'attrito e raccoglie dati estranei.

La stessa incognita cambia peso. Il significato di «preso» è irrilevante per il pranzo, importante per l'inventario e insufficiente per la contabilità. La forma più informativa può essere una risposta parziale con una sola domanda. Se due attività sono candidate, conviene identificarle attraverso dettagli già visibili e consentiti. Se il messaggio è un racconto, anche una semplice risposta colloquiale è un esito completo.

Proseguire con [il viaggio dei messaggi](20-model-service-protocols.md) e [l'identità dei fatti](21-personal-facts.md).
