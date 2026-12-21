#!/usr/bin/env python3
"""Estrae pagine Notion in Markdown (contenuti/notion/) e ricostruisce indice.json.

USO (dalla cartella "sito web"):
  python estrai-notion.py            -> prova a scaricare le pagine (API pubblica) e rigenera indice.json
  python estrai-notion.py --indice   -> rigenera solo indice.json dai .md esistenti

NOTE
- Il download funziona solo se la pagina Notion e' PUBBLICA ("Condividi sul web").
  Le 3 pagine attuali sono private: l'API pubblica restituisce recordMap vuoto. In quel
  caso lo script NON sovrascrive i .md esistenti (estratti via connettore Notion/MCP) e
  stampa un avviso. Per ri-estrarre: rendi pubblica la pagina, oppure rifai il fetch via MCP.
- Solo libreria standard (urllib). Testo preso verbatim.
"""
import json, re, sys, urllib.request, datetime, pathlib

OUT = pathlib.Path(__file__).parent / "contenuti" / "notion"
PAGINE = [
    ("citazioni-celebri.md", "Spiegazione delle citazioni più celebri della Divina Commedia", "392b4721c6fd800c8c7ffce2cfcd1777", "https://app.notion.com/p/enzoschitini/Spiegazione-delle-citazioni-pi-celebri-della-Divina-Commedia-392b4721c6fd800c8c7ffce2cfcd1777"),
    ("premesse-lettura.md", "Le premesse per leggere la Divina Commedia", "374b4721c6fd807880aefe5bf7253b31", "https://app.notion.com/p/enzoschitini/Le-premesse-per-leggere-la-Divina-Commedia-374b4721c6fd807880aefe5bf7253b31"),
    ("senso-e-morale.md", "Il senso dell'opera e la sua morale", "371b4721c6fd80849caad63cb8c52df6", "https://app.notion.com/p/enzoschitini/Il-senso-dell-opera-e-la-sua-morale-371b4721c6fd80849caad63cb8c52df6"),
]

def uuid(i): return f"{i[:8]}-{i[8:12]}-{i[12:16]}-{i[16:20]}-{i[20:]}"

def post(ep, body):
    req = urllib.request.Request("https://www.notion.so/api/v3/" + ep, json.dumps(body).encode(),
        {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    return json.load(urllib.request.urlopen(req, timeout=30))

def rich(t):
    out = ""
    for seg in t or []:
        s = seg[0]
        for f in (seg[1] if len(seg) > 1 else []):
            if f[0] == "b": s = f"**{s}**"
            elif f[0] == "i": s = f"*{s}*"
            elif f[0] == "c": s = f"`{s}`"
            elif f[0] == "a": s = f"[{s}]({f[1]})"
        out += s
    return out

def scarica(pid):
    blocks, cursor = {}, {"stack": []}
    for n in range(200):
        r = post("loadPageChunk", {"pageId": uuid(pid), "limit": 100, "cursor": cursor, "chunkNumber": n, "verticalColumns": False})
        for k, v in r.get("recordMap", {}).get("block", {}).items():
            blocks[k] = v.get("value", v).get("value", v.get("value", v))
        cursor = r.get("cursor", {"stack": []})
        if not cursor.get("stack"): break
    return blocks

def converti(blocks, pid):
    root = blocks.get(uuid(pid))
    if not root: return None
    lines = []
    def walk(bid, depth=0):
        b = blocks.get(bid)
        if not b: return
        t, p = b.get("type"), b.get("properties", {})
        txt = rich(p.get("title"))
        pre = {"header": "# ", "sub_header": "## ", "sub_sub_header": "### ", "bulleted_list": "- ",
               "numbered_list": "1. ", "quote": "> ", "callout": "> ", "to_do": "- [ ] "}.get(t, "")
        if t == "divider": lines.append("---")
        elif t == "image": lines.append(f"![]({p.get('source', [['']])[0][0]})")
        elif t == "code": lines.append("```\n" + txt + "\n```")
        elif txt or pre: lines.append("  " * depth + pre + txt)
        for c in b.get("content", []): walk(c, depth + (1 if t in ("bulleted_list", "numbered_list", "toggle") else 0))
        if t not in ("bulleted_list", "numbered_list"): lines.append("")
    lines.append("# " + rich(root["properties"]["title"]) + "\n")
    for c in root.get("content", []): walk(c)
    return "\n".join(lines)

def indice():
    voci = []
    for f, titolo, pid, url in PAGINE:
        p = OUT / f
        if not p.exists(): continue
        md = p.read_text(encoding="utf-8")
        voci.append({"titolo": titolo, "file": f, "id_notion": pid, "url": url,
            "parole": len(re.findall(r"\w+", md)), "data_estrazione": datetime.date.fromtimestamp(p.stat().st_mtime).isoformat(),
            "intestazioni": [{"livello": len(m.group(1)), "testo": m.group(2).strip()} for m in re.finditer(r"^(#{1,3}) (.+)$", md, re.M)]})
    (OUT / "indice.json").write_text(json.dumps(voci, ensure_ascii=False, indent=2), encoding="utf-8")
    print("indice.json:", len(voci), "pagine")

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if "--indice" not in sys.argv:
        for f, titolo, pid, url in PAGINE:
            try:
                md = converti(scarica(pid), pid)
            except Exception as e:
                md = None; print("errore", f, e)
            if md: (OUT / f).write_text(md, encoding="utf-8"); print("scaricato", f)
            else: print(f"AVVISO: {f} non pubblica/non scaricabile; file esistente lasciato intatto")
    indice()
