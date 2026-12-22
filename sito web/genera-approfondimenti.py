# -*- coding: utf-8 -*-
"""Converte i testi Markdown di contenuti/notion/ in dati/approfondimenti.js (window.APPROFONDIMENTI),
letto da index.html con un normale <script> (funziona anche da file://, senza fetch).

Uso (dalla cartella 'sito web'):
    python genera-approfondimenti.py

Solo libreria standard. I testi restano VERBATIM (refusi compresi): lo script li struttura soltanto in blocchi.
Il grassetto e il corsivo restano come nel Markdown (**x**, *x*) e li interpreta index.html.
Eccezioni di sola visualizzazione (i .md non vengono toccati):
  - la nota editoriale dell'autore "AGGIUNGERE: ..." non entra nei dati (lo script la segnala a video);
  - le immagini di Notion (notion-file-block://) non entrano nei dati: non sono raggiungibili dal sito.

Per aggiungere un approfondimento: copia il .md in contenuti/notion/, aggiungi una voce in ELENCO qui sotto
e rilancia lo script."""
import json, os, re, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'contenuti', 'notion')
OUT = os.path.join(HERE, 'dati', 'approfondimenti.js')

# Metadati editoriali di ciascun approfondimento (l'ordine e' quello delle card in home).
# tipo: 'testo' = sezioni H2/H3 da leggere; 'citazioni' = elenco consultabile per cantica.
ELENCO = [
    {'id': 'premesse', 'file': 'premesse-lettura.md', 'tipo': 'testo', 'titolo_breve': 'Le premesse per leggere la Commedia',
     'sottotitolo': 'Tre idee da avere in mente prima di aprire il poema.'},
    {'id': 'senso-e-morale', 'file': 'senso-e-morale.md', 'tipo': 'testo', 'titolo_breve': "Il senso dell'opera e la sua morale",
     'sottotitolo': 'Perché Dante scrive la Commedia e che cosa dice a chi la legge.'},
    {'id': 'citazioni', 'file': 'citazioni-celebri.md', 'tipo': 'citazioni', 'titolo_breve': 'Le citazioni più celebri',
     'sottotitolo': 'I versi più noti, cantica per cantica, con la terzina e la spiegazione.'},
]
CANTICHE = {'INFERNO': 'inferno', 'PURGATORIO': 'purgatorio', 'PARADISO': 'paradiso'}
PAROLE_MIN = 200          # parole al minuto per il tempo di lettura stimato
ROM = {'I': 1, 'V': 5, 'X': 10, 'L': 50}


def romano_a_int(s):
    t = 0
    for i, c in enumerate(s):
        v = ROM[c]
        t += -v if i + 1 < len(s) and ROM[s[i + 1]] > v else v
    return t


def conta_citazioni(numero):
    m = re.match(r'^(\d+)[–-](\d+)$', numero)
    return int(m.group(2)) - int(m.group(1)) + 1 if m else 1


def inline_plain(t):
    return re.sub(r'\*+', '', t)


def conta_parole(t):
    return len(re.findall(r'\S+', inline_plain(t)))


def pulisci_riga_quote(r):
    return r.rstrip()  # toglie i due spazi finali (a capo del Markdown)


def blocchi_da_righe(righe, note):
    """Trasforma righe Markdown in blocchi: h (H3/H4), p, q (blockquote), ul. Salta '---', immagini Notion, note AGGIUNGERE."""
    out, i, n = [], 0, len(righe)
    while i < n:
        r = righe[i]
        s = r.strip()
        if not s or re.fullmatch(r'-{3,}', s):
            i += 1; continue
        if s.startswith('!['):
            if 'notion-file-block://' in s:
                note.append('immagine Notion omessa: ' + s[:60])
            i += 1; continue
        m = re.match(r'^(#{3,4})\s+(.*)$', s)
        if m:
            out.append({'t': 'h', 'l': len(m.group(1)), 'x': m.group(2).strip()}); i += 1; continue
        if s.startswith('>'):
            blk = []
            while i < n and righe[i].strip().startswith('>'):
                blk.append(pulisci_riga_quote(re.sub(r'^\s*>\s?', '', righe[i]))); i += 1
            blk = [b for b in blk if b.strip()]
            if blk and blk[0].strip().startswith('AGGIUNGERE'):
                note.append('nota editoriale omessa dal sito: ' + ' '.join(blk)); continue
            out.append({'t': 'q', 'righe': blk}); continue
        if re.match(r'^[-*]\s+', s) and not s.startswith('**') and not re.match(r'^\*[^*]+\*$', s):
            voci = []
            while i < n and re.match(r'^\s*[-*]\s+', righe[i]) and not righe[i].strip().startswith('**'):
                voci.append(re.sub(r'^\s*[-*]\s+', '', righe[i]).rstrip()); i += 1
            out.append({'t': 'ul', 'voci': voci}); continue
        par = []
        while i < n and righe[i].strip() and not righe[i].strip().startswith(('>', '#', '![')) \
                and not re.fullmatch(r'-{3,}', righe[i].strip()):
            par.append(righe[i].strip()); i += 1
        out.append({'t': 'p', 'x': ' '.join(par)})
    return out


def testo_blocco(b):
    if b['t'] in ('p', 'h'): return b['x']
    if b['t'] == 'q': return ' '.join(b['righe'])
    if b['t'] == 'ul': return ' '.join(b['voci'])
    return ''


