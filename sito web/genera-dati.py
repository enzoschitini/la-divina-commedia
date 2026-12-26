# -*- coding: utf-8 -*-
"""Genera i dati del sito per uno o piu' canti, leggendo <Cantica>/<N>° Canto/estrazione/*.json
e il commento <Cantica>, Canto <Romano>.md (riassunto e "senso del canto").

Uso (dalla cartella 'sito web'):
    python genera-dati.py                       rigenera TUTTI i canti elencati in canti.json
    python genera-dati.py inferno 4             genera un solo canto (lo aggiunge a canti.json se manca)
    python genera-dati.py purgatorio 2 --titolo "Il titolo"

Scrive dati/<cantica>-<NN>.js (window.CANTI["<cantica>-<N>"]), copia le illustrazioni in img/<cantica>-<NN>/
e riscrive dati/elenco.js (la lista dei canti disponibili, letta da index.html).
I testi (versi, parafrasi, note, riassunti...) sono copiati verbatim dalla fonte. Le uniche aggiunte editoriali
stanno in canti.json (titolo, abbinamento riassunto/episodi) e nel dizionario EDIT qui sotto (solo Canto I dell'Inferno)."""
import json, re, os, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
ROMANI = [(10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]
CANTICHE = {'inferno': 'Inferno', 'purgatorio': 'Purgatorio', 'paradiso': 'Paradiso'}

def romano(n):
    r = ''
    for v, s in ROMANI:
        while n >= v: r += s; n -= v
    return r
# 30 e 40 per i canti alti
def romano_full(n):
    r = ''
    for v, s in [(50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]:
        while n >= v: r += s; n -= v
    return r

# --- aggiunte editoriali del solo Canto I dell'Inferno (categorie, pattern dei nomi, rimandi): erano le "schede di prova".
EDIT = {'inferno-1': {
    'cat': {'selva-oscura': 'simboli', 'lonza': 'simboli', 'leone': 'simboli', 'lupa': 'simboli', 'cangrande': 'simboli',
            'virgilio': 'persone', 'beatrice': 'persone', 'cesare': 'persone', 'augusto': 'persone', 'enea': 'persone',
            'eurialo-e-niso': 'persone', 'camilla': 'persone', 'turno': 'persone', 'catone': 'persone', 'stazio': 'persone',
            'arrigo-vii': 'persone', 'cacciaguida': 'persone', 'anchise': 'persone',
            'mantova': 'luoghi', 'san-pietro': 'luoghi', 'gerusalemme': 'luoghi', 'roma': 'luoghi', 'limbo': 'luoghi', 'x-cielo-empireo': 'luoghi'},
    'pat': {'selva-oscura': 'selva', 'lonza': 'lonza', 'leone': 'leone', 'lupa': 'lupa', 'cangrande': 'veltro|Cangrande',
            'virgilio': 'Virgilio', 'beatrice': 'Beatrice', 'cesare': 'Cesare|Iulio', 'augusto': 'Augusto', 'enea': 'Enea',
            'eurialo-e-niso': 'Eurialo|Niso', 'camilla': 'Cammilla|Camilla', 'turno': 'Turno', 'catone': 'Catone',
            'stazio': 'Stazio', 'arrigo-vii': 'Arrigo', 'cacciaguida': 'Cacciaguida', 'anchise': 'Anchise',
            'mantova': 'Mantova|mantoan\\w*', 'san-pietro': 'san Pietro|Pietro', 'gerusalemme': 'Gerusalemme',
            'roma': 'Roma', 'limbo': 'Limbo', 'x-cielo-empireo': 'Empireo'},
    'nomi': {'x-cielo-empireo': 'Empireo', 'san-pietro': 'San Pietro', 'catone': 'Catone Uticense', 'arrigo-vii': 'Arrigo VII'},
    'rimandi': {'virgilio': ['inferno-2'], 'beatrice': ['inferno-2'], 'cangrande': ['paradiso-17', 'purgatorio-33'],
                'arrigo-vii': ['purgatorio-33'], 'cacciaguida': ['paradiso-17'], 'stazio': ['purgatorio-22'],
                'selva-oscura': ['inferno-13'], 'limbo': ['inferno-4'], 'catone': ['purgatorio-1'], 'lupa': ['inferno-7']},
    'approfondimenti': {'La profezia del veltro': {'parola': 'veltro', 'verso': 91, 'rimandi': ['paradiso-17', 'purgatorio-33']}},
}}

def leggi_json(path):
    with open(path, encoding='utf8') as f: return json.load(f)

def carica_elenco():
    p = os.path.join(HERE, 'canti.json')
    return leggi_json(p) if os.path.exists(p) else []

def salva_elenco(el):
    el.sort(key=lambda c: (list(CANTICHE).index(c['cantica']), c['numero']))
    with open(os.path.join(HERE, 'canti.json'), 'w', encoding='utf8') as f:
        json.dump(el, f, ensure_ascii=False, indent=1); f.write('\n')

def parse_riassunto(txt):
    righe = [r.rstrip() for r in txt.split('\n')]
    st = {'intro': [], 'chiusa': [], 'tappe': [], 'cur': None, 'ul': None, 'fase': 'intro', 'vuota': False, 'para': []}
    def flush():
        if st['para']:
            t = ' '.join(x.strip() for x in st['para'])
            if st['fase'] == 'intro': st['intro'].append(t)
            elif st['fase'] == 'chiusa': st['chiusa'].append(t)
            else: st['cur']['blocchi'].append({'tipo': 'p', 'testo': t})
            st['para'] = []
    for r in righe:
        if r.strip() == '---': continue
        if r.startswith('### '): break   # sezioni di approfondimento dopo la chiusa (es. Canto VIII): non fanno parte del riassunto
        mt = re.match(r'^(\d+)\. \*\*(.+)\*\*\s*$', r)
        mt2 = None if mt else re.match(r'^\*\*(\d+)\. (.+)\*\*\s*$', r)   # forma alternativa: **1. Titolo**
        mt = mt or mt2
        if mt:
            flush(); st['fase'] = 'tappa'; st['ul'] = None
            st['cur'] = {'n': int(mt.group(1)), 'titolo': mt.group(2), 'blocchi': []}; st['tappe'].append(st['cur']); continue
        if not r.strip():
            flush(); st['ul'] = None; st['vuota'] = True; continue
        mb = re.match(r'^\s+- (.+)$', r)
        if mb and st['fase'] == 'tappa':
            flush()
            if not st['ul']: st['ul'] = {'tipo': 'ul', 'voci': []}; st['cur']['blocchi'].append(st['ul'])
            st['ul']['voci'].append(mb.group(1).strip()); continue
        # una riga NON indentata dopo una riga vuota, quando la tappa ha gia' un blocco, apre la chiusa
        if st['fase'] == 'tappa' and not r.startswith(' ') and st['cur']['blocchi'] and st['vuota']:
            st['fase'] = 'chiusa'
        st['vuota'] = False
        st['para'].append(r)
    flush()
    return {'intro': st['intro'], 'tappe': st['tappe'], 'chiusa': st['chiusa']}

def parse_blocchi(righe):
    """Markdown del commento -> blocchi: p (testo), h / q / ul / ol / table (voci)."""
    blocchi, cur = [], None
    for r in righe:
        x = r.strip()
        if not x or x == '---' or x.startswith('!'): cur = None; continue   # le righe '!file' sono immagini non presenti
        if x.startswith('#'): blocchi.append({'tipo': 'h', 'voci': [x.lstrip('#').replace('*', '').strip()]}); cur = None; continue
        if x.startswith('>'): tipo, t = 'q', x[1:].strip()
        elif re.match(r'- ', x): tipo, t = 'ul', x[2:].strip()
        elif re.match(r'\d+\. ', x): tipo, t = 'ol', x.split(' ', 1)[1].strip()
        elif x.startswith('|'):
            if re.fullmatch(r'[|:\- ]+', x): continue
            tipo, t = 'table', ' | '.join(c.strip() for c in x.strip('|').split('|'))
        else: tipo, t = 'p', x
        if not t: continue
        if cur and cur['tipo'] == tipo:
            if tipo == 'p': cur['testo'] += ' ' + t
            else: cur['voci'].append(t)
        else:
            cur = {'tipo': tipo, 'testo': t} if tipo == 'p' else {'tipo': tipo, 'voci': [t]}
            blocchi.append(cur)
    return blocchi

def parse_narrazione(md):
    """La narrazione completa del commento: una tappa per ogni sezione "## N. Titolo". Le sezioni senza numero
    che precedono la prima restano in testa a quella; le "###" scritte dopo il riassunto vanno in coda all'ultima."""
    fine = re.search(r'^## (Il senso del canto|Riassunto)\s*$', md, re.M)
    corpo = md[:fine.start()] if fine else md
    parti = re.split(r'^## +(.+?)\s*$', corpo, flags=re.M)
    tappe, testa = [], []
    for titolo, testo in zip(parti[1::2], parti[2::2]):
        m = re.match(r'(\d+)\. +(.+)$', titolo)
        if m:
            tappe.append({'n': len(tappe) + 1, 'titolo': m.group(2).replace('*', ''), 'blocchi': testa + parse_blocchi(testo.split('\n'))}); testa = []
        else: testa += parse_blocchi(['### ' + titolo] + testo.split('\n'))
    r = re.search(r'^## Riassunto\s*$', md, re.M)
    if r and tappe:
        coda = re.search(r'^### ', md[r.end():], re.M)
        if coda: tappe[-1]['blocchi'] += parse_blocchi(md[r.end() + coda.start():].split('\n'))
    return tappe

def genera(cfg, elenco_tutti):
    cantica, num = cfg['cantica'], cfg['numero']
    key = cantica + '-' + str(num)
    nome = CANTICHE[cantica]; rom = romano_full(num)
    base = os.path.join(ROOT, nome, str(num) + '° Canto')
    SRC = os.path.join(base, 'estrazione')
    J = lambda n, sub='': leggi_json(os.path.join(SRC, sub, n))
    edit = EDIT.get(key, {})

    testo = J('testo.json'); para = J('parafrasi.json'); epi = J('episodi.json')
    note = J('note.json'); appr = J('approfondimenti.json'); epig = J('epigrafi.json')
    pers = J('personaggi.json'); lnk = J('link.json')
    # pagine di origine senza video (es. Purgatorio VII-X): l'estrazione non crea video.json
    vid = J('video.json') if os.path.exists(os.path.join(SRC, 'video.json')) else {'video': []}
    imm = J('immagini.json', 'illustrazioni'); arg = J('argomento.json'); meta = J('metadati.json')
    with open(os.path.join(SRC, 'interpretazione.md'), encoding='utf8') as f: interp_raw = f.read()

    # --- commento scritto a mano (formato canto-md): "Il senso del canto" e "Riassunto", copiati verbatim
    md_path = os.path.join(base, nome + ', Canto ' + rom + '.md')
    if not os.path.exists(md_path):   # eccezione del Canto V: commento con altro nome (unico .md della cartella)
        alt = [x for x in os.listdir(base) if x.lower().endswith('.md')]
        if len(alt) == 1: md_path = os.path.join(base, alt[0])
    with open(md_path, encoding='utf8') as f: md_raw = f.read()
    def sezione(titolo):
        m = re.search(r'^## ' + re.escape(titolo) + r'\s*$', md_raw, re.M); assert m, titolo
        rest = md_raw[m.end():]; n = re.search(r'^## ', rest, re.M)
        return rest[:n.start()] if n else rest
    da_md = bool(re.search(r'^## Riassunto\s*$', md_raw, re.M))
    if da_md:
        senso = [b.strip() for b in re.split(r'\n\s*\n', sezione('Il senso del canto')) if b.strip()] \
            if re.search(r'^## Il senso del canto\s*$', md_raw, re.M) else []   # Canti IX, X, XI: il commento non ha la sezione
        riassunto = parse_riassunto(sezione('Riassunto'))
    else:   # commento senza "Il senso del canto"/"Riassunto" (Canto V): niente senso, introduzione = sintesi verbatim dell'estrazione
        senso = []
        riassunto = {'intro': [arg['sintesi']], 'tappe': [], 'chiusa': []}
    # le tappe della vista Riassunto sono la narrazione completa; del "## Riassunto" breve restano introduzione e chiusura
    narrazione = parse_narrazione(md_raw)
    if narrazione: riassunto['tappe'] = narrazione
    ne = len(epi); nt = len(riassunto['tappe'])
    mappa = cfg.get('riassunto_episodi') or (list(range(1, ne + 1)) if nt == ne else None)
    if not nt: mappa = []
    assert mappa is not None and len(mappa) == nt, (key, 'serve "riassunto_episodi" in canti.json: una voce per sezione "## N." del commento (%d sezioni, %d episodi)' % (nt, ne))
    assert riassunto['intro'], (key, 'riassunto senza introduzione')
    if not riassunto['chiusa']: print('nota', key, ': riassunto senza paragrafo di chiusura', file=sys.stderr)
    for t, e in zip(riassunto['tappe'], mappa): t['episodio'] = e
    # controllo: nessuna riga della narrazione va persa per strada
    _norm = lambda x: re.sub(r'[\s>*#|]+', '', x)
    _out = _norm(''.join(riassunto['intro'] + riassunto['chiusa'] + senso +
                         [t['titolo'] + ''.join(b['testo'] if b['tipo'] == 'p' else ''.join(b['voci']) for b in t['blocchi']) for t in riassunto['tappe']]))
    for r in re.split(r'^## (?:Il senso del canto|Riassunto)\s*$', md_raw, flags=re.M)[0].split('\n'):
        x = re.sub(r'^\s*(#+ +(\d+\. )?|- |\d+\. )', '', r).strip()
        if x.startswith(('!', '# ')) or r.startswith('# ') or re.fullmatch(r'[|:\- ]*', x): continue
        assert _norm(x) in _out, (key, 'riga del commento assente dal sito', x[:80])

    terzine = [{'n': t['n'], 'da': t['da'], 'a': t['a'], 'versi': [[v['n'], v['testo']] for v in t['versi']]} for t in testo['terzine']]
    t2p = {i + 1: p - 1 for i, p in enumerate(para['terzina_to_paragrafo'])}
    for t in terzine: t['p'] = t2p[t['n']]
    paragrafi = [{'n': p['n'], 'testo': p['testo'], 'da': p['versi']['da'], 'a': p['versi']['a'],
                  'tda': p['terzine']['da'], 'ta': p['terzine']['a'], 'conf': p['confidenza']} for p in para['paragrafi']]
    episodi = [{'n': e['n'], 'titolo': e['titolo'], 'da': e['da'], 'a': e['a'], 'testo': e['testo'],
                'immagini': e['immagini'], 'video': [v['n'] for v in e['video']]} for e in epi]
    for p in paragrafi:
        es = {e['n'] for e in episodi if e['da'] <= p['da'] <= e['a']} | {e['n'] for e in episodi if e['da'] <= p['a'] <= e['a']}
        if len(es) != 1: print('AVVISO', key, 'paragrafo di parafrasi', p['n'], '(vv.', p['da'], '-', p['a'], ') a cavallo di due episodi: l\'interfaccia lo mostra nell\'episodio in cui comincia', file=sys.stderr)

    # immagini: copia in img/<cantica>-<NN>/
    cartella = '%s-%02d' % (cantica, num)
    dest = os.path.join(HERE, 'img', cartella); os.makedirs(dest, exist_ok=True)
    immagini = []
    for i in imm['immagini']:
        fn = i['aggiunti']['file']
        src = os.path.join(SRC, 'illustrazioni', fn)
        assert os.path.exists(src), src
        shutil.copyfile(src, os.path.join(dest, fn))
        immagini.append({'n': i['n'], 'file': 'img/' + cartella + '/' + fn, 'didascalia': i['didascalia'] or 'Illustrazione del Canto ' + rom,   # didascalia assente nella fonte (Purgatorio VIII)
                         'w': i['aggiunti']['width'], 'h': i['aggiunti']['height'],
                         'episodio': (i['episodio'] or {}).get('indice'), 'sezione': i.get('sezione_pagina')})
    video = []
    # id YouTube non valido nella pagina di origine (es. Inferno XXXIV): il video non va sul sito
    validi = [v for v in vid['video'] if re.fullmatch(r'[\w-]{11}', v['derivati']['id_youtube'] or '')]
    scartati = {v['n'] for v in vid['video']} - {v['n'] for v in validi}
    if scartati: print('AVVISO', key, 'video con id non valido esclusi:', sorted(scartati), file=sys.stderr)
    for e in episodi: e['video'] = [n for n in e['video'] if n not in scartati]
    for v in validi:
        ag = v.get('aggiunti') or {}; pg = v['pagina']; d = pg.get('descrizione') or {}
        desc = d.get('testo_in_risorse') or ' '.join(d.get('righe') or [])
        can = pg.get('canale_nella_pagina') or {}
        video.append({'n': v['n'], 'id': v['derivati']['id_youtube'], 'watch': pg['watch_url'], 'embed': pg['embed_url'],
                      'titolo': pg.get('titolo_youtube') or ag.get('title') or '', 'descrizione': desc,
                      'canale': ag.get('author_name') or can.get('testo') or '', 'canale_url': can.get('url') or '',
                      'episodio': v['episodio']['indice']})
    epigrafi = [{'n': e['n'], 'righe': e['righe'], 'da': e['versi_riferimento']['da'], 'a': e['versi_riferimento']['a'],
                 'terzina': e['terzina']} for e in epig['epigrafi']]
    note_o = [{'n': n['n'], 'rif': n['riferimento_nel_testo'], 'testo': n['testo'], 'versi': n['versi']} for n in note['note']]

    # --- voci (schede): dati reali di personaggi.json; le categorie esistono solo dove le ha messe EDIT (Canto I)
    cat = edit.get('cat', {}); pat_ed = edit.get('pat', {}); nomi = edit.get('nomi', {}); rim = edit.get('rimandi', {})
    voci, visti = [], {}
    for v in pers['voci']:
        s = v['slug']
        if s in visti: continue        # alcune fonti ripetono la stessa voce
        visti[s] = True
        if s in pat_ed: pat, cs = pat_ed[s], False
        else: pat, cs = '|'.join(re.sub(r'([.*+?^${}()|\[\]\\/])', r'\\\1', t) for t in v['termini_cercati']), True
        rx = re.compile(pat, 0 if cs else re.I)
        vt = [vv[0] for t in terzine for vv in t['versi'] if rx.search(vv[1])]
        pp = [p['n'] for p in paragrafi if rx.search(p['testo'])]
        voci.append({'slug': s, 'nome': nomi.get(s, v['testo']), 'testo_fonte': v['testo'], 'url': v['url'],
                     'cat': cat.get(s), 'pat': pat, 'cs': cs, 'versi': vt, 'parafrasi': pp, 'rimandi': rim.get(s, [])})
    rimandi_canti = [{'testo': r['testo'], 'url': r['url'], 'cantica': r['cantica'], 'canto': r['canto_numero'], 'romano': r['canto_romano']}
                     for r in pers['rimandi_a_canti']]
    interp = [b.strip() for b in re.split(r'\n+', interp_raw) if b.strip() and not b.lstrip().startswith('#')]
    appr_ed = edit.get('approfondimenti', {})
    approfondimenti = [dict({'titolo': k, 'testo': v}, **appr_ed.get(k, {})) for k, v in appr.items()]
    eta = (meta.get('eta_dante') or {}).get('valore')

    dati = {'cantica': cantica, 'canto': num, 'romano': rom, 'titolo': meta['titolo_h1'], 'titolo_canto': cfg['titolo'],
            'sorgente': meta['URL sorgente'], 'parole_chiave': meta.get('parole_chiave_lista', []), 'argomento': arg,
            'eta': eta, 'copertina': cfg.get('copertina', 1), 'episodi': episodi, 'terzine': terzine, 'paragrafi': paragrafi,
            'note': note_o, 'epigrafi': epigrafi, 'approfondimenti': approfondimenti, 'voci': voci,
            'rimandi_canti': rimandi_canti, 'immagini': immagini, 'video': video, 'interpretazione': interp, 'senso': senso,
            'riassunto': riassunto, 'link_esterni': lnk['esterni'], 'n_versi': testo['n_versi'],
            'versi_senza_numero_in_fonte': [a['verso'] for a in testo.get('anomalie', []) if a.get('tipo') == 'numero_di_verso_mancante_nella_fonte']}
    os.makedirs(os.path.join(HERE, 'dati'), exist_ok=True)
    out = os.path.join(HERE, 'dati', cartella + '.js')
    with open(out, 'w', encoding='utf8') as f:
        f.write('/* Generato da genera-dati.py da %s/%d° Canto/estrazione/ \u2014 non modificare a mano. */\n' % (nome, num))
        f.write('window.CANTI = window.CANTI || {};\nwindow.CANTI["%s"] = ' % key)
        json.dump(dati, f, ensure_ascii=False, indent=1); f.write(';\n')
    print('scritto', os.path.relpath(out, HERE), os.path.getsize(out), 'byte;', len(voci), 'voci;', len(immagini), 'immagini;', len(video), 'video', file=sys.stderr)

def scrivi_elenco(el):
    voci = []
    for c in el:
        fn = '%s-%02d' % (c['cantica'], c['numero'])
        if os.path.exists(os.path.join(HERE, 'dati', fn + '.js')):
            voci.append({'key': c['cantica'] + '-' + str(c['numero']), 'file': 'dati/' + fn + '.js', 'titolo': c['titolo']})
    with open(os.path.join(HERE, 'dati', 'elenco.js'), 'w', encoding='utf8') as f:
        f.write('/* Generato da genera-dati.py: i canti con dati reali. index.html carica i file elencati qui. */\n')
        f.write('window.ELENCO_CANTI = ' + json.dumps(voci, ensure_ascii=False, indent=1) + ';\n')

def main(argv):
    el = carica_elenco()
    if len(argv) >= 2 and argv[0] in CANTICHE:
        cantica, num = argv[0], int(argv[1])
        c = next((x for x in el if x['cantica'] == cantica and x['numero'] == num), None)
        if not c:
            titolo = argv[argv.index('--titolo') + 1] if '--titolo' in argv else None
            if not titolo:
                base = os.path.join(ROOT, CANTICHE[cantica], str(num) + '° Canto', CANTICHE[cantica] + ', Canto ' + romano_full(num) + '.md')
                with open(base, encoding='utf8') as f: h1 = f.readline().strip()
                titolo = h1.split('\u2014', 1)[-1].split(':')[0].strip() if '\u2014' in h1 else h1.lstrip('# ')
            c = {'cantica': cantica, 'numero': num, 'titolo': titolo}; el.append(c)
            print('aggiunto a canti.json con titolo "%s" (modificalo a mano se serve)' % titolo, file=sys.stderr)
        todo = [c]
    else: todo = el
    for c in todo: genera(c, el)
    salva_elenco(el); scrivi_elenco(el)

if __name__ == '__main__':
    main(sys.argv[1:])
