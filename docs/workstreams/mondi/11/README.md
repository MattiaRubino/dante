# Dante · Mondi · Studio 11

Proposta di progettazione del 30 dicembre 2026. Nessun dato personale reale. Nessuna dipendenza dal repository per le prove.

## Lettura

- Studio-11.md contiene il testo modificabile. schema.html è il diagramma vettoriale autonomo, schema11.jpg è la copia per il documento.
- fonti.json conserva i riferimenti GitHub al momento del confronto. L’accesso può richiedere i permessi del repository. La classificazione e gli scenari riprendono gli studi interni 10 e 10.1.
- catalogo.csv distingue le 54 voci storiche. La responsabilità indicata è una proposta logica. Uno stesso servizio può implementare più responsabilità. Gli ID sono testo a due cifre.
- contratti.csv estende i sei contratti iniziali dello Studio 10. Le colonne Prova e Blocco riprendono il piano di lavoro. Evidenza 11 indica il sottoinsieme effettivamente simulato.
- prove.csv collega ogni ipotesi al corrispettivo metodo di prove.py. Gli identificativi C01–09 dei test di Corsa sono distinti dai contratti M-C01–09.

## Riproduzione

Dalla cartella estratta, con Python 3.11 o successivo, eseguire `python -B prove.py`. Sono sufficienti i moduli standard. Confrontare con esito.txt ignorando la durata. Le 30 prove devono terminare con OK.

Per i cinque esempi strutturali separati usare un ambiente con jsonschema 4.18 o successivo ed eseguire `python -B verifica.py`. Confrontare con esito-schema.txt. sposta.schema.json usa JSON Schema 2020-12. L’indice di destinazione parte da zero e riguarda la lista dopo la rimozione dall’origine. I due riferimenti allo stesso Mondo devono dichiarare la stessa revisione. Questa verifica incrociata avviene nel codice. L’esempio formalmente ammesso richiede ancora verifica di accesso, revisione corrente, appartenenza, indice massimo, capienza e idempotenza sul server.

## Limiti

modello.py isola alcune invarianti in memoria su un soggetto dimostrativo. Le revisioni simulate sostituiscono le scritture concorrenti. Il modello non esegue il contratto JSON, non simula autenticazione reale, persistenza o rete e non implementa il posizionamento geometrico. La ricevuta del tentativo è provata per la rettifica di distanza. La rimozione si applica al Mondo nel laboratorio. Per le serie di pasti la revisione 2 è fissa. Il totale usa una sola unità e presuppone identificatori canonici. Evitare di importare questo codice nell’applicazione.

Prima di qualunque implementazione verificare nuovamente i branch, le scelte M-D01–06 e i titolari reali delle informazioni. Le prove ancora necessarie sono nella sezione 10.
