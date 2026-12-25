# Dante 3D: cosa manca per portarlo nel web

Passaggio di consegne per Claude Code. Data: 24 dicembre 2026.

Il gatto 3D e le sue animazioni sono pronti in Blender. Dante è **montato nel codice dell'app web, nella pagina di accesso e nella striscia del giorno della home** (vedi punto 11). L'utente le ha approvate il 25 dicembre 2026 (vedi 11.18).

---

## 1. File di partenza

Cartella: `assets/brand/mascot/3d/`

| File                                       | Uso                                                                                                                       |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------- |
| `Dante_Cat_3D_sequenza_web_v1.blend`       | **Da usare per l'esportazione.** Sequenza completa, con le ossa preparate per glTF                                        |
| `Dante_Cat_3D_giro_v1.blend`               | `sequenza_web_v1` più il movimento per voltarsi (vedi 9.1). Giro approvato dall'utente il 24 dicembre 2026                |
| `Dante_Cat_3D_cuffie_v1.blend`             | `giro_v1` più cuffie e testa a ritmo di lato. **Superato** da `cuffie_v2` (11.7)                                          |
| `Dante_Cat_3D_cuffie_v2.blend`             | `giro_v1` più cuffie allineate e scena in piedi. **Superato** da `cuffie_v3` (11.8)                                       |
| `Dante_Cat_3D_cuffie_v3.blend`             | Scena della musica da seduto, orecchie dritte. **Superato** da `cuffie_v4` (11.8)                                         |
| `Dante_Cat_3D_cuffie_v4.blend`             | Scena della musica da seduto, orecchie girate troppo. **Superato** da `cuffie_v5` (11.8)                                  |
| `Dante_Cat_3D_cuffie_v5.blend`             | `giro_v1` più scena della musica da seduto, orecchie girate in fuori (11.8). **Approvato** il 24/12/2026, non è nell'app  |
| `Dante_Cat_3D_cuffie_v6.blend`             | `cuffie_v5` con i cuscinetti sotto le zampe (vedi 11.16). **Approvato** il 25/12/2026, usato per l'app (vedi 11.18)       |
| `Dante_Cat_3D_giornata_v1.blend`           | `cuffie_v5` più i movimenti della giornata (vedi 11.9). **Non approvato**, movimenti da rifare                            |
| `Dante_Cat_3D_giornata_v2.blend`           | Primo sonno rifatto dai video (vedi 11.10). **Superata** da v3                                                            |
| `Dante_Cat_3D_giornata_v3.blend`           | `cuffie_v5` con tutti i movimenti della giornata rifatti (vedi 11.11). Approvati solo alcuni. **Superata** da v4          |
| `Dante_Cat_3D_giornata_v4.blend`           | v3 corretta, con cuscinetti e orecchie vive (vedi 11.12). **Superata** da v5                                              |
| `Dante_Cat_3D_giornata_v5.blend`           | v4 con sonno, stiracchiata, agguato e gioco corretti (vedi 11.13). **Superata** da v6                                     |
| `Dante_Cat_3D_giornata_v6.blend`           | v5 con sonno, lavaggio e gioco corretti (vedi 11.14). Andava bene per ora. **Superata** da v7                             |
| `Dante_Cat_3D_giornata_v7.blend`           | v6 con zampe sul pavimento e zampa fuori dal muso (vedi 11.15). **Approvato** il 25/12/2026, usato per l'app (vedi 11.18) |
| `Dante_Cat_3D_camminata_v10.blend`         | Camminata continua, ciclo di 160 fotogrammi. Si esporta bene così com'è                                                   |
| `Dante_Cat_3D_sequenza_v1.blend`           | Sequenza completa di riferimento. **Non esportarla in glTF** (vedi 4.1)                                                   |
| `Dante_Cat_3D_seduto_scheletro_v2.blend`   | Posa seduta di riferimento                                                                                                |
| `Dante_Cat_3D_in_piedi_scheletro_v7.blend` | Posa in piedi di riferimento                                                                                              |

Creati con Blender 5.1.1, 30 fotogrammi al secondo. Texture incluse nei file.

**Non modificare e non sovrascrivere questi file.** Ogni variante va salvata con un nome nuovo.

## 2. Già approvato, da non cambiare

- Forma del gatto, pittura, coda, sole, costellazioni.
- Movimenti: alzata, camminata, fermata, seduta, giro su se stesso.

Approvati dall'utente uno per uno. Se nel web qualcosa appare diverso, si corregge il web, non il modello.

La sequenza unica e la correzione della coscia (camminata v10) sono state viste in anteprima video. L'utente ha dato l'ok a salvarle, ma non ha ancora confermato di averle riviste dentro Blender.

---

## 3. Decisioni prese dall'utente (24 dicembre 2026)

| #   | Domanda                | Decisione                                                                                                                                                                              |
| --- | ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Dove appare Dante?     | **Accesso, sotto il testo.** **Home, striscia del giorno**, dove cammina seguendo l'orario al posto del personaggio verde. In questa sezione sono previsti altri movimenti (vedi 11.3) |
| 2   | Quando si muove?       | Da solo, in continuo                                                                                                                                                                   |
| 3   | Attraversa lo schermo? | Sì. Arrivato al bordo **si gira e torna indietro**                                                                                                                                     |
| 4   | Angolo                 | Si deve poter girare: quindi **3D vero**, non video                                                                                                                                    |
| 5   | Sfondo                 | Trasparente, con le ombre sotto le zampe. Niente puntini a terra                                                                                                                       |
| 6   | Piattaforme            | Solo web per ora. `apps/mobile` si valuta dopo                                                                                                                                         |
| 7   | `.blend` in Git?       | No, restano fuori. In Git andrà solo il file leggero per il web                                                                                                                        |

- Il movimento per voltarsi **non esisteva** tra quelli approvati: è stato creato in un file nuovo e approvato dall'utente il 24 dicembre 2026.
- I `.blend` fuori da Git esistono solo su questo computer: serve una copia di sicurezza altrove.

---

## 4. Cosa sappiamo dell'esportazione glTF

Provata con l'esportatore di Blender, calcolando poi la forma direttamente dal file `.glb` secondo le regole glTF. **Non è mai stata provata in un browser.**

### 4.1 Perché esiste il file "web"

