# -*- coding: utf-8 -*-
"""Genera dati-canto1.js dai JSON di Inferno/1° Canto/estrazione/.
Uso:  python genera-dati.py   (dalla cartella 'sito web')
I testi (versi, parafrasi, note, riassunti...) sono copiati verbatim dalla fonte.
Le uniche aggiunte editoriali sono: categorie delle voci, pattern di riconoscimento dei nomi, rimandi."""
import json, re, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'Inferno', '1° Canto', 'estrazione')
def J(n, sub=''):
    with open(os.path.join(SRC, sub, n), encoding='utf8') as f: return json.load(f)

testo = J('testo.json'); para = J('parafrasi.json'); epi = J('episodi.json')
note = J('note.json'); appr = J('approfondimenti.json'); epig = J('epigrafi.json')
pers = J('personaggi.json'); vid = J('video.json'); lnk = J('link.json')
imm = J('immagini.json', 'illustrazioni'); arg = J('argomento.json'); meta = J('metadati.json')
with open(os.path.join(SRC, 'interpretazione.md'), encoding='utf8') as f: interp_raw = f.read()

# --- commento scritto a mano (formato canto-md): "Il senso del canto" e "Riassunto", copiati verbatim
MD = os.path.join(HERE, '..', 'Inferno', '1° Canto', 'Inferno, Canto I.md')
with open(MD, encoding='utf8') as f: md_raw = f.read()
def sezione(titolo):
    m = re.search(r'^## ' + re.escape(titolo) + r'\s*$', md_raw, re.M); assert m, titolo
    rest = md_raw[m.end():]; n = re.search(r'^## ', rest, re.M)
    return rest[:n.start()] if n else rest
senso = [b.strip() for b in re.split(r'\n\s*\n', sezione('Il senso del canto')) if b.strip()]
def parse_riassunto(txt):
    righe = [r.rstrip() for r in txt.split('\n')]
    intro, chiusa, tappe, cur_t, blocchi_ul = [], [], [], None, None
    fase = 'intro'; vuota = False; para = []
    def flush_p():
        nonlocal para
        if para:
            testo = ' '.join(x.strip() for x in para)
            if fase == 'intro': intro.append(testo)
            elif fase == 'chiusa': chiusa.append(testo)
            else: cur_t['blocchi'].append({'tipo': 'p', 'testo': testo})
            para = []
    for r in righe:
        if r.strip() == '---': continue
        mt = re.match(r'^(\d+)\. \*\*(.+)\*\*\s*$', r)
        if mt:
            flush_p(); fase = 'tappa'; blocchi_ul = None
            cur_t = {'n': int(mt.group(1)), 'titolo': mt.group(2), 'blocchi': []}; tappe.append(cur_t); continue
        if not r.strip():
            flush_p(); blocchi_ul = None; vuota = True; continue
        mb = re.match(r'^\s+- (.+)$', r)
        if mb and fase == 'tappa':
            flush_p()
            if not blocchi_ul: blocchi_ul = {'tipo': 'ul', 'voci': []}; cur_t['blocchi'].append(blocchi_ul)
            blocchi_ul['voci'].append(mb.group(1).strip()); continue
        # riga di testo: nella fase "tappa" una riga NON indentata dopo una riga vuota chiude l'elenco e apre la chiusa
        if fase == 'tappa' and not r.startswith(' ') and cur_t['blocchi'] and vuota:
            fase = 'chiusa'
        vuota = False
        para.append(r)
    flush_p()
    return {'intro': intro, 'tappe': tappe, 'chiusa': chiusa}
