# Sito web: come aggiungere un canto

Il sito (`index.html`) è una pagina statica: si apre con il doppio clic, senza server. I dati di ogni canto sono in un file a parte.

## Struttura

- `index.html`: interfaccia (nessun dato di canto al suo interno).
- `canti.json`: l'elenco dei canti disponibili (cantica, numero, titolo corto, eventuale abbinamento riassunto/tappe).
- `genera-dati.py`: legge `<Cantica>/<N>° Canto/estrazione/*.json` e il commento `<Cantica>, Canto <Romano>.md` e scrive i dati del sito.
- `dati/<cantica>-<NN>.js`: dati di un canto (generati, non modificare a mano). `dati/elenco.js`: elenco dei file da caricare (generato).
- `img/<cantica>-<NN>/`: illustrazioni del canto, copiate da `estrazione/illustrazioni/` dal generatore.
- `cronologia.js` / `genera-cronologia.py` / `cronologia-fonte.txt`: luogo, giorno e orario di tutti i cento canti.

## Aggiungere un canto

1. Prepara nella cartella del canto (`Inferno/4° Canto/`, ecc.) la cartella `estrazione/` e il commento `Inferno, Canto IV.md`.
2. Dalla cartella `sito web`, lancia:

   `python genera-dati.py inferno 4`

   Se il canto non è ancora in `canti.json`, il comando aggiunge la riga con un titolo ricavato dal titolo del commento: correggilo a mano se vuoi un titolo più breve. Per fissarlo subito: `python genera-dati.py inferno 4 --titolo "Il titolo"`.
3. La vista «Riassunto» mostra la narrazione completa del commento (una tappa per ogni sezione `## N. Titolo`), con in testa e in coda l'introduzione e la chiusura di `## Riassunto`, poi «Il senso del canto». Se le sezioni sono in numero diverso dagli episodi dell'estrazione, il generatore si ferma e chiede di aggiungere in `canti.json` il campo `"riassunto_episodi": [1, 2, 2, 3, 4]` (per ogni sezione, il numero dell'episodio a cui appartiene).
4. Ricarica la pagina: il canto compare come «Disponibile» nella home, nel selettore, nella cronologia e nella ricerca.

`python genera-dati.py` senza argomenti rigenera tutti i canti elencati in `canti.json`.

## Progressi di lettura

Segnalibri, posizione, percentuali e canti letti si salvano nel browser (`localStorage`, chiave `dc-progress`, versione 1) e, se si sceglie un profilo ("Chi sei?", icona in alto a destra, senza password), si sincronizzano su Supabase (progetto `divina-commedia-sito`, tabella `profiles`, un documento JSON per utente) per seguire la lettura tra PC e telefono. Senza profilo il sito funziona come prima, solo in locale. URL e chiave pubblica del progetto sono in `index.html` (blocco «Profili e sincronizzazione»); l'accesso è aperto per scelta: chiunque abbia il link vede ed edita i profili. Dalle impostazioni (icona a ingranaggio) si può attivare la ripresa automatica o azzerare i progressi.

Il profilo «Enzo Schitini» richiede un PIN all'ingresso (fisso nel codice, `LOCKS` in `index.html`: serve solo a evitare clic involontari) e, nelle impostazioni, offre «Esporta backup» (scarica i progressi in un file JSON) e «Importa backup» (ripristina da quel file, sostituendo i progressi attuali).

## Navigazione

- Quattro sezioni (pagine vere): Home, Scopri, Studio, Galleria. Da 1024 px in su sono nella barra in alto; sotto, in una barra a schede in basso (tema e scorciatoie passano nelle Impostazioni). La voce attiva la imposta `setNav()`. Cantiche e Cronologia sono finestre, non sezioni: si aprono dal selettore dei canti e dal pulsante con l'orologio, e non cambiano la voce attiva.
- Home, nell'ordine: copertina di lettura, punto nel viaggio, continua a leggere (senza il canto già in copertina), Inferno, Purgatorio, Paradiso (due file di canti ciascuna, `carouselTwo`). La home contiene solo i canti e termina con il Paradiso: il resto si raggiunge da Scopri, Studio e Galleria.
- Scopri (`#/scopri`, `renderHub()`): Dantedì, gioco, mappe, luoghi, personaggi. Studio (`#/studio`, `renderStudio()`): in cima l'ultimo riassunto aperto in questo browser (`localStorage`, chiave `dc-studio`), poi una fila di copertine per cantica (toccandone una si apre l'anteprima; «Vai al canto» apre il tastierino), le Letture e le Citazioni. «Tutte» apre `#/studio/letture` e `#/studio/citazioni` (schede da sfogliare; ogni citazione ha la sua schermata `#/studio/citazioni/<id>`). Le immagini sono le tavole Dell'Otto e le illustrazioni dei canti. L'elenco completo delle citazioni con ricerca resta in `#/approfondimenti/citazioni`.
- Nell'intestazione, lo spazio libero ospita la barra «Cerca nella Commedia…» (`/`); se restano meno di 180 px circa torna la sola lente (`fitSearch()`).
- Sulle copertine dei canti il contorno colorato indica solo ciò che è già letto (`isDone`): classe `letto`. Non usare `read` sulle card, è la classe della colonna di lettura.
- «Indietro» ed `Esc` tornano a Studio dalle letture e dalle citazioni, a Scopri dalla mappa dei cerchi e dal Dantedì. Scorciatoie: `s` Scopri, `a` Studio, `m` mappe.

