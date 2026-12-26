# -*- coding: utf-8 -*-
"""Aspetto di 'canti': colori, mappe dei tre regni e schede dei canti. Solo libreria standard.
Luoghi e date vengono da 'sito web/cronologia.js'. Senza terminale (o con NO_COLOR) scrive senza colori."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COLORI = {'inferno': (238, 90, 46), 'purgatorio': (111, 196, 160), 'paradiso': (138, 160, 240)}
ORO, CARTA, GRIGIO = (224, 180, 90), (236, 223, 197), (130, 122, 112)
USA_COLORI = sys.stdout.isatty() and 'NO_COLOR' not in os.environ
if USA_COLORI and os.name == 'nt':
    os.system('')   # abilita le sequenze ANSI nella console di Windows

def c(testo, colore, grassetto=False):
    if not USA_COLORI:
        return testo
    return '\x1b[%s38;2;%d;%d;%dm%s\x1b[0m' % (('1;' if grassetto else ''), *colore, testo)

GIGLIO = r"""
          .
         /|\
     _  ( | )  _
    ( \  \|/  / )
     \_)==#==(_/
         /|\
         \|/
"""

def intestazione():
    try:
        nome = subprocess.run(['git', 'config', 'user.name'], cwd=ROOT, capture_output=True, text=True,
                              encoding='utf8').stdout.split()[0]
    except (OSError, IndexError):
        nome = None
    print(c(GIGLIO.rstrip(), COLORI['inferno']))
    print()
    print(c('  L A   D I V I N A   C O M M E D I A', ORO, True))
    print(c('  «Nel mezzo del cammin di nostra vita»', CARTA))
    print(c('  Bentornato%s. Quale viaggio oggi?' % (', ' + nome if nome else ''), GRIGIO))
    print()

def menu_cantiche(nel_sito, totali):
    """nel_sito: {cantica: quanti canti sono già pubblicati}."""
    for i, (cantica, totale) in enumerate(totali.items(), 1):
        fatti = nel_sito.get(cantica, 0)
        pieni = round(20 * fatti / totale)
        print('  %s  %s %s %s' % (c(str(i), ORO, True), c('%-11s' % cantica.capitalize(), COLORI[cantica], True),
                                  c('■' * pieni, COLORI[cantica]) + c('·' * (20 - pieni), GRIGIO),
                                  c('%d/%d nel sito' % (fatti, totale), GRIGIO)))
    print()

def _cronologia():
    s = (ROOT / 'sito web' / 'cronologia.js').read_text(encoding='utf8')
    return json.loads(s[s.index('{'):s.rindex('}') + 1])['canti']

def _livelli(cantica, canto):
    """A quali livelli della mappa appartiene un canto (0 = prima del primo cerchio, cornice o cielo)."""
    if cantica == 'purgatorio' and canto['n'] >= 28:
        return {8}
    return {int(x) for x in re.findall(r'\d+', canto['cerchio'])} or {0}

# Dall'alto in basso, come si presentano nel disegno: (livello, nome)
MAPPE = {
    'inferno': [(0, 'Selva e Antinferno'), (1, 'I    Limbo'), (2, 'II   Lussuriosi'), (3, 'III  Golosi'),
                (4, 'IV   Avari e prodighi'), (5, 'V    Iracondi'), (6, 'VI   Eretici'), (7, 'VII  Violenti'),
                (8, 'VIII Malebolge'), (9, 'IX   Traditori')],
    'purgatorio': [(8, 'Paradiso terrestre'), (7, 'VII  Lussuriosi'), (6, 'VI   Golosi'), (5, 'V    Avari e prodighi'),
                   (4, 'IV   Accidiosi'), (3, 'III  Iracondi'), (2, 'II   Invidiosi'), (1, 'I    Superbi'),
                   (0, 'Spiaggia e Antipurgatorio')],
    'paradiso': [(10, 'X    Empireo'), (9, 'IX   Primo Mobile'), (8, 'VIII Stelle fisse'), (7, 'VII  Saturno'),
                 (6, 'VI   Giove'), (5, 'V    Marte'), (4, 'IV   Sole'), (3, 'III  Venere'), (2, 'II   Mercurio'),
                 (1, 'I    Luna'), (0, "Verso il cielo")],
}

def _intervalli(numeri):
    gruppi = []
    for n in sorted(numeri):
        if gruppi and n == gruppi[-1][1] + 1:
            gruppi[-1][1] = n
        else:
            gruppi.append([n, n])
    return ', '.join(str(a) if a == b else '%d-%d' % (a, b) for a, b in gruppi)

def mappa(cantica):
    """L'imbuto, il monte o i cieli, con accanto i canti di ogni livello."""
    canti = _cronologia()[cantica]
    colore, righe = COLORI[cantica], MAPPE[cantica]
    largh = 34
    def riga(sin, corpo, des, livello, nome):
        dentro = corpo[:largh]
        disegno = ' ' * sin + c(dentro, colore) + ' ' * (largh - sin - len(dentro))
        numeri = [k['n'] for k in canti if livello in _livelli(cantica, k)]
        print('  %s %s %s' % (disegno, c('%-26s' % nome, CARTA), c('canti ' + _intervalli(numeri), GRIGIO)))
    print()
    if cantica == 'inferno':
        print(c('            ~ la selva oscura ~', GRIGIO))
        for i, (liv, nome) in enumerate(righe):
            sin = i + 1 if i else 1
            riga(sin, '╲' + '▁' * (largh - 2 * sin - 2) + '╱', '', liv, nome)
        print(c(' ' * 16 + '▼ Lucifero', colore, True))
    elif cantica == 'purgatorio':
        print(c('                  ♣ ♣ ♣', ORO))
        for i, (liv, nome) in enumerate(righe):
            sin = 14 - round(i * 1.6)
            riga(sin, '╱' + '▔' * (largh - 2 * sin - 2) + '╲', '', liv, nome)
        print(c('  ' + '≈' * largh, COLORI['paradiso']))
    else:
        print(c('                   ✦', ORO, True))
        for i, (liv, nome) in enumerate(righe):
            if liv == 0:
                riga(13, '▲  ▲  ▲', '', liv, nome)
                continue
            sin = 1 + i
            riga(sin, '(' + ('· ' * 20)[:largh - 2 * sin - 2] + ')', '', liv, nome)
        print(c('                  (⊕) Terra', COLORI['purgatorio']))
    print()

