# V04.1 · Strumenti dentro un Mondo

## Seconda proposta · Lavagna e forme del widget

[Apri la prova della lavagna](Dante-Mondi-Lavagna.html) dopo aver scaricato il file. Revisione del 2 gennaio 2027, per discutere insieme V03 e V04.1. La prima proposta rimane disponibile per esaminare le funzioni. La sua disposizione a colonne è stata scartata. La lavagna conserva le coordinate e i vuoti lasciati intenzionalmente. Un widget può essere un quadrante, una curva, un indicatore testuale, un oggetto illustrato o anche una scheda, a seconda del contenuto.

- Selezionare Obiettivo e alternare Quadrante, Traguardo e Cifra. Cambiare l’aspetto conserva i dati. Panoramica e Sintesi usano gli stessi esempi con posizioni e forme indipendenti.
- Trascinare un widget. Appaiono le guide. La prova applica la [regola di posizionamento V00](../V00/05-frontend.md) su 24 colonne. Un rilascio non valido ripristina la posizione. Se una variante richiede più spazio viene proposto un posto libero vicino, da confermare. Nessun vicino si sposta.
- Il più laterale permette di inserire una vista con selezione o trascinamento. L’inserimento automatico cerca il primo spazio libero per riga. Sono rappresentate 39 voci con 60 combinazioni fra strumento e forma. Le varianti si scelgono per utilità, senza una quota obbligatoria.
- Rotella, due dita, pulsanti e trascinamento del fondo modificano soltanto l’inquadratura. Inquadra tutto torna all’insieme degli elementi della pagina attiva. Le frecce della tastiera spostano l’elemento selezionato. Con Fine si passa all’uso. Selezionare il widget apre il dettaglio.
- Registrare 5 km, cambiare pagina, annullare una modifica di posizione. Il totale rimane 79 km. La cronologia dei dati è separata dalla cronologia della disposizione.

**Limiti della prova** — Dati e modifiche rimangono in memoria fino al ricaricamento. Il tracciato è un’illustrazione. Le copie dello stesso strumento condividono la fonte di esempio. Tre pagine e il limite verticale di 96 righe servono per provare le interazioni. Restano aperti gli ingombri minimi, il comportamento della navigazione su schermi stretti, il salvataggio, le fonti indipendenti e le forme definitive per ogni strumento. Nessuna modifica alla chat o all’app.

Controlli locali in Chromium con dati sintetici su 60 combinazioni alla dimensione iniziale, aggiunta, trascinamento con zoom, collisione, proposta alternativa, correzione della disposizione, registrazione, rotella e gesto a due dita simulato. Verifica visiva su desktop e anteprima mobile. Le prove non sostituiscono la verifica in Dante.

## Prima proposta · Catalogo e dettaglio delle funzioni

[Indice](../README.md) · [Roadmap](../ROADMAP.md) · [Catalogo V00](../V00/catalogo.csv) · [Contratti dello Studio 11](../11/contratti.csv) · [Dati personali](../12/README.md)

**Stato della revisione del 1 gennaio 2027** — Proposta di design da discutere. Il riferimento per l’ingresso resta V01.2. Questo studio anticipa la revisione V04.1 nella roadmap. V01–V03 e i verticali operativi restano da realizzare. La testata del prototipo riprende Dante, la modalità di revisione non è il menu finale. Nessuna nuova esperienza chat.

| Materiale | Uso |
|---|---|
| [Prototipo HTML autonomo](Dante-Mondi-Strumenti.html) | Scaricare e aprire nel browser. Esplora permette la revisione per numero. Lavagna permette prove con più strumenti. Ripristina o ricarica per azzerare le modifiche |
| [Atlante PDF](Dante-Mondi-Atlante.pdf) | Indice cliccabile e 54 schede con dati di esempio. Le illustrazioni dei pulsanti sono statiche |
| [Matrice funzionale CSV](strumenti.csv) | Una riga per ID, due livelli visivi proposti, azioni, campi, fonti, relazioni, controlli e possibile aiuto di Dante. Leggere gli ID come testo |

## Cosa vede l’utente

Partire dal bisogno. Cercando “peso” si arriva a Misura, “corsa” mostra l’esempio della Rilevazione multipla. Servono nomi d’uso anche quando l’operazione sottostante è la stessa. Le sei sezioni da nove sono un indice editoriale per la revisione delle 54 voci. Mantenere separati famiglia di composizione, capacità implementata e presentazione nel menu.