def parse_testo(righe, note):
    """H1 = titolo; H2 = sezioni; H3 dentro una sezione = sottosezioni. Il testo prima del primo H2 e' una sezione senza titolo."""
    titolo, sezioni, cur, buf = None, [], None, []

    def chiudi():
        nonlocal cur, buf
        if cur is not None or buf:
            if cur is None: cur = {'titolo': None}
            cur['blocchi'] = blocchi_da_righe(buf, note)
            if cur['blocchi'] or cur['titolo']: sezioni.append(cur)
        cur, buf = None, []

    for r in righe:
        m1 = re.match(r'^#\s+(.*)$', r); m2 = re.match(r'^##\s+(.*)$', r)
        if m1 and titolo is None: titolo = m1.group(1).strip(); continue
        if m2: chiudi(); cur = {'titolo': m2.group(1).strip()}; continue
        buf.append(r)
    chiudi()
    # id stabili per sezioni e sottosezioni (indice navigabile)
    for si, s in enumerate(sezioni, 1):
        s['id'] = 's%d' % si
        s['sotto'] = []
        for bi, b in enumerate(s['blocchi'], 1):
            if b['t'] == 'h':
                b['id'] = 's%d-%d' % (si, bi)
                s['sotto'].append({'id': b['id'], 'titolo': b['x']})
    return titolo, sezioni


def parse_citazioni(righe, note):
    titolo, intro, cits, cantica, cur, buf = None, [], [], None, None, []

    def chiudi():
        nonlocal cur, buf
        if cur is not None:
            bl = blocchi_da_righe(buf, note)
            terz, spieg, rif = [], [], None
            for b in bl:
                if b['t'] == 'q': terz.extend(b['righe'])
                elif b['t'] == 'p':
                    mr = re.fullmatch(r'\*\((.+)\)\*', b['x'])
                    if mr and rif is None: rif = mr.group(1)
                    else: spieg.append(b['x'])
            cur['rif'] = rif
            mc = re.match(r'Canto\s+([IVXL]+)', rif or '')
            cur['canto'] = romano_a_int(mc.group(1)) if mc else None
            cur['terzina'] = terz
            cur['spiegazione'] = spieg
            cits.append(cur)
        cur, buf = None, []

    for r in righe:
        s = r.strip()
        m1 = re.match(r'^#\s+(.*)$', s); m2 = re.match(r'^##\s+(.*)$', s); m3 = re.match(r'^###\s+(.*)$', s)
        if m1 and titolo is None: titolo = m1.group(1).strip(); continue
        if m2:
            chiudi(); cantica = CANTICHE.get(m2.group(1).strip()); continue
        if m3:
            chiudi()
            t = m3.group(1).strip()
            mn = re.match(r'^(\d+(?:[–-]\d+)?)\.\s+(.*)$', t)
            if mn and cantica:
                num = mn.group(1)
                cur = {'id': '%s-%s' % (cantica[:3], num.replace('–', '-')), 'cantica': cantica, 'numero': num, 'titolo': mn.group(2)}
            else:
                intro.append(t)   # il sottotitolo in corsivo del documento
            continue
        buf.append(r)
    chiudi()
    return titolo, [re.sub(r'^\*(.*)\*$', r'\1', x) for x in intro], cits


def carica_collegamenti(note):
    """contenuti/notion/citazioni-canti.json (generato da genera-collegamenti-citazioni.py): citazione -> canto e versi."""
    p = os.path.join(SRC, 'citazioni-canti.json')
    if not os.path.exists(p):
        note.append('citazioni-canti.json non trovato: le citazioni restano senza collegamento ai canti'); return {}
    with open(p, encoding='utf8') as f:
        return {(x['cantica'], x['numero']): x for x in json.load(f) if x.get('trovato')}


def main():
    note, out = [], []
    coll = carica_collegamenti(note)
    for e in ELENCO:
        with open(os.path.join(SRC, e['file']), encoding='utf8') as f:
            righe = f.read().replace('\r\n', '\n').split('\n')
        d = {'id': e['id'], 'file': e['file'], 'tipo': e['tipo'], 'titolo_breve': e['titolo_breve'], 'sottotitolo': e['sottotitolo']}
        if e['tipo'] == 'citazioni':
            titolo, intro, cits = parse_citazioni(righe, note)
            for c in cits:
                x = coll.get((c['cantica'], c['numero']))
                if x: c['collegamento'] = {'canto': x['canto'], 'da': x['verso_inizio'], 'a': x['verso_fine']}
            d.update({'titolo': titolo, 'intro': ' '.join(intro), 'citazioni': cits})
            testo = ' '.join([titolo, ' '.join(intro)] + [c['titolo'] + ' ' + (c['rif'] or '') + ' ' + ' '.join(c['terzina']) + ' ' + ' '.join(c['spiegazione']) for c in cits])
            d['conteggio'] = sum(conta_citazioni(c['numero']) for c in cits)   # '5–6' vale due citazioni
        else:
            titolo, sezioni = parse_testo(righe, note)
            d.update({'titolo': titolo, 'sezioni': sezioni})
            testo = ' '.join([titolo] + [(s['titolo'] or '') + ' ' + ' '.join(testo_blocco(b) for b in s['blocchi']) for s in sezioni])
        d['parole'] = conta_parole(testo)
        d['minuti'] = max(1, math.ceil(d['parole'] / PAROLE_MIN))
        out.append(d)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf8') as f:
        f.write('/* Generato da genera-approfondimenti.py da contenuti/notion/*.md: non modificare a mano. */\n')
        f.write('window.APPROFONDIMENTI = ' + json.dumps(out, ensure_ascii=False, indent=1) + ';\n')
    print('Scritto', os.path.relpath(OUT, HERE), '-', len(out), 'approfondimenti')
    for d in out:
        print(' -', d['id'], '|', d['parole'], 'parole,', d['minuti'], 'min', '|', len(d.get('citazioni', d.get('sezioni', []))), 'voci')
    for n in note: print('NOTA:', n)


if __name__ == '__main__':
    main()