In `sequenza_v1` alcune ossa si allungano o si accorciano (coda fino a circa 1,5 volte) senza trasmetterlo alle ossa figlie. glTF non sa rappresentarlo: da seduto Dante risultava deformato, fino a 0,43 unità di errore su un gatto alto circa 5,4.

In `sequenza_web_v1` le ossa non cambiano più misura e la differenza è passata nelle forme della pelle.

- Rispetto a `sequenza_v1`: differenza massima 0,0014 unità nei 4 fotogrammi confrontati.
- Dal `.blend` al `.glb`: corpo, coda e sole coincidono nei 7 fotogrammi controllati (seduto, alzata, camminata, seduta).
- `camminata_v10`: coincide nei 4 fotogrammi controllati.

### 4.2 Impostazioni usate

```python
sc.frame_start, sc.frame_end = 1, 471   # un solo giro: la scena ne contiene due (1-942)
bpy.ops.export_scene.gltf(
    filepath=OUT, export_format='GLB',
    export_animation_mode='SCENE', export_force_sampling=True,
    export_morph=True, export_morph_normal=False,
    export_attributes=True,              # serve per il contorno dorato
)
```

- Non usare `export_apply=True`: le forme della pelle andrebbero perse.
- Il fotogramma `f` corrisponde al tempo `f / 30`: l'animazione parte da 0,033 s, non da 0.
- L'esportazione crea **13 animazioni separate** (scheletro, corpo, coda, palpebre, ombre...). Vanno fatte partire insieme, oppure unite.
- Alcune forme hanno pesi negativi: non vanno limitati a 0-1. Reimportando il `.glb` in Blender vengono tagliati e il gatto sembra rotto: non usare quel metodo come controllo.

### 4.3 Cosa va perso e va rifatto nel web

| Elemento                   | Situazione                                         | Cosa serve                                                                                                                                                                                                                                                                             |
| -------------------------- | -------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Contorno dorato**        | È un modificatore Solidify, non viene esportato    | Rifarlo con un guscio rovesciato (facce posteriori) spinto lungo le normali. Lo spessore per vertice è già nell'attributo `_CONTORNO`: `0.0115 × _CONTORNO` per corpo e coda, `0.0065 × _CONTORNO` per `Orbit_Ring`. Colore lineare (0.92, 0.50, 0.12). Va calcolato dopo ossa e forme |
| **Colori**                 | Tutti i materiali sono a sola emissione, base nera | Usarli senza luci (tipo `MeshBasicMaterial`), senza tone mapping. In Blender la vista è "Standard"                                                                                                                                                                                     |
| **Alone e raggi del sole** | Trasparenze fatte con nodi, non esportate          | Piccoli shader dedicati                                                                                                                                                                                                                                                                |
| **Ombre sotto le zampe**   | Si muovono, ma la dissolvenza va persa             | Rifare l'opacità in base all'altezza della zampa                                                                                                                                                                                                                                       |
| **Camera**                 | Non inclusa nell'esportazione provata              | Ortografica, scala 8,1, inclinazione 7°. Di lato 90°, di tre quarti 42°                                                                                                                                                                                                                |

### 4.4 Peso: il problema principale

Il `.glb` di un giro pesa **63 MB**, troppo per una pagina web:

- circa 39 MB di forme della pelle (111 per il corpo, 14 per la coda e gli ornamenti);
- circa 20 MB di texture PNG (la più grande è 4096×4096);
- circa 55.000 vertici e 85.000 triangoli in tutto.

Da provare: texture più piccole in WebP o KTX2, compressione meshopt, meno forme. Riducendo le forme aumenta l'errore: con 110 il massimo sul corpo è 0,012 unità. Non è stata misurata la fluidità, e 111 forme possono essere pesanti sui telefoni.

---

## 5. Quale tecnica

|                     | 3D vero nel browser         | Video con sfondo trasparente                             |
| ------------------- | --------------------------- | -------------------------------------------------------- |
| Si può girare       | Sì                          | No, angolo fisso                                         |
| Reagisce all'utente | Molto                       | Solo passando da una clip all'altra                      |
| Lavoro              | Alto (tutto il punto 4)     | Basso                                                    |
| Aspetto             | Da ricostruire e verificare | Identico a Blender                                       |
| Attenzione a        | Peso, telefoni              | Safari richiede un formato trasparente diverso da Chrome |

**Consiglio:** se Dante si vede sempre dallo stesso angolo, partire dal video. Passare al 3D solo se deve girare o muoversi liberamente. La scelta resta all'utente.

**Scelta dell'utente:** 3D vero, perché Dante si deve poter girare.

---

## 6. Fotogrammi utili della sequenza

Primo giro, numerazione di Blender. Il fotogramma 472 è uguale al primo, più avanti nello spazio.

| Parte                      | Fotogrammi |
| -------------------------- | ---------- |
| Seduto                     | 1 - 41     |
| Si alza                    | 41 - 129   |
| In piedi, fermo            | 129 - 133  |
| Cammina (parte e si ferma) | 133 - 336  |
| di cui passo pieno         | 182 - 259  |
| In piedi, fermo            | 336 - 344  |
| Si siede                   | 344 - 436  |
| Seduto                     | 436 - 472  |