- 17 strumenti autonomi, 11 configurazioni e 11 viste sono affiancabili nella prova. Nella versione reale includere una voce solo quando il flusso manuale è disponibile.
- 10 funzioni interne si scoprono nel loro contesto. Un ingrediente si aggiunge alla scheda. Una soglia si imposta sull’inventario. I tre comandi Timeline rimandano all’editor nativo. 18 e 45 restano rinviati.
- Un modello di strumento precompila una configurazione. Un modello di Mondo compone pagine e strumenti usando le medesime configurazioni. Alla creazione mostrare fonti da scegliere e impegni eventualmente proposti. Pubblicare impegni richiede un passaggio esplicito.
- Conservare la differenza tra uso e modifica della lavagna. Nella prova i comandi Su, Giù e Rimuovi rimangono visibili per confrontare rapidamente disposizioni. La versione d’uso quotidiano privilegia l’azione propria dello strumento.

## Regole visive da valutare

Lasciare visibile lo sfondo della lavagna tra gli strumenti. Usare il colore insieme a icona, unità e testo. Gli indicatori a quadrante hanno senso con un denominatore definito. Tenere visibile il valore oltre il limite anche ad arco pieno. Per le misure puntuali mostrare valore, unità e campione precedente. Una copertina, una ricetta e una galleria devono poter occupare lo spazio principale senza una cornice standard.

La modalità Compatta riduce lo spazio di anteprima a 350 px quando c’è spazio. Il dettaglio si adatta alla larghezza disponibile. La matrice specifica per ogni voce quali informazioni preservare con meno spazio e quali aprire nel dettaglio. Le varianti descrivono anche comportamenti futuri. Le misure definitive e gli ingombri minimi vanno provati nella griglia V03 con la chat Home aperta e chiusa, zoom, testi lunghi e touch. La posizione salvata non cambia all’apertura di un pannello.

Distinguere assenza di dati, valore zero, fonte non accessibile, attività saltata e fallimento di un invio. La modalità Vuoto esemplifica l’avvio. Prima del rilascio verificare caricamento, ritento senza duplicati, revoca durante la lettura, errore vicino al campo, focus al ritorno, tastiera e lettura alternativa dei grafici. Gli esempi non qualificano questi comportamenti in produzione.

## Percorsi da provare

| Prova manuale | Risultato osservabile nella simulazione | Vincolo per il verticale |
|---|---|---|
| Corsa · 07 → 40, 46, 48 | Registra 5 km. Il totale sale da 74 a 79 km. Apri le uscite dal confronto, correggi l’ultima a 6 km. Ora sono 80 km su 10 uscite. Annulla riporta a 79 | Una sola identità di esecuzione. Durata, km e dislivello possono avere fonti diverse |
| Peso · 03 → 47 | Registra un valore e correggilo dalla curva tramite Apri misure | Conservare campione originale, unità, istante e cronologia della correzione secondo le regole della fonte |
| Viaggio · 28 → 33, 34 | Spendi 30 €. Uscite 420 €, saldo 780 €, residuo 180 € | Un movimento si conta una volta per misura. Un trasferimento 31 cambia il conto ma conserva il totale |
| Inglese B2 · 39 → 49 | Completa la terza tappa. L’indicatore passa dal 40 al 60%. Riapri la tappa | Le ore di sessione 09 non provano il completamento di una tappa |
| Alimentazione · 19 ↔ 22, 24 → 38 | Due porzioni portano la pasta a 180 g. Prova la variante di oggi e guarda lunedì. La settimana di base resta invariata | La porzione prevista non equivale a un consumo. Nessuna deduzione automatica delle scorte |
| Dispensa · 30, 32, 35 | Rettifica a 1,1 kg sotto la soglia di 1,2. Modifica poi la soglia, osserva la quantità | Il conteggio cambia la quantità. La soglia cambia solo la valutazione |
| Altri legami | 01 e 51 semine, 08 e 15 irrigazione, 13 e 52 candidature, 14 e 50 interventi | L’originale deve restare consultabile anche da una vista alternativa |

**Dati condivisi nella prova** indica una fonte o uno stato comune. **Esplora anche** indica un’affinità o un collegamento possibile. Il CSV esplicita questa distinzione. Affiancare due strumenti non autorizza alcuna fusione. Il prototipo usa una sola istanza per tipo e dati sintetici condivisi tra le pagine. La versione reale deve supportare istanze distinte dello stesso tipo, ad esempio due misure indipendenti, e più viste della medesima serie quando scelte esplicitamente.

## Integrazioni da qualificare

