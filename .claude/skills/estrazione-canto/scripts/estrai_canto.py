#!/usr/bin/env python3
"""Estrazione generica da `content.txt` di un canto -> `estrazione/`.

Uso:
    python -I estrai_canto.py <cartella_canto> [opzioni]

    <cartella_canto>   es. "Inferno/13° Canto" (contiene content.txt)
    --out DIR            cartella di output (default: <cartella_canto>/estrazione)
    --sovrascrivi        rigenera anche se estrazione/ contiene gia' un'estrazione
    --scarica-immagini   scarica le immagini in illustrazioni/ (NN_slug.ext)
    --oembed             interroga YouTube oEmbed (autore/titolo) -> blocco "aggiunti"
    --url URL            se content.txt manca, lo ricostruisce dalla pagina Weebly (best effort)
    --refusi FILE        file JSON di refusi noti (default: estrazione/refusi_noti.json)
    --mappa FILE         override manuale della mappa parafrasi (default: estrazione/parafrasi_mappa.json)
    --no-euristica-refusi  disattiva il rilevamento euristico dei refusi

Regole (ferree):
- content.txt e' la fonte e non viene mai modificato.
- Versi, parafrasi, note, interpretazione, episodi, epigrafi e descrizioni dei video sono
  copiati IDENTICI alla fonte (solo CRLF -> LF). Nessuna correzione dei refusi: si registrano
  in refusi.json.
- I dati NON presenti nella fonte (autore/titolo oEmbed dei video, dimensioni/hash/nome file
  delle immagini) stanno solo nei blocchi "aggiunti".
- La mappa parafrasi -> versi non e' nella fonte: e' sempre "stimata" (euristica documentata).
- Codice di uscita: 0 = ok (anche con avvisi), 1 = controlli gravi falliti, 2 = fonte non
  analizzabile, 3 = estrazione esistente (usare --sovrascrivi).
"""
import argparse
import difflib
import hashlib
import json
import math
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
REFERER = "https://divinacommedia.weebly.com/"
FONTE = "content.txt"

SEZIONI_FISSE = {
    "argomento": "Argomento del Canto",
    "interpretazione": "Interpretazione complessiva",
    "note": "Note e passi controversi",
    "testo": "Testo",
    "parafrasi": "Parafrasi",
    "risorse": "RISORSE DELLA PAGINA",
}
NOME2CHIAVE = {v.lower(): k for k, v in SEZIONI_FISSE.items()}
NOME2CHIAVE_ESATTO = {v: k for k, v in SEZIONI_FISSE.items()}
# refusi noti nelle intestazioni della fonte (es. Inferno XXXIII)
NOME2CHIAVE["intepretazione complessiva"] = "interpretazione"
NOME2CHIAVE_ESATTO["Intepretazione complessiva"] = "interpretazione"
RE_HASH = re.compile(r"^#{1,6}\s+(.*\S)\s*$")
RE_EPISODIO = re.compile(r"^(.*?\S)\s*\((\d+)\s*[-–]\s*(\d+)\)\s*$")
RE_TITOLO = re.compile(r"^(\w+),?\s+Canto\s+([IVXLC]+)\s*$")
RE_BLOCCO = re.compile(r"^(Metadati|Immagini|Video|Link interni|Link esterni):\s*$")
ROM = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
MESI = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7,
        "agosto": 8, "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12}


def rom(s):
    t = 0
    for i, c in enumerate(s.upper()):
        v = ROM[c]
        t += -v if i + 1 < len(s) and ROM[s[i + 1].upper()] > v else v
    return t


