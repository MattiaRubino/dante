# Dante · Mondi

[V05 · Architettura candidata dei dati](V05/README.md) · [54 schede](V05/schede.md) · [Input e output](V05/matrice.csv) · [Documento PDF](V05/Dante-Mondi-Architettura.pdf)

[V04.1 · Revisione visiva e funzionale delle 54 voci](V04/README.md) · [Prototipo](V04/Dante-Mondi-Strumenti.html) · [Atlante](V04/Dante-Mondi-Atlante.pdf) · [Matrice](V04/strumenti.csv)

[V01 · Specifica della pagina Mondi e prototipo approvato](V01/README.md) · [Percorsi di verifica](V01/verifica.md)

[V01 · Persistenza del catalogo](V01/database.md) · Migrazione candidata 254, mapping e prove PostgreSQL. API e collegamento Timeline ancora da implementare.

**Stato** — Sviluppo per verticali. [Roadmap V00–V09](ROADMAP.md) · [V00 · Architettura comune](V00/README.md) · [Prima dimostrazione prevista](V00/03-primo-percorso.md) · [Decisioni aperte](V00/07-decisioni.md)

La sequenza operativa è quella della roadmap. I documenti numerati e i prototipi riportati sotto restano materiale di studio. V00 definisce le responsabilità condivise e prepara V01. Non dichiara implementati i comportamenti descritti.

## Studi e materiale di ricerca

Per approfondire le fondamenta consultare lo [Studio 11](11/Studio-11.md), le [sei operazioni logiche](11/contratti.csv) e il [catalogo delle 54 voci](11/catalogo.csv). Le istruzioni per le prove isolate sono nel [pacchetto tecnico](11/README.md).

Prosegue nello [Studio 12 · Informazioni personali](12/README.md) la discussione su M-D01 e M-D02 insieme alle proposte per registrazione e correzione.

## Come leggere gli studi

- La revisione 10.1 distingue 17 strumenti autonomi, 11 configurazioni e 11 viste aggiungibili. Le altre 15 voci sono 10 azioni interne, 3 comandi Timeline e 2 funzioni rinviate. I nove produttori discussi in precedenza non delimitano il catalogo.
- Lo Studio 11 propone di separare la composizione del Mondo dai dati custoditi dalle fonti. Le decisioni M-D01–06 sono descritte nella sezione 11. Il salvataggio in Git preserva le proposte e le alternative.
- I prototipi visivi documentano esplorazioni successive. Il loro numero di versione è indipendente dalla numerazione degli studi. Non attribuire a una schermata dimostrativa il valore di requisito approvato.
- I contratti applicativi già vigenti restano di competenza dei rispettivi domini. Le prove qui presenti usano dati sintetici. Il codice dimostrativo non viene collegato all’applicazione.

## Documenti originali

I collegamenti seguenti conservano i file consegnati. Per i prototipi interattivi aprire localmente i file HTML dopo averli scaricati. Gli originali sono identificati dal [manifesto SHA-256](SHA256SUMS). Dalla cartella di questo indice si possono verificare con `sha256sum -c SHA256SUMS`.

### 11 · Fondamenta della fase 1

- [Dante-Mondi-11-Contratti.zip](11/Dante-Mondi-11-Contratti.zip)
- [Dante-Mondi-11-Fondamenta.pdf](11/Dante-Mondi-11-Fondamenta.pdf)

### 10 e 10.1 · Specifiche e revisione del catalogo

- [Dante-Mondi-10-Consolidamento.pdf](10/Dante-Mondi-10-Consolidamento.pdf)
- [Dante-Mondi-10-Specifiche.zip](10/Dante-Mondi-10-Specifiche.zip)
- [Dante-Mondi-10.1-Atlante.html](10/Dante-Mondi-10.1-Atlante.html)
- [Dante-Mondi-10.1-Revisione.pdf](10/Dante-Mondi-10.1-Revisione.pdf)

### 07–09.1 · Identità visiva, strumenti e lavagna

- [Dante-Mondi-07-Identita.pdf](07-09/Dante-Mondi-07-Identita.pdf)
- [Dante-Mondi-08-Strumenti.pdf](07-09/Dante-Mondi-08-Strumenti.pdf)
- [Dante-Mondi-09-Laboratorio.html](07-09/Dante-Mondi-09-Laboratorio.html)
- [Dante-Mondi-09-Lavagna.pdf](07-09/Dante-Mondi-09-Lavagna.pdf)
- [Dante-Mondi-09.1-Lavagna-AI.pdf](07-09/Dante-Mondi-09.1-Lavagna-AI.pdf)
- [Dante-Mondi-09.1-Prove.cjs](07-09/Dante-Mondi-09.1-Prove.cjs)

### 05–06 · Esperienza e ricerca tecnica

