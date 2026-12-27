# 45.7 · Quando due cose sono la stessa cosa

[Precedente](06-rappresentazione.md) · [Contratti K27–30](../46-personal-knowledge-lld/08-identita.md) · [Tempo](08-tempo.md)

## Quattro domande indipendenti

«Ho usato la Canon di Luca nel corso di fotografia». Posso riconoscere il marchio, lasciare aperto quale esemplare fosse, conoscere il corso e ignorare quale Luca. Posso sapere che la persona ha usato una fotocamera anche senza conoscere il proprietario. La conoscenza ammessa è la parte per cui soggetto, relazione e scopo sono sufficienti. L’intero messaggio non diventa una scheda su Luca.

| Domanda | Prova utile | Errore che evita |
|---|---|---|
| A chi si riferisce? | Associazione esplicita al soggetto e ruolo nell’episodio | Chi scrive per un familiare non ne acquisisce i risultati |
| Quale cosa? | Riferimento nativo, relazione controllata tra due identità | Due copie dello stesso libro rimangono distinguibili |
| Quale episodio? | Legame di esecuzione o correzione della stessa radice | Leggere lo stesso libro due volte conta due episodi |
| Quale proposizione? | Predicato, periodo, qualificatori, base e dipendenze | «Mia» e «a mia disposizione» possono divergere |

Il [modello logico storico](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/logical-model/slices/identity-reference-v1.md#L456-L515) prevede riconciliazioni revocabili e attribuzioni irrisolte dopo una separazione. [Person](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/person.md) e [Subject](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/domain/concepts/subject.md) guidano la distinzione tra individuo e soggetto. Il modello concettuale non prova che esista già un archivio operativo generale. Nel primo rilascio riusare i riferimenti dei produttori. Introdurre una relazione durevole solo quando un caso autorizzato deve ritrovarla tra operazioni diverse.

## Quali collegamenti servono

Nel [perimetro esercitato](../../../workstreams/44-implementation-plan/registro.md#fonti-identita) un titolo con le stesse lettere e gli stessi accenti conserva il proprio significato indipendentemente dalla codifica Unicode. Una ricerca più larga può proporre candidati, ma non autorizza un’attribuzione. La scelta puntuale rimane legata alla singola menzione. Un collegamento fra viste non assegna la proprietà di un bene e non moltiplica gli episodi.

| Relazione | Direzione e limiti | Impiego |
|---|---|---|
| Alias | Etichetta verso referente entro lingua, ambito e periodo. Omonimia possibile | Ricerca e presentazione |
| Stesso referente accettato | Simmetrica entro il tipo e il perimetro di risoluzione. Compatibilità dell’intero insieme obbligatoria | Vista unificata reversibile |
| Menziona, riguarda, partecipa | Ruolo direzionale e databile | Contesto. Nessun trasferimento automatico di proprietà |
| Esemplare di, parte di, prerequisito | Relazioni diverse con regole proprie | Navigazione. Un corso completato non certifica ogni abilità associata |
| Prodotto da, corretto da, copia di | Provenienza causale | Esclusione dei doppi conteggi e ritiro |
| Distinti per decisione | Coppia simmetrica con base e versione | Veto su una riunione anche indiretta |

Una serie, un’occorrenza, una sessione e una valutazione restano oggetti distinti. Un Percorso può includere una stessa attività due volte. Un record può sostenere due affermazioni con periodi diversi. Il grafo logico va quindi attraversato con percorsi dichiarati per domanda. Una ricerca indiscriminata dei vicini produrrebbe effetti privi di fondamento. Partire da chiavi e relazioni PostgreSQL. Considerare un indice specializzato solo dopo aver misurato latenza, cardinalità, costo di invalidazione e possibilità di applicare i permessi prima dei risultati.

## Confronto delle alternative

* [Contatti Apple](https://support.apple.com/guide/iphone/merge-or-hide-duplicate-contacts-iph2ab28320d/ios) separa la vista collegata dalle schede sorgenti e documenta la propagazione di alcune modifiche. Riprendere la prima proprietà. In Dante ogni modifica a una fonte passa dal relativo comando nativo. Una correzione del nome mostrato non modifica tutte le fonti.
* [OpenRefine](https://openrefine.org/docs/manual/reconciling) distingue candidati, punteggi e giudizio. Il suo [confronto dei metodi](https://openrefine.org/docs/technical-reference/clustering-in-depth) documenta collisioni dovute anche alla normalizzazione degli accenti. Utilizzare indizi imperfetti per recuperare alternative. Non confrontare punteggi prodotti da servizi diversi come se avessero la stessa scala.
* [Splink](https://moj-analytical-services.github.io/splink/) offre collegamento probabilistico su più campi con frequenze e confronti approssimati. Rivalutarlo per grandi importazioni con etichette affidabili, falsi positivi misurabili e attributi indipendenti sufficienti. Nei piccoli archivi personali nome, soprannome e titolo copiato spesso discendono dallo stesso testo.
* [SKOS](https://www.w3.org/TR/skos-reference/) è utile per corrispondenze tra vocabolari. La vicinanza tra concetti non si concatena come un’identità. Una corrispondenza tra categorie di due strumenti non unifica automaticamente le loro righe.

## Quanto chiedere alla persona

La verifica dei legami residui dopo una rettifica è interna e silenziosa. Dante conserva i collegamenti ancora validi. Non chiede alla persona di suddividere le registrazioni e non presenta risultati tecnici in chat o nel Profilo. Questa verifica è distinta dalla scelta dell’oggetto di una richiesta ambigua.

Se la domanda riguarda il tempo totale delle sessioni già attribuite, l’omonimia del docente è irrilevante. Se riguarda quale attrezzatura portare, presentare al massimo gli elementi distinguibili e pertinenti o chiedere «Quale fotocamera intendi?». Consentire «solo questa volta», «sono distinte» e «decido dopo». Una decisione puntuale non diventa un alias globale. Se una fonte è privata o non più disponibile, non rivelarne nome, presenza o quantità tramite la domanda.