def ascii_fold(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")


# ============================================================================ lettura fonte
class Fonte:
    def __init__(self, path):
        self.path = path
        self.bytes = path.read_bytes()
        self.sha256 = hashlib.sha256(self.bytes).hexdigest()
        raw = self.bytes.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        self.lines = raw.split("\n")
        if self.lines and self.lines[-1] == "":
            self.lines.pop()

    def L(self, n):
        return self.lines[n - 1]


def paragrafi(rows, picture_log=None, didas=None):
    """Paragrafi = blocchi di righe non vuote. La riga nuda 'Picture' separa e marca la didascalia seguente.
    Se 'didas' e' dato, una didascalia attaccata (senza riga vuota) all'inizio di un blocco viene separata."""
    res, cur, dopo_pic, flag = [], [], False, False

    def flush():
        nonlocal cur, flag
        if cur:
            if didas and len(cur) > 1 and cur[0][1].strip() in didas:
                res.append({"righe": [cur[0][1]], "da": cur[0][0], "a": cur[0][0], "dopo_picture": True})
                cur, flag = cur[1:], False
            res.append({"righe": [t for _, t in cur], "da": cur[0][0], "a": cur[-1][0], "dopo_picture": flag})
        cur, flag = [], False

    for n, t in rows:
        if t.strip() == "Picture":
            flush()
            dopo_pic = True
            if picture_log is not None:
                picture_log.append(n)
            continue
        if t.strip():
            if not cur:
                flag, dopo_pic = dopo_pic, False
            cur.append((n, t))
        else:
            flush()
    flush()
    return res


def e_desc_video(righe):
    t = " ".join(x.strip() for x in righe)
    return bool(len(t) < 600 and len(righe) <= 12 and re.search(r"\bvideo\b", t, re.I) and re.search(r"canale|youtube", t, re.I))


def spezza_desc(ps, nomi_canale):
    """Marca ('desc': True) i blocchi che descrivono un video. Un blocco puo' contenere narrativa + descrizione
    (nessuna riga vuota in mezzo) o piu' descrizioni: lo si spezza dopo le righe che citano un canale noto."""
    out = []
    for p in ps:
        n0, righe = p["da"], p["righe"]
        # numeri di riga reali: i paragrafi sono contigui
        nums = list(range(n0, n0 + len(righe)))
        k0 = None
        if e_desc_video(righe):
            k0 = 0
        else:
            for k in range(1, len(righe)):
                if e_desc_video(righe[k:]) and not e_desc_video(righe[:k]):
                    k0 = k
                    break
        if k0 is None:
            out.append(dict(p, desc=False))
            continue
        if k0 > 0:
            out.append({"righe": righe[:k0], "da": nums[0], "a": nums[k0 - 1], "dopo_picture": p["dopo_picture"], "desc": False})
        pezzo = []
        for k in range(k0, len(righe)):
            pezzo.append((nums[k], righe[k]))
            if k < len(righe) - 1 and any(c in righe[k] for c in nomi_canale):
                out.append({"righe": [x for _, x in pezzo], "da": pezzo[0][0], "a": pezzo[-1][0], "dopo_picture": False, "desc": True})
                pezzo = []
        out.append({"righe": [x for _, x in pezzo], "da": pezzo[0][0], "a": pezzo[-1][0], "dopo_picture": False, "desc": True})
    return out


def ptext(p):
    return "\n".join(p["righe"])


# ============================================================================ sezioni
def segmenta(F):
    sezioni = []
    cur = {"chiave": "testata", "titolo": "__testata__", "riga": 0, "righe": [], "stile": None}
    titolo_visto = False
    for n, ln in enumerate(F.lines, 1):
        s = ln.strip()
        if not s:
            cur["righe"].append((n, ln))
            continue
        m = RE_HASH.match(ln)
        nome = m.group(1).strip() if m else s
        chiave = NOME2CHIAVE.get(nome.lower()) if m else NOME2CHIAVE_ESATTO.get(s)
        zona_ok = cur["chiave"] not in ("testo", "parafrasi", "note", "risorse")
        me = RE_EPISODIO.match(nome) if (zona_ok and not chiave) else None
        if me and not (1 <= int(me.group(2)) <= int(me.group(3)) <= 400):
            me = None
        if not titolo_visto and RE_TITOLO.match(nome):
            titolo_visto = True
            sezioni.append(cur)
            cur = {"chiave": "titolo", "titolo": nome, "riga": n, "righe": [], "stile": "hash" if m else "nuda"}
        elif chiave:
            sezioni.append(cur)
            cur = {"chiave": chiave, "titolo": nome, "riga": n, "righe": [], "stile": "hash" if m else "nuda"}
        elif me:
            sezioni.append(cur)
            cur = {"chiave": "episodio", "titolo": me.group(1).strip(), "riga": n, "righe": [], "stile": "hash" if m else "nuda",
                   "da": int(me.group(2)), "a": int(me.group(3)), "intestazione": nome}
        elif m and zona_ok:
            sezioni.append(cur)
            cur = {"chiave": "extra", "titolo": nome, "riga": n, "righe": [], "stile": "hash"}
        else:
            cur["righe"].append((n, ln))
    sezioni.append(cur)
    return sezioni


# ============================================================================ risorse
CHIAVI_CAMPO = ["didascalia", "alt", "sezione", "posizione", "copertina", "embed", "titolo YouTube", "titolo",
                "canale", "guarda", "introduzione", "descrizione sulla pagina", "testo di presentazione nella pagina"]
RE_CAMPO = re.compile(r"(?:(?<=^)|(?<=[\s|;\[(]))(" + "|".join(
    re.escape(k) for k in sorted(CHIAVI_CAMPO, key=len, reverse=True)) + r")\s*:\s*", re.I | re.M)
RE_MARC_FINE = re.compile(r"^(.*?)\s*[|;]\s*(\[[^\]]*\]|og:image.*|COPERTINA.*|copertina.*)\s*$", re.I | re.S)
RE_URL = re.compile(r"https?://[^\s)|;\]\"]+")


def estrai_campi(testo):
    """Ritorna (pre, campi{chiave_minuscola: valore}). Valori ripuliti da separatori finali."""
    ms = list(RE_CAMPO.finditer(testo))
    pre = testo[:ms[0].start()] if ms else testo
    campi = {}
    for i, m in enumerate(ms):
        fine = ms[i + 1].start() if i + 1 < len(ms) else len(testo)
        v = testo[m.end():fine]
        v = re.sub(r"[\s|;(]+$", "", v.strip())
        campi.setdefault(m.group(1).lower(), v)
    return pre, campi


def spezza_marcatore(v):
    m = RE_MARC_FINE.match(v or "")
    return (m.group(1).strip(), m.group(2).strip()) if m else (v, None)


def entry_blocco(righe, ammetti_senza_trattino=False):
    """Divide un blocco di RISORSE in voci: inizio = riga a colonna 0 che inizia con '- ' o 'N. '."""
    voci, cur, liberi = [], None, []
    for n, t in righe:
        if not t.strip():
            continue
        if re.match(r"^(?:-|\d+\.)\s+\S", t):
            cur = {"righe": [(n, t)]}
            voci.append(cur)
        elif t[0] in " \t" and cur is not None:
            cur["righe"].append((n, t))
        elif ammetti_senza_trattino:
            cur = {"righe": [(n, t)]}
            voci.append(cur)
        else:
            liberi.append((n, t))
            cur = None
    return voci, liberi


def blocchi_risorse(rows):
    b, cur = {}, None
    for n, t in rows:
        m = RE_BLOCCO.match(t.strip())
        if m and not t.startswith((" ", "\t")):
            cur = m.group(1)
            b[cur] = []
        elif cur is not None:
            b[cur].append((n, t))
    return b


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


def img_size(b):
    try:
        if b[:2] == b"\xff\xd8":
            return jpeg_size(b)
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
        if b[:6] in (b"GIF87a", b"GIF89a"):
            return int.from_bytes(b[6:8], "little"), int.from_bytes(b[8:10], "little")
    except Exception:
        pass
    return None, None


def slug_didascalia(d, n):
    toks = re.findall(r"[a-z0-9]+", ascii_fold(d).lower())
    toks = [t for t in toks if not (len(t) == 1 and t.isalpha())]
    s = "-".join(toks)[:60].strip("-") or "immagine"
    return f"{n:02d}_{s}"


def scarica(url, dest_noext):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": REFERER})
    with urllib.request.urlopen(req, timeout=40) as r:
        data = r.read()
        ctype = r.headers.get("Content-Type", "")
    ext = Path(urllib.parse.urlparse(url).path).suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        ext = {"image/png": ".png", "image/gif": ".gif", "image/webp": ".webp"}.get(ctype.split(";")[0], ".jpg")
    dest = dest_noext.with_suffix(ext)
    dest.write_bytes(data)
    return dest


def oembed(watch_url):
    u = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(watch_url, safe="")
    req = urllib.request.Request(u, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


# ============================================================================ mappa parafrasi (euristica)
STOP = set("""a ad al alla alle allo ai agli anche che chi ci come con cui da dal dalla dei del della delle degli dello
di e ed era erano essere fu gli ha hanno i il in io la le lo ma mi ne nel nella nelle non o per piu poi quando quel
quella quello questo se si sono su sul sulla ti tra tu un una uno vi mio mia miei suo sua suoi sue tuo tua""".split())


def stemmi(t):
    toks = re.findall(r"[a-z]+", ascii_fold(t).lower())
    return [x[:5] for x in toks if len(x) >= 3 and x not in STOP]


def mappa_stimata(par_testi, terz_testi):
    """Allinea P paragrafi a T terzine (P <= T) con programmazione dinamica.

    Punteggio di un paragrafo su un gruppo di terzine consecutive = similarita' coseno (pesi idf) tra gli stemmi
    (prime 5 lettere) delle parole piene del paragrafo e del gruppo, meno una piccola penalita' per ogni terzina
    oltre la prima (prior: un paragrafo = una terzina). Si massimizza la somma sull'intera partizione ordinata.
    Ritorna lista di (ta, tb, cos) con indici di terzina 1-based, oppure None se P > T."""
    P, T = len(par_testi), len(terz_testi)
    if P > T or P == 0:
        return None
    ts = [set(stemmi(x)) for x in terz_testi]
    ps = [set(stemmi(x)) for x in par_testi]
    df = {}
    for s in ts:
        for w in s:
            df[w] = df.get(w, 0) + 1
    idf = lambda w: math.log(1 + (T + 1) / (df.get(w, 0) + 1))
    MAXG = 6
    PEN = 0.04

    def cos(i, a, b):
        g = set().union(*ts[a:b + 1])
        pi = ps[i]
        num = sum(idf(w) ** 2 for w in pi & g)
        den = math.sqrt(sum(idf(w) ** 2 for w in pi)) * math.sqrt(sum(idf(w) ** 2 for w in g))
        return num / den if den else 0.0

    NEG = -1e9
    best = [[NEG] * (T + 1) for _ in range(P + 1)]
    back = [[None] * (T + 1) for _ in range(P + 1)]
    best[0][0] = 0.0
    for i in range(1, P + 1):
        for j in range(i, T + 1):
            for sz in range(1, min(MAXG, j) + 1):
                prev = best[i - 1][j - sz]
                if prev == NEG:
                    continue
                v = prev + cos(i - 1, j - sz, j - 1) - PEN * (sz - 1)
                if v > best[i][j]:
                    best[i][j], back[i][j] = v, sz
    if best[P][T] == NEG:
        return None
    out, j = [], T
    for i in range(P, 0, -1):
        sz = back[i][j]
        out.append((j - sz + 1, j, cos(i - 1, j - sz, j - 1)))
        j -= sz
    return out[::-1]


# ============================================================================ utilita' di output
class Uscita:
    def __init__(self, out):
        self.out = out
        out.mkdir(parents=True, exist_ok=True)
        self.file_scritti = []

    def txt(self, name, text):
        p = self.out / name
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        self.file_scritti.append(name)

    def js(self, name, obj):
        p = self.out / name
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
        self.file_scritti.append(name)

    def load(self, name):
        return json.loads((self.out / name).read_text("utf-8"))


# ============================================================================ estrazione
def estrai(cartella, out_dir, opz):
    fpath = cartella / FONTE
    F = Fonte(fpath)
    U = Uscita(out_dir)
    L = F.L
    avvisi_estrazione = []  # note non legate a un controllo (limiti incontrati)
    controlli = []

    def chk(nome, ok, gravita="grave", dettaglio=""):
        controlli.append({"controllo": nome, "esito": "OK" if ok else "FALLITO", "gravita": gravita, "dettaglio": dettaglio})

    sezioni = segmenta(F)
    per_chiave = {}
    for s in sezioni:
        per_chiave.setdefault(s["chiave"], []).append(s)
    S = lambda k: per_chiave[k][0] if k in per_chiave else None
    ris = S("risorse")
    RIS_RIGA = ris["riga"] if ris else len(F.lines) + 1
    episodi_raw = per_chiave.get("episodio", [])
    extra_raw = per_chiave.get("extra", [])

    if not S("testo") or not S("parafrasi"):
        raise SystemExit("ERRORE: sezioni 'Testo' e/o 'Parafrasi' non trovate in content.txt (fonte non analizzabile)")

    def sez_di_riga(n):
        for s in sezioni:
            rs = s["righe"]
            if s["riga"] and s["riga"] <= n and (not rs or n <= rs[-1][0]):
                return s
            if rs and rs[0][0] <= n <= rs[-1][0]:
                return s
        return None

    # ---- titolo / testata
    tit = S("titolo")
    titolo = tit["titolo"] if tit else None
    # ---- risorse
    blocchi = blocchi_risorse(ris["righe"]) if ris else {}

    # metadati
    meta, meta_righe = {}, {}
    for n, t in blocchi.get("Metadati", []):
        m = re.match(r"^(?:-\s*)?([^:]{1,40}):\s*(.*)$", t.strip())
        if m:
            meta[m.group(1)] = m.group(2)
            meta_righe[m.group(1)] = n

    # immagini
    imgs = []
    voci_img, liberi_img = entry_blocco(blocchi.get("Immagini", []))
    for k, v in enumerate(voci_img, 1):
        testo = "\n".join(t for _, t in v["righe"])
        pre, c = estrai_campi(testo)
        mu = RE_URL.search(pre) or RE_URL.search(testo)
        mn = re.match(r"^\s*(\d+)\.\s", v["righe"][0][1])
        marcatori = []
        sezione = c.get("sezione")
        sezione_tipo = "sezione"
        if sezione is None and "posizione" in c:
            sezione, sezione_tipo = c["posizione"], "posizione"
        sezione, mk = spezza_marcatore(sezione) if sezione else (sezione, None)
        if mk:
            marcatori.append(mk)
        if sezione_tipo == "posizione" and sezione:
            mq = re.match(r'^sezione\s+"(.*)"$', sezione)
            sezione = mq.group(1) if mq else sezione
        for campo in ("alt", "didascalia"):
            if campo in c:
                c[campo], mk = spezza_marcatore(c[campo])
                if mk:
                    marcatori.append(mk)
        mb = re.search(r"\[([^\]]*)\]", pre)
        if mb:
            marcatori.append(mb.group(1))
        if c.get("copertina"):
            marcatori.append(c["copertina"])
        marc = " | ".join(m.strip("[] ") for m in marcatori) if marcatori else None
        mo = re.search(r"og:image n\.(\d+)", marc or "")
        imgs.append({
            "n": int(mn.group(1)) if mn else k,
            "url": mu.group(0) if mu else None,
            "didascalia": c.get("didascalia"),
            "alt": c.get("alt"),
            "sezione": sezione,
            "og_image": {"n": int(mo.group(1)) if mo else None, "marcatore": marc,
                         "copertina_candidata": bool(marc),
                         "copertina_principale": bool(marc and "PRINCIPALE" in marc.upper())},
            "righe_fonte": [v["righe"][0][0], v["righe"][-1][0]],
        })
        if sezione_tipo == "posizione":
            imgs[-1]["posizione_originale"] = c["posizione"]
    righe_blocco_img = [n for n, t in blocchi.get("Immagini", []) if t.strip()]
    didas_set = {im["didascalia"] for im in imgs if im["didascalia"]}

    # video
    vids = []
    bullets_pres = []  # descrizioni elencate nelle risorse
    voci_vid, _ = entry_blocco(blocchi.get("Video", []))
    for k, v in enumerate(voci_vid, 1):
        testo = "\n".join(t for _, t in v["righe"])
        # i punti elenco della descrizione (righe indentate '- ...') non sono campi del video
        righe_ok, righe_bul = [], []
        in_pres = False
        for n, t in v["righe"]:
            if re.search(r"testo di presentazione nella pagina\s*:", t, re.I):
                in_pres = True
                continue
            if in_pres and re.match(r"^\s+-\s+", t):
                righe_bul.append((n, re.sub(r"^\s+-\s+", "", t).strip()))
            else:
                righe_ok.append(t)
        pre, c = estrai_campi("\n".join(righe_ok))
        urls = RE_URL.findall("\n".join(righe_ok))
        watch = c.get("guarda") and (RE_URL.search(c["guarda"]) or [None])[0]
        watch = watch or next((u for u in urls if "youtube.com/watch" in u), None)
        embed = c.get("embed") and (RE_URL.search(c["embed"]) or [None])[0]
        embed = embed or next((u for u in urls if "/embed/" in u), None)
        mid = re.search(r"[?&]v=([\w-]+)", watch or "") or re.search(r"/embed/([\w-]+)", embed or "")
        canale_nome = canale_url = None
        if "canale" in c:
            mc = re.match(r"^(.*?)\s*\((https?://[^)]+)\)\s*$", c["canale"])
            canale_nome, canale_url = (mc.group(1), mc.group(2)) if mc else (c["canale"], None)
        pos = c.get("posizione")
        if not canale_nome and pos:
            mc = re.search(r'canale\s+"([^"]+)"', pos)
            canale_nome = mc.group(1) if mc else None
        sez = c.get("sezione")
        if sez is None and pos:
            mp = re.search(r'dopo la sezione\s+"([^"]+)"', pos)
            sez = mp.group(1) if mp else None
        sez = spezza_marcatore(sez)[0] if sez else sez
        desc_ris = c.get("introduzione") or c.get("descrizione sulla pagina")
        vids.append({"n": k, "watch_url": watch, "embed_url": embed, "titolo_youtube": c.get("titolo youtube") or c.get("titolo"),
                     "sezione": sez, "posizione_originale": pos, "canale_nome": canale_nome, "canale_url": canale_url,
                     "righe_fonte": [v["righe"][0][0], max([n for n, t in v["righe"] if t in righe_ok] or [v["righe"][0][0]])], "id_youtube": mid.group(1) if mid else None,
                     "desc_risorse": desc_ris, "desc_risorse_riga": v["righe"][0][0] if desc_ris else None,
                     "bullets": righe_bul})
    for v in vids:
        for bn, bt in v["bullets"]:
            bullets_pres.append((bn, bt))

    # link
    def parse_link(righe):
        res = []
        for n, t in righe:
            m = re.match(r"^(?:-\s*)?(.*?) -> (\S+)\s*$", t.strip())
            if m:
                res.append({"testo": m.group(1), "url": m.group(2), "riga_fonte": n})
        return res
    inte = parse_link(blocchi.get("Link interni", []))
    ext = parse_link(blocchi.get("Link esterni", []))

    # ---- didascalie nel testo e marker Picture
    cap_nel_testo = {}
    for im in imgs:
        if im["didascalia"]:
            pos = [n for n in range(1, RIS_RIGA) if L(n).strip() == im["didascalia"]]
            cap_nel_testo[im["n"]] = pos[0] if pos else None

    # ---- testata, episodi, descrizioni dei video nel testo della pagina
    head_paras = paragrafi(tit["righe"], None, didas_set) if tit else []
    nomi_canale = {e["testo"].strip() for e in ext if e["testo"].strip()} | {v["canale_nome"].strip() for v in vids if v["canale_nome"]}
    par_sez = {}  # id(sezione) -> paragrafi (con didascalie staccate e descrizioni video marcate)
    desc_paras = []
    for sz in episodi_raw + extra_raw:
        ps = spezza_desc(paragrafi(sz["righe"], None, didas_set), nomi_canale)
        par_sez[id(sz)] = ps
        desc_paras += [p for p in ps if p["desc"]]
    desc_righe_inizio = {p["da"] for p in desc_paras}

    # ======================================================================== 1. testo
    rows_t = [(n, t) for n, t in S("testo")["righe"] if t.strip()]
    versi_flat = []
    for i, (rn, t) in enumerate(rows_t, 1):
        m = re.match(r"^(.*\S)\s+(\d{1,3})$", t)
        versi_flat.append({"n": i, "testo": m.group(1) if m else t.rstrip(), "riga_fonte": rn,
                           "numero_in_fonte": int(m.group(2)) if m else None, "riga_intera": t})
    N = len(versi_flat)
    strofe = paragrafi(S("testo")["righe"])
    con_righe_vuote = len(strofe) > 1
    if con_righe_vuote:
        gruppi = [[versi_flat[i] for i in range(sum(len(x["righe"]) for x in strofe[:k]),
                                                 sum(len(x["righe"]) for x in strofe[:k + 1]))] for k in range(len(strofe))]
    else:
        gruppi = [versi_flat[i:i + 3] for i in range(0, N, 3)]
    terzine = []
    for ti, g in enumerate(gruppi, 1):
        vs = []
        for k, v in enumerate(g):
            fine = (k == len(g) - 1)
            vs.append({"n": v["n"], "testo": v["testo"], "riga_fonte": v["riga_fonte"],
                       "numero_presente_in_fonte": v["numero_in_fonte"] is not None,
                       "numero_in_fonte": v["numero_in_fonte"], "numero_atteso_in_fonte": fine,
                       "numero_mancante_in_fonte": fine and v["numero_in_fonte"] is None})
        terzine.append({"n": ti, "da": vs[0]["n"], "a": vs[-1]["n"], "righe_fonte": [g[0]["riga_fonte"], g[-1]["riga_fonte"]], "versi": vs})
    mancanti = [v["n"] for t in terzine for v in t["versi"] if v["numero_mancante_in_fonte"]]
    num_errati = [v["n"] for t in terzine for v in t["versi"] if v["numero_in_fonte"] is not None and v["numero_in_fonte"] != v["n"]]
    num_non_fine = [v["n"] for t in terzine for v in t["versi"] if v["numero_in_fonte"] is not None and not v["numero_atteso_in_fonte"]]
    dim_terzine_anomale = [t["n"] for t in terzine[:-1] if len(t["versi"]) != 3]
    anomalie_testo = []
    for n in mancanti:
        t = next(t for t in terzine if t["da"] <= n <= t["a"])
        anomalie_testo.append({"tipo": "numero_di_verso_mancante_nella_fonte", "verso": n, "riga_fonte": versi_flat[n - 1]["riga_fonte"],
                               "nota": "la fonte non stampa il numero %d a fine terzina (terzina %d di %d versi); la riga finisce con '%s'"
                                       % (n, t["n"], len(t["versi"]), versi_flat[n - 1]["testo"][-1:])})
    U.js("testo.json", {
        "fonte": {"file": FONTE, "sezione": "Testo", "righe": [rows_t[0][0], rows_t[-1][0]]},
        "regola": "Il testo di ogni verso è identico alla fonte, senza il numero stampato a fine riga. 'numero_in_fonte' riporta il numero "
                  "che la fonte stampa a fine terzina (null altrove). I numeri mancanti nella fonte NON sono stati inventati: vedi 'anomalie'.",
        "n_versi": N, "n_terzine": len(terzine), "terzine": terzine, "anomalie": anomalie_testo,
    })
    tl = [L(n) for n in range(S("testo")["righe"][0][0], S("testo")["righe"][-1][0] + 1)]
    while tl and not tl[0].strip():
        tl.pop(0)
    while tl and not tl[-1].strip():
        tl.pop()
    U.txt("testo.md", "# Testo\n\n" + "\n".join(tl) + "\n")

    # ======================================================================== 2. parafrasi
    par = [{"righe": [t], "da": n, "a": n} for n, t in S("parafrasi")["righe"] if t.strip()]
    terz_testi = [" ".join(v["testo"] for v in t["versi"]) for t in terzine]
    override = None
    mp_path = Path(opz.mappa) if opz.mappa else U.out / "parafrasi_mappa.json"
    if mp_path.is_file():
        override = json.loads(mp_path.read_text("utf-8"))
        override = override.get("paragrafi", override) if isinstance(override, dict) else override
    stima = mappa_stimata([ptext(p) for p in par], terz_testi)
    if override is not None:
        if len(override) != len(par):
            avvisi_estrazione.append("override mappa parafrasi ignorato: %d voci contro %d paragrafi" % (len(override), len(par)))
            override = None
    par_items, t2p, mappa_ok = [], {}, True
    if stima is None and override is None:
        mappa_ok = False
        avvisi_estrazione.append("mappa parafrasi non calcolabile: %d paragrafi contro %d terzine (più paragrafi che terzine)" % (len(par), len(terzine)))
    for i, p in enumerate(par, 1):
        item = {"n": i, "testo": ptext(p), "riga_fonte": p["da"]}
        if mappa_ok:
            if override is not None:
                o = override[i - 1]
                va, vb = (o["versi"]["da"], o["versi"]["a"]) if isinstance(o, dict) else (o[0], o[1])
                ta = next((t["n"] for t in terzine if t["da"] <= va <= t["a"]), 1)
                tb = next((t["n"] for t in terzine if t["da"] <= vb <= t["a"]), len(terzine))
                origine = "override_manuale (%s)" % mp_path.name
                criterio = (o.get("criterio") if isinstance(o, dict) else None) or "Mappa fornita a mano nel file di override."
                conf = (o.get("confidenza") if isinstance(o, dict) else None) or "manuale"
            else:
                ta, tb, cs = stima[i - 1]
                va, vb = terzine[ta - 1]["da"], terzine[tb - 1]["a"]
                origine = "euristica"
                if len(par) == len(terzine):
                    conf = "alta"
                    criterio = "Un paragrafo = una terzina: stesso numero di paragrafi e terzine, ordine sequenziale."
                else:
                    conf = "alta" if cs >= 0.35 else ("media" if cs >= 0.2 else "bassa")
                    criterio = ("Allineamento automatico per similarità lessicale (coseno sugli stemmi, pesi idf) tra il paragrafo e le "
                                "terzine %d-%d (vv. %d-%d): similarità %.2f; prior = un paragrafo per terzina." % (ta, tb, va, vb, cs))
            for t in range(ta, tb + 1):
                t2p[t] = i
            item.update({"versi": {"da": va, "a": vb},
                         "terzine": {"da": ta, "a": tb, "indici": list(range(ta, tb + 1))},
                         "mappa": "stimata", "origine_mappa": origine, "confidenza": conf, "criterio": criterio})
        else:
            item.update({"versi": None, "terzine": None, "mappa": "stimata", "origine_mappa": None, "confidenza": None,
                         "criterio": "non calcolabile"})
        item["glosse_tra_parentesi"] = re.findall(r"\([^()]*\)", ptext(p))
        par_items.append(item)
    cop = [v for it in par_items if it["versi"] for v in range(it["versi"]["da"], it["versi"]["a"] + 1)]
    n_terz_par = [it["terzine"]["a"] - it["terzine"]["da"] + 1 for it in par_items if it["terzine"]]
    riepilogo = ("%d paragrafi = 1 terzina, %d = 2 terzine, %d = 3 o più terzine."
                 % (n_terz_par.count(1), n_terz_par.count(2), sum(1 for x in n_terz_par if x >= 3))) if mappa_ok else "mappa non calcolabile"
    U.js("parafrasi.json", {
        "fonte": {"file": FONTE, "sezione": "Parafrasi", "righe": [par[0]["da"], par[-1]["a"]] if par else None},
        "regola": "I paragrafi (una riga della fonte ciascuno) sono identici alla fonte. La mappa verso -> paragrafo NON è presente "
                  "nella fonte: è sempre 'stimata'.",
        "metodo_mappa": "La fonte ha %d paragrafi di parafrasi contro %d terzine, senza indicazione dei versi. Metodo: %s %s"
                        % (len(par), len(terzine),
                           ("override manuale da %s." % mp_path.name) if override is not None else
                           "allineamento ordinato e contiguo paragrafi -> terzine, scelto per massima somma di similarità lessicale "
                           "(stemmi di 5 lettere, pesi idf, glosse tra parentesi comprese), con prior un paragrafo per terzina; i confini "
                           "coincidono sempre con confini di terzina. Va verificato a mano se serve certezza (campo 'confidenza').",
                           riepilogo),
        "n_paragrafi": len(par_items), "paragrafi": par_items,
        "terzina_to_paragrafo": [t2p.get(t) for t in range(1, len(terzine) + 1)] if mappa_ok else None,
        "copertura": {"versi_coperti": ("1-%d" % N) if cop == list(range(1, N + 1)) else None, "buchi": [], "sovrapposizioni": []} if mappa_ok else None,
    })
    U.txt("parafrasi.md", "# Parafrasi\n\n" + "\n\n".join(ptext(p) for p in par) + "\n")

    # ======================================================================== 3. note
    NOTE_RE = re.compile(r"\bvv?\.\s*(\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)*)")
    NOTE_RE2 = re.compile(r"\(\s*(\d+(?:\s*[-–]\s*\d+)?)\s*\)")

    def parse_ref(g):
        res = []
        for tok in g.split(","):
            tok = tok.strip()
            m = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", tok)
            res.append({"da": int(m.group(1)), "a": int(m.group(2))} if m else int(tok))
        return res

    def expand(refs):
        o = []
        for r in refs:
            o += list(range(r["da"], r["a"] + 1)) if isinstance(r, dict) else [r]
        return o
    note, note_senza_rif = [], []
    sn = S("note")
    if sn:
        cap_note = {p["da"] for p in paragrafi(sn["righe"], None, didas_set) if p["dopo_picture"] or ptext(p) in didas_set}
        for n, t in sn["righe"]:
            if not t.strip() or t.strip() == "Picture" or n in cap_note:
                continue
            m = NOTE_RE.search(t) or NOTE_RE2.search(t)
            if m:
                refs = parse_ref(m.group(1))
                ev = expand(refs)
                tipo = "intervallo" if len(refs) == 1 and isinstance(refs[0], dict) else ("singolo" if len(refs) == 1 else "elenco")
            else:
                refs, ev, tipo = [], [], "assente"
                note_senza_rif.append(n)
            note.append({"n": len(note) + 1, "riga_fonte": n, "testo": t,
                         "riferimento_nel_testo": t[m.start():m.end()] if m else None, "tipo_riferimento": tipo,
                         "riferimenti": refs, "versi": ev})
        U.js("note.json", {
            "fonte": {"file": FONTE, "sezione": "Note e passi controversi"},
            "regola": "'testo' è identico alla fonte. 'riferimenti' elenca versi singoli (numeri) e intervalli ({da,a}) come scritti nella "
                      "nota (primo riferimento 'v./vv. ...' oppure '(N)'); 'versi' è l'espansione piatta (es. 'vv. 76, 78' -> [76, 78], senza 77).",
            "note": note,
        })

    # ======================================================================== 4. epigrafi
    def norm(s):
        return re.sub(r"[^\w]", "", s.lower())
    verso_testo = [v["testo"] for v in versi_flat]
    didas_testata, epi_par = [], []
    for p in head_paras:
        if p["dopo_picture"] or ptext(p) in didas_set:
            didas_testata.append(p)
        else:
            epi_par.append(p)
    didascalia_copertina = ptext(didas_testata[0]) if didas_testata else None
    for p in epi_par:
        p["nums"] = list(range(p["da"], p["a"] + 1))
    if epi_par and any(len(p["righe"]) != 3 for p in epi_par) and sum(len(p["righe"]) for p in epi_par) % 3 == 0:
        # epigrafi con righe vuote tra un verso e l'altro: si raggruppano a 3 versi (una terzina ciascuna)
        piatte = [(n, t) for p in epi_par for n, t in zip(p["nums"], p["righe"])]
        epi_par = [{"righe": [t for _, t in piatte[i:i + 3]], "nums": [n for n, _ in piatte[i:i + 3]], "da": piatte[i][0], "a": piatte[i + 2][0]}
                   for i in range(0, len(piatte), 3)]
    epigrafi = []
    for k, p in enumerate(epi_par, 1):
        w = len(p["righe"])
        ep_norm = norm("".join(p["righe"]))
        if N < w:
            continue
        sim = lambda s_: difflib.SequenceMatcher(None, ep_norm, norm("".join(verso_testo[s_:s_ + w]))).ratio()
        best = max(range(0, N - w + 1), key=sim)
        ratio = sim(best)
        diffs = []
        for li, ep_line in enumerate(p["righe"]):
            vt = verso_testo[best + li]
            a, b = ep_line.split(), vt.split()
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
                if tag != "equal":
                    diffs.append({"riga_epigrafe": li + 1, "verso": best + li + 1, "tipo": tag,
                                  "epigrafe": " ".join(a[i1:i2]), "testo_verso": " ".join(b[j1:j2])})
        epigrafi.append({
            "n": k, "righe": p["righe"], "testo": ptext(p), "righe_fonte": [p["da"], p["a"]],
            "versi_riferimento": {"da": best + 1, "a": best + w}, "terzina": best // 3 + 1,
            "verifica": {"similarita": round(ratio, 3),
                         "metodo": "confronto (senza punteggiatura/maiuscole) con tutte le finestre di %d versi consecutivi del Testo" % w},
            "identica_al_testo": not diffs, "differenze_con_il_testo": diffs,
        })
    U.js("epigrafi.json", {
        "fonte": {"file": FONTE, "righe": [epi_par[0]["da"], epi_par[-1]["a"]] if epi_par else None,
                  "posizione": "tra la didascalia della copertina e 'Argomento del Canto'"},
        "regola": "Il testo delle epigrafi è identico alla fonte. Le epigrafi NON sono copie esatte dei versi del Testo: possono differire per "
                  "punteggiatura, apostrofi e virgolette. Le differenze sono elencate, nulla è stato uniformato.",
        "epigrafi": epigrafi,
    })

    # ======================================================================== 5. immagini (con dimensioni/hash in 'aggiunti')
    def episodio_di_riga(n):
        for i, e in enumerate(episodi_raw, 1):
            rows = e["righe"]
            if e["riga"] <= n and (not rows or n <= rows[-1][0]):
                return i
        return None
    ILL = U.out / "illustrazioni"
    scaricate, errori_dl = [], []
    for im in imgs:
        pos = cap_nel_testo.get(im["n"])
        im["riga_didascalia_nel_testo"] = pos
        ep = episodio_di_riga(pos) if pos else None
        im["episodio"] = {"indice": ep, "titolo": episodi_raw[ep - 1]["titolo"]} if ep else None
        sz = sez_di_riga(pos) if pos else None
        im["sezione_pagina"] = ("testata" if sz and sz["chiave"] in ("testata", "titolo") else (sz["titolo"] if sz else None))
        files = sorted(ILL.glob(f"{im['n']:02d}_*")) if ILL.is_dir() else []
        files = [f for f in files if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp")]
        if not files and opz.scarica_immagini and im["url"]:
            try:
                ILL.mkdir(parents=True, exist_ok=True)
                files = [scarica(im["url"], ILL / slug_didascalia(im["didascalia"] or "immagine", im["n"]))]
                scaricate.append(files[0].name)
            except (urllib.error.URLError, OSError, TimeoutError) as ex:
                errori_dl.append({"n": im["n"], "url": im["url"], "errore": str(ex)})
        if files:
            data = files[0].read_bytes()
            w, h = img_size(data)
            im["aggiunti"] = {"file": files[0].name, "width": w, "height": h, "size_bytes": len(data),
                              "sha256": hashlib.sha256(data).hexdigest(),
                              "nota": "campi non presenti in content.txt, calcolati sul file scaricato"}
        else:
            im["aggiunti"] = None
    if imgs:
        U.js("illustrazioni/immagini.json", {
            "fonte": {"file": FONTE, "sezione": "RISORSE DELLA PAGINA > Immagini", "righe": [righe_blocco_img[0], righe_blocco_img[-1]] if righe_blocco_img else None},
            "regola": "I campi fuori da 'aggiunti' e da 'sezione_pagina'/'riga_didascalia_nel_testo'/'episodio' (derivati dalla posizione nella fonte) "
                      "sono quelli della fonte, senza ritocchi (alt compreso). 'aggiunti' contiene solo dati calcolati da noi sui file scaricati "
                      "(null se le immagini non sono state scaricate: usare --scarica-immagini).",
            "marcatori_picture_nel_testo": sorted(n for n, t in enumerate(F.lines, 1) if t.strip() == "Picture" and n < RIS_RIGA),
            "immagini": imgs,
        })

    # ======================================================================== 6. video
    ext_per_nome = ext
    # associazione descrizioni(pagina) -> video
    ass = {}
    if desc_paras and vids:
        if len(desc_paras) == len(vids):
            for i, p in enumerate(desc_paras):
                ass[i] = ("per_ordine", p)
        for i, v in enumerate(vids):
            if i in ass:
                continue
            for p in desc_paras:
                tp = " ".join(p["righe"])
                if v["canale_nome"] and v["canale_nome"].strip() in tp:
                    ass[i] = ("per_canale", p)
                    break
    if desc_paras and vids and len(desc_paras) == len(vids):  # se l'ordine e il canale concordano, meglio il canale
        for i, v in enumerate(vids):
            for p in desc_paras:
                tp = " ".join(p["righe"])
                if v["canale_nome"] and v["canale_nome"].strip() in tp and ass.get(i, (None, None))[1] is not p:
                    ass[i] = ("per_canale", p)
                    break
    usate = {id(p) for _, p in ass.values()}
    video_out = []
    for i, v in enumerate(vids):
        crit, desc = ass.get(i, (None, None))
        txt_ris = v["desc_risorse"]
        riga_ris = v["desc_risorse_riga"]
        if txt_ris is None and desc is not None:
            td = " ".join(x.strip() for x in desc["righe"])
            for bn, bt in bullets_pres:
                if bt.strip() == td:
                    txt_ris, riga_ris = bt, bn
                    break
        if txt_ris is None and desc is None and v["bullets"] and len(v["bullets"]) == 1:
            txt_ris, riga_ris = v["bullets"][0][1], v["bullets"][0][0]
        ep = episodio_di_riga(desc["da"]) if desc else None
        if ep is None and v["sezione"]:
            for k, e in enumerate(episodi_raw, 1):
                if v["sezione"] in (e["intestazione"], e["titolo"]):
                    ep = k
        testo_desc = " ".join(desc["righe"]) if desc else (txt_ris or "")
        chan = next((e for e in ext_per_nome if e["testo"].strip() and e["testo"].strip() in testo_desc), None)
        agg = None
        if opz.oembed and v["watch_url"]:
            try:
                o = oembed(v["watch_url"])
                agg = {"author_name": o.get("author_name"), "author_url": o.get("author_url"), "title_oembed": o.get("title"),
                       "title_oembed_coincide_con_titolo_pagina": o.get("title") == v["titolo_youtube"],
                       "origine": "YouTube oEmbed; non presente in content.txt"}
            except (urllib.error.URLError, OSError, ValueError, TimeoutError) as ex:
                avvisi_estrazione.append("oEmbed fallito per %s: %s" % (v["watch_url"], ex))
        video_out.append({
            "n": v["n"],
            "pagina": {
                "watch_url": v["watch_url"], "embed_url": v["embed_url"], "titolo_youtube": v["titolo_youtube"],
                "sezione": v["sezione"], "righe_fonte": v["righe_fonte"],
                "canale_dichiarato_nelle_risorse": ({"nome": v["canale_nome"], "url": v["canale_url"]} if v["canale_nome"] else None),
                "posizione_originale": v["posizione_originale"],
                "descrizione": ({"righe": desc["righe"], "righe_fonte": [desc["da"], desc["a"]], "testo_in_risorse": txt_ris,
                                 "riga_testo_in_risorse": riga_ris, "associazione": crit} if desc else
                                ({"righe": None, "righe_fonte": None, "testo_in_risorse": txt_ris, "riga_testo_in_risorse": riga_ris,
                                  "associazione": "solo_risorse"} if txt_ris else None)),
                "canale_nella_pagina": chan,
            },
            "episodio": ({"indice": ep, "titolo": episodi_raw[ep - 1]["titolo"], "da": episodi_raw[ep - 1]["da"],
                          "a": episodi_raw[ep - 1]["a"],
                          "sezione_in_risorse_coincide": (v["sezione"] in (episodi_raw[ep - 1]["intestazione"], episodi_raw[ep - 1]["titolo"]))
                          if v["sezione"] else None} if ep else None),
            "derivati": {"id_youtube": v["id_youtube"]},
            "aggiunti": agg,
        })
    desc_non_ass = [{"righe": p["righe"], "righe_fonte": [p["da"], p["a"]]} for p in desc_paras if id(p) not in usate]
    if vids or desc_paras:
        U.js("video.json", {
            "fonte": {"file": FONTE, "sezione": "RISORSE DELLA PAGINA > Video + testo della pagina"},
            "regola": "'pagina' contiene solo dati della fonte; la descrizione è riportata riga per riga come nel testo della pagina. "
                      "'aggiunti' contiene dati oEmbed non presenti nella fonte (solo con --oembed; altrimenti null). "
                      "L'associazione descrizione -> video usa l'ordine dell'elenco o il canale citato (campo 'associazione').",
            "video": video_out,
            "descrizioni_non_associate": desc_non_ass,
        })

    # ======================================================================== 7. episodi
    vid_by_ep, img_by_ep = {}, {}
    for v in video_out:
        if v["episodio"]:
            vid_by_ep.setdefault(v["episodio"]["indice"], []).append(v)
    for im in imgs:
        if im["episodio"]:
            img_by_ep.setdefault(im["episodio"]["indice"], []).append(im)
    cap_picture_righe = set()
    episodi = []
    for i, e in enumerate(episodi_raw, 1):
        ps = par_sez[id(e)]
        caps = [p for p in ps if not p["desc"] and (ptext(p) in didas_set or p["dopo_picture"])]
        narr = [p for p in ps if not p["desc"] and p not in caps]
        episodi.append({
            "n": i, "titolo": e["titolo"], "da": e["da"], "a": e["a"], "intestazione_fonte": e["intestazione"],
            "riga_intestazione": e["riga"],
            "righe_fonte_testo": [narr[0]["da"], narr[-1]["a"]] if narr else None,
            "didascalie_immagini": [ptext(p) for p in caps],
            "immagini": [im["n"] for im in img_by_ep.get(i, [])],
            "video": [{"n": v["n"], "id_youtube": v["derivati"]["id_youtube"], "watch_url": v["pagina"]["watch_url"],
                       "descrizione_righe_fonte": (v["pagina"]["descrizione"] or {}).get("righe_fonte")} for v in vid_by_ep.get(i, [])],
            "testo": "\n\n".join(ptext(p) for p in narr),
        })
    U.js("episodi.json", episodi)
    U.txt("episodi.md", "\n\n".join("## %s (%d-%d)\n\n%s" % (e["titolo"], e["da"], e["a"], e["testo"]) for e in episodi) + ("\n" if episodi else ""))

    # ======================================================================== 8. argomento, interpretazione, approfondimenti
    def body(s):
        return "\n".join(x for _, x in s["righe"]).strip("\n")
    arg = S("argomento")
    data_riga = data_str = None
    if arg:
        data_riga = next((n for n, t in arg["righe"] if re.match(r"^È\s", t) and re.search(r"\b1[23]\d\d\b", t)), None)
        data_str = L(data_riga) if data_riga else None
        sintesi = "\n".join(t.strip() for n, t in arg["righe"] if t.strip() and n != data_riga)
        U.js("argomento.json", {"sintesi": sintesi, "data_viaggio": data_str})
    if S("interpretazione"):
        U.txt("interpretazione.md", "# Interpretazione complessiva\n\n" + body(S("interpretazione")) + "\n")
    U.js("approfondimenti.json", {s["titolo"]: body(s) for s in extra_raw})

    # ======================================================================== 9. metadati
    def analizza_data(ds):
        if not ds:
            return None
        mv = re.search(r"tra (\w+) (\d+) (\w+) \(o (\d+) (\w+)\) e (\w+) (\d+) (\w+) \(o (\d+) (\w+)\) del (\d{4})", ds)

        def giorno(gs, d, m_, d2, m2):
            return {"giorno_settimana": gs, "giorno": int(d), "mese": m_, "mese_numero": MESI.get(m_.lower()),
                    "data_alternativa": {"giorno": int(d2), "mese": m2, "mese_numero": MESI.get(m2.lower())}}
        if mv:
            g = mv.groups()
            return {"anno": int(g[10]), "tipo": "notte", "dalla_sera_di": giorno(*g[0:5]), "fino_al_mattino_di": giorno(*g[5:10]),
                    "nota": "date alternative (in parentesi nella fonte)"}
        m = re.match(r"^È\s+(?:la\s+|l[’']\s?|il\s+)?(\w+)(?:\s+di\s+(\w+)\s+(\d+)\s+(\w+)(?:\s+\(o\s+(\d+)\s+(\w+)\))?)?.*?\bdel\s+(\d{4})(.*)$", ds)
        if not m:
            return None
        o = {"anno": int(m.group(7)), "momento": m.group(1)}
        if m.group(2):
            o.update({"giorno_settimana": m.group(2), "giorno": int(m.group(3)), "mese": m.group(4), "mese_numero": MESI.get(m.group(4).lower())})
            if m.group(5):
                o["data_alternativa"] = {"giorno": int(m.group(5)), "mese": m.group(6), "mese_numero": MESI.get(m.group(6).lower())}
        coda = m.group(8).strip(" .,")
        if coda:
            o["coda"] = coda
        return o
    corpo_par = body(S("parafrasi"))
    eta = re.search(r"età di (\d+) anni", corpo_par)
    eta_riga = next((n for n, t in S("parafrasi")["righe"] if eta and eta.group(0) in t), None)
    cm = RE_TITOLO.match(titolo) if titolo else None
    kw = meta.get("Parole chiave", "")
    U.js("metadati.json", {
        "titolo_h1": titolo, "riga_titolo_h1": tit["riga"] if tit else None, "didascalia_copertina": didascalia_copertina,
        "epigrafi": "vedi epigrafi.json", **meta,
        "parole_chiave_lista": [x.strip() for x in kw.split(",") if x.strip()],
        "data_viaggio": {"originale": data_str, "riga_fonte": data_riga, "strutturata": analizza_data(data_str)},
        "eta_dante": ({"valore": int(eta.group(1)), "citazione": eta.group(0), "riga_fonte": eta_riga, "origine": "Parafrasi"} if eta else None),
        "cantica_canto": ({"cantica": cm.group(1), "canto_romano": cm.group(2), "canto_numero": rom(cm.group(2)), "origine": "titolo H1"} if cm else None),
        "righe_fonte": {"metadati": meta_righe},
    })

    # ======================================================================== 10. link e personaggi
    U.js("link.json", {"interni": inte, "esterni": ext})
    voci, rimandi = [], []
    for l in inte:
        slug = re.sub(r"\.html?$", "", l["url"].rsplit("/", 1)[1])
        termini = [t.strip() for t in l["testo"].split(" / ") if t.strip()] or [l["testo"]]

        def cerca(ts):
            pat = re.compile("|".join(r"(?<!\w)" + re.escape(t) + r"(?!\w)" for t in ts), re.I)
            return [n for n in range(1, RIS_RIGA) if pat.search(L(n))]
        occ = cerca(termini)
        item = {"testo": l["testo"], "url": l["url"], "slug": slug, "riga_fonte": l["riga_fonte"]}
        if not occ and not re.match(r"^(inferno|purgatorio|paradiso)-canto-", slug):
            alt = slug.replace("-", " ")
            occ2 = cerca([alt])
            if occ2:
                termini, occ = [alt], occ2
                item["termini_dallo_slug"] = True
        item.update({"termini_cercati": termini, "occorrenze_righe": occ, "n_occorrenze": len(occ)})
        mc = re.match(r"^(inferno|purgatorio|paradiso)-canto-([ivxlc]+)$", slug)
        if mc:
            item.update({"tipo": "rimando_a_canto", "cantica": mc.group(1).capitalize(), "canto_romano": mc.group(2).upper(),
                         "canto_numero": rom(mc.group(2)), "testo_ambiguo": not re.search(r"(?i)(inferno|purgatorio|paradiso)", l["testo"])})
            rimandi.append(item)
            continue
        item["tipo"] = "voce"
        mcz = re.match(r"^([ivxlc]+)-cielo-(.+)$", slug)
        if mcz:
            item["cielo"] = {"numero_romano": mcz.group(1).upper(), "numero": rom(mcz.group(1)), "nome": mcz.group(2)}
        voci.append(item)
    U.js("personaggi.json", {
        "fonte": {"file": FONTE, "sezione": "RISORSE DELLA PAGINA > Link interni",
                  "righe": [inte[0]["riga_fonte"], inte[-1]["riga_fonte"]] if inte else None},
        "regola": "Solo dati della fonte: testo e URL dei link interni; cantica/canto ricavati dall'URL. Nessuna classificazione persona/luogo: la "
                  "fonte non la fornisce. 'occorrenze_righe' = righe di content.txt (prima di RISORSE) in cui compare il testo del link (parola "
                  "intera, senza distinguere maiuscole; 'A / B' cerca entrambi; se il testo non compare si prova lo slug dell'URL).",
        "voci": voci, "rimandi_a_canti": rimandi,
    })

    # ======================================================================== 11. refusi
    refusi_cfg = {"refusi": [], "osservazioni_di_contenuto": [], "nomi_propri_minuscoli": ["italia", "firenze", "roma", "toscana", "romagna", "europa"],
                  "parole_ripetute_ammesse": ["quatto", "piano", "adagio", "via", "mai", "bene", "male", "forte", "poco", "giù", "sempre", "più", "ben", "pian", "ah", "oh", "no", "sì"]}
    rp = Path(opz.refusi) if opz.refusi else U.out / "refusi_noti.json"
    if rp.is_file():
        cfg = json.loads(rp.read_text("utf-8"))
        for k in refusi_cfg:
            if k in cfg:
                refusi_cfg[k] = cfg[k]
    sez_nome = lambda n: (lambda s: ("testata" if s and s["chiave"] in ("testata", "titolo") else (s["titolo"] if s else None)))(sez_di_riga(n))
    refusi, visti = [], set()

    def aggiungi_refuso(riga, orig, corr, cat, nota, origine, ctx=None, colonna=None, **extra):
        line = L(riga)
        col = colonna or ((line.index(ctx) + ctx.index(orig) + 1) if ctx and ctx in line and orig in ctx else (line.find(orig) + 1))
        if col <= 0 or (riga, col) in visti:
            return
        visti.add((riga, col))
        r = {"id": len(refusi) + 1, "riga_fonte": riga, "colonna": col, "sezione": sez_nome(riga), "categoria": cat,
             "originale": orig, "contesto": line[max(0, col - 31):col - 1 + len(orig) + 30], "correzione_suggerita": corr,
             "nota": nota, "origine_rilevamento": origine, "corretto_nei_file_di_testo": False}
        r.update(extra)
        refusi.append(r)
    for r in refusi_cfg["refusi"]:
        righe_c = [r["riga"]] if r.get("riga") else [n for n in range(1, len(F.lines) + 1) if r["originale"] in L(n)]
        for rn in righe_c:
            aggiungi_refuso(rn, r["originale"], r["correzione"], r.get("categoria", "refuso"), r.get("nota", ""), "refusi_noti.json", ctx=r.get("contesto"))
    # euristiche (solo segnalazioni 'da_verificare')
    anom_form = []
    if not opz.no_euristica_refusi:
        zone = ("episodio", "interpretazione", "note", "parafrasi", "extra", "argomento")
        righe_prosa = [(n, t) for s in sezioni if s["chiave"] in zone for n, t in s["righe"] if t.strip() and t.strip() != "Picture" and t.strip() not in didas_set]
        for n, t in righe_prosa:
            for m in re.finditer(r"\b(\w{3,})\s+\1\b", t, re.I):
                if m.group(1).lower() in refusi_cfg["parole_ripetute_ammesse"]:
                    continue
                aggiungi_refuso(n, m.group(0), m.group(1), "parola_ripetuta", "stessa parola due volte di seguito", "euristica", colonna=m.start() + 1, da_verificare=True)
            for nome in refusi_cfg["nomi_propri_minuscoli"]:
                for m in re.finditer(r"(?<!\w)" + re.escape(nome) + r"(?!\w)", t):
                    aggiungi_refuso(n, nome, nome.capitalize(), "maiuscola_mancante", "nome proprio della lista 'nomi_propri_minuscoli' scritto in minuscolo",
                                    "euristica", colonna=m.start() + 1, da_verificare=True)
        # sospetti: parola rara a distanza 1 (cancellazione/inserzione/trasposizione interna) da parola frequente della pagina
        conta = {}
        pos_parola = {}
        for n, t in righe_prosa + [(v["riga_fonte"], v["testo"]) for v in versi_flat]:
            for m in re.finditer(r"[^\W\d_]{6,}", t):
                w = m.group(0)
                if w.lower() == w:
                    conta[w] = conta.get(w, 0) + 1
                    pos_parola.setdefault(w, (n, m.start() + 1))
        freq = {w for w, c in conta.items() if c >= 3}
        by_len = {}
        for w in freq:
            by_len.setdefault(len(w), []).append(w)

        def vicino(w):
            for k in range(1, len(w) - 1):  # cancellazione interna (w ha una lettera in piu')
                cand = w[:k] + w[k + 1:]
                if cand in freq:
                    return cand
            for k in range(1, len(w) - 2):  # trasposizione
                cand = w[:k] + w[k + 1] + w[k] + w[k + 2:]
                if cand in freq:
                    return cand
            for k in range(1, len(w) - 1):  # lettera mancante (w e' piu' corta)
                for c in "abcdefghilmnopqrstuvz":
                    cand = w[:k] + c + w[k:]
                    if cand in freq:
                        return cand
            return None
        in_prosa = {t for n, tt in righe_prosa for t in re.findall(r"[^\W\d_]{6,}", tt)}
        for w, c in conta.items():
            if c == 1 and w in in_prosa:
                v = vicino(w)
                if v:
                    n, col = pos_parola[w]
                    if n in {x for x, _ in righe_prosa}:
                        aggiungi_refuso(n, w, v, "sospetto_refuso", "parola rara molto simile a una parola frequente della pagina (euristica)",
                                        "euristica", colonna=col, da_verificare=True)
        for n, t in righe_prosa:
            if re.search(r"[ \t]{2,}|\s[,.;:!?](?!\.)\s", t):
                anom_form.append({"tipo": "spazi_anomali", "riga_fonte": n, "dettaglio": "spazi doppi o spazio prima della punteggiatura"})
    refusi.sort(key=lambda r: (r["riga_fonte"], r["colonna"]))
    for i, r in enumerate(refusi, 1):
        r["id"] = i
    for l in voci:  # link con testo che contiene un refuso noto
        if any(r["riga_fonte"] == l["riga_fonte"] for r in refusi):
            l["testo_con_refuso"] = True
    U.js("personaggi.json", {**U.load("personaggi.json"), "voci": voci})
    anomalie = []
    for n in mancanti:
        anomalie.append({"tipo": "numero_di_verso_mancante", "riga_fonte": versi_flat[n - 1]["riga_fonte"],
                         "dettaglio": "verso %d (fine terzina %d) senza numero a fine riga; non aggiunto nel testo" % (n, next(t["n"] for t in terzine if t["da"] <= n <= t["a"]))})
    if num_errati or num_non_fine:
        anomalie.append({"tipo": "numeri_di_verso_incoerenti", "riga_fonte": None,
                         "dettaglio": "numeri diversi dalla posizione: %s; numeri su versi non di fine terzina: %s" % (num_errati, num_non_fine)})
    if dim_terzine_anomale:
        anomalie.append({"tipo": "terzine_non_di_3_versi", "riga_fonte": None, "dettaglio": "terzine: %s" % dim_terzine_anomale})
    for s in sezioni:
        if s["righe"] and s["riga"] and s["righe"][0][1].strip():
            anomalie.append({"tipo": "intestazione_senza_riga_vuota_dopo", "riga_fonte": s["riga"], "dettaglio": s.get("intestazione", s["titolo"])})
    for l in rimandi:
        if l["testo_ambiguo"]:
            anomalie.append({"tipo": "link_con_testo_ambiguo", "riga_fonte": l["riga_fonte"],
                             "dettaglio": "'%s' -> %s %s (ricavato dall'URL)" % (l["testo"], l["cantica"], l["canto_romano"])})
    for e in epigrafi:
        for d in e["differenze_con_il_testo"]:
            anomalie.append({"tipo": "epigrafe_diversa_dal_testo", "riga_fonte": e["righe_fonte"][0] + d["riga_epigrafe"] - 1,
                             "dettaglio": "epigrafe '%s' contro Testo (v. %d) '%s'" % (d["epigrafe"], d["verso"], d["testo_verso"])})
    for n in note_senza_rif:
        anomalie.append({"tipo": "nota_senza_riferimento_ai_versi", "riga_fonte": n, "dettaglio": "nessun 'v./vv. N' né '(N)' trovato"})
    for im in imgs:
        if im["didascalia"] and not im["riga_didascalia_nel_testo"]:
            anomalie.append({"tipo": "didascalia_immagine_non_trovata_nel_testo", "riga_fonte": im["righe_fonte"][0], "dettaglio": im["didascalia"]})
    for p in desc_non_ass:
        anomalie.append({"tipo": "descrizione_video_non_associata", "riga_fonte": p["righe_fonte"][0], "dettaglio": " ".join(p["righe"])[:80]})
    anomalie += anom_form
    osserv = []
    for o in refusi_cfg["osservazioni_di_contenuto"]:
        rn = o.get("riga") or next((n for n, t in (sn["righe"] if sn else []) if o.get("riga_inizia_con") and t.startswith(o["riga_inizia_con"])), None)
        if o.get("riga_inizia_con") and rn is None:
            rn = next((n for n in range(1, len(F.lines) + 1) if L(n).startswith(o["riga_inizia_con"])), None)
        osserv.append({"riga_fonte": rn, "tipo": o.get("tipo", "osservazione"), "dettaglio": o.get("dettaglio", "")})
    U.js("refusi.json", {
        "fonte": {"file": FONTE},
        "regola": "Registro dei refusi della fonte. NON corretti nei file di testo (testo.*, parafrasi.*, note.json, episodi.*, ...): le correzioni "
                  "sono solo suggerimenti. 'origine_rilevamento': 'refusi_noti.json' (elenco a mano) oppure 'euristica' ('da_verificare': possibili "
                  "falsi positivi). Le euristiche sono: parola ripetuta, nome proprio in minuscolo (lista configurabile), parola rara molto simile "
                  "a una parola frequente.",
        "refusi": refusi, "anomalie_formali": anomalie, "osservazioni_di_contenuto": osserv,
    })

    # ======================================================================== 12. controlli
    tj = U.load("testo.json")
    ric = [v["testo"] + (" %d" % v["numero_in_fonte"] if v["numero_presente_in_fonte"] else "") for t in tj["terzine"] for v in t["versi"]]
    # ricostruzione tollerante agli spazi tra testo e numero: confronto sui testi senza numero
    fonte_righe = [x for x in tl if x.strip()]
    ok_versi = len(ric) == len(fonte_righe) and all(re.sub(r"\s+(\d{1,3})$", r" \1", a) == re.sub(r"\s+(\d{1,3})$", r" \1", b) for a, b in zip(ric, fonte_righe)) \
        and all(v["testo"] == versi_flat[v["n"] - 1]["testo"] and fonte_righe[v["n"] - 1].startswith(v["testo"]) for t in tj["terzine"] for v in t["versi"])
    chk("%d versi identici alla fonte (riga per riga)" % N, ok_versi, "grave", "%d versi ricostruiti, %d righe di fonte" % (len(ric), len(fonte_righe)))
    chk("versi consecutivi 1-%d, terzine che li coprono tutti senza buchi" % N,
        [v["n"] for t in tj["terzine"] for v in t["versi"]] == list(range(1, N + 1)), "grave")
    chk("numeri di verso della fonte coerenti con la posizione e a fine terzina", not num_errati and not num_non_fine, "avviso",
        "errati=%s su_non_fine=%s" % (num_errati, num_non_fine))
    chk("numeri di verso mancanti nella fonte (segnalati, non inventati)", not mancanti, "avviso", "versi: %s" % mancanti)
    chk("terzine: tutte di 3 versi, l'ultima di 1-4 versi (il verso finale isolato o accorpato)", not dim_terzine_anomale and 1 <= len(terzine[-1]["versi"]) <= 4, "avviso",
        "terzine anomale: %s; ultima di %d versi" % (dim_terzine_anomale, len(terzine[-1]["versi"])))
    chk("testo.md identico alla fonte (nessun numero aggiunto)", (U.out / "testo.md").read_text("utf-8") == "# Testo\n\n" + "\n".join(tl) + "\n", "grave")
    pj = U.load("parafrasi.json")
    fonte_par = [t for n, t in S("parafrasi")["righe"] if t.strip()]
    chk("parafrasi: %d paragrafi identici alla fonte" % len(fonte_par), [p["testo"] for p in pj["paragrafi"]] == fonte_par, "grave")
    chk("parafrasi.md identica alla fonte", (U.out / "parafrasi.md").read_text("utf-8") == "# Parafrasi\n\n" + "\n\n".join(fonte_par) + "\n", "grave")
    if mappa_ok:
        covp = [v for p in pj["paragrafi"] for v in range(p["versi"]["da"], p["versi"]["a"] + 1)]
        chk("mappa parafrasi: copertura 1-%d senza buchi né sovrapposizioni" % N, covp == list(range(1, N + 1)), "grave")
        chk("mappa parafrasi: ogni paragrafo marcato 'stimata', confini di terzina",
            all(p["mappa"] == "stimata" and (p["versi"]["da"] - 1) % 3 == 0 and (p["versi"]["a"] % 3 == 0 or p["versi"]["a"] == N) for p in pj["paragrafi"]), "grave")
        tz = [t for p in pj["paragrafi"] for t in p["terzine"]["indici"]]
        chk("mappa terzine: ogni terzina in un solo paragrafo", tz == list(range(1, len(terzine) + 1)) and len(pj["terzina_to_paragrafo"]) == len(terzine), "grave")
        bassa = [p["n"] for p in pj["paragrafi"] if p["confidenza"] == "bassa"]
        chk("mappa parafrasi: nessun paragrafo a confidenza bassa", not bassa, "avviso", "paragrafi: %s" % bassa)
    else:
        chk("mappa parafrasi calcolabile", False, "avviso", "più paragrafi che terzine")
    if sn:
        nj = U.load("note.json")["note"]
        fonte_note = [t for n, t in sn["righe"] if t.strip() and t.strip() != "Picture" and n not in cap_note]
        chk("%d note identiche alla fonte" % len(fonte_note), [x["testo"] for x in nj] == fonte_note, "grave")
        chk("note: tutte con riferimento ai versi esistenti", all(x["versi"] and all(1 <= v <= N for v in x["versi"]) for x in nj), "avviso",
            "senza riferimento: %s; fuori range: %s" % (note_senza_rif, [x["n"] for x in nj if any(not (1 <= v <= N) for v in x["versi"])]))
    ej = U.load("epigrafi.json")["epigrafi"]
    chk("epigrafi: %d, righe identiche alla fonte" % len(ej), [e["righe"] for e in ej] == [[L(n) for n in p["nums"]] for p in epi_par[:len(ej)]], "grave")
    chk("epigrafi: ognuna trova una finestra di versi simile (>= 0.6)", all(e["verifica"]["similarita"] >= 0.6 for e in ej), "avviso",
        "similarità: %s" % [e["verifica"]["similarita"] for e in ej])
    ejj = U.load("episodi.json")
    src_testo = "\n".join(F.lines)
    chk("episodi: testo narrativo = paragrafi identici della fonte", all(all(x in src_testo for x in e["testo"].split("\n\n") if x) for e in ejj), "grave")
    cov_ep = [v for e in ejj for v in range(e["da"], e["a"] + 1)]
    chk("episodi: coprono 1-%d senza buchi né sovrapposizioni" % N, cov_ep == list(range(1, N + 1)), "avviso" if ejj else "avviso",
        "%d episodi" % len(ejj))
    narr_contaminato = [e["n"] for e in ejj for x in e["testo"].split("\n\n") if x in didas_set or any(x == ptext(p) for p in desc_paras)]
    chk("episodi: nessuna didascalia o descrizione video rimasta nel testo narrativo", not narr_contaminato, "grave", "episodi: %s" % narr_contaminato)
    vj = U.load("video.json")["video"] if (U.out / "video.json").is_file() else []
    chk("video: descrizioni riga per riga = righe della fonte",
        all(v["pagina"]["descrizione"] is None or v["pagina"]["descrizione"]["righe"] is None or
            v["pagina"]["descrizione"]["righe"] == [L(n) for n in range(v["pagina"]["descrizione"]["righe_fonte"][0], v["pagina"]["descrizione"]["righe_fonte"][1] + 1)]
            for v in vj), "grave")
    chk("video: ogni video ha una descrizione e un episodio", all(v["pagina"]["descrizione"] and v["episodio"] for v in vj), "avviso",
        "video senza descrizione/episodio: %s" % [v["n"] for v in vj if not (v["pagina"]["descrizione"] and v["episodio"])])
    chk("video: id YouTube ricavato per tutti", all(v["derivati"]["id_youtube"] for v in vj), "avviso")
    if imgs:
        ij = U.load("illustrazioni/immagini.json")["immagini"]
        chk("immagini: dati della fonte presenti, dati calcolati solo in 'aggiunti'",
            all(i["url"] and i["didascalia"] and (i["aggiunti"] is None or set(i["aggiunti"]) >= {"file", "width", "height", "size_bytes", "sha256"}) for i in ij), "grave")
        chk("immagini: didascalia ritrovata nel testo della pagina", all(i["riga_didascalia_nel_testo"] for i in ij), "avviso",
            "mancanti: %s" % [i["n"] for i in ij if not i["riga_didascalia_nel_testo"]])
        chk("immagini: file scaricati per tutte (--scarica-immagini)", all(i["aggiunti"] for i in ij), "avviso",
            "senza file: %s" % [i["n"] for i in ij if not i["aggiunti"]])
    chk("link: ogni link interno ed esterno ha testo e URL", all(l["testo"] and l["url"] for l in inte + ext), "avviso")
    cm_dir = re.match(r"^(\d+)°\s*Canto$", cartella.name)
    if cm and cm_dir:
        ok = rom(cm.group(2)) == int(cm_dir.group(1)) and cm.group(1).lower() == cartella.parent.name.lower()
        chk("titolo della fonte coerente con la cartella (%s/%s)" % (cartella.parent.name, cartella.name), ok, "avviso",
            "titolo: %s" % titolo)
    elif not cm:
        chk("titolo del canto riconosciuto", False, "avviso", "prima riga non nel formato '<Cantica>, Canto <Romano>'")
    bad = []
    for p in sorted(U.out.rglob("*.json")):
        try:
            json.loads(p.read_text("utf-8"))
        except Exception as ex:  # noqa
            bad.append((str(p.relative_to(U.out)), str(ex)))
    chk("tutti i JSON sono validi", not bad, "grave", "%d file; errori: %s" % (len(list(U.out.rglob("*.json"))), bad))
    chk("fonte non modificata (hash invariato)", hashlib.sha256(fpath.read_bytes()).hexdigest() == F.sha256, "grave")

    gravi = [c for c in controlli if c["esito"] != "OK" and c["gravita"] == "grave"]
    avvisi = [c for c in controlli if c["esito"] != "OK" and c["gravita"] == "avviso"]
    stili = {s["stile"] for s in sezioni if s["stile"]}
    rep = {
        "fonte": str(fpath), "fonte_sha256": F.sha256,
        "esito": "ERRORI_GRAVI" if gravi else ("OK_CON_AVVISI" if (avvisi or avvisi_estrazione) else "OK"),
        "n_controlli": len(controlli), "n_gravi": len(gravi), "n_avvisi": len(avvisi),
        "versi": N, "terzine": len(terzine), "verso_senza_numero": mancanti,
        "paragrafi_parafrasi": len(par_items), "mappa_parafrasi": "stimata (%s)" % ("override" if override is not None else "euristica") if mappa_ok else "non calcolabile",
        "note": len(note), "epigrafi": len(epigrafi),
        "episodi": [[e["titolo"], e["da"], e["a"]] for e in episodi], "approfondimenti": [s["titolo"] for s in extra_raw],
        "immagini": len(imgs), "immagini_scaricate_ora": scaricate, "errori_download": errori_dl, "video": len(video_out),
        "link_interni": len(inte), "link_esterni": len(ext), "refusi": len(refusi),
        "refusi_da_verificare": sum(1 for r in refusi if r.get("da_verificare")), "anomalie_formali": len(anomalie),
        "osservazioni_di_contenuto": len(osserv),
        "formato_rilevato": {
            "intestazioni": sorted(stili), "titolo_con_hash": bool(tit and tit["stile"] == "hash"),
            "terzine_con_righe_vuote": con_righe_vuote, "riga_picture": any(t.strip() == "Picture" for t in F.lines),
            "sezioni_assenti": [k for k in SEZIONI_FISSE if k not in per_chiave],
            "ordine_blocchi_risorse": list(blocchi.keys()),
        },
        "avvisi_estrazione": avvisi_estrazione,
        "opzioni": {"scarica_immagini": opz.scarica_immagini, "oembed": opz.oembed, "euristica_refusi": not opz.no_euristica_refusi,
                    "override_mappa": override is not None, "refusi_noti": rp.is_file()},
        "controlli": controlli,
    }
    U.js("_report.json", rep)
    for c in controlli:
        print(c["esito"].ljust(8), ("[%s]" % c["gravita"]).ljust(8), c["controllo"], ("- " + c["dettaglio"]) if c["dettaglio"] and c["esito"] != "OK" else "")
    for a in avvisi_estrazione:
        print("AVVISO   ", a)
    print("\n%s: %d versi, %d terzine, %d episodi, %d note, %d immagini, %d video, %d refusi (%d da verificare), %d anomalie formali"
          % (rep["esito"], N, len(terzine), len(episodi), len(note), len(imgs), len(video_out), len(refusi), rep["refusi_da_verificare"], len(anomalie)))
    return 1 if gravi else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Estrazione da content.txt di un canto -> estrazione/")
    ap.add_argument("cartella")
    ap.add_argument("--out")
    ap.add_argument("--sovrascrivi", action="store_true")
    ap.add_argument("--scarica-immagini", action="store_true")
    ap.add_argument("--oembed", action="store_true")
    ap.add_argument("--url")
    ap.add_argument("--refusi")
    ap.add_argument("--mappa")
    ap.add_argument("--no-euristica-refusi", action="store_true")
    opz = ap.parse_args(argv)
    cartella = Path(opz.cartella).resolve()
    if cartella.is_file():
        cartella = cartella.parent
    if not (cartella / FONTE).is_file():
        if opz.url:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import scarica_content
            testo = scarica_content.da_url(opz.url)
            cartella.mkdir(parents=True, exist_ok=True)
            (cartella / FONTE).write_text(testo, encoding="utf-8", newline="\n")
            print("content.txt ricostruito da", opz.url, "(best effort: controllarlo prima di fidarsi dell'estrazione)")
        else:
            print("ERRORE: %s non trovato (usare --url per ricostruirlo dalla pagina)" % (cartella / FONTE), file=sys.stderr)
            return 2
    out = Path(opz.out).resolve() if opz.out else cartella / "estrazione"
    if (out / "_report.json").exists() or (out / "testo.json").exists():
        if not opz.sovrascrivi:
            print("ERRORE: %s contiene già un'estrazione. Rigenerare solo con --sovrascrivi (dopo conferma dell'utente)." % out, file=sys.stderr)
            return 3
    try:
        return estrai(cartella, out, opz)
    except SystemExit as ex:
        print(ex, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
