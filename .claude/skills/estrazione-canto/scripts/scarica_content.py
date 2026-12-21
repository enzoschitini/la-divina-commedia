#!/usr/bin/env python3
"""Ricostruisce un `content.txt` dalla pagina Weebly di un canto (best effort).

Uso (di norma chiamato da estrai_canto.py --url):
    python -I scarica_content.py <URL> <file_di_output>

Il formato prodotto e' quello di `Inferno/13° Canto/content.txt` (riferimento canonico):
    # <Cantica>, Canto <N>, didascalia di copertina, epigrafi, ## sezioni (Argomento, episodi con (a-b),
    Interpretazione, eventuali approfondimenti, Note, Testo, Parafrasi) e infine ## RISORSE DELLA PAGINA
    (Metadati / Immagini / Video / Link interni / Link esterni).

Limiti: la struttura HTML di Weebly e' regolare ma non garantita; spazi non separabili e spazi multipli
sono ridotti a uno spazio; il risultato va SEMPRE riletto prima di fidarsi dell'estrazione. Il testo dei
versi e della parafrasi proviene dalla pagina cosi' com'e' (nessuna correzione).
"""
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
REFERER = "https://divinacommedia.weebly.com/"


class Parser(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.items = []          # ("h2", testo) ("par", testo) ("img", src, alt, didascalia) ("video", embed)
        self.links = []          # (testo, url)
        self.meta = {}
        self.og_images = []
        self.title = None
        self.in_content = False
        self.stop = False
        self.buf = None          # (tipo, [chunk])
        self.par_depth = 0
        self.skip = 0
        self.cap = None
        self.pending_img = None
        self.cur_link = None
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            k = a.get("property") or a.get("name")
            if k:
                if k == "og:image":
                    self.og_images.append(a.get("content", ""))
                else:
                    self.meta.setdefault(k, a.get("content", ""))
            return
        if tag == "title":
            self.in_title = True
        if a.get("id") == "wsite-content":
            self.in_content = True
        if tag in ("script", "style"):
            self.skip += 1
            return
        if not self.in_content or self.stop:
            return
        if tag == "h2":
            self.buf = ("h2", [])
        elif tag == "div" and "paragraph" in (a.get("class") or "").split():
            self.buf = ("par", [])
            self.par_depth = 1
        elif tag == "div" and self.buf and self.buf[0] == "par":
            self.par_depth += 1
        elif tag == "div" and self.pending_img is not None and self.buf is None:
            self.cap = []
        elif tag == "br" and self.buf is not None:
            self.buf[1].append("\n")
        elif tag == "img" and "wsite-image" in (a.get("class") or ""):
            self.pending_img = {"src": urllib.parse.urljoin(self.base, a.get("src", "")), "alt": a.get("alt")}
        elif tag == "iframe" and "youtube.com/embed/" in (a.get("src") or ""):
            self.items.append(("video", urllib.parse.urljoin("https:", a["src"])))
        elif tag == "a" and a.get("href"):
            self.cur_link = [urllib.parse.urljoin(self.base, a["href"]), []]

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
            return
        if not self.in_content or self.stop:
            return
        if tag == "a" and self.cur_link:
            t = re.sub(r"\s+", " ", "".join(self.cur_link[1]).replace("\xa0", " ")).strip()
            if t and self.buf is not None:
                self.links.append((t, self.cur_link[0]))
            self.cur_link = None
        if tag == "h2" and self.buf and self.buf[0] == "h2":
            t = "".join(self.buf[1])
            self.buf = None
            if re.sub(r"\s+", " ", t).strip().startswith("Guida ai Canti"):
                self.stop = True
                return
            self.items.append(("h2", t))
        elif tag == "div":
            if self.buf and self.buf[0] == "par":
                self.par_depth -= 1
                if self.par_depth == 0:
                    self.items.append(("par", "".join(self.buf[1])))
                    self.buf = None
            elif self.cap is not None:
                p = self.pending_img
                self.items.append(("img", p["src"], p["alt"], re.sub(r"\s+", " ", "".join(self.cap).replace("\xa0", " ")).strip()))
                self.cap, self.pending_img = None, None

    def handle_data(self, data):
        if self.in_title:
            self.title = (self.title or "") + data
        if self.skip or not self.in_content or self.stop:
            return
        if self.cur_link is not None:
            self.cur_link[1].append(data)
        if self.buf is not None:
            self.buf[1].append(data)
        elif self.cap is not None:
            self.cap.append(data)


def pulisci(testo):
    righe = []
    for r in testo.replace("\xa0", " ").split("\n"):
        r = re.sub(r"[ \t]+", " ", r).strip()
        righe.append(r)
    out = []
    for r in righe:
        if r or (out and out[-1]):
            out.append(r)
    while out and not out[-1]:
        out.pop()
    while out and not out[0]:
        out.pop(0)
    return out


def da_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": REFERER})
    with urllib.request.urlopen(req, timeout=40) as r:
        html = r.read().decode("utf-8", "replace")
    p = Parser(url)
    p.feed(html)
    out, sezione, immagini, video, primo_h2 = [], "intestazione", [], [], True
    for it in p.items:
        if it[0] == "h2":
            righe = pulisci(it[1])
            if not righe:
                continue
            testo = " ".join(righe)
            out += [("# " if primo_h2 else "## ") + testo, ""]
            if not primo_h2:
                sezione = testo
            primo_h2 = False
        elif it[0] == "par":
            righe = pulisci(it[1])
            if righe:
                out += righe + [""]
        elif it[0] == "img":
            immagini.append({"url": it[1], "didascalia": it[3], "alt": it[2], "sezione": sezione})
            if it[3]:
                out += [it[3], ""]
        elif it[0] == "video":
            m = re.search(r"/embed/([\w-]+)", it[1])
            video.append({"embed": it[1], "id": m.group(1) if m else None, "sezione": sezione})
    # risorse
    R = ["## RISORSE DELLA PAGINA", "", "Metadati:"]
    R.append("- Titolo: " + re.sub(r"\s+", " ", p.title or "").strip())
    for k, lab in (("og:title", "Titolo og"), ("og:url", "URL sorgente"), ("description", "Descrizione"),
                   ("keywords", "Parole chiave"), ("og:site_name", "Sito")):
        if p.meta.get(k):
            R.append("- %s: %s" % (lab, p.meta[k]))
    if not p.meta.get("og:url"):
        R.append("- URL sorgente: " + url)
    R += ["", "Immagini:"]
    for i, im in enumerate(immagini):
        base = im["url"].split("?")[0]
        og = [k for k, u in enumerate(p.og_images, 1) if u.split("?")[0] == base]
        R.append("- " + im["url"])
        R.append("    didascalia: " + im["didascalia"])
        if im["alt"] is not None:
            R.append("    alt: " + im["alt"])
        R.append("    sezione: " + im["sezione"])
        if og:
            R.append("    copertina: %s (og:image n.%d)" % ("COPERTINA PRINCIPALE" if og[0] == 1 else "candidata copertina", og[0]))
    R += ["", "Video:"]
    for v in video:
        R.append("- Embed: " + v["embed"])
        if v["id"]:
            R.append("    Guarda: https://www.youtube.com/watch?v=" + v["id"])
        R.append("    sezione: " + v["sezione"])
    host = urllib.parse.urlparse(url).netloc
    seen, inte, est = set(), [], []
    for t, u in p.links:
        if (t, u) in seen:
            continue
        seen.add((t, u))
        (inte if urllib.parse.urlparse(u).netloc.endswith(host) or "weebly.com" in u else est).append((t, u))
    R += ["", "Link interni:"] + ["- %s -> %s" % x for x in inte]
    R += ["", "Link esterni:"] + ["- %s -> %s" % x for x in est]
    return "\n".join(out + R) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    open(sys.argv[2], "w", encoding="utf-8", newline="\n").write(da_url(sys.argv[1]))
