# Formati riconosciuti e file prodotti

## Varianti di `content.txt` gestite
- Titolo: `# Inferno, Canto XIII`, `## ...` o riga nuda. Sezioni fisse (Argomento del Canto, Interpretazione complessiva, Note e passi controversi, Testo, Parafrasi, RISORSE DELLA PAGINA): con `#`/`##` o righe nude.
- Episodi: `## Titolo (a-b)` oppure riga nuda `Titolo (a-b)`. Altre `##` = approfondimenti (es. "La cronologia del viaggio dantesco", "La profezia del veltro").
- Riga nuda `Picture`: la riga dopo è una didascalia. Didascalie attaccate al testo sono separate. Epigrafi anche con righe vuote tra i versi (raggruppate a 3).
- Testo: terzine con o senza righe vuote (senza: a gruppi di 3); numero di verso a fine riga (anche con buchi); ultimo gruppo di 1-4 versi.
- Parafrasi: un paragrafo per riga.
- RISORSE: blocchi Metadati/Immagini/Video/Link interni/Link esterni in qualsiasi ordine; voci con `- `, `N.` o senza prefisso; campi su una riga (`|`, `;`) o su righe separate; marcatori og:image/copertina; descrizioni video nel testo (anche attaccate alla narrativa) o nelle risorse.

## File prodotti in `estrazione/`
testo.json/.md, parafrasi.json/.md (+ `parafrasi_mappa.json` opzionale in ingresso), episodi.json/.md, argomento.json, interpretazione.md, note.json, approfondimenti.json, metadati.json, epigrafi.json, refusi.json, personaggi.json, link.json, video.json, illustrazioni/immagini.json (+ immagini con `--scarica-immagini`), `_report.json`.

## `refusi_noti.json` (ingresso opzionale)
```json
{"refusi": [{"riga": 70, "originale": "domendo", "correzione": "dormendo", "categoria": "refuso", "nota": "manca la 'r'", "contesto": "domendo"}],
 "osservazioni_di_contenuto": [{"riga_inizia_con": "Noia e gioia", "tipo": "possibile_inversione_di_contenuto", "dettaglio": "..."}],
 "nomi_propri_minuscoli": ["italia"], "parole_ripetute_ammesse": ["quatto"]}
```
`riga` e `contesto` sono facoltativi (senza `riga` cerca in tutto il file).

## `parafrasi_mappa.json` (override)
Lista, una voce per paragrafo: `{"versi": {"da": 1, "a": 3}, "criterio": "...", "confidenza": "..."}` (o `[da, a]`). Resta `mappa: "stimata"`, `origine_mappa: "override_manuale"`.

## Mappa parafrasi (euristica)
Allineamento ordinato e contiguo paragrafi -> terzine (programmazione dinamica) che massimizza la similarità coseno (stemmi di 5 lettere, pesi idf) con prior un paragrafo per terzina. Con paragrafi = terzine è 1:1 (confidenza alta).
