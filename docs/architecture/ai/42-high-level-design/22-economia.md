# H22 · Costi, quote e profili di servizio

[Indice 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b13c) · [Contratti](../43-low-level-design/22-risorse.md) · [Fonti](19-22-evidenze.md#h22) · [Scenari](../43-low-level-design/19-22-accettazione.md#ac22) · [Revisione](../43-low-level-design/19-22-revisione.md#insieme)

**22 dicembre 2026 · Disegno.** Tenere una sola configurazione interna iniziale, versionata per attività. Prevedere futuri profili differenziati come richiesto nel [41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#profili-servizio), senza fissare piani, prezzi, quantità incluse o provider. L’utente deve poter distinguere cosa può fare Dante, quale livello di approfondimento è disponibile e cosa è già stato impegnato.

## Perché il costo del messaggio da solo inganna

Attribuire le [spese dei rami](../43-low-level-design/cicli-automazioni.md#limiti) alla causa comune, compresi gli avvii differiti. La vista aggregata usa le medesime riserve del registro economico. Il passaggio di giorno non rinnova il massimo dell’incarico.

Una frase può produrre una risposta nativa, due chiamate per interpretazione e correzione, una verifica di disponibilità e un monitoraggio per un mese. Un abbonamento alla chat, la quota tecnica del provider e le risorse che Dante decide di destinare al lavoro rispondono a domande diverse. Per ogni incarico distinguere quattro conti.

| Misura | Domanda | Decisione che può influenzare |
|---|---|---|
| Consumo fisico | Quanto lavoro resta possibile su CPU, GPU, database e code entro la scadenza? | Parallelismo, durata, rinvio e attesa di H21. |
| Spesa esterna | Quale esposizione massima assumiamo e quali importi sono attestati, provvisori o ignoti? | Ammissione, riconciliazione e prevenzione di nuove spese incompatibili. |
| Allocazione interna | Quale porzione del servizio di Dante può usare questa attività, questo account o questa finestra? | Qualità ulteriore, frequenza e profondità ammissibili. |
| Eventuale consumo commerciale | Quale unità la persona ha diritto di usare secondo una regola di prodotto adottata? | Solo se e quando esiste un’offerta. La politica deve definire errori, tentativi e rimborsi. |

Una stessa operazione può richiedere capacità e incidere contemporaneamente su più tetti. Il costo economico totale si ricava dai movimenti elementari, senza sommare di nuovo i totali per account, squadra, provider o famiglia.

## Da dove partire in Dante

Il [candidato Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L460-L469) documenta un limite interno cumulativo di 10 USD sul registro, 0,10 USD per turno, un turno in corso per chat e al massimo due per account nel percorso descritto. [Il codice](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/ledger.py#L75-L82) acquisisce un lock globale e confronta la somma di `Turn.charge` con il limite. È una base semplice per un laboratorio con budget chiuso. Non rappresenta il credito effettivo presso il fornitore né un abbonamento personale.

Terrei la distinzione fra tentativo ed esito, la riserva prima della rete, il blocco sull’incertezza e la prova tariffaria. Per condivisione reale e lavoro durevole, proporrei un responsabile comune delle risorse che conosca anche lavori originati fuori dalla chat. Il passaggio è per famiglia, con un solo punto di ammissione onerosa. I [contratti di risorsa](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/contracts/resource.py#L11-L31) descrivono già certezza, ammissione e regolazione parziale del consumo. C22 esplicita ciò che serve per sopravvivere al processo.

I [limiti di servizio](../43-low-level-design/22-risorse.md#c22-02) possono aggregare più percorsi verso la stessa risorsa. Tenere separati frequenza sostenuta, picco, finestra mobile e saldo monetario. Un invio escluso con prova libera la relativa quota. Una rettifica del prezzo mantiene le misure tecniche. Per chiudere un'esposizione oltre termine servono una [decisione attribuibile](../43-low-level-design/22-risorse.md#c22-06) e la verifica dello stato corrente.

## Come rendere Dante più capace senza cambiare i diritti

| Attività concordata | Garanzia minima | Cosa può modulare un profilo più ricco |
|---|---|---|
| Conversazione semplice | Risposta utile nel perimetro ammesso e senza attese non necessarie | Concorrenza, latenza obiettivo e accesso a configurazioni più costose quando migliorano l’esito. |
| Comprensione complessa | Conservare clausole, negazioni, soggetti e fonti determinanti | Seconda analisi qualificata, confronto tra interpretazioni o contesto ulteriore consentito. |
| Operazione sul calendario | Autorità, versione, condizioni e prova di esito | Simulazioni supplementari prima della scelta. Mai ridurre il controllo finale. |
| Pianificazione articolata | Fattibilità e chiarezza della garanzia fornita | Tempo solver, ampiezza della ricerca, soluzioni confrontate e prova di ottimalità quando sostenibile. |
| Analisi personale periodica | Basi attuali, confronto sensato e incertezza esplicita | Frequenza, profondità e verifiche aggiuntive entro scopo e limiti. |
| Elaborazioni in background | Nessuna interferenza oltre il budget assegnato | Quota di manutenzione e consolidamento differibile. |
| Notifiche temporali | Promessa ammessa, termine e canale rispettati | Più incarichi ammissibili se esiste capacità. La soglia di disturbo resta sotto il controllo della persona. |
| Eventuali documenti | Completezza dichiarata, provenienza e privacy | Dimensioni e complessità delle elaborazioni già ammesse. Nessuna attivazione automatica dell’upload. |

**Esempio.** Un profilo consente di valutare due programmi, l’altro dieci. Se la richiesta è «trova un programma praticabile», entrambi possono dare un risultato valido. Se è «dimostra che non esiste un modo per evitare lo spostamento», il primo potrebbe rispondere soltanto «non ho dimostrato che sia indispensabile». Il secondo deve comunque produrre una prova idonea. Pagare di più non modifica la logica della necessità.

## Costo del risultato e scelta fra server e API

Usare contemporaneamente spesa per tentativo, costo per risultato utile, capacità occupata, scarto di qualità e rispetto del termine. Il [laboratorio H18](18-modelli.md) ha già mostrato che totale conforme uguale può nascondere categorie di errore differenti e tempi peggiori nella coda della distribuzione. L’obiettivo è ridurre il costo del risultato qualificato per famiglia a parità di vincoli. Scartare prima alternative che falliscono un requisito essenziale.

Per confrontare capacità propria e API usare una medesima finestra e unità funzionale. Includere il costo incrementale della GPU, disponibilità a riposo, manutenzione, energia, sostituzione, eventuali limiti di capacità e chiamate esterne residue. Il server che sarebbe necessario comunque per il calendario è comune ai due casi. Tenerlo nel costo completo di Dante, evitando di attribuirlo due volte alla sola scelta AI.

**Scenario di sensibilità, senza preventivi.** Se la capacità locale aggiuntiva costasse 120 unità monetarie al mese, un risultato remoto equivalente 0,012 e uno locale 0,002 variabili, il pareggio lineare sarebbe 12.000 risultati al mese. Se il 20% richiedesse anche una seconda analisi remota allo stesso costo, il costo marginale ibrido diventerebbe 0,0044 e il pareggio salirebbe a circa 15.790 risultati. Vale solo se qualità, privacy, latenza e volumi sostenibili coincidono, senza salti di capacità e con costi realmente incrementali. Se il differenziale è nullo o negativo non esiste pareggio positivo dovuto al volume.

## Quali infrastrutture rimangono opzionali

Per ora userei PostgreSQL per movimenti e limiti condivisi quando il requisito durevole si attiva, adapter nativi per le misure e dashboard per famiglia con dati minimizzati. LiteLLM è interessante per funzioni trasversali del proxy, OpenMeter per aggregazioni e un eventuale sistema di fatturazione per uso commerciale. Nessuno dei tre sostituisce la decisione sincrona su un'uscita potenzialmente onerosa. Evitare due componenti che ritengano entrambi disponibile la stessa riserva.

[Contratti C22](../43-low-level-design/22-risorse.md) e [ricerca](19-22-evidenze.md#h22) separano le scelte già sostenute dai dati dai parametri da qualificare. La politica iniziale non richiede una decisione commerciale del titolare.
