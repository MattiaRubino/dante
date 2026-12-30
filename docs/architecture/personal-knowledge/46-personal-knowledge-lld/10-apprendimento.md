# 46.10 · Contratti delle evidenze e criteri per l’adattamento

[HLD](../45-personal-knowledge-hld/09-apprendimento.md) · [Specifiche AI del candidato](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/architecture/ai/43-low-level-design/11-stime.md) · [PK100–109](../47-personal-knowledge-integration/06-prove.md)

## K35 · Preparazione della popolazione

Per la [provenienza della stima](../../../workstreams/44-implementation-plan/registro.md#fonti-stime) mantenere distinte l’acquisizione iniziale, la versione corretta e l’eventuale esito finale. A ogni nuova lettura verificare che esista una ricevuta di provenienza per ciascuna sessione della base, con la stessa versione. Una copia non è un’ulteriore occasione e non può riabilitare una radice ritirata. La prova della scelta volontaria resta separata.

Nel [lettore delle registrazioni](../../../workstreams/44-implementation-plan/registro.md#qualifica-personale) accettare un’interruzione finale soltanto dalla fonte autorizzata per quella popolazione, revisione e finestra di uso. Verificare insieme decisione, soggetto, sessione, generazione, impronta delle registrazioni e disponibilità dell’esito al taglio. Preservare tempo attivo e occupazione. Una pausa o la sola durata non attestano un’interruzione. Ripetere i controlli alla consegna anche se i minuti coincidono.

Dichiarare domanda, unità (tentativo, occasione o scelta), criterio di comparabilità, dimensione, periodo, fuso, revisione di fonte, radice causale, limite temporale, impiego e regole per mancanti e rettifiche. Creare insiemi diversi per durata, esito e preferenza. Prima risolvere ultima revisione visibile per riferimento e ritiro. Poi filtrare coorte e finestra, come in [estimates](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/intelligence/application/estimates.py#L146-L196). Due versioni incompatibili a parità di revisione invalidano il calcolo.

Per 8 occasioni ammesse con 5 durate complete (20, 25, 30, 45, 80), una non svolta, una interrotta e una non verificata, mediana delle complete 30, estremi 20 e 80. Se l’interruzione è esito finale noto e non è completamento, gli esiti definiti sono 7 su 8. Completamenti possibili da 5 a 6. La pratica parziale attendibile può entrare nel tempo svolto senza diventare una durata completa. Una sessione iniziata e ancora aperta non prova una durata finale breve. Senza inventario chiuso non esporre 5/8 come tasso generale.

Nel [calcolo interno](../../../../apps/backend/src/dante/modules/intelligence/application/estimates.py) l’esito finale interrotto richiede una base esplicita. Può non avere misure. Se presenti, gli intervalli attivi devono essere contenuti in quelli trascorsi. Il campione delle durate comprende solo completamenti. L’esito interrotto concorre invece alla copertura e riduce il massimo dei completamenti possibili. Le aperture e le osservazioni da verificare hanno conteggi distinti. Le occasioni senza osservazione sono quantificabili solo con un inventario autorizzato chiuso. Senza tale inventario rimangono indeterminati assenza, copertura e massimo. Il lettore delle sessioni non attribuisce l’esito interrotto a partire dalla durata.

## K36 · Riprodurre il caso verticale delle fasce

Per le coppie equivalenti prodotte dal pianificatore settimanale verificare entrambe le alternative esposte, compresa quella scartata. Ricostruire pagina ed evento dalla vista, ordine e riferimenti dai due piani. Deve variare un solo inizio nello stesso giorno, a pari distanza dall’originale, a durata invariata e con il resto del comando identico. Una discordanza toglie alla scelta il valore di prova anche alla successiva conferma della deduzione.

Comportamento letto in [period_choices](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/period_choices.py#L54-L204). Queste condizioni appartengono alla proposta di fascia del candidato.

1. Verificare pausa, blocchi, rifiuto e limite di ripresa. Considerare ramo vivo delle conversazioni disponibili e non archiviate, turni completati, coppia di spostamenti equivalenti presentata, applicazione coerente con proprietario, attore, sessione, passi e fuso. Escludere copie, citazioni e ripristini secondo il lettore nativo.
2. Per attività attiva e medesima data di collocazione delle due alternative richiedere fasce riconosciute e diverse. Finestra di decisione aperta a sinistra e chiusa a destra negli ultimi 90 giorni, ulteriormente limitata dalla ripresa. Ultima decisione per data di collocazione in ordine di istante e riferimento del lettore.
3. Almeno sei date distinte, **tutte** le scelte residue concordi, almeno tre settimane ISO distinte nel fuso locale della decisione. Contare le settimane dell’atto di scelta. Sei date future pianificate in una sola seduta non bastano.
4. Entrambe le posizioni osservate e almeno una medesima coppia in entrambi gli ordini. Mattina prima rispetto a sera e mattina seconda rispetto a pomeriggio non bastano. Sopprimere se esiste livello di fascia attuale o impostazione futura pertinente oppure fascia esclusa.
5. Mostrare ipotesi legata alla base verificabile. Alla conferma ricostruire la base e validare il riepilogo. Se mutata, non applicare quella proposta. Adozione della sola fascia base. Il rifiuto attuale copre tutte le attività. La granularità alternativa rimane D3.

Per la coppia settimanale ricostruire i due identificativi nello stesso ordine della presentazione, usando sessione, impronta della proposta, revisione e partenze dei rispettivi piani. Il riscontro indicato dalla risposta deve essere unico e riferirsi alla conversazione e al turno di anteprima. I due piani riguardano lo stesso calendario e la stessa attività. Scartare anche una coppia della lunghezza corretta se invertita, duplicata o sostituita. Dopo il ripristino ammesso dal proprietario del piano, riesaminare la proposta anche a revisione personale invariata.

<a id="spareggio-interno"></a>

## K37 · Tenere separato il confronto E2

Nel [confronto privato](../../../workstreams/44-implementation-plan/registro.md#qualifica-personale) il pianificatore consegna il gruppo intero, la firma di equivalenza e la caratteristica ammessa. Controllare scopo, persona, sessione, politica e costo prima dello storico. Per più opzioni usare due classi stabili. Verificare di nuovo concessione, accesso e popolazione prima di consegnare l’ordine. L’assenza di una politica qualificata mantiene l’ordine neutro anche in presenza di preferenze ipotizzate in K36.

[choices](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/intelligence/application/choices.py#L115-L245) verifica attore e destinatario, vista e riscontro, opzioni effettivamente esposte, selezione manuale, fattibilità, indipendenza, firma di comparabilità e assenza di preselezione. Rifiutare voti derivati da automazioni, trascinamenti obbligati o risposte senza prova di esposizione. Un ritiro invalida la base. Non convertire il conteggio K36 in voti E2.

Usare l’istante rettificato della scelta. Il limite storico esclude l’estremo iniziale e include quello finale. Il permesso decorre invece dal suo istante iniziale incluso. Applicare separatamente i due vincoli anche quando coincidono. Prima della decorrenza restituire l’ordine neutro senza leggere lo storico. Nella verifica successiva una decisione anteriore alla decorrenza rimane fuori dal denominatore e dalle astensioni.

Per la direzione binaria contare A e B indipendenti. Con n voti e vantaggio assoluto v, richiedere minimi qualificati di episodi e periodi, segno non nullo, v ≥ n × margine, e v−1 ≥ (n−1) × margine. Verificare vantaggio positivo in ciascuna posizione, assenza di periodo contrario e margine conservato togliendo ciascun periodo. Con 5 contro 1 tutti esposti nello stesso ordine restare neutrali. Riesaminare autorizzazione e base alla consegna. Per più opzioni applicare il criterio già definito in C11-04, senza ordinare coppie potenzialmente cicliche.

## K38 · Qualificazione per famiglia

La [revisione interna](../../../workstreams/44-implementation-plan/registro.md#qualifica-personale) fissa famiglia, politica, riferimento, separazione temporale e soglie prima della valutazione. Rendere espliciti casi nascosti e ancora in attesa. Tenere separati i casi ignorati da quelli rifiutati. Escludere la contaminazione tra radici e decisioni. Arrestare separatamente durata, proposte e spareggio se falliscono i rispettivi criteri. Un rapporto favorevole non abilita automaticamente una politica.

Per il [rapporto interno](../../../workstreams/44-implementation-plan/registro.md#letture-comparabili) controllare l’abbinamento della decisione nella coppia di previsioni e il tipo effettivo degli indicatori di veto e automatismo. Per ogni esclusione conteggiare una causa. Tenere separati i cambi di scelta e le correzioni esplicite delle proposte. Per dati ritirati o privi di permesso mantenere solo il conteggio indisponibile.

Separare per tempo di ricezione la storia dall’insieme successivo, senza radici comuni. Riprodurre ciò che era noto alla previsione. Una correzione tardiva può cambiare l’esito valutato e non le informazioni disponibili in anticipo. Usare [adaptation_review](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/intelligence/application/adaptation_review.py#L30-L95) come riferimento per il confronto appaiato. L’accordo osservato con la scelta non dimostra l’effetto causale della posizione.

| Lettura | Misure da riportare insieme | Condizione di arresto |
|---|---|---|
| Durata | Numero previsto, astensioni, errore assoluto medio sulle previsioni, frequenza ed entità delle sottostime, confronto a copertura comune | Guadagno ottenuto solo scartando casi difficili o peggioramento materiale delle sottostime |
| Proposta | Ammissibili, mostrate, ignorate, accettate, rettificate, rifiutate, ripresentazioni dopo veto | Anche una ripresentazione vietata o un’autopromozione |
| E2 | Stesso insieme binario, accordi neutri e adattati, vantaggi e perdite discordanti, non supportati, astensioni, strati per periodo e posizione | Nessuna politica approvata, vantaggio instabile o alterazione dei vincoli |
| Integrità | Ritiri rispettati, duplicati, radici contaminate, azioni fuori scopo | Violazione confermata. Spegnere l’uso dipendente e ricostruire |

Per le durate richiedere gli stessi identificativi, gli stessi istanti di previsione e osservazione e lo stesso esito. Dichiarare ogni astensione. Un caso mancante invalida il confronto. Calcolare la copertura su tutti gli ammissibili, la frequenza di sottostima sulle previsioni e lo scarto medio sulle sole sottostime. Un denominatore nullo lascia la misura indeterminata. Ripetere il confronto sulle unità previste da entrambi. Per E2 distinguere i due versi del disaccordo anche in ciascuna combinazione di periodo e posizione iniziale.

Prima di qualsiasi prova successiva fissare popolazione, riferimento, copertura minima, differenza utile, tolleranza alle regressioni e regola di ritorno. In assenza di tali condizioni nessuna promozione. Analisi per unità indipendenti, mantenendo separate le ripetizioni dello stesso individuo dalle evidenze di generalità. Nessuna raccolta supplementare implicita per produrre queste misure.

### Esempio minimo per smascherare una falsa preferenza

Sei decisioni ammesse su sei giorni di collocazione, due per settimana di scelta. M indica mattina e S sera. Nella variante positiva le coppie esposte in successione sono M/S, S/M, M/S, S/M, M/S, S/M e viene sempre selezionata M. A parità di tutti i controlli K36 lascia mostrare una proposta M. Non salva una preferenza. Se la seconda settimana conteneva soltanto ripetizioni delle date della prima, rimangono quattro date e la proposta cade.

Per un esperimento E2 distinto, immaginare 100 coppie ammissibili. Il neutro concorda con 60 scelte. La variante corregge 12 discordanti ma perde 10 concordanti, quindi concorda con 62. Se le due concordanze in più dipendono da un solo periodo, il vantaggio aggregato di due punti non dimostra stabilità. Riportare anche quante volte la variante ha mantenuto il neutro per mancanza di base. Questi numeri esemplificano il calcolo e non sono risultati osservati.

Per ogni nuova famiglia documentare separatamente criterio di interruzione, evento che riapre la valutazione, epoca di ripresa e trattamento delle osservazioni antecedenti. Una riattivazione non riabilita episodi esclusi. Una correzione di provenienza può ridurre il campione sotto soglia e impone di ritirare le proposte dipendenti. Una preferenza già adottata segue il suo specifico contratto di autonomia.