1. **Solo dati**. La misura del peso non genera un impegno. Un eventuale promemoria è una scelta indipendente.
2. **Lettura della Timeline**. Tempo dedicato legge sessioni valide. Obiettivo usa il risultato nativo disponibile. Conservare fuso, periodo di calcolo e provenienza. Per una corsa già registrata aggiungere soltanto il dato mancante.
3. **Solo collegamento**. Associare più Mondi alla stessa attività o evento lasciando intatte Life Area e proprietà native. Evitare sezioni vuote e copie delle sessioni.
4. **Contenuto pianificato**. Da scheda o programma aprire il flusso temporale esistente con anteprima di tipo, date, ripetizioni, occorrenze ed eccezioni. Al pranzo mostrare la versione assegnata e l’azione del giorno. Il modello si modifica nel Mondo. Conservare separatamente previsione, variazione e consuntivo. Vedere [casi A–D](../V00/06-integrazioni.md).
5. **Origini future**. Prima di importare da dispositivi o app esterne qualificare identità esterna, revisione, metrica, unità, intervallo, provenienza e permessi. Due rilevazioni vicine nel tempo sono candidate alla riconciliazione. Solo un legame confermato o una chiave affidabile permette di conteggiarle come la stessa esecuzione.
6. **Analisi**. Dal singolo valore alle righe sottostanti. Per selezione, pagina e Mondo usare l’unione delle identità autorizzate per metrica, con intervalli e unità compatibili. Il riepilogo di Corsa deve dare 79 km anche se il valore compare in quattro punti. Esporre copertura e criteri. Evitare di sommare percentuali e di suggerire causalità da sole coincidenze. Un futuro riepilogo AI deve poter rimandare alle osservazioni autorizzate.
7. **Rimozione**. Distinguere togliere una vista, cancellare un fatto, salvare una scheda riutilizzabile ed eliminare il Mondo. Per ultimo legame e impegni futuri vale [la decisione V01](../V01/eliminazione.md). La prova locale rimuove soltanto la rappresentazione.

## Riferimenti e scelte

| Prodotto e documentazione originale | Cosa sperimentare in Dante |
|---|---|
| [Notion · viste](https://www.notion.com/help/views-filters-and-sorts) e [bacheche](https://www.notion.com/help/boards) | 13 e 52 condividono la candidatura. Cambiando fase nella bacheca, lo stato è visibile nella raccolta. Evitare di chiedere uno schema all’utente |
| [Strava · riepilogo](https://support.strava.com/en-us/articles/15401618-progress-summary-chart) | Distanza, durata, dislivello e numero uscite sono quattro letture della stessa attività. Rendere esplicito il periodo |
| [Hevy · valori precedenti](https://help.hevyapp.com/hc/en-us/articles/36011896355479-How-to-Use-Previous-Workout-Values-to-Improve-Performance-in-Hevy) | In 23 affiancare l’ultima prestazione ai valori della nuova serie. Non trasformare il riferimento in una nuova serie già svolta |
| [YNAB · spese](https://support.ynab.com/en_us/spending-breakdown-H1H7YxmD0) | Tenere distinti totale speso, residuo di budget e saldo. Rendere rintracciabili le singole uscite |
| [Grafana · collegamenti ai dati](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/configure-data-links/) | Dal grafico alle osservazioni con il contesto appropriato. La prova passa dal comando Apri le uscite all’elenco correggibile |

## Passaggio allo sviluppo

Rivedere prima le differenze fra caso numerico, scheda strutturata e percorso a tappe. Dopo il confronto riallineare il branch Mondi con quello AI, ripetere l’inventario dei contratti e delle migrazioni e mantenere la sequenza [V01–V09](../ROADMAP.md). In parallelo la parte AI può preparare comprensione e proposta su esempi qualificati. Il dominio proprietario mantiene una sola implementazione dei comandi e delle autorizzazioni. Una sola linea di lavoro aggiorna migrazioni e client generato per ciascun contratto concordato.

Per ogni verticale portare alla revisione il percorso manuale, regole e contratti, interfaccia reale, transazione, rilettura dopo ricarica e prove di errore, correzione e isolamento tra utenti. Collegare la chat Home quando disponibile. Le azioni AI specifiche si qualificano dopo le equivalenti operazioni manuali.

**Verifica limitata al prototipo**. Chromium locale a 320, 390, 1024 e 1500 px. Esaminate le 54 anteprime e gli stati vuoti, richiamate le 52 azioni disponibili, provati 40 moduli con valori iniziali per larghezza. Verifiche mirate su somme, correzioni, annullamento, tappe, porzioni e variante del giorno. Controllati indice e ritorni del PDF. Non sono prove di integrazione. Alcuni moduli producono soltanto l’anteprima del risultato. Nessun accesso a servizi, calendario, file personali o AI. Le licenze di Inter e delle icone Tabler sono incorporate nell’HTML.
