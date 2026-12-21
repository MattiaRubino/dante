# 20 · Cosa viaggia fra modello, applicazione e servizio

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Sintesi e decisioni aperte](26-research-decisions.md)


Quattro livelli possono usare linguaggi diversi nella stessa operazione. Il modello genera una sequenza. Un adattatore la trasforma in messaggi. Un servizio accetta una richiesta tipizzata. L'interfaccia riceve un esito, eventualmente accompagnato da testo. Vedere JSON nella rete non identifica la grammatica del modello, il formato di archiviazione o la forma migliore per il contenuto.

## 1. Contratti pubblici confrontati

| Fonte primaria | Unità scambiata | Collegamento e responsabilità |
|---|---|---|
| [OpenAI Responses](https://developers.openai.com/api/docs/guides/function-calling) | La sequenza di uscita può includere zero o più elementi `function_call`. Per le funzioni il campo `arguments` è una stringa JSON | Il chiamante restituisce `function_call_output` con il relativo `call_id`. Il nome non identifica una singola invocazione |
| [Claude Messages](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) e [ritorno degli strumenti](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) | Blocchi di testo e `tool_use` con oggetto `input`. Per strumenti client il ritorno è `tool_result` | Il risultato richiama `tool_use_id`. Sono possibili contenuti non testuali e indicazione di errore. Gli strumenti eseguiti dal fornitore seguono un percorso distinto |
| [Qwen-Agent, variante Nous](https://github.com/QwenLM/Qwen-Agent/blob/31a4d36d123688581a9e9744427272b33ce940e0/qwen_agent/llm/fncall_prompts/nous_fncall_prompt.py#L128-L198) | Chiamate delimitate da tag nel testo, contenuto strutturato, gestione delle emissioni parziali | Il parser deve distinguere blocchi incompleti e delimitatori fuori posto. Il [ciclo dell'agente](https://github.com/QwenLM/Qwen-Agent/blob/31a4d36d123688581a9e9744427272b33ce940e0/qwen_agent/agents/fncall_agent.py#L77-L108) rileva e invoca strumenti entro un limite di chiamate |
| [MCP, revisione 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) | Un risultato può contenere blocchi `content` e un valore `structuredContent` compatibile con lo schema di uscita dichiarato | Il server costruisce il risultato. La conformità della generazione del modello è un'altra verifica. Distinguere errore di protocollo ed errore operativo |
| [Notion, server MCP ospitato](https://www.notion.com/en-gb/blog/notions-hosted-mcp-server-an-inside-look) | Markdown esteso per il contenuto delle pagine dentro un protocollo strutturato | Riduce l'attrito della navigazione fra blocchi gerarchici. Il formato delle pagine non descrive quello di permessi, identificatori o ricevute |

### Il caso Notion cambia la domanda

Notion racconta di aver inizialmente preferito JSON per la ricchezza dei blocchi, poi di aver ripreso Markdown con estensioni dedicate nel server MCP remoto. Per navigare una gerarchia di figli, una struttura molto fedele al database può costringere un agente a molte richieste. Una pagina lineare con marcatori può essere più leggibile e compatta. L'azienda riferisce vantaggi nei propri casi comuni. Il confronto non basta a quantificare il beneficio in un calendario.

Per una lezione intera, il modello può leggere un programma in Markdown. Per sapere se una lezione entra in uno spazio, convengono estremi, zona, durata e copertura. Per selezionare la seconda fra tre alternative basta un riferimento alla lista giusta. Tradurre tutto in paragrafi perde precisione. Tradurre ogni frase in decine di proprietà perde economia e può produrre falsa precisione.

[Shopify Sidekick](https://shopify.engineering/building-production-ready-agentic-systems) affronta un problema complementare. Con molti strumenti simili aumenta l'interferenza fra istruzioni. Il servizio può restituire indicazioni pertinenti al passo, differenziate per pagina e capacità. Il vantaggio è ridurre il contesto permanente. Il costo è una nuova dipendenza dal risultato precedente. Una descrizione proveniente da un documento dell'utente resta contenuto, anche quando compare accanto alle istruzioni del servizio.

## 2. Un viaggio esemplificativo con due risultati

Ricostruzione sintetica indipendente dal fornitore. «Dimmi quando posso nuotare oggi per 40 minuti prima del pranzo delle 12 e ricordami quale fotocamera ho acquistato». Qui “ricordami quale” significa consultare, non scrivere né impostare un promemoria. L'identità proviene dalla sessione. Il giorno viene risolto nel fuso effettivo. Il testo seguente è una notazione didattica per due richieste logiche.

```json
[
  {"id":"a","operation":"calendar.free_busy","window":"today_before_12","duration_minutes":40},
  {"id":"b","operation":"memory.lookup","subject":"current_user","relation":"camera_purchase"}
]
```

Il destinatario di A non ha bisogno del dettaglio fotografico. B non ha bisogno dei titoli in calendario. L'operazione A può essere scomposta ulteriormente in lettura degli intervalli e calcolo locale. Il servizio B può restituire una dichiarazione priva di marca.

```json
[
  {"reply_to":"b","status":"partial","evidence":"purchase_reported","model":null},
  {"reply_to":"a","status":"ok","coverage":"complete","free":[["10:20","11:10"]]}
]
```

Per brevità gli orari appartengono allo stesso giorno locale già risolto, in un esempio precedente alle 10. Un intervallo di 50 minuti copre la durata richiesta ma non dimostra che basti anche per lo spostamento. Si potrebbe rispondere «Hai 50 minuti liberi dalle 10:20 alle 11:10. Risulta che hai acquistato una fotocamera, ma manca il modello». Nessuna voce creata. Nessuna nuova preferenza personale.

Se invece la richiesta fosse «scegli l'orario e poi mandalo a Luca», il secondo passo dipenderebbe dal primo, dalla scelta del destinatario e dall'autorizzazione all'invio. Il parallelismo è una proprietà delle dipendenze, non del numero di funzioni citate nella frase.

## 3. Che garanzia dà il formato

| Livello | Garanzia ottenibile | Controesempio residuo |
|---|---|---|
| Delimitazione e trasporto | Un messaggio completo è arrivato | L'ordine di due risposte è invertito |
| Sintassi e schema | Tipi, campi ammessi, valori enumerati nei limiti del provider | Le 12 sono state associate al nuoto |
| Fonte e interpretazione | Il valore è rintracciabile e attribuito al soggetto corretto | Era un esempio o un vincolo scaduto |
| Regole applicative | L'operazione è disponibile per quel soggetto e stato | L'utente ha chiesto solo una simulazione |
| Conferma e applicazione | È stata approvata una modifica identificabile | Un altro dispositivo ha cambiato l'oggetto |
| Ricevuta e rilettura | Il servizio documenta l'effetto alla revisione indicata | Un cambiamento successivo può averlo già superato |

Per i meccanismi di generazione vincolata vedere [18, sezioni 4–6](18-structured-communication.md). Un campo richiesto di cui non si conosce il valore ha bisogno di una rappresentazione dell'assenza o di un percorso di chiarimento. Un oggetto parziale durante la generazione può alimentare un'anteprima, ma non basta per impegnare un servizio. Un identificativo di ritorno lega una risposta alla chiamata. La deduplicazione dell'effetto richiede garanzie proprie del servizio.

[Codice comparato](23-open-source-traces.md) · [Casi di incoerenza](25-cross-system-consistency.md)