- In un giro Dante avanza di **8,714 unità** lungo −Y di Blender (+Z in glTF). Lo spostamento è nell'osso `radice`: per tenerlo sul posto, annullare quella traslazione.
- Un passo completo dura 40 fotogrammi e copre 2,42 unità. A velocità diverse le zampe scivolano.
- Per una camminata senza fine usare `camminata_v10` (1-160, avanzamento nell'oggetto `Dante_avanza`): nella sequenza il passo pieno è più corto del ciclo della coda.
- Il passaggio dalla sequenza alla camminata continua e ritorno **non è mai stato provato**.

---

## 7. Lavoro da fare, in ordine

- [x] Rileggere `AGENTS.md` e i documenti che richiama, e controllare il branch attivo
- [x] Avere dall'utente le risposte del punto 3 (compreso dove metterlo)
- [x] Scegliere la tecnica (punto 5): 3D vero
- [x] Movimento per voltarsi: creato e approvato dall'utente (24 dicembre 2026)
- [x] Prova isolata e mockup: visti dall'utente, che ha scelto i due posti
- [ ] Provarla su un telefono vero e in Safari e Firefox (mai fatto)
- [x] Esportare, alleggerire, rifare contorno, sole e ombre (nella prova)
- [x] Aggiungere la libreria `three` ad `apps/web`
- [x] Confrontare fianco a fianco con Blender: di lato e di tre quarti, seduto, in piedi, mentre cammina
- [x] Gestire `prefers-reduced-motion`: immagine ferma al posto dell'animazione
- [x] Caricare Dante solo quando serve, con un'immagine di attesa
- [x] Metterlo in pausa quando non si vede
- [x] Segnato come decorativo: nessun testo nuovo
- [x] Controllare che `build` passi: include `tooling/observability/check-web-bundle.mjs`
- [ ] Test secondo `docs/development/testing-standard.md`: scritti e passati su una copia (vedi 11.4); **manca il controllo completo del progetto**, da lanciare in WSL
- [ ] Approvazione dell'utente dentro l'app vera

## 8. Ancora aperto sul modello

- **Seduto a riposo:** `Dante_Cat_3D_seduto_animato.blend` (respiro e piccoli movimenti) ha la pittura vecchia e una mesh diversa. Va rifatto sul gatto attuale. Nella sequenza, da seduto, ci sono solo coda, anelli del sole e occhi.
- **Espressioni e reazioni:** non esistono. C'è solo il battito delle palpebre.
- **Piccoli difetti noti**, visibili solo da molto vicino: pittura del fianco leggermente tirata da seduto, qualche filo dorato all'interno della coscia, pieghine vicino al tallone.
- **Documentazione del marchio:** `assets/brand/README.md` elenca solo la mascotte 2D e chiede un passaggio separato per le derivazioni. La cartella `3d/` non è ancora registrata lì.

---

## 9. Prova web isolata (24 dicembre 2026)

`prova-web/dante-3d-prova.html` si apre con un doppio clic e contiene tutto. I pulsanti in alto servono solo alla prova: non sono una proposta di interfaccia.

### 9.1 Il movimento per voltarsi

- Dura 4 secondi (120 fotogrammi). Parte e finisce nella posa in piedi del fotogramma 340.
- In `Dante_Cat_3D_giro_v1.blend`: fotogrammi 1001-1121 (`giro_A`, camminando verso sinistra) e 1201-1321 (`giro_B`, verso destra). In entrambi il muso passa davanti a chi guarda di lato.
- Le zampe fanno passi veri. A terra scivolano al massimo di 0,002 unità per fotogramma.
- Il perno è 1,33 unità davanti alla radice. Finito il giro, il web ruota Dante di 180° su quel punto e riprende dal fotogramma 340.

### 9.2 Il percorso

Seduto, si alza, cammina, si ferma. Se è al bordo si gira. Poi si siede e ricomincia. Il numero di tratti dipende dalla larghezza dello schermo: ogni tratto è lungo 8,714 unità, quindi **su schermi larghi Dante si siede anche a metà strada**. La camminata senza soste (`camminata_v10`) non è usata.

### 9.3 Cosa è stato misurato

| Controllo                          | Risultato                                                                                                      |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| Peso del modello                   | 5,24 MB (era 63 MB). 48 forme del corpo invece di 111, texture 2048 WebP, meshopt                              |
| Errore della riduzione forme       | massimo circa 0,027 unità su un punto; 99,9% sotto 0,004                                                       |
| Confronto con Blender, 12 immagini | sagoma diversa per meno dello 0,7% dei pixel; le differenze sono sui bordi                                     |
| Raccordi del percorso              | nessuno scatto; nessuna deriva dopo 20 giri                                                                    |
| Fluidità                           | 120 fotogrammi al secondo nel browser dell’app; 8 ms per immagine in Edge. Solo su questo computer (Intel Arc) |
| `prefers-reduced-motion`           | Dante resta seduto e fermo                                                                                     |

**Non provato:** telefoni veri, Safari, Firefox. Su sfondo scuro le ombre non si vedono; il corpo si legge grazie al contorno dorato.

### 9.4 Rifare i file

In `prova-web/sorgenti/`, in quest'ordine: `giro.py` (crea il giro), `esporta.py` (fa il `.glb`), `alleggerisci.mjs`, `costruisci.mjs` (fa la pagina). `scatti.mjs`, `render.py` e `percorso.js` servono ai controlli.

---

## 10. Mockup nelle schermate dell'app (24 dicembre 2026)

`prova-web/dante-mockup.html` mostra Dante sopra **foto vere** dell'app (accesso e home, computer e telefono), prese da una copia temporanea in modalità di prova. Il codice dell'app non è stato toccato. È servito all'utente per scegliere i posti (punto 3).

- Posti confrontati: accesso sotto il testo, accesso a tutta larghezza, chat, davanti ai mondi, striscia del giorno.
- Movimenti confrontati: in continuo (scelta attuale), una volta, al clic, fermo.
- Nell'accesso da telefono Dante non ha posto: sotto i 900 px il riquadro del marchio è nascosto.
- "Seduto a riposo" non esiste ancora (punto 8): quando si ferma, nel mockup resta immobile.

---

## 11. Dante nell'app (24 dicembre 2026)

Codice: `apps/web/src/platform/mascot/`. Modelli leggeri: `assets/` nella stessa cartella.

### 11.1 Accesso, sotto il testo

- Attraversa il riquadro del marchio, si gira e torna indietro (percorso del punto 9.2).
- Alto fino a 200 px. Si rimpicciolisce se c'è meno spazio; sotto i 70 px non appare, per non coprire il testo. Il testo è rimasto dov'era.
- Trascinandolo gira su se stesso, solo in orizzontale. Quando lo si lascia torna di profilo. Nella prova la vista restava ruotata e si poteva inclinare: nell'app finiva sopra la nota in fondo.
- Sotto i 900 px di larghezza (telefoni) il riquadro del marchio è nascosto: Dante non c'è e non viene scaricato.

### 11.2 Home, striscia del giorno

- Sostituisce il personaggio verde. Cammina sul posto, nel punto dell'ora attuale, e avanza con l'orario. Alto 46 px, per stare tra l'etichetta dell'ora e la strada.
- All'inizio e alla fine della giornata si ferma prima del bordo, così resta intero.
- Usa la camminata continua (`camminata_v10`, 160 fotogrammi) in un modello più piccolo. Non si può ruotare.

### 11.3 Aggiungere un movimento alla striscia

Idea dell'utente: se mette musica, Dante porta le cuffie e muove la testa a ritmo. Cuffie e movimento sono pronti in un file a parte e sono **approvate** il 24/12/2026 ma non ancora nell'app (vedi 11.8). Nell'app non è stato trovato un lettore musicale.

1. Creare il movimento in un `.blend` nuovo, sul posto. L'ultima posa deve combaciare con la prima. Farlo approvare.
2. Esportarlo come clip dentro `dante-ribbon.glb` (`esporta_camminata.py`, poi `alleggerisci.mjs`).
3. Aggiungere una riga in `mascot-moves.ts`. Un test controlla che la clip e le sue ombre esistano davvero nel modello.
4. Far scegliere il movimento a `day-ribbon.tsx` (`move="walk"` oggi è fisso). Quando cambiarlo lo decide l'utente.

Per la musica resta da decidere: da dove arriva la musica, e se il ritmo va seguito davvero o basta un movimento a tempo fisso. Il passaggio morbido da un movimento all'altro non è ancora fatto.

### 11.4 Misure e controlli

| Voce                                         | Risultato                                                                    |
| -------------------------------------------- | ---------------------------------------------------------------------------- |
| Modello accesso                              | 4,56 MB, texture 1024                                                        |
| Modello striscia                             | 1,50 MB, 20 forme, texture 512                                               |
| Camminata leggera e Blender, 2 immagini      | sagoma diversa per meno dell'1% dei pixel                                    |
| Codice 3D                                    | circa 170 kB compressi, scaricato solo quando Dante è visibile               |
| Movimento ridotto, niente 3D, errore di rete | resta l'immagine ferma; con movimento ridotto il modello non viene scaricato |

I controlli sono stati fatti su una copia temporanea del progetto, in Edge. **Non provato:** telefoni veri, Safari, Firefox, app con server e dati veri.

### 11.5 Rifare i file dell'app

```text
esporta.py           -> dante.glb, dante.json
esporta_camminata.py -> cammina.glb, cammina.json
node alleggerisci.mjs dante.glb   dante-crossing.glb 1024 dante.json
node alleggerisci.mjs cammina.glb dante-ribbon.glb   512  cammina.json camminata
```

Le immagini ferme si rifanno con `immagini-ferme/still.mjs`, da copiare in `apps/web`.

### 11.6 Cuffie, prima versione (24 dicembre 2026, superata)

L'utente ha chiesto cuffie allineate meglio alle orecchie e la vista di fronte: vedi 11.7.

File: `Dante_Cat_3D_cuffie_v1.blend`, fotogrammi 2001-2161 (segnaposto `Musica`). Si apre già su quel tratto. Anteprima: `prova-web/dante-cuffie.html`. **Nell'app non è entrato niente.**

- **Cuffie:** padiglioni sulle orecchie, archetto dietro la testa, fronte libera. Posizioni chieste dall'utente. Sono un oggetto separato, `Cuffie`, agganciato all'osso `testa`: il gatto non è stato toccato. Fuori dal tratto `Musica` sono nascoste.
- **Movimento:** Dante è fermo in piedi e muove testa e collo, un colpo ogni 20 fotogrammi (90 al minuto). Le zampe restano a terra. A un certo punto chiude gli occhi. Dura 160 fotogrammi e si ripete senza salti.
- **Verificato:** prima e ultima posa uguali; zampe ferme; forme del gatto uguali a `giro_v1`, e pose uguali nei 17 fotogrammi confrontati. L'archetto entra nella testa al massimo di 0,016 unità, nei 7 fotogrammi controllati. Le punte delle orecchie attraversano i cuscinetti.
- **Suono:** il ritmo dell'anteprima è solo una prova, generata dalla pagina.
- **Da fare dopo l'approvazione:** passi 2-4 di 11.3, passaggio morbido dalla camminata, comparsa delle cuffie, quando parte il movimento e da dove viene la musica.

Sorgenti in `prova-web/sorgenti/cuffie/`: `cuffie_texture.py`, `musica.py`, `esporta_musica.py`, poi `alleggerisci.mjs ... musica` e `musica-fai.mjs` (da lanciare in `apps/web`; i percorsi sono quelli della cartella di lavoro temporanea).

### 11.7 Scena della musica in piedi (24 dicembre 2026, superata)

L'utente la vuole da seduto, con le cuffie più avanti e senza farle comparire dal nulla: vedi 11.8.

Richiesta dell'utente: quando parte la musica, se Dante sta camminando si ferma, si gira di fronte e muove la testa con le cuffie. File: `Dante_Cat_3D_cuffie_v2.blend`. Anteprima: `prova-web/dante-musica.html`. **Nell'app non è entrato niente.**

| Tratto          | Fotogrammi  | Cosa succede                                                     |
| --------------- | ----------- | ---------------------------------------------------------------- |
| `Cammina`       | 2001 - 2161 | Passo della sequenza, sul posto, si ripete                       |
| `Fermata`       | 2201 - 2301 | La fermata già approvata (240-340 della sequenza)                |
| `Giro_fronte`   | 2401 - 2481 | Un quarto di giro verso chi guarda; alla fine arrivano le cuffie |
| `Musica_fronte` | 2501 - 2661 | Testa a ritmo, 90 colpi al minuto, si ripete                     |
| `Giro_lato`     | 2701 - 2781 | Le cuffie spariscono e Dante torna di lato                       |
| `Ripartenza`    | 2801 - 2868 | La partenza già approvata, poi di nuovo `Cammina`                |

- **Allineamento:** posizione e inclinazione dei padiglioni sono calcolate sul bordo esterno dell'orecchio, non a occhio. Destra e sinistra sono uguali.
- **Attese:** dopo l'accensione Dante finisce il passo (al massimo 1,3 secondi), poi 3,3 per fermarsi e 2,7 per girarsi.
- **Verificato:** ogni tratto finisce nella posa in cui inizia il successivo; nessuno scatto in quattro prove con accensioni e spegnimenti in momenti diversi; movimenti di `giro_v1` uguali nei 17 fotogrammi confrontati.
- **Da sapere per l'app:** qui la camminata è quella della sequenza, non `camminata_v10` che sta ora nella striscia. Serve la miscela di due clip (`setMix` in `mascot-scene-prova.ts`) e bisogna nascondere le cuffie quando la loro scala è quasi zero. Di fronte la coda sta dietro la testa e il sole tocca l'etichetta dell'ora.
- **Musica nell'app:** la accende il pulsante "Ascolta musica", senza suono (vedi 11.17).

Sorgenti in `prova-web/sorgenti/cuffie/`: `musica2.py`, `esporta_scena.py`, `alleggerisci.mjs`, `scena-fai.mjs`.

### 11.8 Scena della musica da seduto (approvata il 24 dicembre 2026)

Richieste dell'utente: cuffie più avanti sulle orecchie (ma non troppo), Dante **seduto** di fronte, cuffie che non compaiono dal nulla ma **le porta la coda**, ritmo regolare se si preme "Ascolta musica" e non c'è un brano. File: `Dante_Cat_3D_cuffie_v5.blend`. Anteprima: `prova-web/dante-ascolta-v3.html`. **Nell'app non è entrato niente.**

| Tratto          | Fotogrammi  | Cosa succede                                                                       |
| --------------- | ----------- | ---------------------------------------------------------------------------------- |
| `Cammina`       | 2001 - 2161 | Passo della sequenza, sul posto, si ripete                                         |
| `Fermata`       | 2201 - 2301 | La fermata già approvata                                                           |
| `Giro_fronte`   | 2401 - 2473 | Un quarto di giro verso chi guarda                                                 |
| `Siede`         | 2501 - 2585 | La seduta già approvata, vista di fronte                                           |
| `Cuffie_su`     | 2601 - 2701 | La coda va dietro, prende le cuffie da dietro la schiena e le mette sulle orecchie |
| `Musica_seduto` | 2751 - 2911 | Testa a ritmo, 90 colpi al minuto, si ripete                                       |
| `Cuffie_giu`    | 2951 - 3043 | La coda toglie le cuffie e le riporta dietro la schiena                            |
| `Si_alza`       | 3051 - 3136 | L'alzata già approvata                                                             |
| `Giro_lato`     | 3151 - 3223 | Torna di lato e recupera lo spostamento fatto sedendosi                            |
| `Ripartenza`    | 3251 - 3318 | La partenza già approvata, poi di nuovo `Cammina`                                  |

- **Orecchie:** in `cuffie_v3` si infilavano nei cuscinetti. L'utente le ha chieste girate verso l'esterno: ora ruotano di 45 gradi (70 in `cuffie_v4`, troppi per l'utente: di fronte il rosa si deve vedere solo in parte) poco prima che arrivino le cuffie e si raddrizzano quando se ne vanno. Le cuffie sono più larghe di circa un decimo per lato. In 37 fotogrammi controllati (`c_infila.py`) l'orecchio resta fuori dalle cuffie; solo mentre vengono tolte un punto le sfiora di 0,002, non visibile.
- **Come escono le cuffie:** nascono piccole dentro il corpo ed escono dalla schiena verso la punta della coda. Di fronte il corpo le copre; di lato si vede l'uscita dalla schiena.
- **Attese:** da quando si preme a quando la testa comincia a muoversi passano circa 11-13 secondi.
- **Verificato:** i dieci tratti si attaccano con scarto zero; nessuno scatto in cinque prove con accensioni e spegnimenti in momenti diversi; movimenti di `giro_v1` uguali nei 17 fotogrammi confrontati.
- **Etichetta dell'ora, scelta del 25/12/2026:** da seduto Dante sarebbe alto fino all'etichetta, quindi **si riduce del 18%** mentre si siede e torna alla sua misura mentre si alza; l'etichetta non si muove. Confronto in `prova-web/dante-etichetta.html`. Controllato a otto ore del giorno: Dante e le cuffie non toccano mai l'etichetta. Verso le 12 e le 15 il punto giallo dell'ora, che segue la curva, si vede dietro la testa.
- **Da sapere per l'app:** valgono le note tecniche di 11.7 (`setMix`, cuffie nascoste quando la scala è quasi zero).
- **Comando "Ascolta musica", scelto il 25/12/2026:** pulsante tra la data e la striscia, **icona con scritta** ("Ascolta musica" a riposo, "Ferma musica" in arancione quando è attivo); sugli schermi stretti e sul telefono **solo l'icona**, sul telefono accanto al saluto. Immagine in `prova-web/pulsante-musica.png`, versione A. Nel costruirlo: larghezza fissa, così la striscia non si sposta quando cambia la scritta, e nome leggibile dai lettori di schermo anche quando c'è solo l'icona.
- **Suono:** nessuno, deciso il 25/12/2026 (vedi 11.17).
- **Prova funzionante, approvata il 25/12/2026:** pulsante e scena costruiti in una copia separata della home; i file pronti da portare nel progetto sono in `prova-web/sorgenti/musica-app/`. Non è nel progetto e i nuovi test non sono ancora nel registro.
- **Da costruire:** serve prima la versione di partenza concordata con Mattia (`ONBOARDING.md`, sezione 8).

Sorgenti in `prova-web/sorgenti/cuffie/`: `musica5.py`, `esporta_scena.py`, `ascolta-fai.mjs`, `ascolta-pagina.ts`.

### 11.9 Movimenti durante la giornata (mockup del 25 dicembre 2026, non approvato)

**Esito: movimenti bocciati dall'utente il 25/12/2026** ("sembra che si stia slogando tutto": dorme, si stiracchia, si lava; "un po' tutti strani"). Causa misurata: gomito chiuso fino a 7 gradi e ginocchio fino a 15 (nella camminata approvata mai sotto 79 e 72), braccio girato su se stesso fino a 76 gradi (nella camminata 5). Da rifare partendo da video di gatti veri, con limiti alle articolazioni.

Richiesta dell'utente: Dante fa movimenti diversi durante la giornata. Mockup: `prova-web/dante-giornata.html`. **Movimenti e orari sono una proposta**, niente è nell'app.

- **Movimenti nuovi:** dorme (si accuccia, dorme, si sveglia), si stiracchia, si guarda intorno, si lava, fa l'agguato e salta, gioca con una luce, guarda la luna, saluta, si gode le coccole.
- **Orari proposti:** 00:00 dorme, 06:30 si stiracchia, 10:00 si guarda intorno, 13:00 si lava, 16:00 agguato e salto, 17:00 gioca con la luce, 19:30 guarda la luna, 22:30 dorme. Nelle altre ore cammina.
- **Quando si interagisce:** clic su Dante per le coccole, saluto all'apertura dell'app, "Ascolta musica" (già approvata).
- **Nella striscia il cielo è disegnato:** il sole è verso le 12 e la luna verso le 21, quindi alle 19 non c'è un tramonto da guardare.
- Da seduto e nel salto Dante si riduce del 18%, come scelto per la musica.
- **Verificato:** gli agganci fra i tratti hanno scarto zero; una giornata intera scorre senza blocchi. **Non verificato:** telefoni veri, Safari, Firefox, peso nell'app.
- Sorgenti in `prova-web/sorgenti/giornata/`.

### 11.10 Sonno rifatto dai video (25 dicembre 2026, superato da 11.11)

File: `Dante_Cat_3D_giornata_v2.blend`; anteprima `prova-web/dante-sonno.html`; sorgenti in `prova-web/sorgenti/giornata-v2/`.

- **Sequenza:** si siede, fa due passettini avanti con le zampe, scende con il petto, appoggia la testa sulle zampe, dorme respirando, si sveglia e si rialza.
- **Articolazioni:** gomiti e ginocchia si piegano come cerniere, nel loro piano, senza torcersi. Gomito fra 52 e 168 gradi, ginocchio fra 30 e 160.
- **Coda:** l'utente ha bocciato l'attaccatura della prima versione, che forzava la coda verso destra. Ora esce a sinistra come da seduto, abbraccia il fianco e porta il sole davanti al muso. Piega massima all'attacco 39 gradi (prima 81 poco dopo l'attacco).
- **Controlli eseguiti:** nessuno scarto fra un pezzo e l'altro; nessun contatto fra coda (dal terzo osso) e corpo, misurato ogni 3 fotogrammi; zampe che affondano al massimo di 0,06 unità.
- **Riferimenti:** video 2 (secondi 53-62) per la posa; video 4 (secondi 53-61) per come si sdraia. Servono solo per studiare le pose, non sono nel progetto.
- **Stiracchiata:** bozza nello stesso file, non ancora mostrata. Resta una piega spigolosa al gomito da correggere.

### 11.11 Tutti i movimenti rifatti (25 dicembre 2026, giudicati, vedi 11.12)

File: `Dante_Cat_3D_giornata_v3.blend`. Anteprime: `prova-web/dante-movimenti.html` (uno alla volta, con il video accanto) e `prova-web/dante-giornata-v2.html` (nella striscia del giorno). Sorgenti in `prova-web/sorgenti/giornata-v3/`.

Giudizio dell'utente sul sonno 11.10: "quando si sdraia la zampa davanti fa uno strano movimento con il gomito, la zampa è sollevata". Causa: i due gomiti si scambiavano di lato passando sotto il petto, e la punta della zampa restava a 0,12 unità da terra. L'utente ha chiesto di rifare anche le altre pose e darà il giudizio alla fine.

- **Regole per tutti i movimenti:** il gomito resta dalla sua parte del corpo; vicino a terra si apre verso l'esterno invece di sprofondare; la zampa appoggiata è piatta; i passaggi non si fermano a ogni posa chiave.
- **Dai video:** sonno, stiracchiata (video 4, secondi 1-9), lavaggio (la testa scende verso la zampa, che resta all'altezza del petto), agguato (video 1, secondi 19-31, solo la posizione bassa).
- **Senza video:** salto, gioco con la zampa, sguardo intorno, luna, saluto, coccole.
- **Stiracchiata:** due forme correttive nuove, `Gomito_steso_L` e `Gomito_steso_R`, attive solo in quel movimento. La forma di Dante negli altri movimenti non cambia.
- **Controlli eseguiti:** 32 agganci fra movimenti senza scarto; nessun gomito dalla parte sbagliata; coda mai a contatto con il corpo e braccia mai sotto terra (sonno, stiracchiata, salto, gioco, lavaggio, saluto, sguardo intorno, coccole; ogni 3 fotogrammi). La zampa tocca la testa solo quando si strofina la guancia. Una giornata intera scorre senza blocchi.
- **Non verificato:** telefoni veri, Safari, Firefox. Niente è nell'app.

### 11.12 Correzioni dopo il giudizio (25 dicembre 2026, giudicate, vedi 11.13)

File: `Dante_Cat_3D_giornata_v4.blend`. Anteprime: `prova-web/dante-movimenti-v2.html` e `prova-web/dante-giornata-v3.html`. Sorgenti in `prova-web/sorgenti/giornata-v4/`.

Giudizio dell'utente su 11.11 (25/12/2026):

- **Vanno bene:** si stiracchia, si guarda intorno, guarda la luna, coccole. Agli ultimi tre l'utente ha chiesto di aggiungere micro-movimenti delle orecchie.
- **Dorme:** la zampa davanti ha uno scalino; cerchiata anche la zona scura fra pancia e gomito.
- **Si lava e gioca:** il movimento della zampa non è naturale, e alzandosi si porta dietro un pezzo di petto. Mancano i cuscinetti.
- **Agguato:** davanti deve restare fermo, si muove solo la parte di dietro.
- **Saluta:** no alla zampa alzata; il gatto quando saluta si struscia.

Cosa è cambiato:

- **Pelle:** la pelle del petto e della pancia era legata all'avambraccio e ruotava con lui. Ora ha pesi puliti, solo nei movimenti rifatti, con le forme `Pelle_00`-`Pelle_39`. Nel sonno la pancia si appoggia a terra.
- **Zampa del sonno:** il polso scende a terra e la zampa continua dritta dall'avambraccio.
- **Cuscinetti:** dipinti sotto le quattro zampe in un'immagine nuova (`f_color_cuscinetti`), con un rilievo di 0,022 unità. La pittura del resto del corpo non cambia.
- **Si lava, gioca, agguato, saluta:** rifatti guardando video di gatti veri (YouTube `OVKB4QpA7yU`, `p_cCcMUs-pI`, `6a6eaDBz0lc`, `FLR3WTEmOfg`). I video servono solo da riferimento e non sono nel progetto. Il saluto parte e finisce in piedi, senza sedersi.
- **Orecchie:** si muovono una per volta, con giri lenti e scatti veloci.

Controlli eseguiti: 32 agganci fra movimenti senza scarto; coda mai a contatto con il corpo; nei movimenti già approvati le ossa del corpo sono identiche a v3 (cambiano solo le orecchie, dove richiesto); una giornata intera scorre senza blocchi; le pagine non sbordano su schermo largo e a 390 px.

**Non verificato:** telefoni veri, Safari, Firefox. Niente è nell'app. La scena della musica già approvata non ha ancora i cuscinetti.

### 11.13 Seconda correzione (25 dicembre 2026, giudicata, vedi 11.14)

File: `Dante_Cat_3D_giornata_v5.blend`. Anteprime: `prova-web/dante-movimenti-v3.html` e `prova-web/dante-giornata-v4.html`. Sorgenti in `prova-web/sorgenti/giornata-v5/`.

Giudizio dell'utente su 11.12 (25/12/2026), guardando di lato:

- **Dorme:** la zampa si porta ancora dietro il petto.
- **Si stiracchia:** anche qui si porta dietro il petto, e la zampa sembra slogata. (Prima era stata giudicata buona.)
- **Agguato:** la parte dietro deve partire lenta e poi andare un po' più veloce.
- **Gioca:** non si capisce.
- Lavaggio, saluto, guarda intorno, luna e coccole: nessuna osservazione, quindi non toccati. Non sono ancora approvati in modo esplicito.

Cosa è cambiato:

- **Pelle dietro al gomito** (sonno, stiracchiata, agguato): il torace non segue più il braccio, il distacco è netto subito dietro al gomito (`pelle_lib5.py`). Nel sonno la pancia non viene più tirata verso terra.
- **Sonno:** petto più basso e zampe più vicine al corpo.
- **Stiracchiata:** il braccio era girato di oltre 120 gradi rispetto al petto. Ora i gomiti stanno sotto le spalle e gli avambracci a terra; le zampe davanti fanno un altro passo quando il gatto si rialza.
- **Agguato:** più lungo di 26 fotogrammi, dondolio che accelera.
- **Gioca:** nella pagina dei movimenti la luce non era disegnata. Ora si vede: arriva, due tocchi la fanno scappare, al terzo la tiene sotto la zampa, sbircia, e la luce sguscia via. L'oggetto con cui gioca è una **proposta**, da decidere con l'utente.

Controlli eseguiti: 32 agganci senza scarto; coda mai a contatto con il corpo; ossa identiche a v4 in guarda, luna, coccole e camminata; durante l'agguato testa e zampe davanti ferme; una giornata intera scorre senza blocchi; le pagine non sbordano su schermo largo e a 390 px.

**Non verificato:** telefoni veri, Safari, Firefox. Niente è nell'app. La scena della musica già approvata non ha ancora i cuscinetti.

### 11.14 Spalla al suo posto e gomitolo (25 dicembre 2026, va bene per ora)

File: `Dante_Cat_3D_giornata_v6.blend`. Anteprime: `prova-web/dante-movimenti-v5.html` e `prova-web/dante-giornata-v6.html` (solo gomitolo); il confronto fra gomitolo e stella resta in `dante-movimenti-v4.html` e `dante-giornata-v5.html`. Sorgenti in `prova-web/sorgenti/giornata-v6/`.

Giudizio dell'utente su 11.13 (25/12/2026), con due registrazioni in cui ha cerchiato i punti:

- **Dorme:** non va ancora. Cerchiato il blocco fra ginocchio e gomito, da sdraiato e mentre si alza.
- **Si lava:** la zampa davanti sembra ancora più slogata. Cerchiati il gomito e la zona sotto il braccio.
- **Gioca:** al posto della luce un gomitolo, oppure una stella.

**Causa trovata:** nella posa seduta la spalla è scivolata in basso dentro il petto (il gomito è circa 0,7 unità più giù rispetto a quando Dante è in piedi). Partendo da lì, ogni volta che si sdraiava o alzava la zampa il braccio trascinava il fianco. In più il calcolo apriva il gomito verso l'esterno.

Cosa è cambiato:

- **Spalla** (`base6.py`, parametri `sp`, `spL`, `spR`): torna nella posizione di quando è in piedi mentre la zampa si alza o il gatto si sdraia. L'apertura forzata del gomito si può spegnere (`ch_a`).
- **Sonno:** petto orizzontale, zampe distese in avanti, mento sulle zampe. Il braccio ruota di circa 15 gradi rispetto a quando è in piedi (erano 66).
- **Lavaggio:** nella leccata il braccio ruota di circa 9 gradi (erano 55); quando passa la zampa sull'orecchio la testa scende verso la zampa.
- **Gioca:** la zampa si appoggia all'altezza del gioco. **Scelto dall'utente il gomitolo** (25/12/2026), dopo il confronto con la stella. Lo disegna la pagina (`gomitolo.ts`), non è nel file Blender.

Giudizio dell'utente su sonno e lavaggio (25/12/2026): **"per ora vanno bene, ma c'è margine di miglioramento"**. Si può andare avanti con questa versione, ma non è un'approvazione definitiva. L'utente non ha indicato che cosa migliorare. Punti notati durante i controlli:

- nel sonno gli avambracci entrano di poco nel pavimento (circa 0,05);
- nel lavaggio, visto di fronte, la zampa tocca il muso.

Controlli eseguiti: 32 agganci senza scarto; nel sonno coda mai a contatto con il corpo; zampe sempre a portata nel sonno e nel gioco, scarto massimo 0,09 nel lavaggio mentre la zampa sale; ossa identiche a v5 in tutti gli altri movimenti (camminata, stiracchiata, agguato, guarda, luna, saluto, coccole, musica); viste di lato negli stessi momenti cerchiati; una giornata intera scorre senza blocchi; le pagine non sbordano su schermo largo e a 390 px. Restano gli avambracci circa 0,05 sotto il pavimento nel sonno.

**Non verificato:** telefoni veri, Safari, Firefox. Niente è nell'app. La scena della musica già approvata non ha ancora i cuscinetti.

### 11.15 Rifinitura di zampe e muso (approvata il 25 dicembre 2026)

File: `Dante_Cat_3D_giornata_v7.blend`. Anteprime: `prova-web/dante-movimenti-v6.html` e `prova-web/dante-giornata-v7.html`. Sorgenti in `prova-web/sorgenti/giornata-v7/`.

**Approvata dall'utente il 25/12/2026.** Gli orari della giornata sono in 11.17.

Richiesta dell'utente (25/12/2026): rifinire i movimenti di 11.14, cioè zampe nel pavimento e zampa sul muso.

- **Pavimento** (sonno, e per lo stesso difetto anche stiracchiata e agguato): la parte che affondava di più era il polso, circa 0,12 nel sonno e 0,10 negli altri due. La zampa ora poggia piatta e il gomito tocca terra in modo graduale (`base7.py`).
- **Muso** (lavaggio): la zampa entrava nella testa fino a 0,27. Ora la sfiora: al massimo 0,04.
- Gli altri movimenti non sono cambiati (ossa identiche a v6).

Controlli eseguiti: 32 agganci senza scarto; polsi e avambracci sopra il pavimento in sonno, stiracchiata e agguato; la parte bassa delle zampe dietro resta circa 0,03 sotto nel sonno; coda mai a contatto con il corpo; mento e zampe separati mentre dorme; zampa e muso misurati ogni 5 fotogrammi in tutto il lavaggio; viste di lato e di fronte; una giornata intera scorre senza blocchi; le pagine non sbordano su schermo largo e a 390 px. Nell'agguato i gomiti restano appena sollevati (circa 0,13).

**Non verificato:** telefoni veri, Safari, Firefox. Niente è nell'app. I cuscinetti nella scena della musica sono in 11.16.

### 11.16 Cuscinetti nella scena della musica (approvata il 25 dicembre 2026)

File: `Dante_Cat_3D_cuffie_v6.blend`. Anteprima: `prova-web/dante-ascolta-v4.html`. Sorgenti e modello per l'app (`dante-listening.glb`) in `prova-web/sorgenti/cuffie-v6/`.

Richiesta dell'utente (25/12/2026): mettere i cuscinetti anche nella scena della musica, già approvata in 11.8, senza cambiare i movimenti.

- Rispetto a `cuffie_v5` cambiano solo colore e un leggero rilievo sotto le zampe (354 punti su 19494, al massimo 0,022). Ossa, ombre, cuffie e tempi sono identici.
- Da seduto di fronte i cuscinetti non si vedono, perché le zampe poggiano a terra. Si vedono da dietro, quando cammina.
- In `prova-web/sorgenti/musica-app/` il modello è già quello con i cuscinetti, lo stesso usato nei controlli. Quello di prima è in `prova-web/sorgenti/cuffie/dante-listening-senza-cuscinetti.glb`.
- **Senza cuscinetti restano** i due modelli della camminata, `dante-ribbon.glb` (home) e `dante-crossing.glb` (accesso).

Controlli eseguiti sulla copia separata della home: 47 test di mascotte e striscia passati con il modello nuovo; scena accesa e spenta senza errori.

**Non verificato:** telefoni veri, Safari, Firefox. Niente è nell'app.

### 11.17 Orari della giornata (approvati il 25 dicembre 2026)

| Orario        | Movimento             |
| ------------- | --------------------- |
| 00:00 - 06:30 | Dorme                 |
| 06:30 - 07:30 | Si stiracchia         |
| 07:30 - 10:00 | Cammina               |
| 10:00 - 11:30 | Si guarda intorno     |
| 11:30 - 13:00 | Cammina               |
| 13:00 - 14:00 | Si lava               |
| 14:00 - 16:00 | Cammina               |
| 16:00 - 17:00 | Fa l'agguato e salta  |
| 17:00 - 18:30 | Gioca con il gomitolo |
| 18:30 - 19:30 | Cammina               |
| 19:30 - 21:00 | Guarda la luna        |
| 21:00 - 22:30 | Cammina               |
| 22:30 - 24:00 | Dorme                 |

Senza orario: saluta all'apertura dell'app, coccole quando lo si accarezza, musica con il pulsante "Ascolta musica".

**Nessun suono, deciso dall'utente il 25/12/2026:** il pulsante "Ascolta musica" avvia solo la scena, Dante si muove a ritmo in silenzio. Il "Suono di prova" esiste solo nelle anteprime e non va portato nell'app.

Sono gli orari dell'anteprima `prova-web/dante-giornata-v7.html`. Portati nell'app: vedi 11.18.

### 11.18 Dante nell'app (approvato dall'utente il 25 dicembre 2026)

L'utente ha scelto da dove partire: ramo di onboarding unito a `codex/phase-2-ai`. Il merge è nel ramo locale `feature/dante-mascot-3d`, senza conflitti e senza push. Il lavoro su Dante è registrato nello stesso ramo, solo in locale.

**La cartella `prova-web/` non è in Git**, come i `.blend`: contiene anteprime e sorgenti pesanti e sta solo sul computer dell'utente. Serve una copia di sicurezza.

- **Un solo modello per la striscia:** `dante-day.glb` (6,48 MB), da `giornata_v7`, con camminata, musica e movimenti della giornata, tutti con i cuscinetti. Sostituisce `dante-ribbon.glb` e il `dante-listening.glb` previsto in 11.8. Si rifà con i file in `prova-web/sorgenti/giornata-app/`. I tre tratti superati (`Siede`, `Si_alza`, `Ripartenza`) sono esclusi.
- **Codice** in `apps/web/src/platform/mascot/`: `mascot-schedule.ts` (orari), `mascot-day.ts` (movimenti e ordine), `mascot-yarn.ts` (gomitolo), `dante-walker.tsx`. Il pulsante è `music-toggle.tsx`.
- **Saluto:** una volta per ogni apertura dell'app, non a ogni ritorno sulla home. Poi Dante fa quello che prevede l'ora.
- **Coccole:** clic su Dante. Mentre ascolta la musica il clic non fa niente.
- **Ritmo:** la scena della musica ha i tempi approvati. Se dorme o è seduto di lato, si alza un po' più in fretta (1,8 volte, come nell'anteprima). Lo stesso per le coccole.
- **Movimento ridotto:** resta l'immagine ferma, che cambia quando si preme il pulsante.
- **Pagina di accesso:** non cambiata, `dante-crossing.glb` resta senza cuscinetti.

Controlli eseguiti: 1916 test web, 170 test nel browser con dati di prova, tipi, lint, architettura e registro dei test passati. Il controllo del formato segnala solo `ONBOARDING.md`, già così prima. Nel browser Dante è stato guardato in sette momenti della giornata, più saluto, coccole e musica accesa mentre dorme.

**Non verificato da Claude:** app vera dopo l'accesso, telefoni veri, Safari, Firefox, controllo completo del progetto (`verify-all-current-tests-local.sh`). Il ramo unito contiene due aggiornamenti del database (`20261224_229`, `20261225_230`) non applicati al database locale.