riassunto = parse_riassunto(sezione('Riassunto'))
assert len(riassunto['tappe']) == 6 and riassunto['intro'] and riassunto['chiusa']
# la tappa N del riassunto e' collegata a una tappa (episodio) del sito: aggiunta editoriale
RIASS_EP = {1: 1, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}
for t in riassunto['tappe']: t['episodio'] = RIASS_EP[t['n']]
def _norm(x): return re.sub(r'\s+', ' ', x)
_all = _norm(md_raw)
for b in senso + riassunto['intro'] + riassunto['chiusa']: assert _norm(b) in _all, b[:60]
for t in riassunto['tappe']:
    assert _norm(t['titolo']) in _all
    for b in t['blocchi']:
        for x in ([b['testo']] if b['tipo'] == 'p' else b['voci']): assert _norm(x) in _all, x[:60]

terzine = []
for t in testo['terzine']:
    terzine.append({'n': t['n'], 'da': t['da'], 'a': t['a'],
                    'versi': [[v['n'], v['testo']] for v in t['versi']]})
t2p = {i + 1: p - 1 for i, p in enumerate(para['terzina_to_paragrafo'])}
for t in terzine: t['p'] = t2p[t['n']]
paragrafi = [{'n': p['n'], 'testo': p['testo'], 'da': p['versi']['da'], 'a': p['versi']['a'],
              'tda': p['terzine']['da'], 'ta': p['terzine']['a'], 'conf': p['confidenza']} for p in para['paragrafi']]

episodi = []
for e in epi:
    episodi.append({'n': e['n'], 'titolo': e['titolo'], 'da': e['da'], 'a': e['a'], 'testo': e['testo'],
                    'immagini': e['immagini'], 'video': [v['n'] for v in e['video']]})
# controllo: nessun paragrafo attraversa due episodi
for p in paragrafi:
    es = {e['n'] for e in episodi if e['da'] <= p['da'] <= e['a']} | {e['n'] for e in episodi if e['da'] <= p['a'] <= e['a']}
    assert len(es) == 1, ('paragrafo a cavallo', p['n'])

immagini = [{'n': i['n'], 'file': 'img/' + i['aggiunti']['file'], 'didascalia': i['didascalia'],
             'w': i['aggiunti']['width'], 'h': i['aggiunti']['height'],
             'episodio': (i['episodio'] or {}).get('indice')} for i in imm['immagini']]
video = [{'n': v['n'], 'id': v['derivati']['id_youtube'], 'watch': v['pagina']['watch_url'],
          'embed': v['pagina']['embed_url'], 'titolo': v['pagina']['titolo_youtube'],
          'descrizione': v['pagina']['descrizione']['testo_in_risorse'],
          'canale': v['aggiunti']['author_name'], 'canale_url': v['pagina']['canale_nella_pagina']['url'],
          'episodio': v['episodio']['indice']} for v in vid['video']]

epigrafi = [{'n': e['n'], 'righe': e['righe'], 'da': e['versi_riferimento']['da'],
             'a': e['versi_riferimento']['a'], 'terzina': e['terzina']} for e in epig['epigrafi']]
note_o = [{'n': n['n'], 'rif': n['riferimento_nel_testo'], 'testo': n['testo'], 'versi': n['versi']} for n in note['note']]

# --- voci: categorie, pattern di riconoscimento e rimandi (aggiunte editoriali, non presenti in fonte)
CAT = {'selva-oscura': 'simboli', 'lonza': 'simboli', 'leone': 'simboli', 'lupa': 'simboli', 'cangrande': 'simboli',
       'virgilio': 'persone', 'beatrice': 'persone', 'cesare': 'persone', 'augusto': 'persone', 'enea': 'persone',
       'eurialo-e-niso': 'persone', 'camilla': 'persone', 'turno': 'persone', 'catone': 'persone', 'stazio': 'persone',
       'arrigo-vii': 'persone', 'cacciaguida': 'persone', 'anchise': 'persone',
       'mantova': 'luoghi', 'san-pietro': 'luoghi', 'gerusalemme': 'luoghi', 'roma': 'luoghi', 'limbo': 'luoghi', 'x-cielo-empireo': 'luoghi'}
