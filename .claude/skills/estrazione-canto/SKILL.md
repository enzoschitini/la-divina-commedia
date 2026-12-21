---
name: estrazione-canto
description: Crea la sottocartella `estrazione/` di un canto della Divina Commedia (Inferno, Purgatorio o Paradiso) a partire dal suo `content.txt` grezzo, ricavando tutto ciò che contiene — testo dei versi per terzine, parafrasi con mappa stimata ai versi, episodi, argomento, interpretazione, note, approfondimenti, epigrafi, metadati, link, video, immagini (`illustrazioni/`), refusi — con testi sempre verbatim e controlli automatici finali. Usa questa skill quando l'utente chiede di "estrarre", "fare l'estrazione", "creare la cartella estrazione" o "ricavare i file" per un canto (es. "fai l'estrazione del canto 13", "rigenera l'estrazione del I canto"), o quando indica una cartella `<Cantica>/<N>° Canto/` con un `content.txt` da cui derivare JSON e Markdown. Non serve per generare il commento narrativo `.md` del canto (quello è la skill `canto-md`) né per lavorare su PDF.
---

# Estrazione di un canto

Parte dal `content.txt` di un canto (fonte grezza, scrape della pagina https://divinacommedia.weebly.com/) e produce `<Cantica>/<N>° Canto/estrazione/`, come già fatto per `Inferno/1° Canto/estrazione/` (riferimento: leggi anche `Inferno/1° Canto/estrazione.md`). Il lavoro è fatto dallo script `scripts/estrai_canto.py` (solo libreria standard); la skill serve a usarlo bene e a riferire gli esiti.

## Regole ferree (da non violare mai)

1. **Verbatim.** Versi, parafrasi, note, interpretazione, episodi, epigrafi e descrizioni dei video restano identici alla fonte (cambiano solo i fine riga CRLF -> LF). Mai correggere refusi, mai uniformare punteggiatura, mai inventare numeri di verso (es. un numero mancante a fine terzina resta segnalato come mancante).
2. **Refusi solo registrati** in `refusi.json` (riga, colonna, originale, correzione suggerita). Rilevamento: elenco a mano (`estrazione/refusi_noti.json`, vedi `references/formato-file.md`) più euristiche (parola ripetuta, nome proprio in minuscolo, parola rara simile a una frequente) marcate `da_verificare`. Nessuna correzione automatica.
3. **Dati aggiunti separati.** Ciò che non è in `content.txt` (autore/titolo oEmbed dei video, file/dimensioni/hash delle immagini) sta solo nei blocchi `aggiunti`.
4. **Mappa parafrasi -> terzine sempre `stimata`**, con `criterio` e `confidenza` per paragrafo; un override manuale (`estrazione/parafrasi_mappa.json`) resta comunque marcato `stimata`.
5. Non modificare `content.txt`, né cartelle `estrazione/` di altri canti. **Non fare commit.**

## Flusso

1. **Individua il canto** (cartella `<Cantica>/<N>° Canto/`). Verifica che esista `content.txt`. Se manca e l'utente ha dato l'URL della pagina, usa `--url <URL>` (ricostruzione best effort: avvisa l'utente di rileggere il file creato). Se manca tutto, chiedi.
2. **Se `estrazione/` esiste già, chiedi conferma prima di sovrascrivere** (può contenere lavoro rifinito a mano, `refusi_noti.json`, `parafrasi_mappa.json`, immagini). Senza conferma non usare `--sovrascrivi`; lo script comunque rifiuta (codice 3).
3. **Esegui** dalla radice del repo:
   `python -I .claude/skills/estrazione-canto/scripts/estrai_canto.py "<Cantica>/<N>° Canto" --scarica-immagini --oembed [--sovrascrivi]`
   - `--scarica-immagini`: **USALO SEMPRE di default** (l'utente vuole le foto scaricate in ogni estrazione): scarica in `estrazione/illustrazioni/` come `NN_slug.ext` (User-Agent + Referer). Omettilo solo se l'utente lo chiede esplicitamente. Non costa crediti (è rete, non modello). Dopo l'esecuzione verifica che `illustrazioni/` contenga i file e non solo `immagini.json`.
   - `--oembed`: **usalo sempre di default**: autore/titolo dei video (rete). Senza, `aggiunti` = null.
   - Altre opzioni: `--out`, `--refusi FILE`, `--mappa FILE`, `--no-euristica-refusi`.
4. **Leggi `estrazione/_report.json`** (`esito`, `controlli` con `gravita` grave/avviso, `avvisi_estrazione`, `formato_rilevato`) e `refusi.json` (anomalie formali, osservazioni).
5. **Segnala le anomalie, non correggerle.** Codici di uscita: 0 ok (anche con avvisi), 1 controlli gravi falliti, 2 fonte non analizzabile, 3 estrazione già presente.
6. Se l'utente fornisce refusi già noti, mettili in `estrazione/refusi_noti.json` e riesegui con conferma.

## Cosa riportare all'utente (in italiano, breve)

- Canto e cartella creata; esito (`OK`, `OK_CON_AVVISI`, `ERRORI_GRAVI`) e numeri: versi, terzine, episodi, note, immagini (scaricate o no), video, link, refusi (di cui da verificare).
- Anomalie della fonte: numeri di verso mancanti, note senza riferimento ai versi, epigrafi diverse dal testo, episodi che non coprono tutti i versi, immagini/video senza didascalia o descrizione, paragrafi di parafrasi a confidenza bassa.
- Osservazioni di contenuto: ad esempio nel Canto I la nota "Noia e gioia" sembra invertita (il primo termine detto felicità, il secondo angoscia). **Per queste si segnala soltanto**, mai si corregge.
- Cosa non è stato fatto (immagini non scaricate, oEmbed non richiesto) e i file prodotti.

## Limiti noti

- Le sezioni extra (approfondimenti) sono riconosciute solo se hanno intestazione `#`/`##`; un'intestazione nuda sconosciuta resta nel testo della sezione precedente.
- La mappa parafrasi è euristica (similarità lessicale): verificare i paragrafi a confidenza bassa.
- Dettagli dei formati di input riconosciuti e dei file prodotti: `references/formato-file.md`.