- [Dante-Mondi-05.html](05-06/Dante-Mondi-05.html)
- [Dante-Mondi-05.pdf](05-06/Dante-Mondi-05.pdf)
- [Dante-Mondi-06-Lab.html](05-06/Dante-Mondi-06-Lab.html)
- [Dante-Mondi-06-Ricerca.html](05-06/Dante-Mondi-06-Ricerca.html)
- [Dante-Mondi-06-Ricerca.pdf](05-06/Dante-Mondi-06-Ricerca.pdf)
- [Dante-Mondi-06-Test.zip](05-06/Dante-Mondi-06-Test.zip)

### 02–04 · Scenari, cataloghi e composizione

- [Dante-Mondi-02-4-Catalogo.html](02-04/Dante-Mondi-02-4-Catalogo.html)
- [Dante-Mondi-02-5-Matrice.html](02-04/Dante-Mondi-02-5-Matrice.html)
- [Dante-Mondi-02-5-Studio.md](02-04/Dante-Mondi-02-5-Studio.md)
- [Dante-Mondi-03-4.html](02-04/Dante-Mondi-03-4.html)
- [Dante-Mondi-03-Inglese.png](02-04/Dante-Mondi-03-Inglese.png)
- [Dante-Mondi-03-Studio.html](02-04/Dante-Mondi-03-Studio.html)
- [Dante-Mondi-04-Atlante.html](02-04/Dante-Mondi-04-Atlante.html)
- [Dante-Mondi-32-scenari.md](02-04/Dante-Mondi-32-scenari.md)

### Esplorazioni grafiche precedenti

- [Dante-Mondi-04-0.png](esplorazioni/Dante-Mondi-04-0.png)
- [Dante-Mondi-04-1.png](esplorazioni/Dante-Mondi-04-1.png)
- [Dante-Mondi-04-2.png](esplorazioni/Dante-Mondi-04-2.png)
- [Dante-Mondi-04-3.png](esplorazioni/Dante-Mondi-04-3.png)
- [Dante-Mondi-06-A.png](esplorazioni/Dante-Mondi-06-A.png)
- [Dante-Mondi-06-B.png](esplorazioni/Dante-Mondi-06-B.png)
- [Dante-Mondi-06-C.png](esplorazioni/Dante-Mondi-06-C.png)
- [Dante-Mondi-06.html](esplorazioni/Dante-Mondi-06.html)
- [Dante-Mondi-Chat.png](esplorazioni/Dante-Mondi-Chat.png)
- [Dante-Mondi-Confronto-04.html](esplorazioni/Dante-Mondi-Confronto-04.html)
- [Dante-Mondi-Globale-01.html](esplorazioni/Dante-Mondi-Globale-01.html)
- [Dante-Mondi-Globale.png](esplorazioni/Dante-Mondi-Globale.png)
- [Dante-Mondi-Lavagna-02.png](esplorazioni/Dante-Mondi-Lavagna-02.png)
- [Dante-Mondi-Lavagna-03.html](esplorazioni/Dante-Mondi-Lavagna-03.html)
- [Dante-Mondi-Lavagna-03.png](esplorazioni/Dante-Mondi-Lavagna-03.png)
- [Dante-Mondi-Layout-01.html](esplorazioni/Dante-Mondi-Layout-01.html)
- [Dante-Mondi-Layout-01.png](esplorazioni/Dante-Mondi-Layout-01.png)
- [Dante-Mondi-Lista.png](esplorazioni/Dante-Mondi-Lista.png)
- [Dante-Mondi-Musica.png](esplorazioni/Dante-Mondi-Musica.png)
- [Dante-Mondi-Personalizza.png](esplorazioni/Dante-Mondi-Personalizza.png)
- [Dante-Mondi-Pianeti.png](esplorazioni/Dante-Mondi-Pianeti.png)
- [Dante-Mondi-Primo-accesso.png](esplorazioni/Dante-Mondi-Primo-accesso.png)
- [Dante-Mondi-Quadranti-02.html](esplorazioni/Dante-Mondi-Quadranti-02.html)
- [Dante-Mondi-Quadranti-02.png](esplorazioni/Dante-Mondi-Quadranti-02.png)
- [Dante-Mondi-Schede.png](esplorazioni/Dante-Mondi-Schede.png)
- [Dante-Mondi-Strumenti-05.html](esplorazioni/Dante-Mondi-Strumenti-05.html)
- [Dante-Mondi-Studio.png](esplorazioni/Dante-Mondi-Studio.png)
- [Dante-Mondi-Vuota-03.png](esplorazioni/Dante-Mondi-Vuota-03.png)
- [Dante-Mondi-Vuoto-02.png](esplorazioni/Dante-Mondi-Vuoto-02.png)
- [Dante-Strumenti-A.png](esplorazioni/Dante-Strumenti-A.png)
- [Dante-Strumenti-B.png](esplorazioni/Dante-Strumenti-B.png)
- [Dante-Strumenti-C.png](esplorazioni/Dante-Strumenti-C.png)