def schede(cantica, numeri):
    """Una riga per ogni canto scelto: numero, luogo, giorno."""
    canti = {k['n']: k for k in _cronologia()[cantica]}
    colore = COLORI[cantica]
    largh = max(60, min(shutil.get_terminal_size((100, 30)).columns - 2, 100))
    print()
    print(c('  ╭─ %s ' % cantica.capitalize() + '─' * (largh - len(cantica) - 6) + '╮', colore))
    for n in numeri:
        k = canti[n]
        luogo = k['luogo']
        if len(luogo) > largh - 12:
            luogo = luogo[:largh - 13] + '…'
        quando = '%s · %s' % (k['giorno'], k['data'])
        print(c('  │ ', colore) + c('%-7s' % k['romano'], ORO, True) + c(luogo.ljust(largh - 11), CARTA) + c(' │', colore))
        print(c('  │ ', colore) + ' ' * 7 + c(quando[:largh - 11].ljust(largh - 11), GRIGIO) + c(' │', colore))
    print(c('  ╰' + '─' * (largh - 2) + '╯', colore))

CONGEDO = {'inferno': '«E quindi uscimmo a riveder le stelle.»',
           'purgatorio': '«Puro e disposto a salire a le stelle.»',
           'paradiso': "«L'amor che move il sole e l'altre stelle.»"}

def congedo(cantica):
    print()
    print(c('      ✦        ·      ✧     ·       ✦', ORO))
    print(c('  ' + CONGEDO[cantica], COLORI[cantica], True))
    print()
