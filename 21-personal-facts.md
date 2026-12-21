# 21 · Dalla frase a un fatto personale senza un catalogo infinito

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Sintesi e decisioni aperte](26-research-decisions.md)


«Ho preso una fotocamera» espone una difficoltà che rimane anche con un modello perfettamente conforme al formato. Prendere può indicare acquisto, prestito o semplice disponibilità. Il verbo non contiene né il prezzo né il modello. La possibilità di capire il testo e la possibilità di aggiornare un inventario hanno requisiti diversi.

## 1. Cinque rappresentazioni dello stesso episodio

| Rappresentazione | Cosa rende facile | Informazione che può perdere |
|---|---|---|
| Frase originale con riferimento al passaggio | Rilettura, contestazione, attribuzione | Ricerca per concetti espressi con parole diverse |
| Nota sintetica | Uso rapido nel dialogo | Dubbi, negazioni e condizioni omesse nella riscrittura |
| Profilo con campi stabili | Accesso compatto ai pochi dati frequenti | Storia dei cambiamenti, più oggetti della stessa classe |
| Episodio e relazioni temporali | Distinzione fra acquisto, prestito, restituzione, proprietario | La risoluzione di identità può fondere due apparecchi |
| Record di dominio | Inventario, importo contabilizzato, registrazione sportiva | Non è adatto a ogni osservazione occasionale |

Una rappresentazione vettoriale aiuta a trovare candidati simili. Non costituisce da sola un nuovo fatto. Due frasi quasi identiche come «ho venduto la mia fotocamera» e «non ho venduto la mia fotocamera» possono essere vicine durante il recupero. Il segno della dichiarazione va ricostruito dalla fonte.

## 2. Origine, precisione e soggetto

[Google LangExtract](https://github.com/google/langextract) offre un esempio pubblico di estrazione ancorata al testo. Nel [risolutore](https://github.com/google/langextract/blob/0c2cd083f42a4ea5a38fdf6b135eca5e405cc271/langextract/resolver.py) si distinguono metodi di allineamento e opzioni per corrispondenze approssimate. L'intervallo restituito permette di ritrovare le parole. Una corrispondenza approssimata non equivale a una citazione esatta. Persino una corrispondenza letterale di “fotocamera” può trovarsi dentro «non ne possiedo una».

Per ogni affermazione separare almeno chi parla, di chi parla, che cosa sostiene, con quale modalità e dentro quale contesto. Un esempio concettuale conserva l'incertezza.

```json
{
  "speaker": "user",
  "subject": "speaker",
  "evidence": "Ho preso una fotocamera",
  "assertion": "reported_acquisition_or_access",
  "object": {"class": "camera", "identity": null},
  "ownership": "unresolved",
  "event_time": null,
  "source_kind": "direct_statement"
}
```

L'esempio descrive un significato candidato. Un servizio applicativo stabilisce visibilità, durata e autorizzazioni. Non si può ottenere il diritto di scrivere scegliendo un valore nel JSON.

| Variazione | Cosa cambia rispetto all'interpretazione superficiale |
|---|---|
| «Ho comprato una fotocamera per mia sorella» | Acquirente e utilizzatore possono divergere |
| «Ne avevo comprata una, poi l'ho restituita» | L'evento storico rimane compatibile con assenza attuale |
| «La seconda è di Marco» | Serve l'insieme ordinato e autorizzato delle due candidate |
| «Sara dice che ne ho comprata una» | Fonte indiretta, distinzione fra narratore e autore dell'affermazione |
| «Se comprassi una fotocamera» | Ipotesi, nessuna acquisizione avvenuta |
| «Ho imparato a cambiare obiettivo» | Abilità circoscritta, nessun livello professionale o bene posseduto |
| «Ricordati che non voglio salvare gli acquisti» | Regola di trattamento, il contenuto immediatamente precedente può essere escluso |

## 3. Aggiornamento, evoluzione e correzione

[Graphiti, servizio](https://github.com/getzep/graphiti/blob/2019b9229f3a7a32ffe1d760da53235dc66ad4f4/graphiti_core/graphiti.py#L730-L905) distingue estrazione e risoluzione dei nodi, rimappatura dei riferimenti ed estrazione delle relazioni. La [manutenzione delle relazioni](https://github.com/getzep/graphiti/blob/2019b9229f3a7a32ffe1d760da53235dc66ad4f4/graphiti_core/utils/maintenance/edge_operations.py#L404-L485) considera candidati di invalidazione separatamente dai collegamenti simili, con controlli sul gruppo. L'[articolo Zep](https://arxiv.org/abs/2501.13956) spiega il quadro temporale. È una strategia possibile quando servono rapporti fra molti oggetti. Una relazione errata introdotta durante la risoluzione può alterare diverse risposte successive.

Confrontare tre casi altrimenti simili.

1. «Mi ero spiegato male, era in prestito». Correzione del significato iniziale. Il vecchio acquisto non deve rimanere una verità storica.
2. «L'ho venduta ieri». Cambiamento reale. Conservare la possibilità che fosse posseduta prima della vendita, se le fonti lo dimostrano.
3. «Non usare questa informazione quando parliamo di lavoro». Cambiamento di finalità. La relazione può restare valida in privato ed essere esclusa dal contesto professionale.

Ogni caso richiede di distinguere quando l'evento vale, quando è stato comunicato e quando è ammesso il riuso. Se ieri la macchina era in prestito e oggi la si acquista, deduplicare soltanto per nome cancella proprio la differenza che interessa.

## 4. Quando spostare il lavoro sulla lettura

La [guida Mem0 OSS v3](https://github.com/mem0ai/mem0/blob/01e71093f862b7a76d83384433f7be3a955da06e/docs/migration/oss-v2-to-v3.mdx#L12-L44) descrive un passaggio dall'estrazione con aggiornamenti e cancellazioni all'aggiunta in un passaggio. L'accumulo conserva versioni e semplifica quella fase di scrittura. Il recupero deve poi distinguere ciò che è recente, ciò che è valido e ciò che è solo una citazione del passato. La gestione esplicita e la cancellazione restano questioni autonome.

Una nota corrente modificabile è più economica da consultare per una semplice preferenza. Una serie di episodi è più trasparente quando il passato è importante. Un grafo diventa interessante quando l'identità di persone, oggetti e relazioni cambia le risposte. Non occorre imporre la stessa soluzione a tutte le informazioni.

Per il confine fra informazione e memoria vedere [22](22-memory-selection.md). Per il trattamento delle copie derivate vedere [24](24-background-consolidation.md).
