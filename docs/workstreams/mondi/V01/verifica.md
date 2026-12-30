# Consegne e prove · V01

[Indice](README.md) · [Roadmap](../ROADMAP.md) · [Matrice comune](../V00/verifiche.csv) · [Standard di test](../../../development/testing-standard.md)

## Cosa verificare a ogni consegna

Le sigle PV provengono dalla matrice comune. Le righe seguenti descrivono percorsi da eseguire sul prodotto. Gli esiti reali devono riportare revisione, ambiente, comandi, dati sintetici e limiti. Nessuna riga di questa tabella è qualificata dalla sola anteprima HTML.

| Passo | Azione visibile | Prova sotto l'interfaccia | Condizione di uscita |
|---|---|---|---|
| V01.1, W01–W02 | Entrare da topbar, distinguere attesa, errore, raccolta vuota e ricerca vuota. Aprire un ID da link diretto | API autenticata e PostgreSQL con A e B. Ritardare una pagina di A, passare a B, completare la risposta. Confrontare ID di A e ID assente. Eseguire PV01–04, PV11 | Nessuna fixture né contenuto dell'altro account. Home e ritorno invariati |
| V01.2, W01 W07 W08 | Fissare e ridurre la barra, cercare, ordinare, aprire un Mondo, aggiungerlo ai preferiti e toglierlo | Tastiera e touch, doppio clic, risposta stella fuori ordine, nuova sessione, apertura ripetuta dello stesso ID e prefetch di altro ID | Solo aperture effettive nei recenti. Preferenze confermate al rientro. Nessun aggiornamento della revisione del contenuto |
| V01.3, PV12 | Aprire chat, cambiare larghezza, richiudere. Entrare in un altro Mondo e cambiare account | Intercettare trasporto AI e cronologia. Contare ID DOM e focus attivi. Ripetere con AI disabilitata | Zero invii e nessun messaggio trasferito. Il focus ritorna al comando corretto |
| V01.4a, W03 | Da zero creare Inglese B2, ricaricare il dettaglio, riaprire in nuova sessione, tornare e creare un omonimo | PV05–07 e PV14. Interrompere inserimento pagina, perdere risposta dopo commit, inviare due richieste concorrenti equivalenti e riusare la chiave con altro nome | Fallimento iniziale senza righe residue. Una creazione per intenzione e una prima pagina ciascuna. Omonimo con ID distinto |
| V01.4b, W04 | Cambiare colore in A1 e rinominare da una base vecchia in A2. Ripetere dopo rilettura | PV08–09. Confrontare la revisione restituita, conservare campi futuri, verificare liste ordinate e stato personale | Nessuna sovrascrittura silenziosa e nessuna perdita di bozza nel medesimo account |
| V01.4c, W05–06 | Annullare la prima rimozione, cambiare il contenuto in altra scheda, riprovare, confermare l'ultimo elemento | PV10 e PV14. Preview scaduta, stesso conteggio ma dipendenza cambiata quando disponibile (PV27), risposta persa, vecchio link e Account B | Ricalcolo vincolante, vecchio URL neutro, nessuna rimozione delle fonti. Provare recupero se si sceglie cestino |
| V01.5, W01 | Cambiare vista a metà elenco, poi ricerca e ritorno, pausa, zoom, ricentra e gruppi. Ripetere con grafo disabilitato | PV13 e anticipazione PV45. 0, 1, 2, 5, 6, 7, 23, 24, 25 e più pagine. Cursore scaduto, ID ripetuto e revisione cambiata mentre arriva la seconda pagina | Stessi ID autorizzati, nessuna richiesta per singolo strumento, + escluso dal totale, accesso semplice sempre disponibile |
| Ritorno | Simulare indisponibilità durante rilascio, tornare alla versione compatibile e riattivare | Anticipazione PV44. Verificare anche la catena migrazioni, ripristino e link storici effettivi | Dati leggibili e invarianti conservate. Nessuna chiusura senza prova del recupero |

## Sequenza di integrazione

1. Primo taglio dimostrabile con V01.1 e il nucleo V01.4a. W01–03, percorso da zero al primo dettaglio, ricarica e isolamento. Prima prova interna con dati sintetici. Nessun pulsante finto promosso in produzione.
2. Integrare V01.2–3 con i relativi comandi reali e chat simulata dichiarata. Completare il ciclo modifica e rimozione. In parallelo di progettazione sciogliere P05 prima del DDL di cancellazione.
3. Chiudere la parità fra viste e verificare l'intero percorso dal browser con stack reale. La sequenza riunisce gesti che si provano insieme e conserva gli identificativi della roadmap.

## Evidenze disponibili

- Prototipo 1.2 in Chromium locale, dati dimostrativi. In Universo, Griglia ed Elenco misurati inizio e fine barra a 1440×910, 1280×720, 390×844, 320×630. Verificati anche apertura e chiusura della barra in Universo. In tutti i casi controllati la barra inizia sotto l'intestazione e termina al fondo dell'area. Pulsante chat entro 12 px dal fondo. Nessuna chiamata HTTP nel percorso misurato.
- Schema delle richieste JSON Schema 2020-12. I 27 casi comprendono 10 forme accettate e 17 respinte. La forma accettata con chiave riutilizzata e contenuto diverso deve essere respinta dal servizio. Le prove strutturali non verificano permessi, temporalità, stato persistito o concorrenza.
- Il confronto remoto e la lettura delle route sono evidenze statiche. Non sono stati eseguiti migrazione, suite applicative, prove di carico, stack con due account o merge. La validazione IT/EN, zoom, lettore di schermo e la misurazione prestazionale spettano alla pagina in Dante.

### Ripetere la verifica di forma

Dalla directory V01 con Python e jsonschema disponibili, senza contattare alcun servizio.

```python
import json
from pathlib import Path
from jsonschema import Draft202012Validator

schema = json.loads(Path("richieste.schema.json").read_text(encoding="utf-8"))
cases = json.loads(Path("casi.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)
for case in cases:
    if validator.is_valid(case["richiesta"]) != case["formaValida"]:
        raise ValueError(case["caso"])
print(len(cases), "casi conformi alle attese")
```

Per le prove reali censire prima i test proprietari, estendere quelli compatibili e registrare i nuovi percorsi secondo lo standard. Separare risultati del browser con risposte simulate, integrazione PostgreSQL e browser con stack reale. Registrare errori e condizioni del test senza dati personali.
