# -*- coding: utf-8 -*-
"""Avvia Claude per processare i canti: estrazione, commento e pubblicazione nel sito.

Uso:  canti                                   fa le domande una alla volta
      canti <cantica> <canti> <modello>       tutto in una riga; chiede solo ciò che manca

  cantica   inferno | purgatorio | paradiso
  canti     uno solo (11), un elenco (11,12,15), un intervallo (11-20) o misti (2-5,9)
  modello   sonnet | opus   (alla domanda, Invio = quello predefinito di Claude)
  --prova   mostra la richiesta senza avviare Claude
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
import canti_grafica as grafica

ROOT = Path(__file__).resolve().parent
CANTICHE = {'inferno': 34, 'purgatorio': 33, 'paradiso': 33}
MODELLI = ('sonnet', 'opus')

RICHIESTA = (
    "Processa {quali} del {cantica}. Lancia un subagent per canto, in parallelo. Ogni subagent lavora solo nella cartella "
    "del suo canto (stessa convenzione di nomi delle altre, creala se manca): 1) con la skill estrazione-canto crea "
    "content.txt ed estrazione, prendendo la pagina https://divinacommedia.weebly.com/{slug}-canto-NUMEROROMANO.html "
    "(tutto minuscolo), con immagini e oembed; 2) con la skill canto-md scrive il commento, usando come modelli Inferno XIII "
    "e Purgatorio I, con i versi citati copiati alla lettera da testo.json; 3) rilegge il commento contro content.txt; "
    "4) ti riporta un titolo corto per il sito e, per ogni sezione numerata del commento, il numero del suo episodio. "
    "I subagent non toccano la cartella sito web. Quando hanno finito tutti, pubblica tu i canti uno alla volta seguendo "
    "sito web/LEGGIMI.md: aggiungi titolo e riassunto_episodi in canti.json, lancia genera-dati.py per ogni canto, poi "
    "genera-collegamenti-citazioni.py e genera-approfondimenti.py. Controlla che i dati di ogni canto siano completi e che "
    "le immagini esistano. Non sovrascrivere canti o commenti già presenti, non correggere i refusi della fonte ma "
    "segnalali, non fare commit e non farmi domande. Alla fine dammi un riepilogo breve canto per canto."
)


def leggi_cantica(testo):
    t = testo.strip().lower()
    scelte = list(CANTICHE)
    if t in ('1', '2', '3'):
        return scelte[int(t) - 1]
    if t in CANTICHE:
        return t
    raise ValueError('scrivi inferno, purgatorio o paradiso (oppure 1, 2, 3).')


def leggi_canti(testo, ultimo):
    canti = set()
    testo = re.sub(r'\s*-\s*', '-', testo)
    for pezzo in filter(None, re.split(r'[,\s]+', testo)):
        m = re.fullmatch(r'(\d+)(?:-(\d+))?', pezzo)
        if not m:
            raise ValueError('non capisco "%s". Esempi: 11 oppure 11,12,15 oppure 11-20.' % pezzo)
        da, a = int(m[1]), int(m[2] or m[1])
        if not 1 <= da <= a <= ultimo:
            raise ValueError('"%s" non è valido: i canti vanno da 1 a %d.' % (pezzo, ultimo))
        canti.update(range(da, a + 1))
    if not canti:
        raise ValueError('indica almeno un canto.')
    return sorted(canti)


def leggi_modello(testo):
    t = testo.strip().lower()
    if not t:
        return None
    if t in ('1', '2'):
        return MODELLI[int(t) - 1]
    if t in MODELLI:
        return t
    raise ValueError('scrivi sonnet o opus (oppure 1, 2), o premi Invio per il predefinito.')


def pubblicati():
    with open(ROOT / 'sito web' / 'canti.json', encoding='utf8') as f:
        return [(c['cantica'], c['numero']) for c in json.load(f)]


def chiedi(domanda, leggi):
    """Ripete la domanda finché la risposta è valida."""
    while True:
        try:
            return leggi(input(domanda))
        except ValueError as e:
            print('  ' + str(e))


def errore(messaggio):
    print('ERRORE: ' + messaggio + '\n\n' + __doc__[__doc__.index('Uso:'):])
    sys.exit(2)


def main(argv):
    prova = '--prova' in argv
    argv = [a.lower() for a in argv if a != '--prova']
    cantica = next((a for a in argv if a in CANTICHE), None)
    modello = next((a for a in argv if a in MODELLI), None)
    # tutto il resto sono canti (PowerShell spezza "11,12,15" in più argomenti)
    resto = ' '.join(a for a in argv if a not in (cantica, modello))
    interattivo = not (cantica and resto and modello)

    grafica.intestazione()
    if not cantica:
        fatti = [c for c, _ in pubblicati()]
        grafica.menu_cantiche({c: fatti.count(c) for c in CANTICHE}, CANTICHE)
        cantica = chiedi('Quale cantica? (1, 2, 3 o il nome): ', leggi_cantica)
    ultimo = CANTICHE[cantica]
    if resto:
        try:
            canti = leggi_canti(resto, ultimo)
        except ValueError as e:
            errore(str(e))
    else:
        grafica.mappa(cantica)
        canti = chiedi('Quali canti? (es. 11 | 11,12,15 | 11-20): ', lambda t: leggi_canti(t, ultimo))
    if not modello and interattivo:
        modello = chiedi('Quale modello? 1) Sonnet  2) Opus  (Invio = predefinito): ', leggi_modello)

    nel_sito = {n for c, n in pubblicati() if c == cantica}
    saltati = [n for n in canti if n in nel_sito]
    canti = [n for n in canti if n not in nel_sito]
    if saltati:
        print('Già nel sito, li salto: ' + ', '.join(map(str, saltati)))
    if not canti:
        print('Niente da fare.')
        return 0

    elenco = ', '.join(map(str, canti))
    richiesta = RICHIESTA.format(quali=('il canto ' if len(canti) == 1 else 'i canti ') + elenco,
                                 cantica=cantica.capitalize(), slug=cantica)
    grafica.schede(cantica, canti)
    print('\n%s, canti %s, modello %s' % (cantica.capitalize(), elenco, modello or 'predefinito'))
    if prova:
        print('\n' + richiesta)
        return 0
    if interattivo and input('Avvio? [S/n]: ').strip().lower() not in ('', 's', 'si', 'sì'):
        print('Annullato.')
        return 0
    claude = shutil.which('claude')
    if not claude:
        errore('comando "claude" non trovato.')
    print('Claude è al lavoro: lascia aperta la finestra, il riepilogo arriva alla fine.\n', flush=True)
    comando = [claude, '-p', '--permission-mode', 'auto']
    if modello:
        comando += ['--model', modello]
    esito = subprocess.run(comando, cwd=ROOT, input=richiesta, encoding='utf8').returncode
    if esito == 0:
        grafica.congedo(cantica)
    return esito


if __name__ == '__main__':
    for flusso in (sys.stdout, sys.stderr):
        flusso.reconfigure(encoding='utf8', errors='replace')
    try:
        sys.exit(main(sys.argv[1:]))
    except (KeyboardInterrupt, EOFError):
        print('\nInterrotto.')
        sys.exit(130)