## Ascolto

- Il pulsante «Ascolta» (tasto `o`) nella pagina di un canto apre una barra che legge con la voce italiana del browser (`speechSynthesis`). File: `voce.js` (tratti e lettore), `voce-ui.js` (barra, evidenziazione, memoria), `voce.css`.
- Si legge ciò che è sullo schermo: terzine, paragrafi di parafrasi, entrambi (vista affiancata) o il riassunto. `Spazio` fa play e pausa. Dopo una pausa si riparte dal punto raggiunto: dalla parola esatta se la voce la segnala, altrimenti (voci «online») da una stima sul tempo, una parola indietro. Chiudendo la barra si ricorda solo il tratto.
- Punto raggiunto, velocità e modo restano nel browser (`localStorage`, chiave `dc-voce`); non si sincronizzano con il profilo.
- Limiti: la qualità dipende dalle voci del dispositivo; con lo schermo bloccato di solito la lettura si ferma. Le voci «online» richiedono internet.
- Test: aprire `test-voce.html` nel browser; in alto deve comparire `RESULT: PASS`.

## Approfondimenti e mappe

- `contenuti/notion/*.md`: i tre testi estratti da Notion (premesse, senso dell'opera, citazioni celebri), verbatim. `estrai-notion.py` li estrae; `indice.json` ne riassume titoli e parole.
- `genera-approfondimenti.py` (solo libreria standard) li converte in `dati/approfondimenti.js` (`window.APPROFONDIMENTI`: sezioni, blocchi, citazioni, tempo di lettura). Per le citazioni usa anche `contenuti/notion/citazioni-canti.json` (generato da `genera-collegamenti-citazioni.py`): la citazione ha il link ai versi solo se il canto e' nel sito.
- Dalla cartella `sito web`: `python genera-approfondimenti.py`. Rilancialo dopo ogni modifica ai .md o dopo aver aggiunto canti (rigenera prima `citazioni-canti.json`).
- Il sito li mostra in Studio, nel lettore `#/approfondimenti/<id>` (indice, tempo di lettura, dimensione testo, ripresa dal punto lasciato: `localStorage`, chiave `dc-appr`) e nella ricerca. Le citazioni hanno filtro per cantica e ricerca.
- Non compaiono nel sito (restano nei .md): la nota dell'autore «AGGIUNGERE: ...» e le immagini `notion-file-block://`.
- **Nuovo approfondimento**: copia il .md in `contenuti/notion/`, aggiungi una voce in `ELENCO` di `genera-approfondimenti.py` (id, file, tipo `testo`, titolo breve, sottotitolo) e rilancia lo script. Per mostrarne il titolo breve nelle card di Studio non serve toccare `index.html`; le etichette editoriali opzionali (`APPR_KICK`, `APPR_SHORT`) sono in `index.html`.
- «I cerchi dell'Inferno» (`#/mappa/cerchi`, oppure `#/mappa/cerchi/13` per un canto) è una pagina del sito (`renderCerchi()` in `index.html`): in alto i cerchi, sotto le tappe del cerchio scelto, poi la scheda del canto (dove, dannati, peccato, pena, riassunto, da ricordare). Frecce ← → per cambiare canto. I testi sono in `cerchi-dati.js`, scritto a mano.
- `mappe/cammino-inferno.html` (schermo intero, sempre scura: si apre in una nuova scheda dalla card «Il cammino dell'Inferno») è originale e non va modificato. `mappe/cerchi-inferno.html` è la vecchia linea del tempo: resta come originale, il sito non la usa più.
- Scorciatoie nuove: `a` (Studio), `m` (Mappa), `+`/`-` anche nel lettore, `Esc` torna alla home.

## Il gioco «La sfida dei tre regni»

- File: `gioco.js`, `gioco.css`, `gioco-dati.js`. Si apre dal pulsante «Gioca» nella sezione Approfondimenti e nella pagina delle citazioni; funziona offline.
- Usa le citazioni di `dati/approfondimenti.js`; `gioco-dati.js` aggiunge momento del viaggio, spiegazione breve e finali sbagliati. Se aggiungi una citazione, aggiungi lì le voci con lo stesso `id`.

## Avvio in locale

Doppio clic su `avvia-sito.bat` (nella radice del repository): accende un server su `http://localhost:8000/` e apre il browser. Serve Python; si chiude chiudendo la finestra. Se la porta 8000 è già in uso, apre solo il browser.

## Tavole di Gabriele Dell'Otto

Dalla cartella `sito web`: `python genera-dellotto.py`. Legge `Ars - Gabriele Dell'Otto/` (senza modificarla; esclusi i file `Gemini_Generated_Image_*` e `D8-ARS-*`), copia le tavole in `img/dellotto/` e scrive `dati/dellotto.js` (`window.DELLOTTO`, generato: non modificare a mano). I titoli si correggono nel dizionario `TITOLI` dello script. Le miniature (`img/dellotto/thumb/`) si creano solo se Pillow è installato; altrimenti la galleria usa i file interi.

## Dantedì

- In cima a Scopri la copertina apre la pagina `#/dantedi`. Disegno (SVG), testi e fonti sono in `index.html`, blocco «Dantedì»; non usa file né servizi esterni.
- Il conto alla rovescia al 25 marzo si calcola dalla data del dispositivo quando la pagina viene disegnata: nessun anno da aggiornare.
