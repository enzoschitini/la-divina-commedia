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
3. Se il riassunto del commento ha un numero di tappe diverso dagli episodi dell'estrazione, il generatore si ferma e chiede di aggiungere in `canti.json` il campo `"riassunto_episodi": [1, 2, 2, 3, 4]` (per ogni tappa del riassunto, il numero dell'episodio a cui appartiene).
4. Ricarica la pagina: il canto compare come «Disponibile» nella home, nel selettore, nella cronologia e nella ricerca.

`python genera-dati.py` senza argomenti rigenera tutti i canti elencati in `canti.json`.

## Progressi di lettura

Segnalibri, posizione, percentuali e canti letti si salvano solo nel browser (`localStorage`, chiave `dc-progress`, versione 1). Dalle impostazioni (icona a ingranaggio) si può attivare la ripresa automatica o azzerare i progressi.
