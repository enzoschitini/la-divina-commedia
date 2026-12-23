# -*- coding: utf-8 -*-
"""Prepara le tavole di Gabriele Dell'Otto per la Galleria del sito.

Uso (dalla cartella 'sito web'):  python genera-dellotto.py

Legge "../Ars - Gabriele Dell'Otto/" (senza modificarla), copia le tavole in img/dellotto/ con nomi puliti,
crea le miniature in img/dellotto/thumb/ se Pillow e' installato (altrimenti la miniatura e' il file intero)
e scrive dati/dellotto.js (window.DELLOTTO).
Una tavola nuova riceve un titolo ricavato dal nome del file; per correggerlo aggiungi una riga in TITOLI."""
import json, os, re, shutil, struct, sys, unicodedata

try:
    from PIL import Image
except ImportError:
    Image = None

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', "Ars - Gabriele Dell'Otto")
DEST = os.path.join(HERE, 'img', 'dellotto')
THUMB = os.path.join(DEST, 'thumb')
LARGHEZZA_THUMB = 360
CANTICHE = ['inferno', 'purgatorio', 'paradiso']
ESCLUSI = ('gemini_generated_image', 'd8-ars')

# Titolo mostrato, per nome di file ripulito (vedi pulisci()).
TITOLI = {
    # Inferno
    '00_Selva-Oscura': 'La selva oscura',
    'Canto_01_le-tre-fiere': 'Le tre fiere',
    'Canto_02-laPorta': 'La porta',
    'Canto_03_Caronte': 'Caronte',
    'Canto_04_Limbo': 'Il Limbo',
    'Canto_05-Paolo-e-Francesca': 'Paolo e Francesca',
    'Canto_06-Cerbero': 'Cerbero',
    'Canto_07_AVARI-E-PRODIGHI': 'Avari e prodighi',
    'Canto_08_FIlippo_Argenti': 'Filippo Argenti',
    'Canto_09-Citta_di_Dite': 'La città di Dite',
    'Canto_10_Farinata': 'Farinata',
    'Canto_11_Dante-e-Virgilio-sulla-cima-della-Ruina': 'Dante e Virgilio sulla cima della ruina',
    'Canto_12_Chirone-e-Centauri': 'Chirone e i centauri',
    'Canto_13_i-Suicidi': 'I suicidi',
    'Canto_14_Capaneo': 'Capaneo',
    'Canto_15_Brunetto-LAtini': 'Brunetto Latini',
    'Canto_16_Lancio-Corda': 'Il lancio della corda',
    'Canto_17_Gerione': 'Gerione',
    'Canto_18_Adulatori-sterco': 'Gli adulatori nello sterco',
    'Canto_19_Simoniaci_piedi-in-fiamme': 'I simoniaci con i piedi in fiamme',
    'Canto_20_indovini': 'Gli indovini',
    'Canto_21_Diavoli-dialogo': 'Il dialogo con i diavoli',
    'Inferno_Canto_22_Diavoli-che_si_azzuffano': 'I diavoli che si azzuffano',
    'Canto_23_monaci_oro': "I monaci d'oro",
    'Canto_24_Vanni-Fucci-Serpenti': 'Vanni Fucci e i serpenti',
    'CAnto_25_ladro-iguana': "Il ladro e l'iguana",
    'Canto_26-Ulisse': 'Ulisse',
    'Canto_27_Dante-e-Virgilio-Fiamme-spalle': 'Dante e Virgilio di spalle tra le fiamme',
    'Canto_28-Bertram-con-l-atesta-in-mano': 'Bertram con la testa in mano',
    'Canto_29_Lazzaretto': 'Il lazzaretto',
    'Canto_30-rissano': 'La rissa',
    'Inferno_Canto_31_Anteo': 'Anteo',
    'Canto_32_Dante-prende-capelli-Bocca-degli-Abati': 'Dante afferra Bocca degli Abati per i capelli',
    'Canto_33-Ugolino': 'Il conte Ugolino',
    'Canto_34-Lucifero': 'Lucifero',
    # Purgatorio con numero di canto
    'Purgatorio_Canto_01_Purgatorio_IL-LAVACRO': 'Il lavacro',
    'Purgatorio_Canto_11_Purgatorio_I-SUPERBI': 'I superbi',
    'Purgatorio_Canto_20_Purgatorio_Terremoto': 'Il terremoto',
    'Purgatorio_Canto_23_Purgatorio_Golosi-1': 'I golosi',
    'Purgatorio_Canto_24_Purgatorio_Albero-Golosi': "L'albero dei golosi",
    'Purgatorio_Canto_29_Purgatorio_Candelabri-doro': "I candelabri d'oro",
    'Purgatorio_Canto_30_Purgatorio_Beatrice': 'Beatrice',
    'Purgatorio_Canto_31_Purgatorio_il-Grifone': 'Il grifone',
    'Purgatorio_Canto_32_Purgatorio_IL-GIGANTE': 'Il gigante',
    'Purgatorio_Canto_33_Purgatorio_EnueRev-3': "L'Eunoè",
    # Purgatorio senza numero di canto
    'Accidiosi': 'Gli accidiosi',
    'ADRIANO-V-b': 'Adriano V',
    'Incontro-Sordello': "L'incontro con Sordello",
    'Incontro-Stazio': "L'incontro con Stazio",
    'INVIDIOSI': 'Gli invidiosi',
    'Invidiosi-p1': 'Gli invidiosi (parte 1)',
    'La-Porta-del-Purgatori': 'La porta del Purgatorio',
    'LA-SCALA': 'La scala',
    'La-scalata': 'La scalata',
    'La-Spiaggia': 'La spiaggia',
    'La-valletta-dei-principi-atto-1': 'La valletta dei principi (atto 1)',
    'La-valletta-dei-principi-atto-2': 'La valletta dei principi (atto 2)',
    'Lussuriosi-2': 'I lussuriosi',
    'Lussuriosi-2-atto': 'I lussuriosi (secondo atto)',
    'MANFREDI': 'Manfredi',
    'Marco-Lombardo2': 'Marco Lombardo',
    'Matelda': 'Matelda',
    'Muro-di-fuoco': 'Il muro di fuoco',
    'PIA-DE-TOLOMEI': "Pia de' Tolomei",
    'SantoStefano': 'Santo Stefano',
    'Statue-purganti': 'Statue purganti',
    'Stazio-salita': 'La salita con Stazio',
    'SuperBi-p2': 'I superbi (parte 2)',
}

