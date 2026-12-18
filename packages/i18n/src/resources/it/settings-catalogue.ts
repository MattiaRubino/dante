export const catalogue = {
  appearance: {
    title: 'Aspetto',
    items: [
      { label: 'Tema', options: ['Sistema', 'Chiaro', 'Scuro'], detail: null },
      {
        label: 'Colore principale',
        options: ['Arancio', 'Blu', 'Viola', 'Verde'],
        detail: null,
      },
      { label: 'Densità', options: ['Comoda', 'Compatta'], detail: null },
      {
        label: 'Sfondo della Home',
        options: ['Immagine', 'Tinta unita'],
        detail: null,
      },
      {
        label: 'Trasparenza dei pannelli',
        options: ['Standard', 'Ridotta'],
        detail: null,
      },
    ],
  },
  notifications: {
    title: 'Notifiche',
    items: [
      {
        label: 'Promemoria',
        options: ['Nell’app', 'Email', 'Entrambi'],
        detail: null,
      },
      {
        label: 'Eventi imminenti',
        options: ['5 minuti prima', '15 minuti prima', '1 ora prima'],
        detail: null,
      },
      {
        label: 'Riepilogo',
        options: ['Ogni mattina', 'Ogni settimana', 'Mai'],
        detail: null,
      },
      {
        label: 'Modifiche condivise',
        options: ['Tutte', 'Solo menzioni', 'Nessuna'],
        detail: null,
      },
      {
        label: 'Non disturbare',
        options: ['Disattivato', 'Durante la notte', 'Nel fine settimana'],
        detail: null,
      },
      { label: 'Suoni', options: ['Sì', 'No'], detail: null },
    ],
  },
  accessibility: {
    title: 'Accessibilità',
    items: [
      {
        label: 'Dimensioni del testo',
        options: ['Standard', 'Grandi', 'Molto grandi'],
        detail: null,
      },
      { label: 'Contrasto', options: ['Standard', 'Elevato'], detail: null },
      {
        label: 'Riduci movimento',
        options: ['Sistema', 'Sì', 'No'],
        detail: null,
      },
      { label: 'Sottotitoli', options: ['Sì', 'No'], detail: null },
      {
        label: 'Evidenzia focus',
        options: ['Standard', 'Marcato'],
        detail: null,
      },
    ],
  },
  personalization: {
    title: 'Personalizzazione',
    items: [
      { label: 'Come chiamarti', options: ['Nome', 'Alias'], detail: null },
      {
        label: 'Stile delle risposte',
        options: ['Diretto', 'Amichevole', 'Formale'],
        detail: null,
      },
      {
        label: 'Livello di dettaglio',
        options: ['Sintetico', 'Equilibrato', 'Approfondito'],
        detail: null,
      },
      {
        label: 'Suggerimenti nella Home',
        options: ['Sempre', 'Su richiesta', 'Mai'],
        detail: null,
      },
      {
        label: 'Contesto dei Mondi',
        options: ['Solo il Mondo aperto', 'Mondi selezionati'],
        detail: null,
      },
    ],
  },
  voice: {
    title: 'Voce e contenuti multimediali',
    items: [
      {
        label: 'Lingua della voce',
        options: ['Automatica', 'Italiano', 'Inglese'],
        detail: null,
      },
      {
        label: 'Velocità di lettura',
        options: ['Lenta', 'Normale', 'Veloce'],
        detail: null,
      },
      {
        label: 'Trascrizione',
        options: ['Manuale', 'Automatica'],
        detail: null,
      },
      {
        label: 'Riproduzione automatica',
        options: ['Sempre', 'Solo Wi-Fi', 'Mai'],
        detail: null,
      },
      {
        label: 'Qualità dei media',
        options: ['Automatica', 'Alta', 'Risparmio dati'],
        detail: null,
      },
    ],
  },
  calendar: {
    title: 'Calendario e Timeline',
    items: [
      {
        label: 'Vista iniziale',
        options: ['Giorno', 'Settimana', 'Mese'],
        detail: null,
      },
      {
        label: 'Inizio settimana',
        options: ['Lunedì', 'Domenica'],
        detail: null,
      },
      {
        label: 'Intervallo griglia',
        options: ['15 minuti', '30 minuti', '1 ora'],
        detail: null,
      },
      {
        label: 'Durata dei nuovi eventi',
        options: ['30 minuti', '1 ora'],
        detail: null,
      },
      { label: 'Mostra fine settimana', options: ['Sì', 'No'], detail: null },
      { label: 'Numeri settimana', options: ['Sì', 'No'], detail: null },
    ],
  },
  worlds: {
    title: 'Home e Mondi',
    items: [
      {
        label: 'Pagina iniziale',
        options: ['Home', 'Mondi', 'Oggi'],
        detail: null,
      },
      {
        label: 'Ordine dei Mondi',
        options: ['Manuale', 'Usati di recente', 'Alfabetico'],
        detail: null,
      },
      {
        label: 'Attività completate',
        options: ['Mostra', 'Nascondi'],
        detail: null,
      },
      {
        label: 'Pannello di DANTE',
        options: ['Aperto', 'Ridotto'],
        detail: null,
      },
      {
        label: 'Vista del giorno',
        options: ['Estesa', 'Compatta'],
        detail: null,
      },
    ],
  },
  sharing: {
    title: 'Persone e condivisione',
    items: [
      {
        label: 'Visibilità del profilo',
        options: ['Privato', 'Contatti'],
        detail: null,
      },
      {
        label: 'Chi può trovarti tramite email',
        options: ['Nessuno', 'Contatti'],
        detail: null,
      },
      {
        label: 'Inviti ai Mondi',
        options: ['Contatti', 'Nessuno'],
        detail: null,
      },
      {
        label: 'Condivisione calendario',
        options: ['Occupato o libero', 'Dettagli completi'],
        detail: null,
      },
      {
        label: 'Visibilità predefinita',
        options: ['Solo io', 'Condivisa'],
        detail: null,
      },
      {
        label: 'Persone bloccate',
        options: [],
        detail: 'Elenco dei profili bloccati e opzioni di sblocco.',
      },
    ],
  },
  family: {
    title: 'Famiglia e controlli parentali',
    items: [
      {
        label: 'Gruppo famiglia',
        options: [],
        detail: 'Membri, ruoli e inviti del gruppo.',
      },
      {
        label: 'Inviti in sospeso',
        options: [],
        detail: 'Inviti ricevuti e inviati, con data di scadenza.',
      },
      {
        label: 'Controlli parentali',
        options: [],
        detail: 'Regole di accesso per le diverse funzioni di DANTE.',
      },
      {
        label: 'Limiti di utilizzo',
        options: [],
        detail: 'Durata giornaliera e fasce orarie per giorno della settimana.',
      },
      {
        label: 'Contatto fidato',
        options: [],
        detail: 'Scelta del contatto, conferma e revoca del consenso.',
      },
      {
        label: 'Notifiche di sicurezza',
        options: [],
        detail: 'Avvisi per nuovi accessi e modifiche alle regole familiari.',
      },
    ],
  },
  wellbeing: {
    title: 'Benessere digitale',
    items: [
      {
        label: 'Promemoria pausa',
        options: ['Ogni 30 minuti', 'Ogni ora', 'Mai'],
        detail: null,
      },
      {
        label: 'Tempo di utilizzo',
        options: ['Giornaliero', 'Settimanale'],
        detail: null,
      },
      {
        label: 'Modalità concentrazione',
        options: ['Manuale', 'Da calendario'],
        detail: null,
      },
      {
        label: 'Orario di riposo',
        options: ['Manuale', 'Automatico'],
        detail: null,
      },
    ],
  },
  history: {
    title: 'Cronologia e attività',
    items: [
      {
        label: 'Registro attività',
        options: [],
        detail: 'Attività per data, tipo e Mondo.',
      },
      {
        label: 'Cronologia delle ricerche',
        options: [],
        detail: 'Ricerche recenti e rimozione delle singole voci.',
      },
      {
        label: 'Conversazioni archiviate',
        options: [],
        detail: 'Ricerca e ripristino delle conversazioni.',
      },
      {
        label: 'Salvataggi e raccolte',
        options: [],
        detail: 'Elementi salvati e organizzazione in raccolte.',
      },
      {
        label: 'Cestino',
        options: [],
        detail: 'Elementi eliminati e tempi di recupero.',
      },
      {
        label: 'Eliminazione automatica',
        options: ['Dopo 30 giorni', 'Dopo 90 giorni', 'Mai'],
        detail: null,
      },
    ],
  },
  storage: {
    title: 'Spazio di archiviazione',
    items: [
      {
        label: 'Utilizzo dello spazio',
        options: [],
        detail: 'Ripartizione per tipo di contenuto e Mondo.',
      },
      {
        label: 'File e allegati',
        options: [],
        detail: 'Allegati ordinabili per dimensione e data.',
      },
      {
        label: 'Immagini e video',
        options: [],
        detail: 'Contenuti multimediali, duplicati e qualità degli originali.',
      },
      {
        label: 'Download automatico',
        options: ['Mai', 'Solo Wi-Fi', 'Sempre'],
        detail: null,
      },
      {
        label: 'Gestisci cache',
        options: [],
        detail: 'Spazio locale utilizzato da DANTE su questo dispositivo.',
      },
    ],
  },
  ai: {
    title: 'Memoria e assistente AI',
    items: [
      {
        label: 'Memorie salvate',
        options: [],
        detail:
          'Elenco delle informazioni ricordate, con origine, correzione e rimozione.',
      },
      {
        label: 'Cronologia delle conversazioni',
        options: [],
        detail: 'Scelta delle conversazioni da usare come contesto.',
      },
      {
        label: 'Dati del profilo accessibili',
        options: [],
        detail: 'Scelta dei campi che l’assistente potrà leggere.',
      },
      {
        label: 'Autorizzazioni per Mondo',
        options: [],
        detail:
          'Permessi separati per la lettura e le modifiche in ciascun Mondo.',
      },
      {
        label: 'Suggerimenti automatici',
        options: ['Su richiesta', 'Quando disponibili'],
        detail: null,
      },
      {
        label: 'Conferma delle azioni',
        options: [],
        detail: 'Elenco delle azioni da confermare prima dell’esecuzione.',
      },
    ],
  },
  integrations: {
    title: 'Integrazioni e sincronizzazione',
    items: [
      {
        label: 'Calendari esterni',
        options: [],
        detail: 'Calendari di origine e direzione della sincronizzazione.',
      },
      {
        label: 'Contatti',
        options: [],
        detail: 'Rubriche collegate e gestione dei duplicati.',
      },
      {
        label: 'Servizi cloud',
        options: [],
        detail:
          'Collegamenti a servizi di archiviazione e cartelle accessibili.',
      },
      {
        label: 'Plugin',
        options: [],
        detail: 'Estensioni installate e autorizzazioni richieste.',
      },
      {
        label: 'Sincronizzazione in background',
        options: ['Manuale', 'Automatica'],
        detail: null,
      },
      {
        label: 'Gestione dei permessi',
        options: [],
        detail: 'Dati condivisi con ciascun servizio e revoca dell’accesso.',
      },
    ],
  },
  billing: {
    title: 'Piano e fatturazione',
    items: [
      {
        label: 'Piano e utilizzo',
        options: [],
        detail: 'Funzioni incluse, limiti e consumi del periodo.',
      },
      {
        label: 'Abbonamenti',
        options: [],
        detail: 'Rinnovi, scadenze e opzioni di disdetta.',
      },
      {
        label: 'Metodi di pagamento',
        options: [],
        detail: 'Metodi disponibili e scelta del metodo predefinito.',
      },
      {
        label: 'Cronologia delle fatture',
        options: [],
        detail: 'Fatture per periodo e ricevute scaricabili.',
      },
      {
        label: 'Dati di fatturazione',
        options: [],
        detail: 'Intestatario, indirizzo e dati fiscali.',
      },
    ],
  },
  lifecycle: {
    title: 'Gestione account',
    items: [
      {
        label: 'Foto del profilo',
        options: [],
        detail:
          'Per ora DANTE mostra la foto ricevuta da Google, se disponibile. Caricamento e rimozione manuale sono in anteprima.',
      },
      {
        label: 'Modifica indirizzo email',
        options: [],
        detail:
          'Nuovo indirizzo e verifica della casella. Qui non viene inviata alcuna email.',
      },
      {
        label: 'Telefono e recupero',
        options: [],
        detail: 'Numero di telefono e metodi di recupero alternativi.',
      },
      {
        label: 'Indirizzi di casa e lavoro',
        options: [],
        detail: 'Indirizzi preferiti per gli spostamenti e il calendario.',
      },
      {
        label: 'Verifica in due passaggi',
        options: [],
        detail:
          'App di autenticazione e codici di riserva. Questa anteprima non attiva alcuna protezione.',
      },
      {
        label: 'Disattiva account',
        options: [],
        detail:
          'Sospensione temporanea e opzioni di riattivazione. L’account resta attivo.',
      },
      {
        label: 'Elimina account',
        options: [],
        detail:
          'Eliminazione definitiva del profilo e dei dati associati. Questa anteprima non cancella nulla.',
      },
    ],
  },
  permissions: {
    title: 'Controlli dei dati',
    items: [
      {
        label: 'Cookie e tecnologie simili',
        options: [],
        detail: 'Preferenze per categoria e durata della scelta.',
      },
      {
        label: 'Diagnostica e utilizzo',
        options: [],
        detail: 'Tipi di dati diagnostici e opzioni di condivisione.',
      },
      {
        label: 'Autorizzazioni del microfono',
        options: [],
        detail:
          'Uso del microfono per voce e trascrizione. Qui non viene richiesto l’accesso.',
      },
      {
        label: 'Accesso alla posizione',
        options: [],
        detail:
          'Permessi per luogo e fuso orario. La posizione non viene rilevata qui.',
      },
      {
        label: 'Importa dati',
        options: [],
        detail:
          'Formati supportati e controllo dei duplicati prima dell’importazione.',
      },
      {
        label: 'Esporta tutti i dati',
        options: [],
        detail:
          'Archivio completo di attività, Mondi e allegati. Profilo e preferenze sono già scaricabili da Privacy e dati.',
      },
    ],
  },
};
