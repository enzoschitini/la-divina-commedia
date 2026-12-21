# Estrazione dal `content.txt`

Il `content.txt` di ogni canto è la **fonte grezza**: da lì si derivano tutti gli altri file. Questo documento descrive cosa si può estrarre, i file già prodotti per il Canto I (cartella `estrazione/`) e le regole con cui sono prodotti.

Base dell'analisi: `content.txt` dei canti 1, 5, 13 e 21, con l'estrazione completa sul Canto I.

## 1. Regole (da non violare)

1. **Verbatim**. I testi dei versi, la parafrasi, le note, i paragrafi degli episodi, le epigrafi, le descrizioni dei video sono copiati **identici** alla fonte, carattere per carattere (cambiano solo i fine riga CRLF → LF). Nessuna correzione di refusi, nessuna aggiunta, nessun numero di verso inventato.
2. **Dati "aggiunti" separati**. Ogni dato che non è in `content.txt` (dimensioni, hash e nome file delle immagini; autore e titolo oEmbed dei video) sta in un blocco chiamato `aggiunti`, mai mescolato ai dati della fonte. I dati derivati dalla fonte (es. `id_youtube`, cantica/canto ricavati dall'URL) sono in blocchi `derivati` o dichiarati nel campo `regola` del file.
3. **I refusi non si correggono nei file di testo**: sono solo elencati in `refusi.json`, con riga, originale e correzione suggerita.
4. **Mappe stimate dichiarate**: dove la fonte non dà un'informazione (la mappa parafrasi → versi) il file lo dice (`"mappa": "stimata"`) e spiega come l'ha ricavata.
5. Gli originali fuori da `estrazione/` (`content.txt`, `immagini/`, `video.json`) non si toccano. Il `video.json` e le immagini dentro `estrazione/` sono la versione rielaborata.

## 2. Cosa c'è dentro il content.txt

| Parte | Come si riconosce | Note |
|---|---|---|
| Titolo | prima riga (`## Inferno, Canto N`) | livello di intestazione diverso da canto a canto |
| Didascalia di copertina | primo paragrafo dopo il titolo | nel Canto I coincide con la didascalia dell'immagine n. 1 |
| Epigrafi | 3 citazioni da 3 versi, tra titolo e Argomento | non sono copie esatte dei versi (punteggiatura, apostrofi, virgolette) |
| Argomento del canto | sezione "Argomento del Canto" | contiene anche la data del viaggio |
| Episodi | sezioni `Titolo (a-b)` con intervallo di versi | 5 nel Canto I |
| Didascalie delle immagini | riga corta dentro l'episodio | riconoscibili dalla sezione RISORSE |
| Descrizioni dei video | righe 47-57, in fondo all'ultimo episodio | spezzate in righe corte |
| Interpretazione complessiva | 2 paragrafi lunghi | |
| Approfondimenti | sezioni extra senza intervallo di versi | nel Canto I: "La profezia del veltro" |
| Note e passi controversi | una nota per riga (22) | riferimenti ai versi nella forma `v.`, `vv. a-b`, `vv. a, b, c` |
| Testo | versi con il numero a fine terzina | il v. 135 non ha il numero |
| Parafrasi | 37 paragrafi con glosse tra parentesi | senza riferimento ai versi |
| Metadati, immagini, video, link interni ed esterni | sezione `RISORSE DELLA PAGINA` | |

## 3. File prodotti per il Canto I (cartella `estrazione/`)

Tutti rigenerabili con `estrazione/estrai.py`.

| File | Contenuto | Regola |
|---|---|---|
| `testo.json` | 46 terzine numerate, 136 versi: `n`, `testo`, `riga_fonte`, `numero_presente_in_fonte`, `numero_in_fonte`, `numero_atteso_in_fonte`, `numero_mancante_in_fonte`; `anomalie` | testo del verso identico alla fonte, senza il numero di fine terzina; il v. 135 ha `numero_mancante_in_fonte: true` |
| `testo.md` | copia verbatim della sezione Testo | numeri di fine terzina come nella fonte; **nessun** numero 135 |
| `parafrasi.json` | 37 paragrafi identici + mappa → versi (`da`,`a`) e indici di terzina; `terzina_to_paragrafo` | mappa sempre `stimata` (vedi sotto) |
| `parafrasi.md` | paragrafi verbatim | |
| `note.json` | 22 note con `riferimento_nel_testo`, `riferimenti` (singoli e intervalli), `versi` (elenco piatto) | testo identico; `vv. 76, 78` → `[76, 78]` (senza 77) |
| `epigrafi.json` | 3 epigrafi, righe verbatim, `versi_riferimento` (4-6, 49-51, 91-93), `differenze_con_il_testo` | es. `dura,` (epigrafe) contro `dura` (Testo v. 4) |
| `refusi.json` | refusi (riga, colonna, originale, correzione suggerita), anomalie formali, osservazioni di contenuto | non corretti nei file di testo |
| `episodi.json` / `episodi.md` | 5 episodi: titolo, intervallo, riga di fonte, testo narrativo, didascalie, indici `immagini` e `video` | testo narrativo invariato; `video` collega l'episodio ai video |
| `argomento.json` | sintesi e data del viaggio (stringa originale) | |
| `interpretazione.md` | Interpretazione complessiva | |
| `approfondimenti.json` | sezioni extra con titolo libero | |
| `metadati.json` | titolo, copertina, URL, descrizione, `Parole chiave` (stringa originale) + `parole_chiave_lista`, `data_viaggio` (originale + strutturata), età, cantica/canto | |
| `link.json` | link interni ed esterni con riga di fonte | testi dei link verbatim (anche `an Pietro`) |
| `personaggi.json` | voci e rimandi a canti dai link interni: testo, URL, slug, cantica/canto dall'URL, righe in cui il testo compare | nessuna classificazione persona/luogo (non è nella fonte) |
| `video.json` | 2 video: dati della pagina, descrizione riga per riga (righe 47-52 e 54-57), collegamento all'episodio 5 | `aggiunti` = autore e titolo oEmbed |
| `illustrazioni/immagini.json` | 4 immagini: dati della fonte (`alt` "Picture", marcatori `og:image n.1-4`, copertina candidata, sezione originale) | `aggiunti` = file, width, height, size_bytes, sha256 |
| `illustrazioni/*.jpg` | immagini scaricate (copie di `../immagini/`) | |
| `estrai.py` | script di estrazione e di controllo, percorsi relativi | `python -I estrai.py` dalla cartella `estrazione/` |
| `_report.json` | conteggi ed esito dei controlli | |

### Come è stata ricavata la mappa parafrasi → versi

La fonte ha 37 paragrafi di parafrasi contro 46 terzine e non dice a quali versi corrispondano. La mappa è **stimata**: i paragrafi sono consecutivi e in ordine; il contenuto (e le glosse tra parentesi come `(l'Ariete)`, `(Enea)`, `(Troia)`, `(Dio)`) permette di individuare dove inizia e finisce ciascuno; i confini coincidono sempre con i confini di terzina. 28 paragrafi coprono 1 terzina, 7 ne coprono 2 (par. 5, 7, 9, 12, 13, 31, 36), 1 ne copre 3 (par. 10, vv. 37-45), 1 è il verso finale isolato (par. 37, v. 136). Copertura 1-136 senza buchi né sovrapposizioni. Ogni paragrafo ha il suo `criterio`.

## 4. Problemi della fonte (registrati, non corretti)

- **Verso 135 senza numero** (riga 273 di `content.txt`): segnalato con flag, non inventato.
- **Refusi** (`refusi.json`): `domendo` (dormendo, riga 70), `sensibilimente` (sensibilmente, riga 70), `italia` in minuscolo (riga 80), `an Pietro` nel testo di un link (San Pietro, riga 395).
- **Epigrafi diverse dal Testo**: punteggiatura (`dura,` / `dura`, `magrezza` / `magrezza,`, `grame...` / `grame,`), apostrofi, virgolette `"` contro `«»`, `vuoi` contro `vuo’`.
- **Possibile inversione di contenuto** nella nota su "Noia e gioia" (riga 82): "il primo" (noia) è detto felicità e "il secondo" (gioia) angoscia. Da verificare, non toccata.
- **Intestazione senza riga vuota dopo** (riga 32, "Presentazione di Virgilio (61-90)").
- **Link con testo ambiguo** ("XIII", "IX", "Canto II"…): cantica e canto si ricavano solo dall'URL.
- **Descrizione dei video incollata all'ultimo episodio** (righe 47-57), spezzata in righe corte.
- Il file sorgente ha fine riga CRLF; i file di `estrazione/` usano LF.

## 5. Controlli automatici (eseguiti da `estrai.py`)

Versi identici alla fonte (136, riga per riga); v. 135 senza numero; 46 terzine; `testo.md` identico alla fonte; parafrasi 37 paragrafi identici; copertura della mappa 1-136 senza buchi né sovrapposizioni; note identiche con riferimenti corretti; epigrafi nei versi 4-6 / 49-51 / 91-93; episodi che coprono 1-136; descrizioni dei video riga per riga; collegamento video → episodio; immagini con dati originali e blocco `aggiunti`; JSON validi. L'esito è in `_report.json`.

## 6. Come estendere ai 34 canti dell'Inferno (e agli altri)

1. **Uniformare i `content.txt`** a un solo formato (titolo `# Inferno, Canto N`; sezioni fisse `## Argomento del Canto`, `## Interpretazione complessiva`, `## Note e passi controversi`, `## Testo`, `## Parafrasi`, `## RISORSE DELLA PAGINA`; episodi `## Titolo (a-b)`; riga vuota dopo ogni intestazione e tra le terzine; RISORSE con ordine e chiavi fissi). Differenze note: intestazioni `##`/`#`/riga nuda; Canto V con Metadati in fondo e righe "Picture" sparse; formato di immagini e video diverso da canto a canto; Canto XIII senza righe vuote tra le terzine.
2. **Un solo `estrai.py` per tutti i canti**, con le stesse regole (verbatim, `aggiunti` separati) e gli stessi controlli. Le parti legate al Canto I (mappa parafrasi, tabella refusi, dati oEmbed) vanno rese dati per canto.
3. **Controlli automatici dopo ogni estrazione**: numeri di verso consecutivi, terzine = versi / 3 per eccesso, episodi che coprono tutti i versi, ogni nota con il riferimento ai versi, parafrasi con mappa, nessuna didascalia o descrizione video rimasta nel testo narrativo.
4. Usare i file derivati come base del sito (Markdown + JSON, poi generatore statico).