PAT = {'selva-oscura': 'selva', 'lonza': 'lonza', 'leone': 'leone', 'lupa': 'lupa', 'cangrande': 'veltro|Cangrande',
       'virgilio': 'Virgilio', 'beatrice': 'Beatrice', 'cesare': 'Cesare|Iulio', 'augusto': 'Augusto', 'enea': 'Enea',
       'eurialo-e-niso': 'Eurialo|Niso', 'camilla': 'Cammilla|Camilla', 'turno': 'Turno', 'catone': 'Catone',
       'stazio': 'Stazio', 'arrigo-vii': 'Arrigo', 'cacciaguida': 'Cacciaguida', 'anchise': 'Anchise',
       'mantova': 'Mantova|mantoan\\w*', 'san-pietro': 'san Pietro|Pietro', 'gerusalemme': 'Gerusalemme',
       'roma': 'Roma', 'limbo': 'Limbo', 'x-cielo-empireo': 'Empireo'}
NOMI = {'x-cielo-empireo': 'Empireo', 'san-pietro': 'San Pietro',
        'catone': 'Catone Uticense', 'arrigo-vii': 'Arrigo VII'}
RIMANDI = {'virgilio': ['inferno-2'], 'beatrice': ['inferno-2'], 'cangrande': ['paradiso-17', 'purgatorio-33'],
           'arrigo-vii': ['purgatorio-33'], 'cacciaguida': ['paradiso-17'], 'stazio': ['purgatorio-22'],
           'selva-oscura': ['inferno-13'], 'limbo': ['inferno-4'], 'catone': ['purgatorio-1'], 'lupa': ['inferno-7']}
voci = []
for v in pers['voci']:
    s = v['slug']; rx = re.compile(PAT[s], re.I)
    vt = [vv[0] for t in terzine for vv in t['versi'] if rx.search(vv[1])]
    pp = [p['n'] for p in paragrafi if rx.search(p['testo'])]
    voci.append({'slug': s, 'nome': NOMI.get(s, v['testo']), 'testo_fonte': v['testo'], 'url': v['url'],
                 'cat': CAT[s], 'pat': PAT[s], 'versi': vt, 'parafrasi': pp, 'rimandi': RIMANDI.get(s, [])})
for v in voci: print(v['slug'], v['versi'], v['parafrasi'], file=sys.stderr)

rimandi_canti = [{'testo': r['testo'], 'url': r['url'], 'cantica': r['cantica'], 'canto': r['canto_numero'], 'romano': r['canto_romano']}
                 for r in pers['rimandi_a_canti']]
interp = [b.strip() for b in re.split(r'\n\s*\n', interp_raw) if b.strip() and not b.lstrip().startswith('#')]

dati = {'cantica': 'inferno', 'canto': 1, 'titolo': meta['titolo_h1'], 'sorgente': meta['URL sorgente'],
        'parole_chiave': meta['parole_chiave_lista'], 'argomento': arg, 'eta': meta['eta_dante']['valore'],
        'episodi': episodi, 'terzine': terzine, 'paragrafi': paragrafi, 'note': note_o, 'epigrafi': epigrafi,
        'approfondimenti': [{'titolo': k, 'testo': v} for k, v in appr.items()],
        'voci': voci, 'rimandi_canti': rimandi_canti, 'immagini': immagini, 'video': video,
        'interpretazione': interp, 'senso': senso, 'riassunto': riassunto, 'link_esterni': lnk['esterni'], 'n_versi': testo['n_versi']}
out = os.path.join(HERE, 'dati-canto1.js')
with open(out, 'w', encoding='utf8') as f:
    f.write('/* Generato da genera-dati.py da Inferno/1° Canto/estrazione/ — non modificare a mano. */\n')
    f.write('window.CANTI = window.CANTI || {};\nwindow.CANTI["inferno-1"] = ')
    json.dump(dati, f, ensure_ascii=False, indent=1)
    f.write(';\n')
print('scritto', out, os.path.getsize(out), file=sys.stderr)
