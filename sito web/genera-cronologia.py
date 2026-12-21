# -*- coding: utf-8 -*-
"""Genera cronologia.js da cronologia-fonte.txt (la tabella fornita dall'utente, copiata senza correzioni).
Uso:  python genera-cronologia.py   (dalla cartella 'sito web')
Campi copiati verbatim: cerchio, luogo, giorno, momento (con l'eventuale grassetto **...** della fonte), data.
Campi derivati (aggiunte editoriali): n, romano, ipotetico (la voce contiene "(ipotetico)"),
esplicito (il momento contiene del grassetto = orario esplicito nel testo), giorno_viaggio (1..7)."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROM = {'I':1,'V':5,'X':10,'L':50}
def arabo(r):
    t = 0
    for i, c in enumerate(r):
        v = ROM[c]; t += -v if i + 1 < len(r) and ROM[r[i+1]] > v else v
    return t
def giorno_viaggio(data):
    # "7–8 aprile 1300" -> primo giorno indicato, ma la notte del 7 appartiene al giorno 1 (venerdì 8)
    d = int(re.match(r'(\d+)', data).group(1))
    return max(d, 8) - 7
ORDINE = {'INFERNO': 'inferno', 'PURGATORIO': 'purgatorio', 'PARADISO': 'paradiso'}
out = {k: [] for k in ORDINE.values()}
cur = None
with open(os.path.join(HERE, 'cronologia-fonte.txt'), encoding='utf8') as f:
    for line in f:
        line = line.rstrip('\n')
        if not line.strip(): continue
        if line.strip() in ORDINE: cur = ORDINE[line.strip()]; continue
        c = [x.strip() for x in line.split(' | ')]
        assert len(c) == 6, line
        rom, cerchio, luogo, giorno, momento, data = c
        out[cur].append({'n': arabo(rom), 'romano': rom, 'cerchio': cerchio, 'luogo': luogo, 'giorno': giorno,
                         'momento': momento, 'data': data,
                         'ipotetico': '(ipotetico)' in momento, 'esplicito': '**' in momento,
                         'giorno_viaggio': giorno_viaggio(data)})
for k, v in out.items():
    assert [x['n'] for x in v] == list(range(1, len(v) + 1)), k
assert (len(out['inferno']), len(out['purgatorio']), len(out['paradiso'])) == (34, 33, 33)
GIORNI = [  # etichette dei sette giorni del viaggio (aggiunta editoriale, ricavata dalla colonna "Giorno")
    {'n': 1, 'nome': 'Venerdì Santo', 'data': '8 aprile 1300', 'nota': 'Comprende la notte nella selva, tra il 7 e l\'8.'},
    {'n': 2, 'nome': 'Sabato Santo', 'data': '9 aprile 1300', 'nota': ''},
    {'n': 3, 'nome': 'Domenica di Pasqua', 'data': '10 aprile 1300', 'nota': ''},
    {'n': 4, 'nome': 'Lunedì dell\'Angelo', 'data': '11 aprile 1300', 'nota': ''},
    {'n': 5, 'nome': 'Martedì', 'data': '12 aprile 1300', 'nota': ''},
    {'n': 6, 'nome': 'Mercoledì', 'data': '13 aprile 1300', 'nota': ''},
    {'n': 7, 'nome': 'Giovedì', 'data': '14 aprile 1300', 'nota': ''}]
NOTE = {'ipotetico': 'Gli orari del Paradiso segnati "(ipotetico)" sono ipotesi di lettura: il testo non li dichiara.',
        'esplicito': 'Gli orari in evidenza sono dichiarati esplicitamente nel testo del canto.',
        'cerchio': 'Nella colonna dei luoghi il numero è quello del cerchio (Inferno), della cornice (Purgatorio) o del cielo (Paradiso; l\'Empireo è 10).'}
with open(os.path.join(HERE, 'cronologia.js'), 'w', encoding='utf8') as f:
    f.write('/* Generato da genera-cronologia.py da cronologia-fonte.txt. Non modificare a mano. */\n')
    f.write('window.CRONOLOGIA = ')
    json.dump({'giorni': GIORNI, 'note': NOTE, 'canti': out}, f, ensure_ascii=False, indent=1)
    f.write(';\n')
print('scritto cronologia.js', file=sys.stderr)
