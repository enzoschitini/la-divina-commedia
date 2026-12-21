#!/usr/bin/env python3
"""Collega le citazioni di contenuti/notion/citazioni-celebri.md ai versi dei canti presenti in dati/.
Scrive contenuti/notion/citazioni-canti.json. Solo stdlib. Non deduce nulla a memoria:
se il canto non e' tra quelli caricati, trovato=false."""
import json, re, unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent
MD = BASE / "contenuti" / "notion" / "citazioni-celebri.md"
OUT = BASE / "contenuti" / "notion" / "citazioni-canti.json"
ROMANI = {"I":1,"II":2,"III":3,"IV":4,"V":5,"VI":6,"VII":7,"VIII":8,"IX":9,"X":10,"XI":11,"XII":12,"XIII":13,"XIV":14,"XV":15,"XVI":16,"XVII":17,"XVIII":18,"XIX":19,"XX":20,"XXI":21,"XXII":22,"XXIII":23,"XXIV":24,"XXV":25,"XXVI":26,"XXVII":27,"XXVIII":28,"XXIX":29,"XXX":30,"XXXI":31,"XXXII":32,"XXXIII":33,"XXXIV":34}

def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^\w\s]|_", "", t)
    return re.sub(r"\s+", " ", t).strip()

def carica_canti():
    canti = {}
    for f in sorted((BASE / "dati").glob("*-[0-9][0-9].js")):
        s = f.read_text(encoding="utf-8")
        d = json.loads(s[s.index("= {") + 2 : s.rindex("}") + 1])
        versi = {}
        for t in d["terzine"]:
            for n, txt in t["versi"]:
                versi[n] = txt
        canti[(d["cantica"], d["canto"])] = sorted(versi.items())
    return canti

def parse_md():
    cit, cantica, cur = [], None, None
    for riga in MD.read_text(encoding="utf-8").splitlines():
        m = re.match(r"## (INFERNO|PURGATORIO|PARADISO)\s*$", riga)
        if m:
            cantica = m.group(1).lower(); cur = None; continue
        m = re.match(r"### (\d+(?:[–-]\d+)?)\.\s*(.*)", riga)
        if m and cantica:
            cur = {"numero": m.group(1), "cantica": cantica, "titolo": m.group(2).strip(),
                   "rif": "", "quote": []}
            cit.append(cur); continue
        if cur:
            m = re.match(r"\*\((.*)\)\*\s*$", riga.strip())
            if m and not cur["rif"]: cur["rif"] = m.group(1)
            elif riga.startswith(">"):
                cur["quote"].append(re.sub(r"^>\s?", "", riga).strip())
    return cit

def frammenti_titolo(titolo):
    return [re.sub(r"\.\.\.|…", "", p).strip() for p in re.findall(r"«([^»]*)»", titolo) if p.strip()]

def cerca(frasi, versi):
    """Per ogni frase trova (da,a,intero) con finestra di 1-3 versi consecutivi che la contiene
    (prima finestre piu' corte, a partire dal verso successivo al match precedente)."""
    nv = [(n, norm(t)) for n, t in versi]
    trovati, start = [], 0
    for fr in frasi:
        nf = norm(fr)
        if not nf: continue
        hit = None
        for ini in (start, 0):
            for w in (1, 2, 3):
                for i in range(ini, len(nv) - w + 1):
                    blocco = " ".join(x[1] for x in nv[i:i+w])
                    if nf in blocco:
                        hit = (nv[i][0], nv[i+w-1][0], nf == blocco); break
                if hit: break
            if hit: break
        if hit: start = max(0, next(k for k, x in enumerate(nv) if x[0] == hit[1]))
        trovati.append(hit)
    return trovati

def main():
    canti = carica_canti()
    out = []
    for c in parse_md():
        m = re.search(r"Canto ([IVXL]+)", c["rif"])
        rom = m.group(1) if m else None
        num = ROMANI.get(rom) if rom else None
        rec = {"numero": c["numero"], "cantica": c["cantica"], "titolo": c["titolo"],
               "trovato": False, "canto": None, "verso_inizio": None, "verso_fine": None,
               "confidenza": None, "note": ""}
        if num is None:
            rec["note"] = "Il md non indica il canto: non deduco."
            out.append(rec); continue
        rec["note"] = f"Il md indica {c['cantica'].capitalize()} Canto {rom}."
        chiave = (c["cantica"], num)
        if chiave not in canti:
            rec["note"] += " Canto non presente nel sito."
            out.append(rec); continue
        frasi = c["quote"] or frammenti_titolo(c["titolo"])
        res = cerca(frasi, canti[chiave])
        ok = [r for r in res if r]
        if not ok:
            rec["note"] += " Nessun verso corrispondente nel canto caricato."
            out.append(rec); continue
        da = min(r[0] for r in ok); a = max(r[1] for r in ok)
        completa = len(ok) == len(res) and (a - da + 1) <= len(res) + 2
        rec.update(trovato=True, canto=f"{c['cantica']}-{num}", verso_inizio=da, verso_fine=a,
                   confidenza="esatta" if completa else "parziale")
        rec["note"] += f" Frasi cercate: {len(res)}, trovate: {len(ok)}" + \
                       ("" if c["quote"] else " (ricerca sul titolo: citazione senza blockquote)") + "."
        if len(ok) < len(res): rec["note"] += " Alcune frasi non trovate o fuori dal canto."
        out.append(rec)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    t = [r for r in out if r["trovato"]]
    print(f"{len(out)} citazioni, {len(t)} collegate -> {OUT}")
    for r in out:
        print(r["numero"], r["cantica"], r["trovato"], r["canto"], r["verso_inizio"], r["verso_fine"], r["confidenza"], "|", r["titolo"][:40])

main()
