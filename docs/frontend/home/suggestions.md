# DANTE · Suggerimenti nella Home

**Decisione di prodotto del 23 dicembre 2026 · candidato B12.** Contratto dei riquadri [Orientation](temporal-experience-architecture.md) e della relativa voce nelle impostazioni. [Architettura H14](../../architecture/ai/42-high-level-design/14-proattivita.md) · [Specifiche C14](../../architecture/ai/43-low-level-design/14-contatto.md) · [Evidenza e limiti](../../workstreams/44-implementation-plan/registro.md#esito-b12).

<a id="superfici"></a>

## Dove appare ogni contenuto

| Situazione | Superficie | Risultato |
|---|---|---|
| Chiedi «Come posso organizzare il corso?» | [Chat](chat.md) | Dante risponde alla richiesta nel turno corrente. La domanda da sola termina con la risposta. |
| Chiedi un avviso e confermi un monitoraggio supportato | [Notifiche](../app-shell/notifications.md) | Il servizio gestisce il mandato, le sue scadenze e la pubblicazione richiesta. Anche una ricevuta di spostamento esplicitamente richiesta appartiene a questo canale. |
| Una fonte consentita segnala un concerto o una curiosità pertinente | **Per te** | Informazione consultabile direttamente nella Home. Aprirla non iscrive la persona a un evento. |
| Una verifica trova due giornate adatte per finire un corso | **In evidenza** | Proposta concreta, con motivo, finestre, fuso e termine. Leggerla non modifica il calendario. |

Un promemoria richiesto rimane sul percorso del servizio competente. Questi riquadri non introducono un servizio generale di promemoria. Nessuna iniziativa facoltativa scrive in chat, aumenta il contatore della campanella o autorizza un invio esterno. **Ora e prossimo** mantiene il suo compito.

## Consultazione

La [Home](../../../apps/web/src/features/home/ui/orientation/orientation.tsx) sostituisce i due esempi fissi. [Le schede](../../../apps/web/src/features/home/ui/orientation/suggestions.tsx) mostrano il contenuto nel riquadro stesso. In assenza di risultati compare lo stato vuoto, senza riempitivi. La scheda è raggiungibile da tastiera. Se ci sono più voci, le frecce permettono di scorrere in entrambi i sensi. In **Per te** lo scorrimento è anche automatico, inizialmente ogni **10 secondi**. Si arresta durante la lettura, con puntatore o focus sulla scheda, nel dettaglio, a pagina nascosta e con movimento ridotto. In evidenza mantiene il controllo manuale.

La Home richiede i dati ammessi alla visita. Prima di mostrare il dettaglio verifica ancora la stessa revisione. Cambiando scheda rilegge l’elenco. Alla scadenza chiede lo stato aggiornato. Un errore di rilettura rende indisponibile la proposta. Escape o Chiudi lasciano invariate le scelte.

| Comando nel dettaglio | Effetto |
|---|---|
| Più tardi | Scegli data e ora nel fuso indicato. Servono un istante futuro e univoco e un termine anteriore alla scadenza. La voce potrà riapparire dopo una nuova verifica. Nessun nuovo avviso. |
| Scarta | Sopprime quell’occasione, incluse copie equivalenti dello stesso oggetto e periodo. Non cambia l’interesse per il tema. |
| Non suggerire questo tema | Ferma le iniziative facoltative del tema anche per le visite successive su altri dispositivi. Le attività e gli incarichi confermati restano indipendenti. |

<a id="impostazioni"></a>

## Account → Impostazioni → Suggerimenti

La [sezione account](../../../apps/web/src/features/access/ui/suggestion-settings.tsx) distingue **Eventi e curiosità** e **Corsi**. Le autorizzazioni sono spente all’inizio. Per riattivare un tema scegli di nuovo le origini desiderate. Riattivare un tema conserva gli scarti individuali. Si possono selezionare solo le origini consentite dalla configurazione del servizio.

| Scelta | Cosa permette |
|---|---|
| Quando apro la Home | Valutare ciò che è utile alla visita, senza obbligo di ricostruire il tempo trascorso fra due accessi. |
| Quando cambia l’agenda | Preparare una proposta in anticipo se l’host comunica un cambiamento autorizzato. La presentazione richiede ancora una verifica. |
| Cerca opportunità nelle fonti consentite | Valutare le opportunità di fonti abilitate dal servizio. La facoltà di cercare non comprende il permesso di contattare terzi. |

Le scelte di tema vengono salvate sull’account in PostgreSQL con controllo di versione. La sola apertura delle impostazioni legge i permessi senza produrre schede. L’opzione **Scorrimento automatico in Per te** e l’intervallo in secondi sono preferenze di presentazione del browser corrente, separate per account. Per applicare la modifica usare Salva. Disattivare lo scorrimento mantiene le frecce. Cambiare l’intervallo non modifica i controlli concordati del calendario ogni 15 minuti.

<a id="servizio"></a>

## Contratto di servizio e disponibilità

Il [client](../../../apps/web/src/platform/api/web-suggestions-remote.ts) usa le [operazioni private](../../../apps/backend/src/dante/modules/watches/api.py) sotto `/api/v1/suggestions`. `preferences` legge la configurazione, `topic` aggiorna le origini sulla revisione vista, `visit` rivaluta la presenza e `respond` applica rinvio o scarto. Identità e destinatario provengono dal contesto autenticato. Le schede restano separate dal registro delle notifiche lette.

Il [servizio](../../../apps/backend/src/dante/modules/watches/suggestions.py) richiede autorità locale indipendente e fonti attestate. [Il catalogo](../../../apps/backend/src/dante/modules/watches/opportunities.py) riceve opportunità informative già qualificate dalla fonte. Per i corsi il profilo attuale verifica due sedute da 60 minuti attivi e 10 minuti di preparazione ciascuna. Le occupazioni personali sono rilette prima della presentazione. Se cambia l’orario effettivo in una delle finestre, cambia la versione della stessa scheda. Una risposta alla versione precedente viene respinta. Una revisione tecnica a orario invariato mantiene la versione. Il pannello non accetta itinerari che richiedono sedi non verificabili. Il [registro di attenzione](../../database/dictionary/tables/attention_entry.json) conserva riferimenti, versioni e controlli, senza archiviare il testo delle schede.

Senza una fonte abilitata il tema resta indisponibile. I concerti e i corsi usati dalle prove appartengono esclusivamente all’ambiente sintetico. Il candidato non configura cataloghi commerciali, ricerca sul Web, profilazione da clic, invii spontanei o un produttore esterno di cambiamenti. Queste capacità richiedono qualificazione separata.
