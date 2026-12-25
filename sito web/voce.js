/* Ascolto dei canti: dai dati ai tratti da leggere, e il lettore vocale. Nessun accesso al DOM. */
(function () {
  'use strict';

  function pulisci(s) { return String(s).replace(/\*\*|\*/g, '').trim(); }

  /* Spezza il testo in frasi non più lunghe di max: alcuni browser troncano le letture lunghe. */
  function frasi(s, max) {
    max = max || 200;
    var pezzi = String(s).match(/[^.;:!?\n]+[.;:!?]*|[.;:!?]+/g) || [], brevi = [], out = [], buf = '';
    pezzi.forEach(function (p) {
      p = p.trim();
      while (p.length > max) {
        var i = p.lastIndexOf(' ', max); if (i <= 0) i = max;
        brevi.push(p.slice(0, i).trim()); p = p.slice(i).trim();
      }
      if (p) brevi.push(p);
    });
    brevi.forEach(function (p) {
      if (buf && buf.length + 1 + p.length > max) { out.push(buf); buf = p; }
      else buf = buf ? buf + ' ' + p : p;
    });
    if (buf) out.push(buf);
    return out;
  }

  /* Le righe testo/parafrasi come le disegna la pagina: per episodio, terzine consecutive con lo stesso paragrafo. */
  function righe(D, epOf) {
    var out = [];
    D.episodi.forEach(function (e, ei) {
      var ultima = null;
      D.terzine.forEach(function (t) {
        if (epOf(t) !== ei) return;
        if (ultima && ultima.p === t.p) ultima.tz.push(t);
        else { ultima = { p: t.p, tz: [t] }; out.push(ultima); }
      });
    });
    return out;
  }

  function versi(t) { return t.versi.map(function (v) { return v[1]; }).join('\n'); }
  function numeri(tz) { return tz.map(function (t) { return t.n; }); }
  function dt(n) { return { s: '.terz[data-t="' + n + '"]', i: 0 }; }
  function tratto(id, testo, dove, terzine) { return { id: id, etichetta: '', testo: pulisci(testo), dove: dove, terzine: terzine }; }
  function etichetta(lista, parola) {
    lista.forEach(function (c, i) { c.etichetta = parola + ' ' + (i + 1) + ' di ' + lista.length; });
    return lista;
  }

  function riassunto(D) {
    var R = D.riassunto, out = [];
    function metti(testo, s, i) { out.push(tratto('s' + out.length, testo, [{ s: s, i: i }], [])); }
    var blocco = 0;   /* indice su tutta la pagina: due tappe possono avere lo stesso numero */
    R.intro.forEach(function (p, i) { metti(p, '.rs-intro p', i); });
    D.episodi.forEach(function (e) {
      R.tappe.forEach(function (t) {
        if (t.episodio !== e.n) return;
        var k = 0;
        t.blocchi.forEach(function (b) {
          (b.tipo === 'p' ? [b.testo] : b.tipo === 'q' ? [b.voci.join('\n')] : b.voci).forEach(function (x) {
            metti(k === 0 ? t.titolo + '.\n' + x : x, '#col .rs-t .rs-b, #col .rs-t li', blocco++); k++;
          });
        });
      });
    });
    R.chiusa.forEach(function (p, i) { metti(p, '.rs-end p', i); });
    (D.senso || []).forEach(function (p, i) { metti(p, '#riass-senso p', i); });
    return etichetta(out, 'parte');
  }

  function tratti(D, vista, epOf) {
    var T = D.terzine, P = D.paragrafi;
    if (vista === 'riass') return riassunto(D);
    if (vista === 'para') {
      var visti = {}, out = [];
      righe(D, epOf).forEach(function (r) {
        if (visti[r.p]) return; visti[r.p] = true;
        var p = P[r.p];
        var c = tratto('p' + p.n, p.testo, [{ s: '#row-' + p.n + ' .p', i: 0 }], numeri(T.filter(function (t) { return t.p === r.p; })));
        c.etichetta = 'paragrafo ' + p.n + ' di ' + P.length;
        out.push(c);
      });
      return out;
    }
    if (vista === 'both') {
      var detti = {};
      return etichetta(righe(D, epOf).map(function (r, i) {
        var testo = r.tz.map(versi).join('\n');
        if (!detti[r.p]) testo += '\n' + P[r.p].testo;
        detti[r.p] = true;
        return tratto('r' + i, testo, r.tz.map(function (t) { return dt(t.n); }).concat({ s: '#col .row .p', i: i }), numeri(r.tz));
      }), 'passo');
    }
    return T.map(function (t) {
      var c = tratto('t' + t.n, versi(t), [dt(t.n)], [t.n]);
      c.etichetta = 'terzina ' + t.n + ' di ' + T.length;
      return c;
    });
  }

  function inizioParola(testo, p) { return testo.lastIndexOf(' ', p) + 1; }

  /* Il lettore: legge un tratto alla volta, frase per frase. La pausa annulla la lettura e ricorda
     il punto raggiunto: al play riparte da lì. La pausa nativa del browser non è affidabile. */
  function creaLettore(o) {
    var synth = o.synth, Utterance = o.Utterance, adesso = o.adesso || Date.now;
    var lista = [], i = 0, s = 'fermo', gen = 0, corrente = null, ripresa = null;
    var cps = 14;   /* caratteri al secondo a velocità 1: corretto dopo ogni frase ascoltata per intero */
    var opz = { rate: 1, voce: null, modo: 'tutto' };

    function stato() { return { s: s, i: i }; }
    function segnala(errore) { var x = stato(); if (errore) x.errore = errore; o.onStato(x); }
    /* ogni annullamento apre una nuova generazione: gli eventi in ritardo della precedente si ignorano */
    function zitto() { gen++; corrente = null; synth.cancel(); }

    /* Il punto raggiunto: la parola annunciata dal browser; se la voce non la annuncia (quelle online),
       una stima dal tempo trascorso, indietro di una parola per non saltare niente. */
    function punto() {
      var c = corrente; if (!c) return null;
      var p = c.parola;
      if (p === null) {
        p = Math.min(Math.floor((adesso() - c.inizio) / 1000 * cps * c.u.rate), c.u.text.length - 1);
        p = inizioParola(c.u.text, p);
        if (p > 0) p = inizioParola(c.u.text, p - 2);
      }
      return { k: c.k, da: c.base + p };
    }

    function parla(dove) {
      zitto(); ripresa = null;
      if (!lista.length) return;
      var mia = gen, parti = frasi(lista[i].testo), k = dove ? dove.k : 0, base = dove ? dove.da : 0;
      s = 'leggendo'; segnala();
      (function prossima() {
        var u = new Utterance(parti[k].slice(base));
        var qui = { u: u, k: k, base: base, inizio: adesso(), parola: null };
        base = 0;
        u.lang = 'it-IT'; u.rate = opz.rate;
        if (opz.voce) u.voice = opz.voce;
        u.onstart = function () { qui.inizio = adesso(); };
        u.onboundary = function (ev) { if (!ev.name || ev.name === 'word') qui.parola = ev.charIndex; };
        u.onend = function () {
          if (mia !== gen) return;
          var secondi = (adesso() - qui.inizio) / 1000;
          if (u.text.length >= 40 && secondi > 0) cps = u.text.length / secondi / u.rate;
          if (++k < parti.length) prossima(); else finito();
        };
        u.onerror = function (ev) {
          if (mia !== gen) return;
          gen++; corrente = null; s = 'fermo'; segnala((ev && ev.error) || 'errore');
        };
        corrente = qui;   /* senza un riferimento Chrome può perdere gli eventi */
        synth.speak(u);
      })();
    }
    function finito() {
      if (i >= lista.length - 1) { s = 'fine'; segnala(); }
      else if (opz.modo === 'passi') { s = 'attesa'; segnala(); }
      else { i++; parla(); }
    }
    function limita(n) { return Math.max(0, Math.min(n, lista.length - 1)); }
    function vai(n) { if (!lista.length) return; i = limita(n); parla(); }

    return {
      carica: function (tratti, n) { zitto(); ripresa = null; lista = tratti; i = limita(n || 0); s = 'fermo'; segnala(); },
      play: function () {
        if (s === 'leggendo') return;
        if (s === 'attesa') i = limita(i + 1); else if (s === 'fine') i = 0;
        parla(ripresa);
      },
      pausa: function () { if (s !== 'leggendo') return; ripresa = punto(); zitto(); s = 'fermo'; segnala(); },
      vai: vai,
      precedente: function () { vai(i - 1); },
      successivo: function () { vai(i + 1); },
      imposta: function (x) { Object.keys(x).forEach(function (k) { opz[k] = x[k]; }); },
      stato: stato
    };
  }

  window.Voce = { pulisci: pulisci, frasi: frasi, tratti: tratti, creaLettore: creaLettore };
})();
