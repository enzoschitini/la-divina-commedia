"""Estrazione dal content.txt del Canto I.

Uso (dalla cartella estrazione/):
    python -I estrai.py                      # legge ../content.txt, scrive qui accanto
    python -I estrai.py <content.txt> <outdir>

Regole:
- content.txt è la fonte e non viene mai modificato (sola lettura).
- Versi, parafrasi, note, episodi, epigrafi, descrizioni dei video sono copiati
  IDENTICI alla fonte (solo i fine riga CRLF diventano LF): nessuna correzione
  dei refusi, nessuna aggiunta. I refusi sono solo elencati in refusi.json.
- I dati che NON sono nella fonte (dimensioni/hash delle immagini, dati oEmbed
  dei video) stanno sempre in un blocco separato chiamato "aggiunti".
- Alla fine esegue controlli automatici; codice di uscita 1 se uno fallisce.
"""
import difflib
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "content.txt"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- lettura fonte
RAW = SRC.read_bytes().decode("utf-8").replace("\r\n", "\n")
LINES = RAW.split("\n")
if LINES and LINES[-1] == "":
    LINES.pop()


def L(n):
    """Riga n (1-based) della fonte."""
    return LINES[n - 1]


def wtxt(name, text):
    with open(OUT / name, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def wjson(name, obj):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


FONTE = "content.txt"

# ---------------------------------------------------------------- sezioni
FIXED = {"Argomento del Canto", "Interpretazione complessiva", "Note e passi controversi",
         "Testo", "Parafrasi", "RISORSE DELLA PAGINA"}
sections = []
cur = {"titolo": "__testata__", "riga": 0, "righe": []}
for n, ln in enumerate(LINES, 1):
    m = re.match(r"^#{1,3}\s+(.*\S)\s*$", ln)
    bare = ln.strip() if ln.strip() in FIXED else None
    if m or bare:
        sections.append(cur)
        cur = {"titolo": m.group(1) if m else bare, "riga": n, "righe": []}
    else:
        cur["righe"].append((n, ln))
sections.append(cur)
S = {s["titolo"]: s for s in sections}
assert len(S) == len(sections), "titoli di sezione duplicati"


def body(t):
    return "\n".join(x for _, x in S[t]["righe"]).strip("\n")


def paras(rows):
    """Paragrafi (blocchi separati da righe vuote) con numeri di riga."""
    res, curp = [], []
    for n, t in rows:
        if t.strip():
            curp.append((n, t))
        elif curp:
            res.append(curp)
            curp = []
    if curp:
        res.append(curp)
    return [{"righe": [t for _, t in p], "da": p[0][0], "a": p[-1][0]} for p in res]


def ptext(p, sep="\n"):
    return sep.join(p["righe"])


title = next(s["titolo"] for s in sections if s["titolo"] != "__testata__")
TITLE_SEC = S[title]
head_paras = paras(TITLE_SEC["righe"])
didascalia_copertina = ptext(head_paras[0])
epigrafi_par = head_paras[1:]

RIS_RIGA = S["RISORSE DELLA PAGINA"]["riga"]

# ---------------------------------------------------------------- 1. testo
rows = [(n, t) for n, t in S["Testo"]["righe"] if t.strip()]
verse_rows = rows
# strofe = blocchi separati da righe vuote
strofe = paras(S["Testo"]["righe"])
assert [len(s["righe"]) for s in strofe] == [3] * 45 + [1], "struttura strofe inattesa"
versi_flat = []
for i, (rn, t) in enumerate(verse_rows, 1):
    assert t == t.strip()
    m = re.match(r"^(.*\S) (\d{1,3})$", t)
    num = int(m.group(2)) if m else None
    txt = m.group(1) if m else t
    versi_flat.append({"n": i, "testo": txt, "riga_fonte": rn, "numero_in_fonte": num})
N_VERSI = len(versi_flat)
terzine = []
for ti, s in enumerate(strofe, 1):
    vs = []
    for k, rn in enumerate(range(s["da"], s["a"] + 1)):
        v = versi_flat[(ti - 1) * 3 + k]
        assert v["riga_fonte"] == rn
        fine = (k == len(s["righe"]) - 1)  # ultimo verso della terzina: lì la fonte stampa il numero
        vs.append({
            "n": v["n"],
            "testo": v["testo"],
            "riga_fonte": v["riga_fonte"],
            "numero_presente_in_fonte": v["numero_in_fonte"] is not None,
            "numero_in_fonte": v["numero_in_fonte"],
            "numero_atteso_in_fonte": fine,
            "numero_mancante_in_fonte": fine and v["numero_in_fonte"] is None,
        })
    terzine.append({"n": ti, "da": vs[0]["n"], "a": vs[-1]["n"], "righe_fonte": [s["da"], s["a"]], "versi": vs})
mancanti = [v["n"] for t in terzine for v in t["versi"] if v["numero_mancante_in_fonte"]]
num_errati = [v["n"] for t in terzine for v in t["versi"]
              if v["numero_in_fonte"] is not None and v["numero_in_fonte"] != v["n"]]
num_su_non_fine = [v["n"] for t in terzine for v in t["versi"]
                   if v["numero_in_fonte"] is not None and not v["numero_atteso_in_fonte"]]
testo_obj = {
    "fonte": {"file": FONTE, "sezione": "Testo", "righe": [verse_rows[0][0], verse_rows[-1][0]]},
    "regola": "Il testo di ogni verso è identico alla fonte, senza il numero stampato a fine riga. "
              "'numero_in_fonte' riporta il numero che la fonte stampa a fine terzina (null altrove). "
              "I numeri mancanti nella fonte NON sono stati inventati: vedi 'anomalie'.",
    "n_versi": N_VERSI,
    "n_terzine": len(terzine),
    "terzine": terzine,
    "anomalie": [
        {"tipo": "numero_di_verso_mancante_nella_fonte", "verso": n, "riga_fonte": versi_flat[n - 1]["riga_fonte"],
         "nota": "la fonte non stampa il numero 135 a fine terzina (ultima terzina di 3 versi); la riga finisce con '»'"}
        for n in mancanti
    ],
}
wjson("testo.json", testo_obj)
# testo.md: copia verbatim delle righe della fonte (numeri a fine terzina compresi, nessuno aggiunto)
testo_md_lines = [L(n) for n in range(S["Testo"]["righe"][0][0], S["Testo"]["righe"][-1][0] + 1)]
while testo_md_lines and not testo_md_lines[0].strip():
    testo_md_lines.pop(0)
while testo_md_lines and not testo_md_lines[-1].strip():
    testo_md_lines.pop()
wtxt("testo.md", "# Testo\n\n" + "\n".join(testo_md_lines) + "\n")

# ---------------------------------------------------------------- 2. parafrasi
par = paras(S["Parafrasi"]["righe"])
# Mappa paragrafo -> versi (STIMATA: la fonte non la dichiara). (da, a, confidenza, criterio)
MAPPA = [
    (1, 3, "alta", None), (4, 6, "alta", None), (7, 9, "alta", None), (10, 12, "alta", None),
    (13, 18, "alta", "Un solo paragrafo parafrasa due terzine (vv. 13-18): inizia con 'Ma dopo che fui arrivato ai piedi di un colle' (v. 13) e finisce con 'che conduce ogni uomo sulla giusta strada' (v. 18)."),
    (19, 21, "alta", None),
    (22, 27, "alta", "Due terzine in un paragrafo (vv. 22-27): similitudine del naufrago (vv. 22-24) e 'così il mio animo' (vv. 25-27), unica frase."),
    (28, 30, "alta", None),
    (31, 36, "alta", "Due terzine in un paragrafo (vv. 31-36): la lonza (vv. 31-33) e 'non si allontanava... tornare indietro' (vv. 34-36), unica frase."),
    (37, 45, "alta", "Tre terzine in un paragrafo (vv. 37-45): ora/costellazione/Creazione (vv. 37-42, con la glossa '(l'Ariete)') e la vista del leone (vv. 43-45); ultima parola 'leone' = ultimo verso 45."),
    (46, 48, "alta", None),
    (49, 54, "alta", "Due terzine in un paragrafo (vv. 49-54): la lupa (vv. 49-51) e l'angoscia che gli toglie la speranza dell'altezza (vv. 52-54); inizia con 'Ed ecco apparire una lupa'."),
    (55, 60, "alta", "Due terzine in un paragrafo (vv. 55-60): similitudine di chi acquista e perde (vv. 55-57) e 'così mi rese la belva' (vv. 58-60), unica frase."),
    (61, 63, "alta", None), (64, 66, "alta", None), (67, 69, "alta", None), (70, 72, "alta", None),
    (73, 75, "alta", None), (76, 78, "alta", None), (79, 81, "alta", None), (82, 84, "alta", None),
    (85, 87, "alta", None), (88, 90, "alta", None), (91, 93, "alta", None), (94, 96, "alta", None),
    (97, 99, "alta", None), (100, 102, "alta", None), (103, 105, "alta", None), (106, 108, "alta", None),
    (109, 111, "alta", None),
    (112, 117, "alta", "Due terzine in un paragrafo (vv. 112-117): 'Perciò io penso... che tu mi segui' (vv. 112-114) e 'dove udirai le grida disperate... invoca la morte definitiva' (vv. 115-117); la glossa del v. 117 è 'morte definitiva' (la seconda morte)."),
    (118, 120, "alta", None), (121, 123, "alta", None), (124, 126, "alta", None), (127, 129, "alta", None),
    (130, 135, "alta", "Due terzine in un paragrafo (vv. 130-135): 'E io gli dissi: «Poeta, in nome di quel Dio...' (vv. 130-132) e 'ti chiedo di condurmi là dove hai detto... coloro che descrivi tanto miseri' (vv. 133-135, v. 135 senza numero nella fonte)."),
    (136, 136, "alta", "Verso finale isolato (terzina 46, un solo verso): 'Allora si mise in cammino, e io lo seguii.'"),
]
assert len(par) == len(MAPPA) == 37, (len(par), len(MAPPA))
for i, (a, b, _, _) in enumerate(MAPPA):
    assert (a - 1) % 3 == 0 and (b % 3 == 0 or b == N_VERSI), ("confine fuori terzina", i + 1)
par_items = []
t2p = {}
for i, (p, (a, b, conf, crit)) in enumerate(zip(par, MAPPA), 1):
    ta, tb = (a - 1) // 3 + 1, (b - 1) // 3 + 1
    for t in range(ta, tb + 1):
        t2p[t] = i
    par_items.append({
        "n": i,
        "testo": ptext(p),
        "riga_fonte": p["da"],
        "versi": {"da": a, "a": b},
        "terzine": {"da": ta, "a": tb, "indici": list(range(ta, tb + 1))},
        "mappa": "stimata",
        "confidenza": conf,
        "criterio": crit or ("Un paragrafo = una terzina: ordine sequenziale e contenuto che parafrasa i versi %d-%d." % (a, b)),
        "glosse_tra_parentesi": re.findall(r"\([^()]*\)", ptext(p)),
    })
cop = [v for it in par_items for v in range(it["versi"]["da"], it["versi"]["a"] + 1)]
assert cop == list(range(1, N_VERSI + 1)), "mappa parafrasi: buchi o sovrapposizioni"
_n_terz = [it["terzine"]["a"] - it["terzine"]["da"] + 1 for it in par_items]
RIEPILOGO_MAPPA = ("%d paragrafi = 1 terzina, %d = 2 terzine, %d = 3 terzine, %d = verso finale isolato (v. 136)." % (
    sum(1 for it, n in zip(par_items, _n_terz) if n == 1 and it["versi"]["a"] - it["versi"]["da"] == 2),
    _n_terz.count(2), _n_terz.count(3),
    sum(1 for it in par_items if it["versi"]["da"] == it["versi"]["a"])))
wjson("parafrasi.json", {
    "fonte": {"file": FONTE, "sezione": "Parafrasi", "righe": [par[0]["da"], par[-1]["a"]]},
    "regola": "I paragrafi sono identici alla fonte. La mappa verso -> paragrafo NON è presente nella fonte: "
              "è sempre 'stimata'.",
    "metodo_mappa": "La fonte ha 37 paragrafi di parafrasi contro 46 terzine, senza indicazione dei versi. "
                    "Ogni paragrafo parafrasa i versi in ordine: i paragrafi sono consecutivi, il contenuto "
                    "(e le glosse tra parentesi, es. '(l'Ariete)', '(Enea)', '(Troia)', '(Dio)') consente di "
                    "individuare dove inizia e dove finisce ogni paragrafo; i confini coincidono sempre con "
                    "i confini di terzina. " + RIEPILOGO_MAPPA,
    "n_paragrafi": len(par_items),
    "paragrafi": par_items,
    "terzina_to_paragrafo": [t2p[t] for t in range(1, len(terzine) + 1)],
    "copertura": {"versi_coperti": f"1-{N_VERSI}", "buchi": [], "sovrapposizioni": []},
})
wtxt("parafrasi.md", "# Parafrasi\n\n" + "\n\n".join(ptext(p) for p in par) + "\n")

# ---------------------------------------------------------------- 3. note
note = []
NOTE_RE = re.compile(r"\bvv?\.\s*(\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)*)")


def parse_ref(g):
    res = []
    for tok in g.split(","):
        tok = tok.strip()
        m = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", tok)
        res.append({"da": int(m.group(1)), "a": int(m.group(2))} if m else int(tok))
    return res


def expand(refs):
    out = []
    for r in refs:
        out += list(range(r["da"], r["a"] + 1)) if isinstance(r, dict) else [r]
    return out


for n, t in S["Note e passi controversi"]["righe"]:
    if not t.strip():
        continue
    m = NOTE_RE.search(t)
    assert m and m.start() < 40, ("nota senza riferimento ai versi", n)
    refs = parse_ref(m.group(1))
    ev = expand(refs)
    assert all(1 <= v <= N_VERSI for v in ev)
    tipo = "intervallo" if len(refs) == 1 and isinstance(refs[0], dict) else ("singolo" if len(refs) == 1 else "elenco")
    note.append({
        "n": len(note) + 1,
        "riga_fonte": n,
        "testo": t,
        "riferimento_nel_testo": t[m.start():m.end()],
        "tipo_riferimento": tipo,
        "riferimenti": refs,
        "versi": ev,
    })
wjson("note.json", {
    "fonte": {"file": FONTE, "sezione": "Note e passi controversi"},
    "regola": "'testo' è identico alla fonte. 'riferimenti' elenca versi singoli (numeri) e intervalli ({da,a}) "
              "come scritti nella nota; 'versi' è l'espansione piatta (es. 'vv. 76, 78' -> [76, 78], senza 77).",
    "note": note,
})

# ---------------------------------------------------------------- 4. epigrafi
def norm(s):
    return re.sub(r"[^\w]", "", s.lower())


verso_testo = [v["testo"] for v in versi_flat]
epigrafi = []
for k, p in enumerate(epigrafi_par, 1):
    ep_norm = norm("".join(p["righe"]))
    best = max(range(0, N_VERSI - 2), key=lambda s: difflib.SequenceMatcher(
        None, ep_norm, norm("".join(verso_testo[s:s + 3]))).ratio())
    ratio = difflib.SequenceMatcher(None, ep_norm, norm("".join(verso_testo[best:best + 3]))).ratio()
    diffs = []
    for li, ep_line in enumerate(p["righe"]):
        vt = verso_testo[best + li]
        a, b = ep_line.split(), vt.split()
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
            if tag != "equal":
                diffs.append({"riga_epigrafe": li + 1, "verso": best + li + 1, "tipo": tag,
                              "epigrafe": " ".join(a[i1:i2]), "testo_verso": " ".join(b[j1:j2])})
    epigrafi.append({
        "n": k,
        "righe": p["righe"],
        "testo": ptext(p),
        "righe_fonte": [p["da"], p["a"]],
        "versi_riferimento": {"da": best + 1, "a": best + 3},
        "terzina": (best) // 3 + 1,
        "verifica": {"similarita": round(ratio, 3),
                     "metodo": "confronto (senza punteggiatura/maiuscole) con tutte le finestre di 3 versi consecutivi del Testo"},
        "identica_al_testo": not diffs,
        "differenze_con_il_testo": diffs,
    })
wjson("epigrafi.json", {
    "fonte": {"file": FONTE, "righe": [epigrafi_par[0]["da"], epigrafi_par[-1]["a"]],
              "posizione": "tra la didascalia della copertina e 'Argomento del Canto'"},
    "regola": "Il testo delle epigrafi è identico alla fonte. Le epigrafi NON sono copie esatte dei versi del Testo: "
              "differiscono per punteggiatura, apostrofi e virgolette (es. epigrafe 1, v. 4: 'dura,' contro 'dura' del Testo). "
              "Le differenze sono elencate, nulla è stato uniformato.",
    "epigrafi": epigrafi,
})

# ---------------------------------------------------------------- 5. risorse (metadati, immagini, video, link)
rbl = S["RISORSE DELLA PAGINA"]["righe"]
blocks, curb = {}, None
for n, t in rbl:
    m = re.match(r"^(Metadati|Immagini|Video|Link interni|Link esterni):\s*$", t)
    if m:
        curb = m.group(1)
        blocks[curb] = []
    elif curb is not None:
        blocks[curb].append((n, t))

meta = {}
meta_righe = {}
for n, t in blocks["Metadati"]:
    m = re.match(r"^- ([^:]+):\s*(.*)$", t)
    if m:
        meta[m.group(1)] = m.group(2)
        meta_righe[m.group(1)] = n

# immagini
imgs = []
bl = [(n, t) for n, t in blocks["Immagini"] if t.strip()]
for i in range(0, len(bl), 2):
    (n1, t1), (n2, t2) = bl[i], bl[i + 1]
    m = re.match(r"^(\d+)\.\s+(\S+)$", t1)
    parts = t2.strip().split(" | ")
    assert parts[0].startswith("didascalia: ") and parts[1].startswith("alt: ") and parts[2].startswith("sezione: ")
    marker = " | ".join(parts[3:])
    mo = re.match(r"^og:image n\.(\d+) \((.*)\)$", marker)
    imgs.append({
        "n": int(m.group(1)), "url": m.group(2), "didascalia": parts[0][len("didascalia: "):],
        "alt": parts[1][len("alt: "):], "sezione": parts[2][len("sezione: "):],
        "og_image": {"n": int(mo.group(1)), "marcatore": marker, "copertina_candidata": True,
                     "copertina_principale": "PRINCIPALE" in mo.group(2)},
        "righe_fonte": [n1, n2],
    })

# episodi (servono per collegare immagini e video)
episodi_raw = []
for s in sections:
    m = re.match(r"^(.*?)\s*\((\d+)\s*-\s*(\d+)\)\s*$", s["titolo"])
    if m:
        episodi_raw.append({"titolo": m.group(1), "da": int(m.group(2)), "a": int(m.group(3)),
                            "intestazione": s["titolo"], "riga_intestazione": s["riga"], "sec": s})

didas_set = {im["didascalia"] for im in imgs}


def episodio_di_riga(n):
    for i, e in enumerate(episodi_raw, 1):
        rows = e["sec"]["righe"]
        if rows and rows[0][0] <= n <= rows[-1][0]:
            return i
    return None


# jpeg
def jpeg_size(b):
    i = 2
    while i < len(b) - 8:
        if b[i] != 0xFF:
            i += 1
            continue
        while b[i] == 0xFF:
            i += 1
        mk = b[i]
        i += 1
        if mk == 0xD8 or mk == 0x01 or 0xD0 <= mk <= 0xD7:
            continue
        ln = int.from_bytes(b[i:i + 2], "big")
        if 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(b[i + 5:i + 7], "big"), int.from_bytes(b[i + 3:i + 5], "big")
        i += ln
    return None, None


ILL = OUT / "illustrazioni"
for im in imgs:
    # posizione della didascalia nel testo della pagina (prima di RISORSE)
    pos = [n for n in range(1, RIS_RIGA) if L(n) == im["didascalia"]]
    im["riga_didascalia_nel_testo"] = pos[0] if pos else None
    ep = episodio_di_riga(pos[0]) if pos else None
    im["episodio"] = ({"indice": ep, "titolo": episodi_raw[ep - 1]["titolo"]} if ep else None)
    files = sorted(ILL.glob(f"{im['n']:02d}_*.jpg")) if ILL.is_dir() else []
    if files:
        data = files[0].read_bytes()
        w, h = jpeg_size(data)
        im["aggiunti"] = {"file": files[0].name, "width": w, "height": h, "size_bytes": len(data),
                          "sha256": hashlib.sha256(data).hexdigest(),
                          "nota": "campi non presenti in content.txt, calcolati sul file scaricato"}
    else:
        im["aggiunti"] = None
wjson("illustrazioni/immagini.json", {
    "fonte": {"file": FONTE, "sezione": "RISORSE DELLA PAGINA > Immagini", "righe": [bl[0][0], bl[-1][0]]},
    "regola": "I campi fuori da 'aggiunti' sono quelli della fonte, senza ritocchi (alt 'Picture' compreso; la "
              "'sezione' della prima immagine è 'Inferno, Canto I'; i marcatori og:image e le candidate copertina "
              "sono come nella fonte). 'aggiunti' contiene solo dati calcolati da noi sui file scaricati.",
    "immagini": imgs,
})

# video
vb = [(n, t) for n, t in blocks["Video"] if t.strip()]
vids, bullets, k = [], [], 0
while k < len(vb):
    n1, t1 = vb[k]
    m = re.match(r"^(\d+)\.\s+(\S+)$", t1)
    if m:
        n2, t2 = vb[k + 1]
        parts = t2.strip().split(" | ")
        d = {p.split(": ", 1)[0]: p.split(": ", 1)[1] for p in parts}
        vids.append({"n": int(m.group(1)), "watch_url": m.group(2), "embed_url": d["embed"],
                     "titolo_youtube": d["titolo YouTube"], "sezione": d["sezione"], "righe_fonte": [n1, n2]})
        k += 2
    elif t1.strip().startswith("- "):
        bullets.append((n1, t1.strip()[2:]))
        k += 1
    else:
        k += 1  # 'Testo di presentazione nella pagina:'
assert len(bullets) == len(vids)
ext = []
for n, t in blocks["Link esterni"]:
    m = re.match(r"^- (.*?) -> (\S+)$", t)
    if m:
        ext.append({"testo": m.group(1), "url": m.group(2), "riga_fonte": n})
page_paras = []
for s in sections:
    if s["titolo"] in ("RISORSE DELLA PAGINA", "__testata__"):
        continue
    for p in paras(s["righe"]):
        page_paras.append(p)
AGGIUNTI_VIDEO = {  # dati NON presenti in content.txt (YouTube oEmbed, raccolti a parte)
    "oqhejaRQBWQ": {"author_name": "Video Letteratura", "author_url": "https://www.youtube.com/@VideoLetteratura",
                    "title": "La selva di Saron - Gerusalemme liberata, canti 13, 18"},
    "B3-nCnubcTc": {"author_name": "La Divina Commedia in HD", "author_url": "https://www.youtube.com/@LaDivinaCommediainHD",
                    "title": "La Divina Commedia in HD - INFERNO, canto I [1]"},
}
video_out = []
for v, (bn, btxt) in zip(vids, bullets):
    vid = re.search(r"[?&]v=([\w-]+)", v["watch_url"]).group(1)
    desc = next((p for p in page_paras if " ".join(p["righe"]) == btxt), None)
    assert desc, "descrizione video non trovata nel testo della pagina"
    ep = episodio_di_riga(desc["da"])
    chan = next((e for e in ext if e["testo"] in btxt), None)
    agg = AGGIUNTI_VIDEO.get(vid)
    video_out.append({
        "n": v["n"],
        "pagina": {
            "watch_url": v["watch_url"], "embed_url": v["embed_url"], "titolo_youtube": v["titolo_youtube"],
            "sezione": v["sezione"], "righe_fonte": v["righe_fonte"],
            "descrizione": {
                "righe": desc["righe"], "righe_fonte": [desc["da"], desc["a"]],
                "testo_in_risorse": btxt, "riga_testo_in_risorse": bn,
            },
            "canale_nella_pagina": chan,
        },
        "episodio": {"indice": ep, "titolo": episodi_raw[ep - 1]["titolo"], "da": episodi_raw[ep - 1]["da"],
                     "a": episodi_raw[ep - 1]["a"], "sezione_in_risorse_coincide": v["sezione"] == episodi_raw[ep - 1]["intestazione"]},
        "derivati": {"id_youtube": vid},
        "aggiunti": ({"author_name": agg["author_name"], "author_url": agg["author_url"],
                      "title_oembed": agg["title"], "title_oembed_coincide_con_titolo_pagina": agg["title"] == v["titolo_youtube"],
                      "origine": "YouTube oEmbed; non presente in content.txt"} if agg else None),
    })
wjson("video.json", {
    "fonte": {"file": FONTE, "sezione": "RISORSE DELLA PAGINA > Video + testo della pagina righe %d-%d" % (
        video_out[0]["pagina"]["descrizione"]["righe_fonte"][0], video_out[-1]["pagina"]["descrizione"]["righe_fonte"][1])},
    "regola": "'pagina' contiene solo dati della fonte; la descrizione è riportata riga per riga come nel testo "
              "della pagina (le righe a capo sono quelle della fonte). 'aggiunti' contiene dati oEmbed non presenti nella fonte. "
              "L'associazione descrizione -> video segue l'ordine dell'elenco e il canale citato nel testo.",
    "video": video_out,
})

# ---------------------------------------------------------------- 6. episodi
vid_by_ep = {}
for v in video_out:
    vid_by_ep.setdefault(v["episodio"]["indice"], []).append(v)
img_by_ep = {}
for im in imgs:
    if im["episodio"]:
        img_by_ep.setdefault(im["episodio"]["indice"], []).append(im)
desc_ranges = {(v["pagina"]["descrizione"]["righe_fonte"][0]) for v in video_out}
episodi = []
for i, e in enumerate(episodi_raw, 1):
    ps = paras(e["sec"]["righe"])
    narr = [p for p in ps if ptext(p) not in didas_set and p["da"] not in desc_ranges]
    caps = [p for p in ps if ptext(p) in didas_set]
    vd = [p for p in ps if p["da"] in desc_ranges]
    episodi.append({
        "n": i, "titolo": e["titolo"], "da": e["da"], "a": e["a"],
        "intestazione_fonte": e["intestazione"], "riga_intestazione": e["riga_intestazione"],
        "righe_fonte_testo": [narr[0]["da"], narr[-1]["a"]],
        "didascalie_immagini": [ptext(p) for p in caps],
        "immagini": [im["n"] for im in img_by_ep.get(i, [])],
        "video": [{"n": v["n"], "id_youtube": v["derivati"]["id_youtube"], "watch_url": v["pagina"]["watch_url"],
                   "descrizione_righe_fonte": v["pagina"]["descrizione"]["righe_fonte"]} for v in vid_by_ep.get(i, [])],
        "testo": "\n\n".join(ptext(p) for p in narr),
    })
wjson("episodi.json", episodi)
wtxt("episodi.md", "\n\n".join(f"## {e['titolo']} ({e['da']}-{e['a']})\n\n{e['testo']}" for e in episodi) + "\n")

# ---------------------------------------------------------------- 7. argomento, interpretazione, approfondimenti
arg = body("Argomento del Canto").split("\n")
data_riga = next((n for n, t in S["Argomento del Canto"]["righe"] if re.match(r"^È (la |l’|l')?(notte|sera|mattina|alba)", t)), None)
data_str = L(data_riga) if data_riga else None
wjson("argomento.json", {"sintesi": arg[0].strip(), "data_viaggio": data_str})
wtxt("interpretazione.md", "# Interpretazione complessiva\n\n" + body("Interpretazione complessiva") + "\n")
fixed_titles = FIXED | {e["intestazione"] for e in episodi_raw} | {title, "__testata__"}
extra = {t: body(t) for t in S if t not in fixed_titles}
wjson("approfondimenti.json", extra)

# ---------------------------------------------------------------- 8. metadati
MESI = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8,
        "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12}
mv = re.search(r"tra (\w+) (\d+) (\w+) \(o (\d+) (\w+)\) e (\w+) (\d+) (\w+) \(o (\d+) (\w+)\) del (\d{4})", data_str or "")
data_strutt = None
if mv:
    g = mv.groups()

    def giorno(gs, d, m_, d2, m2):
        return {"giorno_settimana": gs, "giorno": int(d), "mese": m_, "mese_numero": MESI[m_],
                "data_alternativa": {"giorno": int(d2), "mese": m2, "mese_numero": MESI[m2]}}
    data_strutt = {"anno": int(g[10]), "tipo": "notte",
                   "dalla_sera_di": giorno(g[0], g[1], g[2], g[3], g[4]),
                   "fino_al_mattino_di": giorno(g[5], g[6], g[7], g[8], g[9]),
                   "nota": "date alternative (in parentesi nella fonte): 24-25 marzo"}
eta = re.search(r"età di (\d+) anni", body("Parafrasi"))
eta_riga = next((n for n, t in S["Parafrasi"]["righe"] if eta and eta.group(0) in t), None)
cm = re.match(r"^(\w+),?\s+Canto\s+([IVXLC]+)$", title)
ROM = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def rom(s):
    t = 0
    for i, c in enumerate(s):
        v = ROM[c.upper()]
        t += -v if i + 1 < len(s) and ROM[s[i + 1].upper()] > v else v
    return t


kw = meta.get("Parole chiave", "")
wjson("metadati.json", {
    "titolo_h1": title,
    "riga_titolo_h1": TITLE_SEC["riga"],
    "didascalia_copertina": didascalia_copertina,
    "epigrafi": "vedi epigrafi.json",
    **meta,
    "parole_chiave_lista": [x.strip() for x in kw.split(",") if x.strip()],
    "data_viaggio": {
        "originale": data_str,
        "riga_fonte": data_riga,
        "strutturata": data_strutt,
    },
    "eta_dante": ({"valore": int(eta.group(1)), "citazione": eta.group(0), "riga_fonte": eta_riga,
                   "origine": "Parafrasi"} if eta else None),
    "cantica_canto": ({"cantica": cm.group(1), "canto_romano": cm.group(2), "canto_numero": rom(cm.group(2)),
                       "origine": "titolo H1"} if cm else None),
    "righe_fonte": {"metadati": meta_righe},
})

# ---------------------------------------------------------------- 9. link e personaggi
inte = []
for n, t in blocks["Link interni"]:
    m = re.match(r"^- (.*?) -> (\S+)$", t)
    if m:
        inte.append({"testo": m.group(1), "url": m.group(2), "riga_fonte": n})
wjson("link.json", {"interni": inte, "esterni": ext})

OVERRIDE_TERMINI = {"an Pietro": ["san Pietro"], "veltro / Cangrande della Scala": ["veltro", "Cangrande della Scala"]}
voci, rimandi = [], []
for l in inte:
    slug = re.sub(r"\.html$", "", l["url"].rsplit("/", 1)[1])
    termini = OVERRIDE_TERMINI.get(l["testo"], [l["testo"]])
    pat = re.compile("|".join(r"(?<!\w)" + re.escape(t) + r"(?!\w)" for t in termini), re.I)
    occ = [n for n in range(1, RIS_RIGA) if pat.search(L(n))]
    item = {"testo": l["testo"], "url": l["url"], "slug": slug, "riga_fonte": l["riga_fonte"],
            "termini_cercati": termini, "occorrenze_righe": occ, "n_occorrenze": len(occ)}
    mc = re.match(r"^(inferno|purgatorio|paradiso)-canto-([ivxlc]+)$", slug)
    if mc:
        item.update({"tipo": "rimando_a_canto", "cantica": mc.group(1).capitalize(),
                     "canto_romano": mc.group(2).upper(), "canto_numero": rom(mc.group(2)),
                     "testo_ambiguo": not re.search(r"(?i)(inferno|purgatorio|paradiso)", l["testo"])})
        rimandi.append(item)
        continue
    item["tipo"] = "voce"
    mcz = re.match(r"^([ivxlc]+)-cielo-(.+)$", slug)
    if mcz:
        item["cielo"] = {"numero_romano": mcz.group(1).upper(), "numero": rom(mcz.group(1)), "nome": mcz.group(2)}
    if l["testo"] == "an Pietro":
        item["testo_con_refuso"] = True
    voci.append(item)
wjson("personaggi.json", {
    "fonte": {"file": FONTE, "sezione": "RISORSE DELLA PAGINA > Link interni",
              "righe": [inte[0]["riga_fonte"], inte[-1]["riga_fonte"]]},
    "regola": "Solo dati della fonte: testo e URL dei link interni; cantica/canto ricavati dall'URL. Nessuna "
              "classificazione persona/luogo: la fonte non la fornisce. 'occorrenze_righe' = righe di content.txt "
              "(prima di RISORSE) in cui compare il testo del link (parola intera, senza distinguere maiuscole).",
    "voci": voci,
    "rimandi_a_canti": rimandi,
})

# ---------------------------------------------------------------- 10. refusi
REF = [  # (riga, contesto_chiave, originale, correzione, categoria, nota)
    (70, "domendo", "domendo", "dormendo", "refuso", "manca la 'r'"),
    (70, "sensibilimente", "sensibilimente", "sensibilmente", "refuso", "'i' di troppo"),
    (80, "l'italia settentrionale", "italia", "Italia", "maiuscola mancante", "nome proprio scritto in minuscolo"),
    (395, "an Pietro", "an Pietro", "San Pietro", "refuso", "testo del link interno; l'URL è san-pietro.html; manca la 'S' iniziale"),
]
sez_di = lambda n: next((s["titolo"] for s in sections if s["righe"] and s["righe"][0][0] - 1 <= n <= s["righe"][-1][0]), None)
refusi = []
for k, (riga, ctx, orig, corr, cat, nota) in enumerate(REF, 1):
    line = L(riga)
    col = line.index(ctx) + ctx.index(orig) + 1
    refusi.append({"id": k, "riga_fonte": riga, "colonna": col, "sezione": sez_di(riga), "categoria": cat,
                   "originale": orig, "contesto": line[max(0, col - 31):col - 1 + len(orig) + 30],
                   "correzione_suggerita": corr, "nota": nota, "corretto_nei_file_di_testo": False})
anomalie = []
for n in mancanti:
    anomalie.append({"tipo": "numero_di_verso_mancante", "riga_fonte": versi_flat[n - 1]["riga_fonte"],
                     "dettaglio": f"verso {n} (fine terzina 45) senza numero a fine riga; non aggiunto nel testo"})
for s in sections:
    if s["righe"] and s["riga"] and s["righe"][0][1].strip():
        anomalie.append({"tipo": "intestazione_senza_riga_vuota_dopo", "riga_fonte": s["riga"], "dettaglio": s["titolo"]})
for l in rimandi:
    if l["testo_ambiguo"]:
        anomalie.append({"tipo": "link_con_testo_ambiguo", "riga_fonte": l["riga_fonte"],
                         "dettaglio": f"'{l['testo']}' -> {l['cantica']} {l['canto_romano']} (ricavato dall'URL)"})
for e in epigrafi:
    for d in e["differenze_con_il_testo"]:
        anomalie.append({"tipo": "epigrafe_diversa_dal_testo", "riga_fonte": e["righe_fonte"][0] + d["riga_epigrafe"] - 1,
                         "dettaglio": f"epigrafe '{d['epigrafe']}' contro Testo (v. {d['verso']}) '{d['testo_verso']}'"})
osserv = []
rn82 = next(n for n, t in S["Note e passi controversi"]["righe"] if t.startswith("Noia e gioia"))
osserv.append({"riga_fonte": rn82, "tipo": "possibile_inversione_di_contenuto",
               "dettaglio": "La nota dice 'il primo (noia, v. 76) indica la piena e perfetta felicità, il secondo (gioia, v. 78) l'angoscia e la pena': "
                            "sembra invertita rispetto al significato dei termini. Da verificare; non è un refuso e non è stata toccata."})
wjson("refusi.json", {
    "fonte": {"file": FONTE},
    "regola": "Registro dei refusi della fonte. NON corretti nei file di testo (testo.*, parafrasi.*, note.json, "
              "episodi.*, ...): le correzioni sono solo suggerimenti.",
    "refusi": refusi,
    "anomalie_formali": anomalie,
    "osservazioni_di_contenuto": osserv,
})

# ---------------------------------------------------------------- 11. controlli e report
def load(name):
    return json.loads((OUT / name).read_text("utf-8"))


controlli = []


def chk(nome, ok, dettaglio=""):
    controlli.append({"controllo": nome, "esito": "OK" if ok else "FALLITO", "dettaglio": dettaglio})


# a) versi identici alla fonte: ricostruzione riga per riga da testo.json
tj = load("testo.json")
ric = []
for t in tj["terzine"]:
    for v in t["versi"]:
        ric.append(v["testo"] + (f" {v['numero_in_fonte']}" if v["numero_presente_in_fonte"] else ""))
fonte_righe = [x for x in (L(n) for n in range(S["Testo"]["righe"][0][0], S["Testo"]["righe"][-1][0] + 1)) if x.strip()]
chk("136 versi identici alla fonte (riga per riga, numeri di fine terzina compresi)",
    len(ric) == 136 and ric == fonte_righe, f"{len(ric)} versi ricostruiti, {len(fonte_righe)} righe di fonte")
chk("verso 135 senza numero (flag, non inventato)",
    mancanti == [135] and not any(v["numero_presente_in_fonte"] for t in tj["terzine"] for v in t["versi"] if v["n"] == 135))
chk("numeri di verso della fonte coerenti con la posizione", not num_errati and not num_su_non_fine,
    f"errati={num_errati} su_non_fine={num_su_non_fine}")
chk("46 terzine (45 da 3 versi + 1 da 1 verso), versi consecutivi 1-136",
    len(tj["terzine"]) == 46 and [v["n"] for t in tj["terzine"] for v in t["versi"]] == list(range(1, 137)))
tm = (OUT / "testo.md").read_text("utf-8")
chk("testo.md identico alla fonte (nessun numero aggiunto)",
    tm == "# Testo\n\n" + "\n".join(L(n) for n in range(verse_rows[0][0], verse_rows[-1][0] + 1)) + "\n")
# b) parafrasi
pj = load("parafrasi.json")
fonte_par = [L(n) for n in range(S["Parafrasi"]["righe"][0][0], S["Parafrasi"]["righe"][-1][0] + 1) if L(n).strip()]
chk("parafrasi: 37 paragrafi identici alla fonte", [p["testo"] for p in pj["paragrafi"]] == fonte_par and len(fonte_par) == 37,
    f"{len(pj['paragrafi'])} paragrafi")
pm = (OUT / "parafrasi.md").read_text("utf-8")
chk("parafrasi.md identica alla fonte", pm == "# Parafrasi\n\n" + "\n\n".join(fonte_par) + "\n")
cov = [v for p in pj["paragrafi"] for v in range(p["versi"]["da"], p["versi"]["a"] + 1)]
chk("mappa parafrasi: copertura 1-136 senza buchi ne sovrapposizioni", cov == list(range(1, 137)))
chk("mappa parafrasi: ogni paragrafo ha mappa 'stimata' e confini di terzina",
    all(p["mappa"] == "stimata" and (p["versi"]["da"] - 1) % 3 == 0 and (p["versi"]["a"] % 3 == 0 or p["versi"]["a"] == 136) for p in pj["paragrafi"]))
tz = [t for p in pj["paragrafi"] for t in p["terzine"]["indici"]]
chk("mappa terzine: 1-46 una sola volta", tz == list(range(1, 47)) and len(pj["terzina_to_paragrafo"]) == 46)
# c) note, epigrafi
nj = load("note.json")["note"]
fonte_note = [L(n) for n, t in S["Note e passi controversi"]["righe"] if t.strip()]
chk("22 note identiche alla fonte con riferimenti ai versi", [x["testo"] for x in nj] == fonte_note and len(nj) == 22)
d = {x["n"]: x for x in nj}
chk("note: 'vv. 44, 46, 48' -> [44,46,48]; 'vv. 76, 78' -> [76,78]; 'vv. 37-40' -> 37..40",
    d[8]["versi"] == [44, 46, 48] and d[13]["versi"] == [76, 78] and d[7]["versi"] == [37, 38, 39, 40] and d[7]["riferimenti"] == [{"da": 37, "a": 40}])
ej = load("epigrafi.json")["epigrafi"]
chk("epigrafi: 3, righe identiche alla fonte, versi 4-6 / 49-51 / 91-93",
    [e["righe"] for e in ej] == [[L(n) for n in range(5, 8)], [L(n) for n in range(9, 12)], [L(n) for n in range(13, 16)]]
    and [(e["versi_riferimento"]["da"], e["versi_riferimento"]["a"]) for e in ej] == [(4, 6), (49, 51), (91, 93)])
chk("epigrafi: differenza 'dura,' / 'dura' rilevata",
    any(x["epigrafe"] == "dura," and x["testo_verso"] == "dura" for x in ej[0]["differenze_con_il_testo"]))
# d) episodi, interpretazione, video
ejj = load("episodi.json")
srcparas = {ptext(p) for s in sections for p in paras(s["righe"])}
chk("episodi: testo narrativo identico a paragrafi della fonte", all(all(x in srcparas for x in e["testo"].split("\n\n")) for e in ejj))
chk("episodi coprono 1-136 senza buchi", [v for e in ejj for v in range(e["da"], e["a"] + 1)] == list(range(1, 137)))
vj = load("video.json")["video"]
chk("video: descrizioni riga per riga = righe 47-52 e 54-57 della fonte",
    vj[0]["pagina"]["descrizione"]["righe"] == [L(n) for n in range(47, 53)] and vj[1]["pagina"]["descrizione"]["righe"] == [L(n) for n in range(54, 58)])
chk("video collegati all'episodio 5 'Il viaggio di Dante'",
    all(v["episodio"]["indice"] == 5 and v["episodio"]["sezione_in_risorse_coincide"] for v in vj) and [x["n"] for x in ejj[4]["video"]] == [1, 2])
ij = load("illustrazioni/immagini.json")["immagini"]
chk("immagini: alt 'Picture', marcatori og:image e sezione originali; 'aggiunti' separati",
    all(i["alt"] == "Picture" for i in ij) and ij[0]["sezione"] == "Inferno, Canto I" and ij[0]["og_image"]["copertina_principale"]
    and all(i["aggiunti"] and set(i["aggiunti"]) >= {"width", "height", "size_bytes", "sha256"} for i in ij))
# e) JSON validi
bad = []
for p in sorted(OUT.rglob("*.json")):
    try:
        json.loads(p.read_text("utf-8"))
    except Exception as ex:  # noqa
        bad.append((str(p.relative_to(OUT)), str(ex)))
chk("tutti i JSON sono validi", not bad, f"{len(list(OUT.rglob('*.json')))} file; errori: {bad}")
# f) fonte non modificata (hash stampato per riferimento)
rep = {
    "fonte_sha256": hashlib.sha256(SRC.read_bytes()).hexdigest(),
    "versi": N_VERSI, "terzine": len(terzine), "verso_senza_numero": mancanti,
    "paragrafi_parafrasi": len(par_items), "note": len(note), "epigrafi": len(epigrafi),
    "episodi": [(e["titolo"], e["da"], e["a"]) for e in episodi], "immagini": len(imgs), "video": len(video_out),
    "link_interni": len(inte), "link_esterni": len(ext), "refusi": len(refusi), "anomalie_formali": len(anomalie),
    "controlli": controlli,
}
wjson("_report.json", rep)
fall = [c for c in controlli if c["esito"] != "OK"]
for c in controlli:
    print(c["esito"].ljust(8), c["controllo"], ("- " + c["dettaglio"]) if c["dettaglio"] else "")
print("\nTUTTI I CONTROLLI OK" if not fall else f"\n{len(fall)} CONTROLLI FALLITI")
sys.exit(1 if fall else 0)
