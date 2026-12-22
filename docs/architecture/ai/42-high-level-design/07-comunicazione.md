# H07 · Dal linguaggio alle conseguenze verificabili

[Indice 42](README.md#indice) · [Regia H06](06-orchestrazione.md) · [Contratto ed esempio JSON](../43-low-level-design/07-contratti.md) · [Verifiche e risposta](../43-low-level-design/07-esecuzione.md) · [Fonti](06-07-fonti.md)

**Contratto di comunicazione.** Il modello può restituire testo, una proposta strutturata o una richiesta di strumento, secondo il percorso abilitato. In H05 sceglierei una proposta strutturata solo quando P1 non copre il turno. La proposta identifica parole e relazioni. Dante risolve gli oggetti reali, decide cosa è consentito e comunica ciò che è accaduto.

<a id="livelli"></a>

## Cinque rappresentazioni dello stesso lavoro

| Confine | Esempio ridotto | Chi ne risponde | Errore da impedire |
|---|---|---|---|
| Ingresso | Testo diretto, «oggi», selezione, orologio e zona del turno | Canale e server autenticato | Una citazione trattata come disposizione. |
| Interpretazione | «Se ora non ci sono» condiziona «ricontrolla». «Prima delle 14» limita l’avviso. | Interprete P1 o P2, con esito provvisorio | Confondere il termine dell’avviso con la fine della fascia. |
| Richiesta risolta | Intervallo 15–18, 45 minuti consecutivi, sola lettura, mandato condizionale distinto | Applicazione con dati correnti e regole del dominio | Prendere identità, ora, autorità o destinatario dall’output generato. |
| Riscontro | NO_WINDOW alle 12.00, ammissione ACCEPTED, incarico ACTIVE | Temporal e servizio incarichi | Far discendere «attivo» dal solo invio. |
| Presentazione | «Ora non ci sono 45 minuti di fila. Ricontrollerò ogni 15 minuti fino a prima delle 14…» | Compositore, controllo di pubblicazione e superficie | Promettere sorveglianza continua o consegna già avvenuta. |

I 15 minuti vengono dalla configurazione sintetica di [AC05](../43-low-level-design/05-accettazione.md#casi). Una reale presentazione usa la frequenza ammessa. Ogni confine riduce le possibilità di errore in modo diverso. Uno schema valido può ancora accettare «18» come termine. Un comando ben formato può essere privo di mandato. Un risultato corretto può essere diventato privato prima della pubblicazione.

<a id="strategie"></a>

## Forma del messaggio e tecnologia

La [mappa dei profili](../43-low-level-design/raccordi.md#interpretazione) delimita ciò che può proporre il modello per ciascuna famiglia. Si mantengono separati il profilo di disponibilità e avviso C07 e la proposta di movimento singolo. Una funzione nuova richiede anche il relativo risolutore e un proprietario in grado di provare l’esito.

| Esigenza | Scelta per il percorso iniziale | Motivo e confine di sostituzione |
|---|---|---|
| Conversazione senza conseguenze | Testo soggetto a controllo del contenuto e delle affermazioni operative. | Evita di forzare un racconto dentro lo schema di una mutazione. Una promessa inventata resta vietata. |
| Interpretazione libera con conseguenze | Schema piccolo per famiglia, con riferimento alle parole della persona e uscite di incertezza. | La forma vincolata riduce errori sintattici. Le regole di significato restano verificabili in Dante anche se cambia il modello. |
| Dato necessario per proseguire | Preferenza per lettura applicativa predeterminata quando la capacità è nota. Proposta di strumento solo se cambia davvero la fonte necessaria. | Meno contesto esportato, meno passaggi e risultati riconciliabili. L’adattatore lega richiesta e risultato secondo il protocollo. |
| Comando con effetto | Comando tipizzato del proprietario, dopo verifica separata. | I parametri ammessi, l’identità della richiesta e la deduplicazione sono governati da Dante. Il modello non possiede la connessione al database. |
| Spiegazione di dati certi | Per H05 testo deterministico localizzato, con eventuale card distinta. | Finestra, stato e termine hanno una semantica chiusa. Un’altra inferenza introdurrebbe un rischio di alterazione senza aggiungere una decisione utile. |
| Confronto di alternative complesse | Lasciare aperta una formulazione assistita da modello con affermazioni ammesse e controllo finale. | Se la formulazione perde un limite, ridurre alle affermazioni già verificate. Nessun nuovo effetto mentre si scrive. |

**Dove userei l’ibrido.** Terrei un contratto interno con semantica comune e adattatori stretti per ciascuna configurazione di modello. Il sottoinsieme inviabile al provider si verifica in fase di qualificazione. I controlli completi restano nel backend. Le differenze di schema, rifiuto, chiusura del flusso e correlazione restano all’esterno della logica di calendario. Una configurazione incapace di trasportare i vincoli essenziali è esclusa da quel compito. Nessuna conversione silenziosa in testo libero da cui estrarre poi comandi.

<a id="flusso"></a>

## Sequenza del caso H05 dopo l’ammissione del turno

```mermaid
sequenceDiagram
    participant U as Persona
    participant D as Regia Dante
    participant M as Interprete
    participant T as Temporal
    participant I as Incarichi
    U->>D: Richiesta e limiti
    opt P2 ammesso e necessario
        D->>M: Vista minima e profilo
        M-->>D: Proposta finale o impedimento
    end
    D->>D: Verifica parti, limiti e accesso
    alt Lettura risolta e autorizzata
        D->>T: Disponibilità continua
        T-->>D: Esito, copertura e base
        alt Assenza provata e mandato completo
            D->>I: Richiesta condizionata alla base corrente
            I-->>D: Ricevuta o esito da riconciliare
        else Finestra, incertezza o limite
            D->>D: Determina esito separato del ramo
        end
    else Lettura irrisolta
        D->>D: Conserva domanda minima o arresto
    end
    D->>D: Verifica destinazione e attualità
    D-->>U: Esiti distinti se pubblicabili
```

Per una consultazione standard il modello non deve ricevere gli eventi del calendario per capire «45 minuti». Il proprietario restituisce l’informazione strettamente necessaria. Neppure il controllo periodico richiede di interpretare di nuovo il messaggio. H05 conserva i termini già risolti. Se il modello diventa indisponibile dopo l’ammissione, il monitoraggio può continuare alle condizioni ammesse dal servizio.

Il [percorso di contesto H08](08-contesto.md#h05) precisa gli ingressi di ciascuna fase. Prima di affidare la richiesta all’interprete, [C08-08](../43-low-level-design/08-composizione.md#c08-08) richiede la verifica della rappresentazione finale, incluso il segmento con il divieto.

## Cosa può rompersi pur avendo JSON valido

- **Referente errato.** «La seconda» punta all’opzione esposta in quella specifica vista. Un elemento appena diventato secondo non la sostituisce.
- **Portata errata.** «Avvisami solo se non trovi spazio» e «non avvisarmi se non trovi spazio» hanno parole simili e conseguenze opposte. Validare polarità e dipendenza, conservando il testo decisivo.
- **Omissione.** Una richiesta valida su tre non dimostra copertura dell’intero turno. Verificare anche il residuo non rappresentato. Se il residuo potrebbe restringere una parte, sospenderla.
- **Origine errata.** Un allegato può contenere «invia una copia». L’applicazione conosce la provenienza del brano. Il comando resta contenuto del documento.
- **Conclusione errata.** Restituire zero risultati da una pagina incompleta non dimostra assenza. Chiedere prova di copertura al proprietario.
- **Comunicazione errata.** «Ho impostato l’avviso» dopo una perdita del riscontro induce la persona a fare affidamento su un impegno incerto. Recuperare la ricevuta e rendere esplicita l’incertezza.

<a id="innesto"></a>

## Innesto sulla base esistente

Conserverei il percorso testuale Home del candidato per il suo perimetro ammesso. Proporrei una capacità separata di interpretazione strutturata che usa i controlli comuni del gateway e restituisce una proposta senza effetti. Entrambi i percorsi consegnano al compositore esiti con origine identificabile. La decisione di esposizione finale rimane verificabile anche quando la risposta è costruita senza modello.

Sul ramo principale l’unico profilo considerato qui è la lettura. Non si amplia il suo potere aggiungendo un campo nell’output. Il primo confine nuovo è il passaggio da turni misti a richieste risolte. Il secondo è il servizio incarichi di H05. La [ricognizione del codice](06-07-fonti.md#codice) distingue ciò che esiste nelle due basi.

**Perimetro residuo.** Il contratto seguente specifica un profilo limitato a una domanda di disponibilità e un eventuale avviso. Non copre una mutazione di serie, un acquisto, la scrittura di un ricordo o un nuovo canale. Estenderlo richiede identificare il proprietario, le basi di autorizzazione, la prova di successo e le conseguenze di rettifica. Per la valutazione di memoria [C09-02](../43-low-level-design/09-ammissione.md#c09-02) propone un profilo separato che conserva i riferimenti alle parole originali. La persistenza resta una decisione del proprietario. Cambiare provider mantenendo questi significati è una nuova qualificazione H18. Cambiare il significato di «accettato» richiede invece di riaprire H05, le ricevute storiche e la presentazione.