def pulisci(nome):
    """Nome del file senza estensione ne' suffissi di esportazione (-e1608..., -691x1024, DEF, NEW, copia)."""
    s = os.path.splitext(nome)[0]
    s = re.sub(r'-\d+x\d+$', '', s)
    s = re.sub(r'-e\d{9,}$', '', s)
    s = re.sub(r'([-_](DEF|NEW|NF|copia))+$', '', s, flags=re.I)
    return s.rstrip('-_')

def slug(testo):
    t = unicodedata.normalize('NFKD', testo).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')

def romano(n):
    r = ''
    for v, s in [(10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]:
        while n >= v: r += s; n -= v
    return r

def classifica(base):
    """(cantica, canto o None). Senza prefisso: 'Canto_NN' e la selva sono Inferno, il resto Purgatorio."""
    m = re.match(r'(?:(inferno|purgatorio|paradiso)_)?canto_(\d+)', base, re.I)
    if m: return (m.group(1) or 'inferno').lower(), int(m.group(2))
    return ('inferno' if base.startswith('00_Selva') else 'purgatorio'), None

def dimensioni(path):
    """Larghezza e altezza lette dall'intestazione JPEG (senza dipendenze)."""
    with open(path, 'rb') as f:
        assert f.read(2) == b'\xff\xd8', 'non e\' un JPEG: ' + path
        while True:
            b = f.read(1)
            assert b, 'dimensioni non trovate: ' + path
            if b != b'\xff': continue
            while b == b'\xff': b = f.read(1)
            m = b[0]
            if m == 0x01 or 0xD0 <= m <= 0xD9: continue
            n = struct.unpack('>H', f.read(2))[0]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack('>xHH', f.read(5))
                return w, h
            f.seek(n - 2, 1)

def main():
    os.makedirs(DEST, exist_ok=True)
    if Image: os.makedirs(THUMB, exist_ok=True)
    tavole, visti = [], set()
    for nome in sorted(os.listdir(SRC)):
        if nome.lower().startswith(ESCLUSI) or not nome.lower().endswith(('.jpg', '.jpeg')): continue
        base = pulisci(nome)
        cantica, canto = classifica(base)
        titolo = TITOLI.get(base)
        if not titolo:
            resto = re.sub(r'^(?:(?:inferno|purgatorio|paradiso)_)?canto_\d+', '', base, flags=re.I)
            titolo = re.sub(r'[-_]+', ' ', resto).strip()
            titolo = titolo[:1].upper() + titolo[1:] if titolo else '%s, Canto %s' % (cantica.capitalize(), romano(canto))
            if resto.strip('-_'): print('nota: titolo ricavato dal nome per', nome, '->', titolo, file=sys.stderr)
        parti = [cantica] + (['%02d' % canto] if canto else [])
        # il Paradiso ha il titolo "Paradiso, Canto N": l'id resta paradiso-NN
        if not titolo.startswith(cantica.capitalize() + ', Canto'): parti.append(slug(titolo))
        ident = '-'.join(parti)
        assert ident not in visti, 'due tavole con lo stesso id: ' + ident
        visti.add(ident)
        fn = ident + '.jpg'
        src = os.path.join(SRC, nome)
        shutil.copyfile(src, os.path.join(DEST, fn))
        w, h = dimensioni(src)
        thumb = 'img/dellotto/' + fn
        if Image:
            with Image.open(src) as im:
                im = im.convert('RGB')
                im.thumbnail((LARGHEZZA_THUMB, im.height))
                im.save(os.path.join(THUMB, fn), 'JPEG', quality=80, optimize=True)
            thumb = 'img/dellotto/thumb/' + fn
        tavole.append({'id': ident, 'file': 'img/dellotto/' + fn, 'thumb': thumb, 'w': w, 'h': h,
                       'cantica': cantica, 'canto': canto, 'titolo': titolo})

    tavole.sort(key=lambda t: (CANTICHE.index(t['cantica']), t['canto'] is None, t['canto'] or 0, t['id']))
    os.makedirs(os.path.join(HERE, 'dati'), exist_ok=True)
    with open(os.path.join(HERE, 'dati', 'dellotto.js'), 'w', encoding='utf8') as f:
        f.write('/* Generato da genera-dellotto.py: le tavole di Gabriele Dell\'Otto. Non modificare a mano. */\n')
        f.write('window.DELLOTTO = [\n')
        f.write(',\n'.join(' ' + json.dumps(t, ensure_ascii=False) for t in tavole))
        f.write('\n];\n')

    for c in CANTICHE:
        sel = [t for t in tavole if t['cantica'] == c]
        print('%-10s %3d tavole (%d senza canto)' % (c, len(sel), sum(t['canto'] is None for t in sel)))
    print('totale     %3d tavole -> dati/dellotto.js' % len(tavole))
    if not Image:
        print('AVVISO: Pillow non e\' installato, nessuna miniatura: la galleria usa i file interi.')
    vecchi = sorted(x for x in os.listdir(DEST) if x.endswith('.jpg') and x[:-4] not in visti)
    if vecchi: print('AVVISO: in img/dellotto/ ci sono file non piu\' usati:', ', '.join(vecchi))

if __name__ == '__main__':
    main()
